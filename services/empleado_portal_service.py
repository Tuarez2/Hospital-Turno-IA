from datetime import date, timedelta

from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.turno import Turno
from services.permiso_service import PermisoService


class EmpleadoPortalService:
    @staticmethod
    def perfil(usuario):
        empleado, fallback = EmpleadoPortalService._empleado_actual(usuario)
        if empleado is None:
            return {"empleado": None, "mock_controlado": True}
        data = empleado.to_dict()
        data["nombre_completo"] = f"{empleado.nombres} {empleado.apellidos}"
        data["rol"] = empleado.usuario.rol.nombre if empleado.usuario and empleado.usuario.rol else None
        data["mock_controlado"] = fallback
        return data

    @staticmethod
    def mi_horario(usuario):
        empleado, fallback = EmpleadoPortalService._empleado_actual(usuario)
        if empleado is None:
            return {
                "empleado": None,
                "turnos": [],
                "proximo_turno": None,
                "total_horas": 0,
                "mock_controlado": True,
            }

        detalles = (
            HorarioDetalle.query.join(Horario)
            .filter(
                Horario.activo.is_(True),
                HorarioDetalle.id_empleado == empleado.id_empleado,
            )
            .order_by(HorarioDetalle.fecha.asc())
            .all()
        )
        turnos = [
            EmpleadoPortalService._detalle_to_turno(detalle)
            for detalle in detalles
        ]
        if not turnos:
            turnos = EmpleadoPortalService._turnos_muestra(empleado)
            fallback = True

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
            "mock_controlado": fallback,
        }

    @staticmethod
    def mis_permisos(usuario):
        empleado, fallback = EmpleadoPortalService._empleado_actual(usuario)
        if empleado is None:
            return {"permisos": [], "total": 0, "mock_controlado": True}
        permisos = PermisoService.listar_permisos_empleado(empleado.id_empleado)
        return {
            "permisos": [permiso.to_dict() for permiso in permisos],
            "total": len(permisos),
            "mock_controlado": fallback,
        }

    @staticmethod
    def solicitar_permiso(usuario, data):
        empleado, fallback = EmpleadoPortalService._empleado_actual(usuario)
        if empleado is None:
            return {"permiso": None, "mock_controlado": True}
        payload = dict(data or {})
        payload["id_empleado"] = empleado.id_empleado
        payload["estado"] = "PENDIENTE"
        permiso = PermisoService.crear_permiso(payload)
        return {"permiso": permiso.to_dict(), "mock_controlado": fallback}

    @staticmethod
    def _empleado_actual(usuario):
        empleado = getattr(usuario, "empleado", None)
        if empleado is not None:
            return empleado, False
        empleado = Empleado.query.filter_by(activo=True).order_by(
            Empleado.id_empleado.asc()
        ).first()
        return empleado, True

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

    @staticmethod
    def _turnos_muestra(empleado):
        hoy = date.today()
        turnos = Turno.query.filter_by(activo=True).limit(5).all()
        rows = []
        for index, turno in enumerate(turnos):
            fecha = hoy + timedelta(days=index)
            rows.append(
                {
                    "fecha": fecha.isoformat(),
                    "dia": fecha.strftime("%A"),
                    "turno": turno.nombre,
                    "area": empleado.area.nombre if empleado.area else "",
                    "cargo": empleado.cargo.nombre if empleado.cargo else "",
                    "hora": (
                        f"{turno.hora_inicio.strftime('%H:%M')} - "
                        f"{turno.hora_fin.strftime('%H:%M')}"
                    ),
                    "horas": float(turno.duracion_horas or 0),
                }
            )
        return rows
