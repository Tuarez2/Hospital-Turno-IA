from database.connection import db


class Cargo(db.Model):
    __tablename__ = "cargos"

    id_cargo = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

    empleados = db.relationship("Empleado", back_populates="cargo", lazy=True)
    requerimientos_turno = db.relationship(
        "RequerimientoTurno",
        back_populates="cargo",
        lazy=True
    )

    def __repr__(self):
        return f"<Cargo {self.nombre}>"
