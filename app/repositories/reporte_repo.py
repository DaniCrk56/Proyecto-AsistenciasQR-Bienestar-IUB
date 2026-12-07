
from app.core.database import Database


class ReporteRepository:
    def __init__(self):
        self.db = Database()

    def obtener_reporte(self, id_actividad=None, id_categoria=None,
                        fecha_inicio=None, fecha_fin=None):

        conn = self.db.get_connection()

        if not conn:
            raise Exception("No se pudo conectar con la base de datos")

        cursor = conn.cursor()

        try:
            consulta = """
                SELECT
                    u.nombres,
                    u.apellidos,
                    u.numero_documento,
                    u.correo_institucional,
                    act.nombre AS actividad,
                    cat.nombre AS categoria,
                    act.fecha,
                    CASE
                        WHEN COUNT(asi.id) > 0 THEN 'Asistió'
                        ELSE 'No asistió'
                    END AS estado_asistencia,
                    COUNT(i.id) AS total_inscripciones
                FROM inscripcion i
                INNER JOIN usuario u
                    ON i.id_usuario = u.id
                INNER JOIN actividad act
                    ON i.id_actividad = act.id
                LEFT JOIN categoria_actividad cat
                    ON act.id_categoria = cat.id
                LEFT JOIN asistencia asi
                    ON asi.id_inscripcion = i.id
                    AND asi.estado = TRUE
                WHERE i.estado = TRUE
                AND u.estado = TRUE
                AND act.estado = TRUE
            """

            parametros = []

            if id_actividad is not None:
                consulta += " AND act.id = %s"
                parametros.append(id_actividad)

            if id_categoria is not None:
                consulta += " AND act.id_categoria = %s"
                parametros.append(id_categoria)

            if fecha_inicio is not None:
                consulta += " AND act.fecha >= %s"
                parametros.append(fecha_inicio)

            if fecha_fin is not None:
                consulta += " AND act.fecha <= %s"
                parametros.append(fecha_fin)

            consulta += """
                GROUP BY
                    i.id,
                    u.nombres,
                    u.apellidos,
                    u.numero_documento,
                    u.correo_institucional,
                    act.nombre,
                    cat.nombre,
                    act.fecha
                ORDER BY act.fecha DESC, act.nombre ASC;
            """

            cursor.execute(consulta, tuple(parametros))

            return cursor.fetchall()

        finally:
            cursor.close()
            conn.close()

