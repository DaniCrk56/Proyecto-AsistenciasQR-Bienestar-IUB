
import os
import json
import secrets
import base64
from io import BytesIO
from datetime import date
from email.message import EmailMessage

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request as GoogleRequest
from googleapiclient.discovery import build

from app.core.database import Database
from app.repositories.reporte_repo import ReporteRepository
from app.api.rutas_auth import validar_administrador


router = APIRouter(
    prefix="/reportes/gmail",
    tags=["Envío de reportes por Gmail"]
)

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


class SolicitudCorreo(BaseModel):
    correo_destino: str
    id_actividad: int | None = None
    id_categoria: int | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None


def obtener_configuracion_google():
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

    if not client_id or not client_secret or not redirect_uri:
        raise HTTPException(
            status_code=500,
            detail="Faltan las variables de configuración de Google en Render."
        )

    return {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri]
        }
    }, redirect_uri


def guardar_estado(estado, code_verifier):
    db = Database()
    conn = db.get_connection()

    if not conn:
        raise HTTPException(
            status_code=500,
            detail="No se pudo conectar con la base de datos."
        )

    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO gmail_oauth_state (estado, code_verifier)
            VALUES (%s, %s)
            """,
            (estado, code_verifier)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def obtener_code_verifier(estado):
    db = Database()
    conn = db.get_connection()

    if not conn:
        raise HTTPException(
            status_code=500,
            detail="No se pudo conectar con la base de datos."
        )

    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id, code_verifier
            FROM gmail_oauth_state
            WHERE estado = %s
            AND creado > CURRENT_TIMESTAMP - INTERVAL '10 minutes'
            """,
            (estado,)
        )

        resultado = cursor.fetchone()

        if not resultado:
            raise HTTPException(
                status_code=400,
                detail="El estado de autorización no es válido o ha expirado."
            )

        return resultado["id"], resultado["code_verifier"]

    finally:
        cursor.close()
        conn.close()


def eliminar_estado(id_estado):
    db = Database()
    conn = db.get_connection()

    if not conn:
        raise HTTPException(
            status_code=500,
            detail="No se pudo conectar con la base de datos."
        )

    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM gmail_oauth_state WHERE id = %s",
            (id_estado,)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def guardar_token(token_json):
    db = Database()
    conn = db.get_connection()

    if not conn:
        raise HTTPException(
            status_code=500,
            detail="No se pudo conectar con la base de datos."
        )

    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO gmail_oauth_tokens (id, token_json, actualizado)
            VALUES (1, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (id)
            DO UPDATE SET
                token_json = EXCLUDED.token_json,
                actualizado = CURRENT_TIMESTAMP
            """,
            (token_json,)
        )

        conn.commit()

    finally:
        cursor.close()
        conn.close()


def obtener_token():
    db = Database()
    conn = db.get_connection()

    if not conn:
        raise HTTPException(
            status_code=500,
            detail="No se pudo conectar con la base de datos."
        )

    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT token_json
            FROM gmail_oauth_tokens
            WHERE id = 1
            """
        )

        resultado = cursor.fetchone()

        return resultado["token_json"] if resultado else None

    finally:
        cursor.close()
        conn.close()


def crear_excel(datos):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Reporte de asistencia"

    encabezados = [
        "Nombres",
        "Apellidos",
        "Documento",
        "Correo institucional",
        "Actividad",
        "Categoría",
        "Fecha",
        "Estado de asistencia"
    ]

    hoja.append(["INSTITUCIÓN UNIVERSITARIA DE BARRANQUILLA"])
    hoja.append(["REPORTE DE ASISTENCIA"])
    hoja.append([])
    hoja.append(encabezados)

    for fila in datos:
        hoja.append([
            fila["nombres"],
            fila["apellidos"],
            fila["numero_documento"],
            fila["correo_institucional"],
            fila["actividad"],
            fila["categoria"] or "Sin categoría",
            str(fila["fecha"]),
            fila["estado_asistencia"]
        ])

    hoja.merge_cells("A1:H1")
    hoja.merge_cells("A2:H2")

    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF", size=14)
        celda.fill = PatternFill("solid", fgColor="007F86")
        celda.alignment = Alignment(horizontal="center")

    for celda in hoja[2]:
        celda.font = Font(bold=True, color="FFFFFF", size=12)
        celda.fill = PatternFill("solid", fgColor="007F86")
        celda.alignment = Alignment(horizontal="center")

    for celda in hoja[4]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="007F86")
        celda.alignment = Alignment(horizontal="center")

    for columna in hoja.columns:
        letra = columna[0].column_letter
        hoja.column_dimensions[letra].width = min(
            max(max(len(str(c.value or "")) for c in columna) + 3, 15),
            35
        )

    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)

    return archivo.read()


def crear_pdf(datos):
    archivo = BytesIO()

    documento = SimpleDocTemplate(
        archivo,
        pagesize=landscape(letter),
        rightMargin=25,
        leftMargin=25,
        topMargin=25,
        bottomMargin=25
    )

    estilos = getSampleStyleSheet()

    contenido = [
        Paragraph(
            "<b>INSTITUCIÓN UNIVERSITARIA DE BARRANQUILLA</b>",
            estilos["Title"]
        ),
        Paragraph("REPORTE DE ASISTENCIA", estilos["Heading2"]),
        Spacer(1, 15)
    ]

    tabla_datos = [[
        "Nombres",
        "Apellidos",
        "Documento",
        "Correo",
        "Actividad",
        "Categoría",
        "Fecha",
        "Asistencia"
    ]]

    for fila in datos:
        tabla_datos.append([
            str(fila["nombres"]),
            str(fila["apellidos"]),
            str(fila["numero_documento"]),
            str(fila["correo_institucional"]),
            str(fila["actividad"]),
            str(fila["categoria"] or "Sin categoría"),
            str(fila["fecha"]),
            str(fila["estado_asistencia"])
        ])

    tabla = Table(
        tabla_datos,
        repeatRows=1,
        colWidths=[75, 75, 65, 115, 105, 75, 60, 65]
    )

    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#007F86")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#EAF5F5")
        ]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))

    contenido.append(tabla)
    documento.build(contenido)

    archivo.seek(0)
    return archivo.read()


