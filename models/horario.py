"""Modelo principal de horarios generados o gestionados manualmente.

Este módulo pertenece a la capa de datos. Almacena el rango, estado, área y
métricas globales de un horario; sus asignaciones viven en HorarioDetalle.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class Horario(db.Model):
    """Cabecera de un horario semanal o por rango de fechas."""

    __tablename__ = "horarios"

    id_horario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(150), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)
    id_area = db.Column(db.Integer, db.ForeignKey("areas.id_area"), nullable=True)
    estado = db.Column(db.String(20), nullable=False)
    fitness_score = db.Column(db.Numeric(10, 2), nullable=True)
    penalizaciones = db.Column(db.Text, nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    creado_por = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id_usuario"),
        nullable=True,
    )
    actualizado_por = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id_usuario"),
        nullable=True,
    )
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    __table_args__ = (
        # Los estados delimitan el ciclo de vida esperado por API, IA y frontend.
        db.CheckConstraint(
            "estado IN ('BORRADOR', 'GENERADO', 'APROBADO', 'CANCELADO')",
            name="ck_horarios_estado",
        ),
        db.CheckConstraint(
            "fecha_fin >= fecha_inicio",
            name="ck_horarios_rango_fechas",
        ),
    )

    detalles = db.relationship(
        "HorarioDetalle",
        back_populates="horario",
        lazy=True,
    )
    area = db.relationship("Area", back_populates="horarios", lazy=True)
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="horarios_creados",
        lazy=True,
    )

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Horario {self.nombre}>"

    def to_dict(self):
        """Serializa la cabecera del horario para listados y detalle."""

        return {
            "id_horario": self.id_horario,
            "nombre": self.nombre,
            "fecha_inicio": (
                self.fecha_inicio.isoformat() if self.fecha_inicio else None
            ),
            "fecha_fin": self.fecha_fin.isoformat() if self.fecha_fin else None,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "area": self.area.to_dict() if self.area else None,
            "estado": self.estado,
            "fitness_score": (
                float(self.fitness_score) if self.fitness_score is not None else None
            ),
            "penalizaciones": self.penalizaciones,
            "activo": self.activo,
            "creado_por": self.creado_por,
            "actualizado_por": self.actualizado_por,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
