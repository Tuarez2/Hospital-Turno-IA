"""Modelo de solicitudes de permiso del personal.

Este módulo pertenece a la capa de datos. Los permisos aprobados bloquean
asignaciones de horario y los pendientes alimentan alertas operativas.
"""

from database.connection import db


class SolicitudPermiso(db.Model):
    """Solicitud de ausencia o permiso laboral de un empleado."""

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
        """Devuelve una representación corta útil para depuración."""

        return f"<SolicitudPermiso {self.id_empleado} - {self.tipo}>"

    def to_dict(self):
        """Serializa el permiso junto con datos básicos del empleado."""

        return {
            "id_permiso": self.id_permiso,
            "id_empleado": self.id_empleado,
            "tipo": self.tipo,
            "fecha_inicio": (
                self.fecha_inicio.isoformat() if self.fecha_inicio else None
            ),
            "fecha_fin": self.fecha_fin.isoformat() if self.fecha_fin else None,
            "motivo": self.motivo,
            "estado": self.estado,
            "fecha_solicitud": (
                self.fecha_solicitud.isoformat()
                if self.fecha_solicitud
                else None
            ),
            "fecha_respuesta": (
                self.fecha_respuesta.isoformat()
                if self.fecha_respuesta
                else None
            ),
            "aprobado_por": self.aprobado_por,
            "observaciones": self.observaciones,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
            "empleado": (
                {
                    "id_empleado": self.empleado.id_empleado,
                    "nombres": self.empleado.nombres,
                    "apellidos": self.empleado.apellidos,
                    "nombre_completo": (
                        f"{self.empleado.nombres} {self.empleado.apellidos}"
                    ),
                }
                if self.empleado
                else None
            ),
        }
