from database.connection import db


class SolicitudPermiso(db.Model):
    __tablename__ = "solicitudes_permiso"

    id_permiso = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)
    motivo = db.Column(db.Text, nullable=True)
    estado = db.Column(db.String(20), nullable=False)
    fecha_solicitud = db.Column(db.DateTime, nullable=True)
    fecha_respuesta = db.Column(db.DateTime, nullable=True)
    aprobado_por = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    observaciones = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

    empleado = db.relationship("Empleado", back_populates="solicitudes_permiso", lazy=True)
    aprobador = db.relationship(
        "Usuario",
        foreign_keys=[aprobado_por],
        back_populates="permisos_aprobados",
        lazy=True
    )

    def __repr__(self):
        return f"<SolicitudPermiso {self.id_empleado} - {self.tipo}>"
