from datetime import datetime

from database.connection import db


class RequerimientoTurno(db.Model):
    __tablename__ = "requerimientos_turno"

    id_requerimiento = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fecha = db.Column(db.Date, nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("cargos.id_cargo"), nullable=False)
    id_area = db.Column(db.Integer, db.ForeignKey("areas.id_area"), nullable=True)
    cantidad_requerida = db.Column(db.Integer, nullable=False)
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
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
    _activo_unico = db.Column(
        "activo_unico",
        db.Integer,
        db.Computed(
            "CASE WHEN activo = 1 THEN 1 ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )

    __table_args__ = (
        db.UniqueConstraint(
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

    def __repr__(self):
        return f"<RequerimientoTurno Turno {self.id_turno} - Cargo {self.id_cargo}>"

    def to_dict(self):
        return {
            "id_requerimiento": self.id_requerimiento,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_cargo": self.id_cargo,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "cantidad_requerida": self.cantidad_requerida,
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
