from database.connection import db


class Disponibilidad(db.Model):
    __tablename__ = "disponibilidad"

    id_disponibilidad = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    disponible = db.Column(db.Boolean, nullable=False)
    observacion = db.Column(db.Text, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("id_empleado", "fecha", name="uq_empleado_fecha"),
    )

    empleado = db.relationship("Empleado", back_populates="disponibilidades", lazy=True)

    def __repr__(self):
        return f"<Disponibilidad {self.id_empleado} - {self.fecha}>"
