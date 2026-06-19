from database.connection import db


class Horario(db.Model):
    __tablename__ = "horarios"

    id_horario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    id_generacion = db.Column(db.Integer, db.ForeignKey("generaciones_ia.id_generacion"), nullable=True)
    fecha = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(30), nullable=False)
    generado_por = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=False)
    observaciones = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("id_empleado", "fecha", "id_turno", name="uq_empleado_fecha_turno"),
        db.Index("ix_fecha", "fecha"),
        db.Index("ix_generacion", "id_generacion"),
    )

    empleado = db.relationship("Empleado", back_populates="horarios", lazy=True)
    turno = db.relationship("Turno", back_populates="horarios", lazy=True)
    generacion = db.relationship("GeneracionIA", back_populates="horarios", lazy=True)
    generador = db.relationship(
        "Usuario",
        foreign_keys=[generado_por],
        back_populates="horarios",
        lazy=True,
    )

    def __repr__(self):
        return f"<Horario {self.id_empleado} - {self.fecha}>"
