import json

from database.connection import db
from utils.datetime_utils import utc_now


class GeneracionIA(db.Model):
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
        return f"<GeneracionIA {self.id_generacion} - {self.estado}>"

    @staticmethod
    def _json_or_none(value):
        if not value:
            return None
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return value

    def to_dict(self, incluir_resultado=True):
        data = {
            "id_generacion": self.id_generacion,
            "id_usuario": self.id_usuario,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "id_horario": self.id_horario,
            "algoritmo": self.algoritmo,
            "fecha_inicio": (
                self.fecha_inicio.isoformat() if self.fecha_inicio else None
            ),
            "fecha_fin": self.fecha_fin.isoformat() if self.fecha_fin else None,
            "estado": self.estado,
            "fitness": (
                float(self.fitness) if self.fitness is not None else None
            ),
            "fitness_final": (
                float(self.fitness_final)
                if self.fitness_final is not None
                else None
            ),
            "cobertura_porcentaje": (
                float(self.cobertura_porcentaje)
                if self.cobertura_porcentaje is not None
                else None
            ),
            "total_empleados": self.total_empleados,
            "total_turnos": self.total_turnos,
            "total_requerimientos": self.total_requerimientos,
            "total_asignaciones": self.total_asignaciones,
            "total_conflictos": self.total_conflictos,
            "tiempo_ejecucion_seg": (
                float(self.tiempo_ejecucion_seg)
                if self.tiempo_ejecucion_seg is not None
                else None
            ),
            "tiempo_ejecucion_ms": self.tiempo_ejecucion_ms,
            "fecha_generacion": (
                self.fecha_generacion.isoformat()
                if self.fecha_generacion
                else None
            ),
            "mensaje": self.mensaje,
            "observaciones": self.observaciones,
            "parametros": self._json_or_none(self.parametros),
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
        if incluir_resultado:
            data["resultado"] = self._json_or_none(self.resultado)
        return data
