from datetime import date, timedelta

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
            cobertura_actual = 100 if empleados_activos and turnos_activos else 0
        conflictos = max(0, int(requeridos_hoy) - asignados_hoy)

        turnos_hoy = DashboardService._turnos_desde_detalles(detalles_hoy)
        if not turnos_hoy:
            turnos_hoy = DashboardService._turnos_muestra()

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
            "turnos_dia": asignados_hoy or turnos_activos,
            "cobertura_actual": cobertura_actual,
            "conflictos": conflictos,
            "turnos_hoy": turnos_hoy,
            "alertas": alertas,
            "actividad_reciente": DashboardService._actividad_reciente(),
            "nota_calculo": (
                "Cobertura y conflictos son cálculos iniciales derivados de "
                "requerimientos y asignaciones disponibles."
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
    def _turnos_muestra():
        empleados = Empleado.query.filter_by(activo=True).limit(4).all()
        turnos = Turno.query.filter_by(activo=True).limit(4).all()
        rows = []
        for index, empleado in enumerate(empleados):
            turno = turnos[index % len(turnos)] if turnos else None
            rows.append(
                {
                    "empleado": f"{empleado.nombres} {empleado.apellidos}",
                    "cargo": empleado.cargo.nombre if empleado.cargo else "",
                    "area": empleado.area.nombre if empleado.area else "",
                    "turno": turno.nombre if turno else "Sin turno",
                    "estado": "Pendiente de horario",
                }
            )
        return rows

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
            "nota": "Datos reales para compatibilidad legacy; el flujo oficial usa /api/ia/generar-horario.",
        }

    @staticmethod
    def generar_borrador(data, actor_id=None):
        hoy = date.today()
        id_area = data.get("id_area")
        restricciones = data.get("restricciones") or {}
        area = None
        empleados_query = Empleado.query.filter_by(activo=True)
        requerimientos_query = RequerimientoTurno.query.filter_by(activo=True)
        if id_area:
            area = Area.query.filter_by(id_area=id_area, activo=True).first()
            empleados_query = empleados_query.filter(Empleado.id_area == id_area)
            requerimientos_query = requerimientos_query.filter(
                RequerimientoTurno.id_area == id_area
            )

        empleados_count = empleados_query.count()
        requerimientos_count = requerimientos_query.count()
        cobertura = 92 if empleados_count else 0
        conflictos = max(0, requerimientos_count - empleados_count)
        eficiencia = 87
        advertencias = []
        if not restricciones.get("requerimientos_minimos", True):
            cobertura -= 18
            conflictos += 5
            eficiencia -= 20
            advertencias.append(
                "No se recomienda generar horarios sin requerimientos mínimos."
            )
        if not restricciones.get("descanso_minimo", True):
            conflictos += 3
            eficiencia -= 15
        if not restricciones.get("horas_contratadas", True):
            conflictos += 2
            eficiencia -= 11
        if not restricciones.get("preferencias", True):
            eficiencia -= 5
        if restricciones and not any(restricciones.values()):
            cobertura -= 12
            conflictos += 4
            eficiencia -= 10
            advertencias.append(
                "La propuesta puede ser inválida porque no se están considerando restricciones clave."
            )
        cobertura = max(0, min(100, cobertura))
        eficiencia = max(0, min(100, eficiencia))
        horario = Horario.query.filter_by(estado="BORRADOR", activo=True).first()
        if horario is None:
            horario = Horario(
                nombre=data.get("nombre") or "Borrador IA inicial",
                fecha_inicio=hoy,
                fecha_fin=hoy + timedelta(days=6),
                estado="BORRADOR",
                fitness_score=87,
                penalizaciones='{"mock_controlado": true}',
                activo=True,
                creado_por=actor_id,
                actualizado_por=actor_id,
            )
            from database.connection import db

            db.session.add(horario)
            db.session.commit()

        return {
            "estado": "borrador",
            "cobertura": cobertura,
            "conflictos": conflictos,
            "eficiencia": eficiencia,
            "id_horario": horario.id_horario,
            "alcance": area.nombre if area else "Todas las áreas",
            "advertencias": advertencias,
            "mensaje": (
                f"Propuesta generada para el área {area.nombre}."
                if area
                else "Propuesta generada considerando todas las áreas."
            ),
            "nota": "Borrador legacy basado en datos reales; no es el flujo principal de IA.",
        }
