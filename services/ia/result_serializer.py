"""Serialización de resultados internos de IA para API y frontend.

Este módulo pertenece a la capa de IA. Convierte candidatos, restricciones y
métricas en una respuesta estable y explicable para pantallas administrativas.
"""

from models.area import Area
from models.cargo import Cargo
from services.ia.restricciones import obtener_valor


class ResultSerializer:
    """Mezcla que transforma resultados del algoritmo en estructuras JSON."""

    def _formatear_respuesta(self, candidato, evaluacion):
        """Construye la respuesta pública de una propuesta generada."""

        turnos = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", [])
        }
        empleados = {
            obtener_valor(empleado, "id_empleado"): empleado
            for empleado in self.datos.get("empleados", [])
        }
        asignaciones = []
        for asignacion in sorted(
            candidato,
            key=lambda item: (
                obtener_valor(item, "fecha"),
                obtener_valor(item, "id_turno"),
                obtener_valor(item, "id_empleado"),
            ),
        ):
            empleado = empleados.get(obtener_valor(asignacion, "id_empleado"))
            turno = turnos.get(obtener_valor(asignacion, "id_turno"))
            asignaciones.append(
                {
                    "id_empleado": obtener_valor(asignacion, "id_empleado"),
                    "empleado": self._nombre_empleado(empleado),
                    "id_turno": obtener_valor(asignacion, "id_turno"),
                    "turno": obtener_valor(turno, "nombre"),
                    "id_cargo": obtener_valor(asignacion, "id_cargo"),
                    "id_area": obtener_valor(asignacion, "id_area"),
                    "id_requerimiento": obtener_valor(
                        asignacion,
                        "id_requerimiento",
                    ),
                    "area": self.area.nombre,
                    "fecha": obtener_valor(asignacion, "fecha"),
                    "hora_inicio": self._hora_iso(obtener_valor(turno, "hora_inicio")),
                    "hora_fin": self._hora_iso(obtener_valor(turno, "hora_fin")),
                    "estado": "propuesto",
                }
            )

        conflictos = self._formatear_conflictos(evaluacion)
        metricas = self._calcular_metricas(candidato, evaluacion, conflictos)
        return {
            "periodo": {
                "fecha_inicio": self.fecha_inicio.isoformat(),
                "fecha_fin": self.fecha_fin.isoformat(),
            },
            "fecha_inicio": self.fecha_inicio.isoformat(),
            "fecha_fin": self.fecha_fin.isoformat(),
            "id_area": self.id_area,
            "area_nombre": self.area.nombre,
            "semana": self._semana_iso(self.fecha_inicio),
            "reglas": dict(getattr(self, "reglas", {}) or {}),
            "metricas": metricas,
            "asignaciones": asignaciones,
            "conflictos": conflictos,
        }

    def _calcular_metricas(self, candidato, evaluacion, conflictos):
        """Resume cobertura, conflictos, balance y cumplimiento de reglas."""

        restricciones = evaluacion["restricciones"]
        faltantes = restricciones["cubrir_requerimientos_por_cargo"].get(
            "faltantes", []
        )
        cupos_requeridos = sum(
            int(obtener_valor(r, "cantidad_requerida", 0) or 0)
            for r in self.datos.get("requerimientos", [])
        )
        cupos_faltantes = sum(item["faltantes"] for item in faltantes)
        cupos_cubiertos = max(0, cupos_requeridos - cupos_faltantes)
        cobertura = (
            round((cupos_cubiertos / cupos_requeridos) * 100, 2)
            if cupos_requeridos
            else 100.0
        )
        horas_por_empleado = self._horas_por_empleado(candidato)
        empleados_activos = len(self.datos.get("empleados", []) or [])
        horas_promedio = (
            round(sum(horas_por_empleado.values()) / empleados_activos, 2)
            if empleados_activos
            else 0
        )
        resumen = evaluacion.get("resumen", {})
        preferencias = restricciones["preferencias"]
        permisos = restricciones["respetar_permisos_aprobados"]
        hard_checks = (
            "empleado_activo",
            "turno_activo",
            "empleado_compatible_con_requerimiento",
            "no_solapamiento_turnos",
            "no_doble_turno_mismo_dia",
            "respetar_disponibilidad",
            "respetar_permisos_aprobados",
            "cubrir_requerimientos_por_cargo",
            "no_exceder_horas_maximas",
            "validar_descanso_minimo",
        )
        return {
            "fitness": evaluacion["fitness"],
            "cobertura_porcentaje": cobertura,
            "conflictos_total": len(conflictos),
            "horas_promedio": horas_promedio,
            "requerimientos_totales": len(self.datos.get("requerimientos", []) or []),
            "cupos_requeridos": cupos_requeridos,
            "cupos_cubiertos": cupos_cubiertos,
            "restricciones_duras_cumplidas": all(
                restricciones[name].get("valido", False) for name in hard_checks
            ),
            "restricciones_blandas_score": max(
                0,
                100 - int(resumen.get("preferencias_incumplidas", 0)) * 10,
            ),
            "balance_carga": resumen.get("desequilibrio_carga", 0),
            "desviacion_horas": resumen.get("desviacion_horas", 0),
            "distribucion_noches": resumen.get("distribucion_noches", {}),
            "empleados_sobrecargados": resumen.get("empleados_sobrecargados", []),
            "permisos_respetados": not permisos.get("conflictos")
            and not permisos.get("requerimientos_bloqueados"),
            "preferencias_respetadas": len(preferencias.get("respetadas", [])),
        }

    def _formatear_conflictos(self, evaluacion):
        """Normaliza conflictos técnicos en mensajes consumibles por frontend."""

        restricciones = evaluacion["restricciones"]
        conflictos = []
        turnos = {
            obtener_valor(turno, "id_turno"): obtener_valor(turno, "nombre")
            for turno in self.datos.get("turnos", []) or []
        }
        cargos = {
            cargo.id_cargo: cargo.nombre
            for cargo in Cargo.query.filter(Cargo.activo.is_(True)).all()
        }
        areas = {
            area.id_area: area.nombre
            for area in Area.query.filter(Area.activo.is_(True)).all()
        }

        for item in restricciones["cubrir_requerimientos_por_cargo"].get("faltantes", []):
            detalle = dict(item)
            detalle["turno"] = turnos.get(item.get("id_turno"))
            detalle["cargo"] = cargos.get(item.get("id_cargo"))
            detalle["area"] = areas.get(item.get("id_area"))
            conflictos.append(
                {
                    "tipo": "turno_sin_cubrir",
                    "codigo": "REQUIREMENT_UNCOVERED",
                    "descripcion": "No se cubren todos los cupos requeridos para el turno",
                    "id_empleado": None,
                    "fecha": item["fecha"],
                    "severidad": "CRITICA",
                    "gravedad": "alta",
                    "detalle": detalle,
                }
            )
        for item in restricciones["turno_activo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "turno_inactivo",
                    "descripcion": "La asignacion usa un turno inexistente o inactivo",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["empleado_activo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "empleado_inactivo",
                    "descripcion": "La asignacion usa un empleado inexistente o inactivo",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["empleado_compatible_con_requerimiento"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "cargo_incompatible",
                    "descripcion": "El empleado no cumple cargo o area del requerimiento",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_solapamiento_turnos"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "turnos_solapados",
                    "descripcion": "El empleado tiene turnos solapados",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_doble_turno_mismo_dia"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "doble_turno_mismo_dia",
                    "descripcion": "El empleado tiene mas de un turno en la misma fecha",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["respetar_disponibilidad"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "restriccion_disponibilidad_administrativa",
                    "descripcion": "El empleado tiene una restriccion administrativa que impide asignarlo a ese turno",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "severidad": "CRITICA",
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        permisos = restricciones["respetar_permisos_aprobados"]
        for item in permisos.get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "PERMISO_APROBADO_CONFLICT",
                    "descripcion": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "mensaje": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "severidad": "CRITICA",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in permisos.get("requerimientos_bloqueados", []):
            conflictos.append(
                {
                    "tipo": "PERMISO_APROBADO_CONFLICT",
                    "descripcion": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "mensaje": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "severidad": "CRITICA",
                    "id_empleado": None,
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_exceder_horas_maximas"].get("excesos", []):
            conflictos.append(
                {
                    "tipo": "exceso_horas_semanales",
                    "descripcion": "El empleado supera sus horas maximas semanales",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": None,
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["validar_descanso_minimo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "descanso_insuficiente",
                    "descripcion": "El empleado no cumple el descanso minimo entre turnos",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha_siguiente"),
                    "gravedad": "media",
                    "detalle": item,
                }
            )
        for item in restricciones["preferencias"].get("incumplidas", []):
            conflictos.append(
                {
                    "tipo": "preferencia_ignorada",
                    "descripcion": "El empleado fue asignado a un turno que prefiere evitar",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": None,
                    "gravedad": "baja",
                    "detalle": item,
                }
            )
        return conflictos

    def _horas_por_empleado(self, candidato):
        turnos = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", [])
        }
        horas = {}
        for asignacion in candidato:
            id_empleado = obtener_valor(asignacion, "id_empleado")
            turno = turnos.get(obtener_valor(asignacion, "id_turno"))
            horas[id_empleado] = horas.get(id_empleado, 0.0) + float(
                obtener_valor(turno, "duracion_horas", 0) or 0
            )
        return horas

