"""Carga y normalización de datos para la generación IA.

Este módulo pertenece a la capa de IA. Reúne empleados, turnos, requerimientos,
disponibilidades, preferencias y permisos activos para construir una vista de
trabajo consistente antes de ejecutar el algoritmo.
"""

from collections import defaultdict
from datetime import timedelta
from time import perf_counter

from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from services.ia.restricciones import normalizar_fecha, obtener_valor


class HorarioDataLoader:
    """Mezcla responsable de preparar datos e índices para la optimización."""

    def cargar_datos(self):
        """Carga datos activos y relacionados; no modifica registros."""

        inicio_total = perf_counter()
        inicio = perf_counter()
        empleados = Empleado.query.filter(
            Empleado.activo.is_(True),
            Empleado.id_area == self.id_area,
        ).all()
        self._registrar_tiempo("carga_empleados_ms", inicio)
        if not empleados:
            raise self.ServiceError(
                "No existen empleados activos para generar el horario",
                "NO_ACTIVE_EMPLOYEES",
            )

        inicio = perf_counter()
        turnos = Turno.query.filter(Turno.activo.is_(True)).all()
        self._registrar_tiempo("carga_turnos_ms", inicio)
        if not turnos:
            raise self.ServiceError(
                "No existen turnos activos para generar el horario",
                "NO_ACTIVE_SHIFTS",
            )

        ids_turnos_activos = {turno.id_turno for turno in turnos}
        inicio = perf_counter()
        requerimientos_globales = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.tipo_requerimiento == "GLOBAL",
            RequerimientoTurno.id_area == self.id_area,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos_globales = [
            req
            for req in requerimientos_globales
            if req.id_turno in ids_turnos_activos
        ]
        requerimientos_fecha = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.tipo_requerimiento == "FECHA",
            RequerimientoTurno.fecha >= self.fecha_inicio,
            RequerimientoTurno.fecha <= self.fecha_fin,
            RequerimientoTurno.id_area == self.id_area,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos_fecha = [
            req
            for req in requerimientos_fecha
            if req.id_turno in ids_turnos_activos
        ]
        requerimientos = self._expandir_requerimientos_globales(
            requerimientos_globales
        )
        claves_globales = {
            (
                obtener_valor(req, "fecha"),
                obtener_valor(req, "id_area"),
                obtener_valor(req, "id_turno"),
                obtener_valor(req, "id_cargo"),
            )
            for req in requerimientos
        }
        requerimientos_fecha = [
            req
            for req in requerimientos_fecha
            if (
                req.fecha,
                req.id_area,
                req.id_turno,
                req.id_cargo,
            )
            not in claves_globales
        ]
        requerimientos.extend(requerimientos_fecha)
        requerimientos.sort(
            key=lambda req: (
                normalizar_fecha(obtener_valor(req, "fecha")),
                obtener_valor(req, "id_turno"),
                obtener_valor(req, "id_cargo"),
                obtener_valor(req, "id_requerimiento"),
            )
        )
        self._registrar_tiempo("carga_requerimientos_ms", inicio)
        if not requerimientos:
            self.datos = {
                "fecha_inicio": self.fecha_inicio,
                "fecha_fin": self.fecha_fin,
                "empleados": empleados,
                "turnos": turnos,
                "disponibilidades": [],
                "preferencias": [],
                "permisos_aprobados": [],
                "requerimientos": [],
                "reglas": dict(self.reglas),
                "descanso_minimo_horas": self.reglas["descanso_minimo_horas"],
            }
            raise self.ServiceError(
                "No existen requerimientos globales activos para el área seleccionada.",
                "NO_ACTIVE_REQUIREMENTS_FOR_AREA",
            )

        ids_empleados = [empleado.id_empleado for empleado in empleados]
        inicio = perf_counter()
        disponibilidades = Disponibilidad.query.filter(
            Disponibilidad.id_empleado.in_(ids_empleados),
            Disponibilidad.fecha >= self.fecha_inicio,
            Disponibilidad.fecha <= self.fecha_fin,
        ).all()
        self._registrar_tiempo("carga_disponibilidades_ms", inicio)
        inicio = perf_counter()
        preferencias = PreferenciaTurno.query.filter(
            PreferenciaTurno.activo.is_(True),
            PreferenciaTurno.id_empleado.in_(ids_empleados),
        ).all()
        self._registrar_tiempo("carga_preferencias_ms", inicio)
        inicio = perf_counter()
        permisos_aprobados = SolicitudPermiso.query.filter(
            SolicitudPermiso.estado == "APROBADO",
            SolicitudPermiso.id_empleado.in_(ids_empleados),
            SolicitudPermiso.fecha_inicio <= self.fecha_fin,
            SolicitudPermiso.fecha_fin >= self.fecha_inicio,
        ).all()
        self._registrar_tiempo("carga_permisos_ms", inicio)

        self.datos = {
            "fecha_inicio": self.fecha_inicio,
            "fecha_fin": self.fecha_fin,
            "empleados": empleados,
            "turnos": turnos,
            "disponibilidades": disponibilidades,
            "preferencias": preferencias,
            "permisos_aprobados": permisos_aprobados,
            "requerimientos": requerimientos,
            "requerimientos_globales": requerimientos_globales,
            "requerimientos_fecha": requerimientos_fecha,
            "reglas": dict(self.reglas),
            "descanso_minimo_horas": self.reglas["descanso_minimo_horas"],
        }
        inicio = perf_counter()
        self._construir_indices()
        self._registrar_tiempo("precalculo_indices_ms", inicio)
        self.tiempos["carga_datos_total_ms"] = self._elapsed_ms(inicio_total)
        return self.datos

    def _expandir_requerimientos_globales(self, requerimientos):
        """Convierte plantillas globales en requerimientos fechados del rango."""

        expandidos = []
        dias = [
            self.fecha_inicio + timedelta(days=offset)
            for offset in range((self.fecha_fin - self.fecha_inicio).days + 1)
        ]
        for requerimiento in requerimientos:
            dia_semana = obtener_valor(requerimiento, "dia_semana")
            for fecha in dias:
                if dia_semana and fecha.isoweekday() != int(dia_semana):
                    continue
                expandidos.append(
                    {
                        "id_requerimiento": self._id_requerimiento_expandido(
                            requerimiento,
                            fecha,
                        ),
                        "id_requerimiento_origen": obtener_valor(
                            requerimiento,
                            "id_requerimiento",
                        ),
                        "fecha": fecha,
                        "id_turno": obtener_valor(requerimiento, "id_turno"),
                        "id_cargo": obtener_valor(requerimiento, "id_cargo"),
                        "id_area": obtener_valor(requerimiento, "id_area"),
                        "cantidad_requerida": obtener_valor(
                            requerimiento,
                            "cantidad_requerida",
                        ),
                        "tipo_requerimiento": "GLOBAL",
                        "dia_semana": dia_semana,
                        "turno": getattr(requerimiento, "turno", None),
                        "cargo": getattr(requerimiento, "cargo", None),
                        "area": getattr(requerimiento, "area", None),
                    }
                )
        return expandidos

    @staticmethod
    def _id_requerimiento_expandido(requerimiento, fecha):
        base_id = int(obtener_valor(requerimiento, "id_requerimiento") or 0)
        return int(f"{fecha.strftime('%Y%m%d')}{base_id:06d}")

    def _registrar_tiempo(self, nombre, inicio):
        self.tiempos[nombre] = self._elapsed_ms(inicio)

    def _construir_indices(self):
        """Precalcula búsquedas frecuentes para acelerar generación y reparación."""

        turnos_por_id = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", []) or []
        }
        empleados_por_id = {
            obtener_valor(empleado, "id_empleado"): empleado
            for empleado in self.datos.get("empleados", []) or []
        }
        empleados_por_area_cargo = defaultdict(list)
        for empleado in self.datos.get("empleados", []) or []:
            empleados_por_area_cargo[
                (
                    obtener_valor(empleado, "id_area"),
                    obtener_valor(empleado, "id_cargo"),
                )
            ].append(empleado)

        disponibilidad_bloqueada = set()
        for disponibilidad in self.datos.get("disponibilidades", []) or []:
            if obtener_valor(disponibilidad, "disponible", True):
                continue
            disponibilidad_bloqueada.add(
                (
                    obtener_valor(disponibilidad, "id_empleado"),
                    normalizar_fecha(obtener_valor(disponibilidad, "fecha")),
                    obtener_valor(disponibilidad, "id_turno"),
                )
            )

        permisos_por_empleado = defaultdict(list)
        for permiso in self.datos.get("permisos_aprobados", []) or []:
            permisos_por_empleado[obtener_valor(permiso, "id_empleado")].append(
                (
                    normalizar_fecha(obtener_valor(permiso, "fecha_inicio")),
                    normalizar_fecha(obtener_valor(permiso, "fecha_fin")),
                )
            )

        preferencias_por_empleado_turno = {}
        for preferencia in self.datos.get("preferencias", []) or []:
            preferencias_por_empleado_turno[
                (
                    obtener_valor(preferencia, "id_empleado"),
                    obtener_valor(preferencia, "id_turno"),
                )
            ] = preferencia

        requerimientos = list(self.datos.get("requerimientos", []) or [])
        candidatos_por_requerimiento = {}
        for requerimiento in requerimientos:
            candidatos = self._candidatos_base_para(
                requerimiento,
                empleados_por_area_cargo,
                disponibilidad_bloqueada,
                permisos_por_empleado,
                turnos_por_id,
            )
            candidatos_por_requerimiento[
                obtener_valor(requerimiento, "id_requerimiento")
            ] = candidatos

        requerimientos_ordenados = sorted(
            requerimientos,
            key=lambda req: (
                len(candidatos_por_requerimiento.get(
                    obtener_valor(req, "id_requerimiento"),
                    [],
                )),
                normalizar_fecha(obtener_valor(req, "fecha")),
                obtener_valor(req, "id_turno"),
                -int(obtener_valor(req, "cantidad_requerida", 0) or 0),
            ),
        )
        self.indices = {
            "turnos_por_id": turnos_por_id,
            "empleados_por_id": empleados_por_id,
            "empleados_por_area_cargo": dict(empleados_por_area_cargo),
            "disponibilidad_bloqueada": disponibilidad_bloqueada,
            "permisos_por_empleado": dict(permisos_por_empleado),
            "preferencias_por_empleado_turno": preferencias_por_empleado_turno,
            "candidatos_por_requerimiento": candidatos_por_requerimiento,
            "requerimientos_ordenados": requerimientos_ordenados,
        }
        self.advertencias = self._advertencias_capacidad()

    def _candidatos_base_para(
        self,
        requerimiento,
        empleados_por_area_cargo,
        disponibilidad_bloqueada,
        permisos_por_empleado,
        turnos_por_id,
    ):
        id_turno = obtener_valor(requerimiento, "id_turno")
        if id_turno not in turnos_por_id:
            return []
        fecha = normalizar_fecha(obtener_valor(requerimiento, "fecha"))
        id_area = obtener_valor(requerimiento, "id_area")
        id_cargo = obtener_valor(requerimiento, "id_cargo")
        candidatos = empleados_por_area_cargo.get((id_area, id_cargo), [])
        elegibles = []
        for empleado in candidatos:
            if not obtener_valor(empleado, "activo", False):
                continue
            id_empleado = obtener_valor(empleado, "id_empleado")
            if (id_empleado, fecha, id_turno) in disponibilidad_bloqueada:
                continue
            if any(
                inicio <= fecha <= fin
                for inicio, fin in permisos_por_empleado.get(id_empleado, [])
            ):
                continue
            elegibles.append(empleado)
        return elegibles

    def _advertencias_capacidad(self):
        """Detecta requerimientos sin suficientes empleados compatibles."""

        demanda = defaultdict(float)
        capacidad = defaultdict(float)
        turnos = self.indices.get("turnos_por_id", {})
        for empleado in self.datos.get("empleados", []) or []:
            key = (
                obtener_valor(empleado, "id_area"),
                obtener_valor(empleado, "id_cargo"),
            )
            capacidad[key] += float(obtener_valor(empleado, "horas_contratadas", 0) or 0)
        for requerimiento in self.datos.get("requerimientos", []) or []:
            turno = turnos.get(obtener_valor(requerimiento, "id_turno"))
            key = (
                obtener_valor(requerimiento, "id_area"),
                obtener_valor(requerimiento, "id_cargo"),
            )
            demanda[key] += float(obtener_valor(turno, "duracion_horas", 0) or 0) * int(
                obtener_valor(requerimiento, "cantidad_requerida", 0) or 0
            )
        advertencias = []
        for key, horas_requeridas in demanda.items():
            horas_disponibles = capacidad.get(key, 0.0)
            if horas_requeridas > horas_disponibles:
                advertencias.append(
                    {
                        "id_area": key[0],
                        "id_cargo": key[1],
                        "horas_disponibles": round(horas_disponibles, 2),
                        "horas_requeridas": round(horas_requeridas, 2),
                        "deficit_horas": round(horas_requeridas - horas_disponibles, 2),
                        "mensaje": "La demanda supera la capacidad disponible para esta área y semana. La generación puede quedar parcial.",
                    }
                )
        return advertencias




