"""Modelo de trazabilidad de generaciones de horarios por IA.

Este módulo pertenece a la capa de datos. Conserva parámetros, métricas,
resultado y estado de cada ejecución para auditoría, historial y diagnóstico.
"""

import json

from sqlalchemy.exc import SQLAlchemyError

from database.connection import db
from utils.datetime_utils import utc_now


class GeneracionIA(db.Model):
    """Registro persistente de una ejecución del generador inteligente."""

    __tablename__ = "generaciones_ia"

    id_generacion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    id_area = db.Column(db.Integer, db.ForeignKey("areas.id_area"), nullable=True)
    id_horario = db.Column(db.Integer, db.ForeignKey("horarios.id_horario"), nullable=True)
    algoritmo = db.Column(db.String(100), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=True)
    fecha_fin = db.Column(db.Date, nullable=True)
    parametros = db.Column(db.Text, nullable=True)
    resultado = db.Column(db.Text, nullable=True)
    fitness = db.Column(db.Numeric(10, 4), nullable=True)
    fitness_final = db.Column(db.Numeric(10, 4), nullable=True)
    cobertura_porcentaje = db.Column(db.Numeric(5, 2), nullable=True)
    total_empleados = db.Column(db.Integer, nullable=True)
    total_turnos = db.Column(db.Integer, nullable=True)
    total_requerimientos = db.Column(db.Integer, nullable=True)
    total_asignaciones = db.Column(db.Integer, nullable=True)
    total_conflictos = db.Column(db.Integer, nullable=True)
    tiempo_ejecucion_seg = db.Column(db.Numeric(10, 2), nullable=True)
    tiempo_ejecucion_ms = db.Column(db.Integer, nullable=True)
    fecha_generacion = db.Column(db.DateTime, nullable=False)
    estado = db.Column(db.String(30), nullable=False)
    mensaje = db.Column(db.Text, nullable=True)
    observaciones = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    usuario = db.relationship("Usuario", lazy=True)
    area = db.relationship("Area", lazy=True)
    horario = db.relationship("Horario", lazy=True)

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<GeneracionIA {self.id_generacion} - {self.estado}>"

    @staticmethod
    def _json_or_none(value):
        """Convierte campos JSON históricos o nativos sin romper compatibilidad."""

        if not value:
            return None
        if isinstance(value, (dict, list, int, float, bool)):
            return value
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return value

    @staticmethod
    def _decimal_or_none(value):
        """Normaliza valores Decimal a float para respuestas JSON."""

        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _iso_or_none(value):
        """Convierte fechas o datetimes a texto ISO cuando existen."""

        if value is None:
            return None
        return value.isoformat() if hasattr(value, "isoformat") else str(value)

    def _relation_attr(self, relation_name, attr_name):
        """Obtiene atributos relacionados sin fallar ante sesiones incompletas."""

        try:
            relation = getattr(self, relation_name, None)
            return getattr(relation, attr_name, None) if relation else None
        except (AttributeError, SQLAlchemyError, Exception):
            return None

    def to_dict(self, incluir_resultado=True):
        """Serializa el registro de IA, opcionalmente omitiendo el resultado pesado."""

        data = {
            "id_generacion": self.id_generacion,
            "id_usuario": self.id_usuario,
            "id_area": self.id_area,
            "area_nombre": self._relation_attr("area", "nombre"),
            "id_horario": self.id_horario,
            "horario_nombre": self._relation_attr("horario", "nombre"),
            "usuario_nombre": self._relation_attr("usuario", "nombre_usuario"),
            "algoritmo": self.algoritmo,
            "fecha_inicio": self._iso_or_none(self.fecha_inicio),
            "fecha_fin": self._iso_or_none(self.fecha_fin),
            "estado": self.estado,
            "fitness": self._decimal_or_none(self.fitness),
            "fitness_final": self._decimal_or_none(self.fitness_final),
            "cobertura_porcentaje": self._decimal_or_none(
                self.cobertura_porcentaje
            ),
            "total_empleados": self.total_empleados,
            "total_turnos": self.total_turnos,
            "total_requerimientos": self.total_requerimientos,
            "total_asignaciones": self.total_asignaciones,
            "total_conflictos": self.total_conflictos,
            "tiempo_ejecucion_seg": self._decimal_or_none(
                self.tiempo_ejecucion_seg
            ),
            "tiempo_ejecucion_ms": self.tiempo_ejecucion_ms,
            "fecha_generacion": self._iso_or_none(self.fecha_generacion),
            "mensaje": self.mensaje,
            "observaciones": self.observaciones,
            "parametros": self._json_or_none(self.parametros),
            "fecha_creacion": self._iso_or_none(self.fecha_creacion),
            "fecha_actualizacion": self._iso_or_none(self.fecha_actualizacion),
        }
        if incluir_resultado:
            data["resultado"] = self._json_or_none(self.resultado)
        return data
