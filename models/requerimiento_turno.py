from database.connection import db


class RequerimientoTurno(db.Model):
    __tablename__ = "requerimientos_turno"

    id_requerimiento = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("cargos.id_cargo"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("id_turno", "id_cargo", name="uq_turno_cargo"),
    )

    turno = db.relationship("Turno", back_populates="requerimientos_turno", lazy=True)
    cargo = db.relationship("Cargo", back_populates="requerimientos_turno", lazy=True)

    def __repr__(self):
        return f"<RequerimientoTurno Turno {self.id_turno} - Cargo {self.id_cargo}>"
