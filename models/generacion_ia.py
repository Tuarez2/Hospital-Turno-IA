from database.connection import db


class GeneracionIA(db.Model):
    __tablename__ = "generaciones_ia"

    id_generacion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    algoritmo = db.Column(db.String(100), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)
    fitness = db.Column(db.Numeric(10, 4), nullable=True)
    tiempo_ejecucion_seg = db.Column(db.Numeric(10, 2), nullable=True)
    fecha_generacion = db.Column(db.DateTime, nullable=False)
    estado = db.Column(db.String(30), nullable=False)
    observaciones = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

    horarios = db.relationship("Horario", back_populates="generacion", lazy=True)

    def __repr__(self):
        return f"<GeneracionIA {self.id_generacion} - {self.estado}>"
