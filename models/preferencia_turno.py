"""Modelo de preferencias de turno por empleado.

Este módulo pertenece a la capa de datos. Registra señales blandas que la IA
usa para favorecer o penalizar asignaciones sin bloquear la cobertura.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class PreferenciaTurno(db.Model):
    """Preferencia activa o histórica de un empleado sobre un turno."""

    __tablename__ = "preferencias_turno"

    id_preferencia = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(
        db.Integer,
        db.ForeignKey("empleados.id_empleado"),
        nullable=False,
    )
    id_turno = db.Column(
        db.Integer,
        db.ForeignKey("turnos.id_turno"),
        nullable=False,
    )
    tipo_preferencia = db.Column(db.String(20), nullable=False)
    peso = db.Column(db.Integer, nullable=False)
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
    _activo_unico = db.Column(
        "activo_unico",
        db.Integer,
        # Solo una preferencia activa por empleado y turno; las inactivas quedan
        # como historial y no intervienen en la optimización.
        db.Computed(
            "CASE WHEN activo = 1 THEN 1 ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )

    __table_args__ = (
        db.UniqueConstraint(
            "id_empleado",
            "id_turno",
            "activo_unico",
            name="uq_preferencias_turno_activa",
        ),
        db.CheckConstraint(
            "tipo_preferencia IN ('PREFERIDO', 'EVITAR')",
            name="ck_preferencias_turno_tipo",
        ),
        db.CheckConstraint(
            "peso > 0",
            name="ck_preferencias_turno_peso_positivo",
        ),
    )

    empleado = db.relationship(
        "Empleado",
        back_populates="preferencias_turno",
        lazy=True,
    )
    turno = db.relationship(
        "Turno",
        back_populates="preferencias_turno",
        lazy=True,
    )
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="preferencias_creadas",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="preferencias_actualizadas",
        lazy=True,
    )

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return (
            f"<PreferenciaTurno {self.id_empleado} - "
            f"Turno {self.id_turno}>"
        )

    def to_dict(self):
        """Serializa la preferencia para formularios y respuestas JSON."""

        return {
            "id_preferencia": self.id_preferencia,
            "id_empleado": self.id_empleado,
            "id_turno": self.id_turno,
            "tipo_preferencia": self.tipo_preferencia,
            "peso": self.peso,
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
