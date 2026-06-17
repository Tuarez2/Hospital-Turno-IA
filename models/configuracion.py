from database.connection import db


class Configuracion(db.Model):
    __tablename__ = "configuracion"

    id_configuracion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    clave = db.Column(db.String(100), unique=True, nullable=False)
    valor = db.Column(db.String(255), nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    tipo = db.Column(db.String(30), nullable=False)
    unidad = db.Column(db.String(30), nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)

    def __repr__(self):
        return f"<Configuracion {self.clave}>"
