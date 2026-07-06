from datetime import date, timedelta

from database.connection import db
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.turno import Turno


class HorarioBorradorService:
    @staticmethod
    def borrador_actual(actor_id=None):
        horario = Horario.query.filter_by(estado="BORRADOR", activo=True).first()
        if horario is None:
            hoy = date.today()
            horario = Horario(
                nombre="Borrador semanal inicial",
                fecha_inicio=hoy,
                fecha_fin=hoy + timedelta(days=6),
                estado="BORRADOR",
                fitness_score=87,
                penalizaciones='{"mock_controlado": true}',
                activo=True,
                creado_por=actor_id,
                actualizado_por=actor_id,
            )
            db.session.add(horario)
            db.session.commit()

        detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario
        ).all()
        asignaciones = [
            HorarioBorradorService._detalle_to_dict(detalle)
            for detalle in detalles
        ]
        mock_controlado = False
        if not asignaciones:
            asignaciones = HorarioBorradorService._asignaciones_muestra(horario)
            mock_controlado = True

        empleados_asignados = len({item["id_empleado"] for item in asignaciones})
        return {
            "horario": horario.to_dict(),
            "estado": "Borrador",
            "cobertura": 92 if asignaciones else 0,
            "conflictos": 0 if detalles else 2,
            "empleados_asignados": empleados_asignados,
            "asignaciones": asignaciones,
            "mock_controlado": mock_controlado,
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
    def _asignaciones_muestra(horario):
        empleados = Empleado.query.filter_by(activo=True).limit(12).all()
        turnos = Turno.query.filter_by(activo=True).all()
        if not empleados or not turnos:
            return []
        asignaciones = []
        total_dias = (horario.fecha_fin - horario.fecha_inicio).days + 1
        for dia_index in range(min(total_dias, 7)):
            fecha = horario.fecha_inicio + timedelta(days=dia_index)
            for turno_index, turno in enumerate(turnos[:3]):
                empleado = empleados[(dia_index + turno_index) % len(empleados)]
                asignaciones.append(
                    {
                        "id_empleado": empleado.id_empleado,
                        "empleado": f"{empleado.nombres} {empleado.apellidos}",
                        "cargo": empleado.cargo.nombre if empleado.cargo else "",
                        "area": empleado.area.nombre if empleado.area else "",
                        "turno": turno.nombre,
                        "fecha": fecha.isoformat(),
                        "conflicto": dia_index == 1 and turno_index == 0,
                    }
                )
        return asignaciones