@router.post("/autorizar")
def autorizar_gmail(administrador=Depends(validar_administrador)):
    configuracion, redirect_uri = obtener_configuracion_google()

    estado = secrets.token_urlsafe(32)

    flow = Flow.from_client_config(
        configuracion,
        scopes=SCOPES,
        state=estado
    )

    flow.redirect_uri = redirect_uri

    url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    # Guardamos también el code_verifier que Google necesita
    guardar_estado(estado, flow.code_verifier)

    return {
        "mensaje": "Abre la siguiente dirección para autorizar el envío de correos.",
        "url_autorizacion": url
    }


@router.get("/callback")
def callback_gmail(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None
):
    if error:
        raise HTTPException(
            status_code=400,
            detail=f"Google no completó la autorización: {error}"
        )

    if not code or not state:
        raise HTTPException(
            status_code=400,
            detail="No se recibió el código o el estado de autorización."
        )

    id_estado, code_verifier = obtener_code_verifier(state)

    configuracion, redirect_uri = obtener_configuracion_google()

    # Recuperamos el code_verifier guardado al generar el enlace
    flow = Flow.from_client_config(
        configuracion,
        scopes=SCOPES,
        state=state,
        code_verifier=code_verifier
    )

    flow.redirect_uri = redirect_uri

    try:
        flow.fetch_token(authorization_response=str(request.url))

    except Exception as error:
        print(f"Error OAuth Google: {error}")

        raise HTTPException(
            status_code=400,
            detail="No se pudo completar la autorización de Google. Revisa la configuración OAuth e intenta nuevamente."
        )

    credenciales = flow.credentials

    if not credenciales.refresh_token:
        raise HTTPException(
            status_code=400,
            detail="Google no entregó un token de actualización. Vuelve a autorizar y acepta los permisos."
        )

    guardar_token(credenciales.to_json())
    eliminar_estado(id_estado)

    return {
        "mensaje": "¡Gmail quedó autorizado correctamente! Ya puedes enviar los reportes desde el sistema."
    }


@router.post("/enviar")
def enviar_reporte_gmail(
    solicitud: SolicitudCorreo,
    administrador=Depends(validar_administrador)
):
    if solicitud.fecha_inicio and solicitud.fecha_fin:
        if solicitud.fecha_inicio > solicitud.fecha_fin:
            raise HTTPException(
                status_code=400,
                detail="La fecha inicial no puede ser posterior a la fecha final."
            )

    token_json = obtener_token()

    if not token_json:
        raise HTTPException(
            status_code=400,
            detail="Primero debes autorizar Gmail desde el endpoint /autorizar."
        )

    try:
        credenciales = Credentials.from_authorized_user_info(
            json.loads(token_json),
            scopes=SCOPES
        )

        if credenciales.expired and credenciales.refresh_token:
            credenciales.refresh(GoogleRequest())
            guardar_token(credenciales.to_json())

        if not credenciales.valid:
            raise HTTPException(
                status_code=401,
                detail="La autorización de Gmail expiró. Debes autorizar nuevamente."
            )

        repositorio = ReporteRepository()

        datos = repositorio.obtener_reporte(
            solicitud.id_actividad,
            solicitud.id_categoria,
            solicitud.fecha_inicio,
            solicitud.fecha_fin
        )

        if not datos:
            raise HTTPException(
                status_code=404,
                detail="No hay registros para los filtros seleccionados."
            )

        contenido_excel = crear_excel(datos)
        contenido_pdf = crear_pdf(datos)

        mensaje = EmailMessage()
        mensaje["To"] = solicitud.correo_destino
        mensaje["Subject"] = "Reporte de asistencia - Bienestar IUB"

        mensaje.set_content(
            "Cordial saludo.\n\n"
            "Adjuntamos el reporte de asistencia generado desde el sistema "
            "de gestión de eventos de Bienestar de la Institución Universitaria "
            "de Barranquilla.\n\n"
            "Se incluyen los archivos PDF y Excel correspondientes a los filtros seleccionados.\n\n"
            "Atentamente,\n"
            "Sistema de Gestión de Eventos y Asistencias - Bienestar IUB"
        )

        mensaje.add_attachment(
            contenido_pdf,
            maintype="application",
            subtype="pdf",
            filename="reporte_asistencia.pdf"
        )

        mensaje.add_attachment(
            contenido_excel,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="reporte_asistencia.xlsx"
        )

        mensaje_codificado = base64.urlsafe_b64encode(
            mensaje.as_bytes()
        ).decode()

        servicio = build(
            "gmail",
            "v1",
            credentials=credenciales,
            cache_discovery=False
        )

        servicio.users().messages().send(
            userId="me",
            body={"raw": mensaje_codificado}
        ).execute()

        guardar_token(credenciales.to_json())

        return {
            "mensaje": "Reporte enviado correctamente.",
            "destinatario": solicitud.correo_destino,
            "registros": len(datos),
            "archivos_adjuntos": [
                "reporte_asistencia.pdf",
                "reporte_asistencia.xlsx"
            ]
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error enviando reporte por Gmail: {error}")

        raise HTTPException(
            status_code=500,
            detail="No se pudo enviar el correo. Revisa la configuración y los registros del servidor."
        )
