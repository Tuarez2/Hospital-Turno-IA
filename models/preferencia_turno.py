from database.connection import db


class PreferenciaTurno(db.Model):
    __tablename__ = "preferencias_turno"

    id_preferencia = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    prioridad = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("id_empleado", "id_turno", name="uq_empleado_turno"),
    )

    empleado = db.relationship("Empleado", back_populates="preferencias_turno", lazy=True)
    turno = db.relationship("Turno", back_populates="preferencias_turno", lazy=True)

    def __repr__(self):
        return f"<PreferenciaTurno {self.id_empleado} - Turno {self.id_turno}>"
