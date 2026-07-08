from collections import defaultdict
from datetime import date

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
    ESTADOS_HORARIO_VISIBLES = ("GENERADO", "APROBADO")

    @staticmethod
    def resumen():
        hoy = date.today()
        empleados_activos = Empleado.query.filter_by(activo=True).count()
        turnos_activos = Turno.query.filter_by(activo=True).count()

        detalles_hoy = (
            HorarioDetalle.query.join(Horario)
            .filter(
                Horario.activo.is_(True),
                Horario.estado.in_(DashboardService.ESTADOS_HORARIO_VISIBLES),
                HorarioDetalle.fecha == hoy,
            )
            .all()
        )
        horarios_hoy = (
            Horario.query.filter(
                Horario.activo.is_(True),
                Horario.estado.in_(DashboardService.ESTADOS_HORARIO_VISIBLES),
                Horario.fecha_inicio <= hoy,
                Horario.fecha_fin >= hoy,
            ).count()
        )
        requerimientos_hoy = (
            RequerimientoTurno.query.join(Turno)
            .filter(
                RequerimientoTurno.activo.is_(True),
                RequerimientoTurno.fecha == hoy,
                Turno.activo.is_(True),
            )
            .all()
        )
        requeridos_hoy = sum(
            int(requerimiento.cantidad_requerida or 0)
            for requerimiento in requerimientos_hoy
        )
        asignados_hoy = len(detalles_hoy)
        if requeridos_hoy:
            cobertura_actual = min(
                100,
                round((asignados_hoy / requeridos_hoy) * 100, 2),
            )
        else:
            cobertura_actual = None

        conflictos_detalle = DashboardService._conflictos_desde_detalles(
            detalles_hoy,
            requeridos_hoy,
            asignados_hoy,
            hoy,
        )
        conflictos = DashboardService._total_conflictos(conflictos_detalle)
        turnos_hoy = DashboardService._turnos_desde_detalles(
            detalles_hoy,
            conflictos_detalle,
        )

        permisos_pendientes = SolicitudPermiso.query.filter_by(
            estado="PENDIENTE"
        ).count()
        cobertura_estado, cobertura_mensaje = DashboardService._estado_cobertura(
            requeridos_hoy,
            asignados_hoy,
            horarios_hoy,
            cobertura_actual,
        )
        turnos_estado, turnos_mensaje = DashboardService._estado_turnos(
            asignados_hoy,
            horarios_hoy,
        )
        conflictos_estado, conflictos_mensaje = DashboardService._estado_conflictos(
            conflictos,
            requeridos_hoy,
            asignados_hoy,
        )
        alertas = DashboardService._alertas(
            conflictos,
            permisos_pendientes,
            cobertura_mensaje,
            conflictos_mensaje,
        )

        return {
            "empleados_activos": empleados_activos,
            "turnos_dia": asignados_hoy,
            "cobertura_actual": cobertura_actual,
            "cobertura_estado": cobertura_estado,
            "cobertura_mensaje": cobertura_mensaje,
            "requerimientos_hoy": int(requeridos_hoy),
            "conflictos": conflictos,
            "conflictos_estado": conflictos_estado,
            "conflictos_mensaje": conflictos_mensaje,
            "conflictos_detalle": conflictos_detalle[:10],
            "turnos_hoy": turnos_hoy,
            "turnos_hoy_estado": turnos_estado,
            "turnos_hoy_mensaje": turnos_mensaje,
            "alertas": alertas,
            "resumen_operativo": DashboardService._resumen_operativo(),
            "actividad_reciente": DashboardService._resumen_operativo(),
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
    def _turnos_desde_detalles(detalles, conflictos_detalle):
        detalles_con_conflicto = {
            conflicto.get("id_detalle")
            for conflicto in conflictos_detalle
            if conflicto.get("id_detalle")
        }
        turnos = []
        for detalle in detalles[:8]:
            empleado = detalle.empleado
            turno = detalle.turno
            estado = DashboardService._estado_detalle(detalle, detalles_con_conflicto)
            turnos.append(
                {
                    "id_horario": detalle.id_horario,
                    "empleado": (
                        f"{empleado.nombres} {empleado.apellidos}"
                        if empleado
                        else "Empleado no disponible"
                    ),
                    "cargo": detalle.cargo.nombre if detalle.cargo else "",
                    "area": detalle.area.nombre if detalle.area else "",
                    "turno": turno.nombre if turno else "",
                    "hora_inicio": DashboardService._format_time(
                        turno.hora_inicio if turno else None
                    ),
                    "hora_fin": DashboardService._format_time(
                        turno.hora_fin if turno else None
                    ),
                    "estado": estado,
                    "horario": detalle.horario.nombre if detalle.horario else "",
                    "observacion": DashboardService._observacion_detalle(
                        detalle,
                        estado,
                    ),
                }
            )
        return turnos

    @staticmethod
    def _conflictos_desde_detalles(detalles, requeridos_hoy, asignados_hoy, hoy):
        conflictos = []
        faltantes = max(0, int(requeridos_hoy) - asignados_hoy)
        if faltantes:
            conflictos.append(
                {
                    "tipo": "REQUERIMIENTO_SIN_CUBRIR",
                    "severidad": "ALTA",
                    "cantidad": faltantes,
                    "mensaje": f"{faltantes} requerimiento(s) de hoy no tienen asignación.",
                }
            )

        ids_empleados = {
            detalle.id_empleado
            for detalle in detalles
            if detalle.id_empleado is not None
        }
        permisos_por_empleado = defaultdict(list)
        disponibilidad_bloqueada = set()
        if ids_empleados:
            permisos = SolicitudPermiso.query.filter(
                SolicitudPermiso.estado == "APROBADO",
                SolicitudPermiso.id_empleado.in_(ids_empleados),
                SolicitudPermiso.fecha_inicio <= hoy,
                SolicitudPermiso.fecha_fin >= hoy,
            ).all()
            for permiso in permisos:
                permisos_por_empleado[permiso.id_empleado].append(permiso)

            bloqueos = Disponibilidad.query.filter(
                Disponibilidad.id_empleado.in_(ids_empleados),
                Disponibilidad.fecha == hoy,
                Disponibilidad.disponible.is_(False),
            ).all()
            disponibilidad_bloqueada = {
                (bloqueo.id_empleado, bloqueo.id_turno)
                for bloqueo in bloqueos
            }

        asignaciones_por_empleado_fecha = defaultdict(list)
        for detalle in detalles:
            asignaciones_por_empleado_fecha[
                (detalle.id_empleado, detalle.fecha)
            ].append(detalle)
            empleado = detalle.empleado
            nombre_empleado = (
                f"{empleado.nombres} {empleado.apellidos}"
                if empleado
                else "Empleado no disponible"
            )
            if permisos_por_empleado.get(detalle.id_empleado):
                conflictos.append(
                    {
                        "tipo": "PERMISO_APROBADO",
                        "severidad": "ALTA",
                        "id_detalle": detalle.id_detalle,
                        "id_empleado": detalle.id_empleado,
                        "mensaje": f"{nombre_empleado} tiene permiso aprobado para hoy.",
                    }
                )
            if (detalle.id_empleado, detalle.id_turno) in disponibilidad_bloqueada:
                conflictos.append(
                    {
                        "tipo": "DISPONIBILIDAD_BLOQUEADA",
                        "severidad": "ALTA",
                        "id_detalle": detalle.id_detalle,
                        "id_empleado": detalle.id_empleado,
                        "mensaje": f"{nombre_empleado} figura como no disponible para este turno.",
                    }
                )
            if empleado and detalle.id_cargo != empleado.id_cargo:
                conflictos.append(
                    {
                        "tipo": "CARGO_INCOMPATIBLE",
                        "severidad": "MEDIA",
                        "id_detalle": detalle.id_detalle,
                        "id_empleado": detalle.id_empleado,
                        "mensaje": f"{nombre_empleado} no coincide con el cargo requerido.",
                    }
                )
            if empleado and detalle.id_area and empleado.id_area and detalle.id_area != empleado.id_area:
                conflictos.append(
                    {
                        "tipo": "AREA_INCOMPATIBLE",
                        "severidad": "MEDIA",
                        "id_detalle": detalle.id_detalle,
                        "id_empleado": detalle.id_empleado,
                        "mensaje": f"{nombre_empleado} pertenece a otra área.",
                    }
                )

        for (_, fecha_asignacion), asignaciones in asignaciones_por_empleado_fecha.items():
            if len(asignaciones) > 1:
                empleado = asignaciones[0].empleado
                nombre_empleado = (
                    f"{empleado.nombres} {empleado.apellidos}"
                    if empleado
                    else "Empleado no disponible"
                )
                conflictos.append(
                    {
                        "tipo": "DOBLE_ASIGNACION",
                        "severidad": "ALTA",
                        "id_detalle": asignaciones[0].id_detalle,
                        "id_empleado": asignaciones[0].id_empleado,
                        "mensaje": (
                            f"{nombre_empleado} tiene {len(asignaciones)} "
                            f"asignaciones el {fecha_asignacion.isoformat()}."
                        ),
                    }
                )
        return conflictos

    @staticmethod
    def _total_conflictos(conflictos):
        return sum(int(conflicto.get("cantidad") or 1) for conflicto in conflictos)

    @staticmethod
    def _estado_cobertura(requeridos_hoy, asignados_hoy, horarios_hoy, cobertura_actual):
        if not requeridos_hoy:
            return "sin_requerimientos", "No hay requerimientos configurados para hoy."
        if not horarios_hoy:
            return "sin_horario", "No hay horario generado para la fecha actual."
        if not asignados_hoy:
            return (
                "sin_asignaciones",
                "Hay horarios para hoy, pero no tienen asignaciones registradas.",
            )
        if cobertura_actual < 100:
            return "parcial", "Cobertura parcial calculada desde asignaciones reales."
        return "completa", "Requerimientos de hoy cubiertos con asignaciones reales."

    @staticmethod
    def _estado_turnos(asignados_hoy, horarios_hoy):
        if asignados_hoy:
            return "con_asignaciones", "Turnos asignados desde horarios reales."
        if horarios_hoy:
            return "sin_asignaciones", "No hay turnos asignados para hoy."
        return "sin_horario", "Sin horario generado para la fecha actual."

    @staticmethod
    def _estado_conflictos(conflictos, requeridos_hoy, asignados_hoy):
        if not requeridos_hoy and not asignados_hoy:
            return "sin_datos", "No hay datos suficientes para evaluar conflictos."
        if conflictos:
            return "detectados", f"Se detectaron {conflictos} conflicto(s) con los datos actuales."
        return "sin_conflictos", "Sin conflictos detectados con los datos actuales."

    @staticmethod
    def _alertas(conflictos, permisos_pendientes, cobertura_mensaje, conflictos_mensaje):
        alertas = []
        if conflictos:
            alertas.append(conflictos_mensaje)
        if permisos_pendientes:
            alertas.append(
                f"{permisos_pendientes} permiso(s) pendiente(s) de revisión."
            )
        if cobertura_mensaje:
            alertas.append(cobertura_mensaje)
        if not alertas:
            alertas.append("Operación sin alertas críticas registradas.")
        return alertas

    @staticmethod
    def _resumen_ia(cobertura_actual, conflictos, requeridos_hoy, asignados_hoy):
        if not requeridos_hoy:
            return (
                "No hay requerimientos activos para hoy; la cobertura no se calcula sin datos base."
            )
        if not asignados_hoy:
            return (
                "Hay requerimientos activos para hoy, pero no existe un horario "
                "con asignaciones reales para la fecha."
            )
        faltantes = max(0, int(requeridos_hoy) - asignados_hoy)
        if conflictos and faltantes:
            return (
                f"La cobertura actual es {cobertura_actual}% y quedan "
                f"{faltantes} cupo(s) sin cubrir."
            )
        if conflictos:
            return (
                f"La cobertura actual es {cobertura_actual}% y se detectaron "
                f"{conflictos} conflicto(s) operativos."
            )
        return "Los requerimientos de hoy están cubiertos con asignaciones reales."

    @staticmethod
    def _resumen_operativo():
        return [
            {
                "etiqueta": "Catálogo",
                "hora": "Catálogo",
                "texto": f"{Empleado.query.filter_by(activo=True).count()} empleados activos en catálogo.",
            },
            {
                "etiqueta": "Turnos",
                "hora": "Turnos",
                "texto": f"{Turno.query.filter_by(activo=True).count()} turnos activos disponibles.",
            },
            {
                "etiqueta": "Requerimientos",
                "hora": "Requerimientos",
                "texto": f"{RequerimientoTurno.query.filter_by(activo=True).count()} requerimientos activos.",
            },
        ]

    @staticmethod
    def _estado_detalle(detalle, detalles_con_conflicto):
        if detalle.id_detalle in detalles_con_conflicto:
            return "Conflicto"
        estado = detalle.horario.estado if detalle.horario else "GENERADO"
        return estado.capitalize()

    @staticmethod
    def _observacion_detalle(detalle, estado):
        horario = detalle.horario.nombre if detalle.horario else "Horario"
        if estado == "Conflicto":
            return f"{horario} requiere revisión por conflicto operativo."
        return f"{horario} registrado como {estado.lower()}."

    @staticmethod
    def _format_time(value):
        return value.strftime("%H:%M") if value else ""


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
