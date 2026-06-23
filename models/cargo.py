from datetime import datetime

from database.connection import db


def utc_now():
    """Retorna UTC sin zona para mantener compatibilidad con DateTime."""
    return datetime.utcnow()


class Cargo(db.Model):
    __tablename__ = "cargos"

    id_cargo = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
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

    empleados = db.relationship("Empleado", back_populates="cargo", lazy=True)
    requerimientos_turno = db.relationship(
        "RequerimientoTurno",
        back_populates="cargo",
        lazy=True
    )
    horario_detalles = db.relationship(
        "HorarioDetalle",
        back_populates="cargo",
        lazy=True,
    )
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="cargos_creados",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="cargos_actualizados",
        lazy=True,
    )

    def __repr__(self):
        return f"<Cargo {self.nombre}>"

    def to_dict(self):
        return {
            "id_cargo": self.id_cargo,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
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
