from datetime import date

from sqlalchemy import func

from models.area import Area
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from services.ia.horario_ia_service import HorarioIaService


class DashboardService:
    @staticmethod
    def resumen():
        hoy = date.today()
        empleados_activos = Empleado.query.filter_by(activo=True).count()
        turnos_activos = Turno.query.filter_by(activo=True).count()

        detalles_hoy = (
            HorarioDetalle.query.join(Horario)
            .filter(Horario.activo.is_(True), HorarioDetalle.fecha == hoy)
            .all()
        )
        requeridos_hoy = (
            RequerimientoTurno.query.filter(
                RequerimientoTurno.activo.is_(True),
                RequerimientoTurno.fecha == hoy,
            )
            .with_entities(func.coalesce(func.sum(RequerimientoTurno.cantidad_requerida), 0))
            .scalar()
            or 0
        )
        asignados_hoy = len(detalles_hoy)
        if requeridos_hoy:
            cobertura_actual = min(100, round((asignados_hoy / requeridos_hoy) * 100))
        else:
            cobertura_actual = None
        conflictos = max(0, int(requeridos_hoy) - asignados_hoy) if requeridos_hoy else 0

        turnos_hoy = DashboardService._turnos_desde_detalles(detalles_hoy)

        permisos_pendientes = SolicitudPermiso.query.filter_by(
            estado="PENDIENTE"
        ).count()
        disponibilidades_hoy = Disponibilidad.query.filter_by(fecha=hoy).count()
        alertas = DashboardService._alertas(
            conflictos,
            permisos_pendientes,
            disponibilidades_hoy,
        )

        return {
            "empleados_activos": empleados_activos,
            "turnos_dia": asignados_hoy,
            "cobertura_actual": cobertura_actual,
            "cobertura_estado": (
                "sin_requerimientos" if requeridos_hoy == 0 else "calculada"
            ),
            "requerimientos_hoy": int(requeridos_hoy),
            "conflictos": conflictos,
            "turnos_hoy": turnos_hoy,
            "alertas": alertas,
            "actividad_reciente": DashboardService._actividad_reciente(),
            "resumen_ia": DashboardService._resumen_ia(
                cobertura_actual,
                conflictos,
                requeridos_hoy,
                asignados_hoy,
            ),
            "nota_calculo": (
                "Cobertura y conflictos se calculan desde requerimientos y "
                "asignaciones reales de la fecha actual."
            ),
        }

    @staticmethod
    def _turnos_desde_detalles(detalles):
        turnos = []
        for detalle in detalles[:8]:
            empleado = detalle.empleado
            turnos.append(
                {
                    "empleado": (
                        f"{empleado.nombres} {empleado.apellidos}"
                        if empleado
                        else "Empleado no disponible"
                    ),
                    "cargo": detalle.cargo.nombre if detalle.cargo else "",
                    "area": detalle.area.nombre if detalle.area else "",
                    "turno": detalle.turno.nombre if detalle.turno else "",
                    "estado": "Cubierto",
                }
            )
        return turnos

    @staticmethod
    def _alertas(conflictos, permisos_pendientes, disponibilidades_hoy):
        alertas = []
        if conflictos:
            alertas.append(
                f"Hay {conflictos} cobertura(s) pendiente(s) para hoy."
            )
        if permisos_pendientes:
            alertas.append(
                f"{permisos_pendientes} permiso(s) pendiente(s) de revisión."
            )
        if not disponibilidades_hoy:
            alertas.append("No hay disponibilidad registrada para hoy.")
        if not alertas:
            alertas.append("Operación sin alertas críticas registradas.")
        return alertas

    @staticmethod
    def _resumen_ia(cobertura_actual, conflictos, requeridos_hoy, asignados_hoy):
        if not requeridos_hoy:
            return (
                "No hay requerimientos activos para hoy. Carga requerimientos "
                "para calcular cobertura y generar propuestas."
            )
        if not asignados_hoy:
            return (
                "Hay requerimientos activos para hoy, pero no existe un horario "
                "con asignaciones reales para la fecha."
            )
        if conflictos:
            return (
                f"La cobertura actual es {cobertura_actual}% y quedan "
                f"{conflictos} cupo(s) sin cubrir."
            )
        return "Los requerimientos de hoy están cubiertos con asignaciones reales."

    @staticmethod
    def _actividad_reciente():
        return [
            {
                "hora": "Hoy",
                "texto": f"{Empleado.query.filter_by(activo=True).count()} empleados activos en catálogo.",
            },
            {
                "hora": "Hoy",
                "texto": f"{Turno.query.filter_by(activo=True).count()} turnos activos disponibles.",
            },
            {
                "hora": "Semana",
                "texto": f"{RequerimientoTurno.query.filter_by(activo=True).count()} requerimientos activos.",
            },
        ]


class GeneradorIaService:
    @staticmethod
    def datos_base():
        empleados = Empleado.query.filter_by(activo=True).all()
        turnos = Turno.query.filter_by(activo=True).all()
        disponibilidades = Disponibilidad.query.all()
        preferencias = []
        for empleado in empleados:
            preferencias.extend(empleado.preferencias_turno)
        requerimientos = RequerimientoTurno.query.filter_by(activo=True).all()
        areas = Area.query.filter_by(activo=True).all()
        cargos = Cargo.query.filter_by(activo=True).all()

        return {
            "conteos": {
                "empleados": len(empleados),
                "turnos": len(turnos),
                "disponibilidades": len(disponibilidades),
                "preferencias": len(preferencias),
                "requerimientos": len(requerimientos),
                "areas": len(areas),
                "cargos": len(cargos),
            },
            "empleados": [empleado.to_dict() for empleado in empleados],
            "turnos": [turno.to_dict() for turno in turnos],
            "areas": [area.to_dict() for area in areas],
            "cargos": [cargo.to_dict() for cargo in cargos],
            "nota": "Datos reales para compatibilidad; el flujo principal usa /api/ia/generar-horario.",
        }

    @staticmethod
    def generar_borrador(data, actor_id=None):
        payload = dict(data or {})
        payload.setdefault("guardar_resultado", True)
        payload.setdefault("nombre", "Borrador IA")
        service = HorarioIaService.desde_request(payload, actor_id=actor_id)
        return service.ejecutar()
