from sqlalchemy import func

from database.connection import db
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno


class HorarioBorradorService:
    @staticmethod
    def borrador_actual(actor_id=None):
        horario = Horario.query.filter_by(estado="BORRADOR", activo=True).first()
        if horario is None:
            return {
                "horario": None,
                "estado": "Sin borrador",
                "cobertura": None,
                "conflictos": 0,
                "empleados_asignados": 0,
                "asignaciones": [],
                "mensaje": "No existe un borrador activo. Genera un horario con IA o crea uno manualmente.",
            }

        detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario
        ).all()
        asignaciones = [
            HorarioBorradorService._detalle_to_dict(detalle)
            for detalle in detalles
        ]
        empleados_asignados = len({item["id_empleado"] for item in asignaciones})
        requeridos = HorarioBorradorService._cupos_requeridos(horario)
        cobertura = (
            min(100, round((len(asignaciones) / requeridos) * 100))
            if requeridos
            else None
        )
        conflictos = max(0, requeridos - len(asignaciones)) if requeridos else 0
        return {
            "horario": horario.to_dict(),
            "estado": "Borrador",
            "cobertura": cobertura,
            "conflictos": conflictos,
            "empleados_asignados": empleados_asignados,
            "asignaciones": asignaciones,
            "mensaje": None if asignaciones else "El borrador no tiene asignaciones registradas.",
        }

    @staticmethod
    def guardar_borrador(id_horario):
        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.estado = "BORRADOR"
        horario.activo = True
        db.session.commit()
        return horario

    @staticmethod
    def descartar(id_horario):
        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.activo = False
        horario.estado = "CANCELADO"
        db.session.commit()
        return horario

    @staticmethod
    def _detalle_to_dict(detalle):
        empleado = detalle.empleado
        return {
            "id_empleado": detalle.id_empleado,
            "empleado": (
                f"{empleado.nombres} {empleado.apellidos}"
                if empleado
                else "Empleado no disponible"
            ),
            "cargo": detalle.cargo.nombre if detalle.cargo else "",
            "area": detalle.area.nombre if detalle.area else "",
            "turno": detalle.turno.nombre if detalle.turno else "",
            "fecha": detalle.fecha.isoformat() if detalle.fecha else None,
            "conflicto": False,
        }

    @staticmethod
    def _cupos_requeridos(horario):
        query = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.fecha >= horario.fecha_inicio,
            RequerimientoTurno.fecha <= horario.fecha_fin,
        )
        if horario.id_area:
            query = query.filter(RequerimientoTurno.id_area == horario.id_area)
        return int(
            query.with_entities(
                func.coalesce(func.sum(RequerimientoTurno.cantidad_requerida), 0)
            ).scalar()
            or 0
        )
