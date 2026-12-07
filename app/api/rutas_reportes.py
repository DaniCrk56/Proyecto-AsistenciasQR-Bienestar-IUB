
from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import date

from app.repositories.reporte_repo import ReporteRepository
from app.api.rutas_auth import validar_administrador


router = APIRouter(prefix="/reportes", tags=["Reportes"])

repo = ReporteRepository()


@router.get("/asistencias")
def generar_reporte_asistencias(
    id_actividad: int = Query(None),
    id_categoria: int = Query(None),
    fecha_inicio: date = Query(None),
    fecha_fin: date = Query(None),
    administrador: dict = Depends(validar_administrador)
):

    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final"
        )

    try:
        resultados = repo.obtener_reporte(
            id_actividad=id_actividad,
            id_categoria=id_categoria,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )

        return {
            "total_registros": len(resultados),
            "resultados": resultados
        }

    except Exception as e:
        print(f"Error al generar reporte: {e}")

        raise HTTPException(
            status_code=500,
            detail="No se pudo generar el reporte"
        )
