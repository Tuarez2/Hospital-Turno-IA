from database.connection import db


class Rol(db.Model):
    __tablename__ = "roles"

    id_rol = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)

    # Relación: un rol puede tener muchos usuarios
    usuarios = db.relationship(
        "Usuario",
        back_populates="rol",
        lazy=True
    )

    def __repr__(self):
        return f"<Rol {self.nombre}>"