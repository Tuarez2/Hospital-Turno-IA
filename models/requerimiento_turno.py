"""Modelo de requerimientos de cobertura por turno, cargo y área.

Este módulo pertenece a la capa de datos. Define cuántas personas se necesitan
para una fecha concreta o como plantilla global reutilizable por día de semana.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class RequerimientoTurno(db.Model):
    """Cantidad requerida de empleados para cubrir un turno y cargo."""

    __tablename__ = "requerimientos_turno"

    id_requerimiento = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fecha = db.Column(db.Date, nullable=True)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("cargos.id_cargo"), nullable=False)
    id_area = db.Column(db.Integer, db.ForeignKey("areas.id_area"), nullable=True)
    cantidad_requerida = db.Column(db.Integer, nullable=False)
    tipo_requerimiento = db.Column(db.String(20), nullable=False, default="GLOBAL")
    dia_semana = db.Column(db.Integer, nullable=True)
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
        # La columna calculada permite duplicados históricos inactivos y mantiene
        # única la versión activa de la misma regla de cobertura.
        db.Computed(
            "CASE WHEN activo = 1 THEN 1 ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )

    __table_args__ = (
        db.UniqueConstraint(
            "tipo_requerimiento",
            "fecha",
            "id_turno",
            "id_cargo",
            "id_area",
            "activo_unico",
            name="uq_requerimientos_turno_activo",
        ),
        db.CheckConstraint(
            "cantidad_requerida > 0",
            name="ck_requerimientos_turno_cantidad_positiva",
        ),
        db.CheckConstraint(
            "tipo_requerimiento IN ('GLOBAL', 'FECHA')",
            name="ck_requerimientos_turno_tipo",
        ),
        db.CheckConstraint(
            "dia_semana IS NULL OR (dia_semana >= 1 AND dia_semana <= 7)",
            name="ck_requerimientos_turno_dia_semana",
        ),
    )

    turno = db.relationship("Turno", back_populates="requerimientos_turno", lazy=True)
    cargo = db.relationship("Cargo", back_populates="requerimientos_turno", lazy=True)
    area = db.relationship("Area", back_populates="requerimientos_turno", lazy=True)
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="requerimientos_creados",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="requerimientos_actualizados",
        lazy=True,
    )

    def __init__(self, **kwargs):
        """Infere el tipo de requerimiento cuando el llamador no lo envía."""

        if "tipo_requerimiento" not in kwargs:
            kwargs["tipo_requerimiento"] = "FECHA" if kwargs.get("fecha") else "GLOBAL"
        if kwargs["tipo_requerimiento"] == "GLOBAL":
            kwargs["fecha"] = None
        super().__init__(**kwargs)

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<RequerimientoTurno Turno {self.id_turno} - Cargo {self.id_cargo}>"

    def to_dict(self):
        """Serializa el requerimiento para API, frontend e IA."""

        return {
            "id_requerimiento": self.id_requerimiento,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_cargo": self.id_cargo,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "cantidad_requerida": self.cantidad_requerida,
            "tipo_requerimiento": self.tipo_requerimiento,
            "dia_semana": self.dia_semana,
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
