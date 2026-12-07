
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from app.repositories.reporte_repo import ReporteRepository
from app.api.rutas_auth import validar_administrador


router = APIRouter(prefix="/reportes", tags=["Reportes"])

repo = ReporteRepository()


def consultar_datos(id_actividad, id_categoria, fecha_inicio, fecha_fin):

    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final"
        )

    try:
        return repo.obtener_reporte(
            id_actividad=id_actividad,
            id_categoria=id_categoria,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )

    except Exception as e:
        print(f"Error al consultar reporte: {e}")
        raise HTTPException(
            status_code=500,
            detail="No se pudo consultar el reporte"
        )


@router.get("/asistencias")
def generar_reporte_asistencias(
    id_actividad: int = Query(None),
    id_categoria: int = Query(None),
    fecha_inicio: date = Query(None),
    fecha_fin: date = Query(None),
    administrador: dict = Depends(validar_administrador)
):

    resultados = consultar_datos(
        id_actividad,
        id_categoria,
        fecha_inicio,
        fecha_fin
    )

    return {
        "total_registros": len(resultados),
        "resultados": resultados
    }


@router.get("/asistencias/excel")
def exportar_reporte_excel(
    id_actividad: int = Query(None),
    id_categoria: int = Query(None),
    fecha_inicio: date = Query(None),
    fecha_fin: date = Query(None),
    administrador: dict = Depends(validar_administrador)
):

    resultados = consultar_datos(
        id_actividad,
        id_categoria,
        fecha_inicio,
        fecha_fin
    )

    try:
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Reporte de asistencia"

        hoja.merge_cells("A1:H1")
        hoja["A1"] = "INSTITUCIÓN UNIVERSITARIA DE BARRANQUILLA"
        hoja["A1"].font = Font(
            bold=True,
            size=15,
            color="FFFFFF"
        )
        hoja["A1"].fill = PatternFill(
            "solid",
            fgColor="087E8B"
        )
        hoja["A1"].alignment = Alignment(horizontal="center")

        hoja.merge_cells("A2:H2")
        hoja["A2"] = "REPORTE DE ASISTENCIA A ACTIVIDADES"
        hoja["A2"].font = Font(
            bold=True,
            size=12,
            color="FFFFFF"
        )
        hoja["A2"].fill = PatternFill(
            "solid",
            fgColor="0B5963"
        )
        hoja["A2"].alignment = Alignment(horizontal="center")

        hoja.append([])
        hoja.append([
            "Nombres",
            "Apellidos",
            "Documento",
            "Correo institucional",
            "Actividad",
            "Categoría",
            "Fecha",
            "Estado de asistencia"
        ])

        encabezado = 4

        for celda in hoja[encabezado]:
            celda.font = Font(bold=True, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor="087E8B")
            celda.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True
            )

        for registro in resultados:
            hoja.append([
                registro["nombres"],
                registro["apellidos"],
                registro["numero_documento"],
                registro["correo_institucional"],
                registro["actividad"],
                registro["categoria"],
                registro["fecha"].strftime("%d/%m/%Y")
                if registro["fecha"] else "",
                registro["estado_asistencia"]
            ])

        anchos = [20, 22, 16, 32, 30, 18, 15, 22]

        for indice, ancho in enumerate(anchos, start=1):
            hoja.column_dimensions[
                get_column_letter(indice)
            ].width = ancho

        for fila in hoja.iter_rows(min_row=5):
            for celda in fila:
                celda.alignment = Alignment(
                    vertical="center",
                    wrap_text=True
                )
                celda.border = Border(
                    bottom=Side(
                        style="thin",
                        color="D9E2F3"
                    )
                )

        hoja.freeze_panes = "A5"
        hoja.auto_filter.ref = f"A4:H{hoja.max_row}"

        archivo = BytesIO()
        libro.save(archivo)
        archivo.seek(0)

        return StreamingResponse(
            archivo,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition":
                'attachment; filename="reporte_asistencias.xlsx"'
            }
        )

    except Exception as e:
        print(f"Error al exportar Excel: {e}")
        raise HTTPException(
            status_code=500,
            detail="No se pudo generar el archivo Excel"
        )


@router.get("/asistencias/pdf")
def exportar_reporte_pdf(
    id_actividad: int = Query(None),
    id_categoria: int = Query(None),
    fecha_inicio: date = Query(None),
    fecha_fin: date = Query(None),
    administrador: dict = Depends(validar_administrador)
):

    resultados = consultar_datos(
        id_actividad,
        id_categoria,
        fecha_inicio,
        fecha_fin
    )

    try:
        archivo = BytesIO()

        documento = SimpleDocTemplate(
            archivo,
            pagesize=landscape(letter),
            rightMargin=1.2 * cm,
            leftMargin=1.2 * cm,
            topMargin=1.2 * cm,
            bottomMargin=1.2 * cm
        )

        estilos = getSampleStyleSheet()

        titulo = ParagraphStyle(
            "TituloInstitucional",
            parent=estilos["Title"],
            fontSize=15,
            textColor=colors.HexColor("#087E8B"),
            alignment=TA_CENTER,
            spaceAfter=8
        )

        subtitulo = ParagraphStyle(
            "Subtitulo",
            parent=estilos["Normal"],
            fontSize=11,
            alignment=TA_CENTER,
            spaceAfter=15
        )

        contenido = []

        contenido.append(
            Paragraph(
                "INSTITUCIÓN UNIVERSITARIA DE BARRANQUILLA",
                titulo
            )
        )

        contenido.append(
            Paragraph(
                "REPORTE DE ASISTENCIA A ACTIVIDADES",
                subtitulo
            )
        )

        contenido.append(
            Paragraph(
                f"<b>Total de registros:</b> {len(resultados)}",
                estilos["Normal"]
            )
        )

        contenido.append(Spacer(1, 12))

        datos = [[
            "Nombres",
            "Apellidos",
            "Documento",
            "Correo institucional",
            "Actividad",
            "Categoría",
            "Fecha",
            "Asistencia"
        ]]

        for registro in resultados:
            datos.append([
                str(registro["nombres"]),
                str(registro["apellidos"]),
                str(registro["numero_documento"]),
                str(registro["correo_institucional"]),
                str(registro["actividad"]),
                str(registro["categoria"]),
                registro["fecha"].strftime("%d/%m/%Y")
                if registro["fecha"] else "",
                str(registro["estado_asistencia"])
            ])

        tabla = Table(
            datos,
            repeatRows=1,
            colWidths=[
                2.5 * cm,
                2.7 * cm,
                2.1 * cm,
                4.2 * cm,
                3.5 * cm,
                2.3 * cm,
                2 * cm,
                2.7 * cm
            ]
        )

        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#087E8B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.4,
             colors.HexColor("#B7C9CC")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#EAF5F6")
            ]),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
        ]))

        contenido.append(tabla)

        documento.build(contenido)

        archivo.seek(0)

        return StreamingResponse(
            archivo,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                'attachment; filename="reporte_asistencias.pdf"'
            }
        )

    except Exception as e:
        print(f"Error al exportar PDF: {e}")
        raise HTTPException(
            status_code=500,
            detail="No se pudo generar el archivo PDF"
        )
