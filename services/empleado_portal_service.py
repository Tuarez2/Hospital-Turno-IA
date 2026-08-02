"""Servicios del portal de empleado.

Este módulo pertenece a la capa de servicios. Expone solo la información del
empleado autenticado: perfil, horario aprobado, permisos propios y cambio de
contraseña.
"""

from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from services.permiso_service import PermisoService
from utils.datetime_utils import utc_now
from utils.validators import validate_password


class EmpleadoPortalServiceError(Exception):
    """Error controlado del portal de empleado."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class EmpleadoPortalService:
    """Casos de uso disponibles para usuarios con rol Empleado."""

    @staticmethod
    def perfil(usuario):
        """Devuelve la ficha laboral del usuario autenticado."""

        empleado = EmpleadoPortalService._empleado_actual(usuario)
        data = empleado.to_dict()
        data["nombre_completo"] = f"{empleado.nombres} {empleado.apellidos}"
        data["rol"] = empleado.usuario.rol.nombre if empleado.usuario and empleado.usuario.rol else None
        return data

    @staticmethod
    def mi_horario(usuario):
        """Lista únicamente turnos aprobados del empleado autenticado."""

        empleado = EmpleadoPortalService._empleado_actual(usuario)

        detalles = (
            HorarioDetalle.query.join(Horario)
            .filter(
                Horario.activo.is_(True),
                Horario.estado == "APROBADO",
                HorarioDetalle.id_empleado == empleado.id_empleado,
            )
            .order_by(HorarioDetalle.fecha.asc())
            .all()
        )
        turnos = [
            EmpleadoPortalService._detalle_to_turno(detalle)
            for detalle in detalles
        ]

        total_horas = sum(item.get("horas", 0) for item in turnos)
        return {
            "empleado": {
                "id_empleado": empleado.id_empleado,
                "nombre_completo": f"{empleado.nombres} {empleado.apellidos}",
                "area": empleado.area.nombre if empleado.area else None,
            },
            "turnos": turnos,
            "proximo_turno": turnos[0] if turnos else None,
            "total_horas": total_horas,
            "mensaje": None if turnos else "Aún no tienes horarios publicados.",
        }

    @staticmethod
    def mis_permisos(usuario):
        empleado = EmpleadoPortalService._empleado_actual(usuario)
        permisos = PermisoService.listar_permisos_empleado(empleado.id_empleado)
        return {
            "permisos": [permiso.to_dict() for permiso in permisos],
            "total": len(permisos),
        }

    @staticmethod
    def solicitar_permiso(usuario, data):
        empleado = EmpleadoPortalService._empleado_actual(usuario)
        payload = dict(data or {})
        payload["id_empleado"] = empleado.id_empleado
        payload["estado"] = "PENDIENTE"
        permiso = PermisoService.crear_permiso(payload)
        return {"permiso": permiso.to_dict()}

    @staticmethod
    def cambiar_password(usuario, data):
        """Cambia contraseña validando la actual y la política de seguridad."""

        EmpleadoPortalService._empleado_actual(usuario)
        if not isinstance(data, dict):
            raise EmpleadoPortalServiceError(
                "Los datos deben ser un objeto",
                "BAD_REQUEST",
                400,
            )

        actual = data.get("password_actual") or ""
        nueva = data.get("password_nueva") or ""
        confirmacion = data.get("confirm_password") or ""

        if not usuario.check_password(actual):
            raise EmpleadoPortalServiceError(
                "La contraseña actual no es correcta",
                "INVALID_CURRENT_PASSWORD",
                400,
            )
        valid, message = validate_password(nueva)
        if not valid:
            raise EmpleadoPortalServiceError(message, "INVALID_PASSWORD", 400)
        if nueva != confirmacion:
            raise EmpleadoPortalServiceError(
                "La confirmación de contraseña no coincide",
                "PASSWORD_CONFIRMATION_MISMATCH",
                400,
            )
        if actual == nueva:
            raise EmpleadoPortalServiceError(
                "La nueva contraseña debe ser diferente a la actual",
                "PASSWORD_UNCHANGED",
                400,
            )

        usuario.set_password(nueva)
        usuario.fecha_actualizacion = utc_now()
        from database.connection import db

        db.session.commit()
        return {"actualizado": True}

    @staticmethod
    def _empleado_actual(usuario):
        """Garantiza que la sesión tenga una ficha laboral asociada."""

        empleado = getattr(usuario, "empleado", None)
        if empleado is not None:
            return empleado
        raise EmpleadoPortalServiceError(
            "El usuario autenticado no tiene un empleado asociado",
            "EMPLEADO_PROFILE_NOT_FOUND",
            404,
        )

    @staticmethod
    def _detalle_to_turno(detalle):
        turno = detalle.turno
        horas = float(turno.duracion_horas) if turno and turno.duracion_horas else 0
        return {
            "fecha": detalle.fecha.isoformat() if detalle.fecha else None,
            "dia": detalle.fecha.strftime("%A") if detalle.fecha else "",
            "turno": turno.nombre if turno else "",
            "area": detalle.area.nombre if detalle.area else "",
            "cargo": detalle.cargo.nombre if detalle.cargo else "",
            "hora": (
                f"{turno.hora_inicio.strftime('%H:%M')} - {turno.hora_fin.strftime('%H:%M')}"
                if turno
                else ""
            ),
            "horas": horas,
        }
