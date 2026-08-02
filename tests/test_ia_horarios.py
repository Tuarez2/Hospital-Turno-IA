"""Pruebas API e integración del generador IA.

Este módulo pertenece a la capa de pruebas. Protege generación, guardado,
trazabilidad, duplicados y restricciones principales del algoritmo.
"""

import os
import sys
import unittest
import json
from datetime import date, time
from decimal import Decimal
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.generacion_ia import GeneracionIA
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario
from services.ia.horario_ia_service import HorarioIAService
from services.ia.reglas_generacion import default_generation_rules


class IaHorariosApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database_uri = Config.SQLALCHEMY_DATABASE_URI
        cls.original_secret_key = Config.SECRET_KEY
        Config.SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        Config.SECRET_KEY = "test-secret-key"
        Config.TESTING = True

        from app import create_app

        cls.app = create_app()

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()
        Config.SQLALCHEMY_DATABASE_URI = cls.original_database_uri
        Config.SECRET_KEY = cls.original_secret_key

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self.rol = Rol(nombre="Administrador", descripcion="Rol para pruebas")
        self.admin = self._usuario("admin_ia_horarios", "admin.ia.horarios@example.com")
        self.area = Area(nombre="Emergencia", activo=True)
        self.otra_area = Area(nombre="UCI", activo=True)
        self.cargo = Cargo(nombre="Enfermero/a", activo=True)
        self.turno_manana = Turno(
            nombre="Manana",
            hora_inicio=time(6),
            hora_fin=time(14),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.turno_tarde = Turno(
            nombre="Tarde",
            hora_inicio=time(14),
            hora_fin=time(22),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.empleado_a = self._empleado("empleado_ia_horarios_a", "51000001")
        self.empleado_b = self._empleado("empleado_ia_horarios_b", "51000002")
        db.session.add_all(
            [
                self.rol,
                self.admin,
                self.area,
                self.otra_area,
                self.cargo,
                self.turno_manana,
                self.turno_tarde,
                self.empleado_a,
                self.empleado_b,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.admin.get_id()
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _usuario(self, nombre, correo):
        usuario = Usuario(
            nombre_usuario=nombre,
            correo=correo,
            rol=self.rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        return usuario

    def _empleado(self, nombre, cedula):
        return Empleado(
            usuario=self._usuario(nombre, f"{nombre}@example.com"),
            cargo=self.cargo,
            area=self.area,
            cedula=cedula,
            nombres=nombre,
            apellidos="Prueba",
            horas_maximas_semana=Decimal("48.00"),
            activo=True,
        )

    def _requerimiento(self, turno=None, cantidad=1, fecha=date(2026, 7, 1)):
        requerimiento = RequerimientoTurno(
            fecha=fecha,
            id_turno=(turno or self.turno_manana).id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=cantidad,
            activo=True,
        )
        db.session.add(requerimiento)
        db.session.commit()
        return requerimiento

    def _permiso(
        self,
        empleado,
        estado="APROBADO",
        fecha_inicio=date(2026, 7, 1),
        fecha_fin=date(2026, 7, 1),
    ):
        permiso = SolicitudPermiso(
            id_empleado=empleado.id_empleado,
            tipo="Permiso personal",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            motivo="Prueba IA",
            estado=estado,
        )
        db.session.add(permiso)
        db.session.commit()
        return permiso

    def _body(self, **changes):
        body = {
            "fecha_inicio": "2026-07-01",
            "fecha_fin": "2026-07-07",
            "id_area": self.area.id_area,
            "guardar_resultado": False,
            "tamano_poblacion": 6,
            "generaciones": 3,
            "probabilidad_mutacion": 0.2,
            "elite_size": 1,
            "semilla_random": 17,
        }
        body.update(changes)
        return body

    def test_endpoint_rechaza_fechas_invalidas(self):
        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(fecha_inicio="2026/07/01"),
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_DATE")

    def test_endpoint_rechaza_generacion_sin_area(self):
        body = self._body()
        body.pop("id_area")

        response = self.client.post("/api/ia/generar-horario", json=body)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_estado_ia_no_expone_campos_especiales_para_usuarios_reales(self):
        normal = self.client.get(f"/api/ia/estado?id_area={self.area.id_area}")

        me = self.client.get("/api/auth/me")

        self.assertEqual(normal.status_code, 200, normal.get_json())
        self.assertEqual(me.status_code, 200, me.get_json())
        self.assertNotIn("modo_" + "de" + "mo", normal.get_json()["data"])
        self.assertNotIn("semana_sugerida_" + "de" + "mo", normal.get_json()["data"])
        self.assertNotIn("modo_" + "de" + "mo", me.get_json()["data"])
        self.assertNotIn("semana_sugerida_" + "de" + "mo", me.get_json()["data"])

    def test_endpoint_rechaza_area_inactiva(self):
        self.area.activo = False
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "AREA_INACTIVE")

    def test_endpoint_responde_error_claro_si_no_hay_empleados(self):
        self._requerimiento()
        Empleado.query.update({"activo": False})
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "NO_ACTIVE_EMPLOYEES")

    def test_endpoint_responde_error_claro_si_no_hay_turnos(self):
        self._requerimiento()
        Turno.query.update({"activo": False})
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "NO_ACTIVE_SHIFTS")

    def test_endpoint_responde_error_claro_si_no_hay_requerimientos_area_semana(self):
        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error_code"],
            "NO_ACTIVE_REQUIREMENTS_FOR_AREA",
        )
        self.assertEqual(
            response.get_json()["message"],
            "No existen requerimientos globales activos para el área seleccionada.",
        )

    def test_endpoint_genera_estructura_valida_con_datos_minimos(self):
        self._requerimiento()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        data = payload["data"]
        self.assertEqual(
            data["periodo"],
            {"fecha_inicio": "2026-07-01", "fecha_fin": "2026-07-07"},
        )
        self.assertEqual(data["id_area"], self.area.id_area)
        self.assertEqual(data["area_nombre"], self.area.nombre)
        self.assertEqual(data["fecha_inicio"], "2026-07-01")
        self.assertEqual(data["fecha_fin"], "2026-07-07")
        self.assertEqual(data["semana"], "2026-W27")
        self.assertNotIn("modo_" + "de" + "mo", data)
        self.assertIn("fitness", data["metricas"])
        self.assertIn("cobertura_porcentaje", data["metricas"])
        self.assertIn("conflictos_total", data["metricas"])
        self.assertIn("horas_promedio", data["metricas"])
        self.assertIn("restricciones_duras_cumplidas", data["metricas"])
        self.assertIn("restricciones_blandas_score", data["metricas"])
        self.assertIn("balance_carga", data["metricas"])
        self.assertIn("desviacion_horas", data["metricas"])
        self.assertIn("distribucion_noches", data["metricas"])
        self.assertIn("empleados_sobrecargados", data["metricas"])
        self.assertEqual(len(data["asignaciones"]), 1)
        self.assertEqual(data["asignaciones"][0]["estado"], "propuesto")
        self.assertFalse(data["guardado"])
        self.assertNotIn("id_horario", data)

    def test_generacion_sin_reglas_usa_valores_predeterminados(self):
        self._requerimiento()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["reglas"], default_generation_rules())
        generacion = GeneracionIA.query.one()
        parametros = json.loads(generacion.parametros)
        self.assertEqual(parametros["reglas"], default_generation_rules())

    def test_descanso_minimo_personalizado_llega_al_algoritmo_y_se_aplica(self):
        self.empleado_b.activo = False
        self._requerimiento(turno=self.turno_tarde, fecha=date(2026, 7, 1))
        self._requerimiento(turno=self.turno_manana, fecha=date(2026, 7, 2))
        db.session.commit()

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                reglas={
                    **default_generation_rules(),
                    "descanso_minimo_horas": 8,
                }
            ),
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 2)
        self.assertTrue(
            all(item["id_empleado"] == self.empleado_a.id_empleado for item in asignaciones)
        )

    def test_reglas_rechazan_descanso_minimo_fuera_de_rango(self):
        self._requerimiento()

        for value in (7, 25):
            with self.subTest(value=value):
                response = self.client.post(
                    "/api/ia/generar-horario",
                    json=self._body(
                        reglas={
                            **default_generation_rules(),
                            "descanso_minimo_horas": value,
                        }
                    ),
                )
                self.assertEqual(response.status_code, 400, response.get_json())
                self.assertEqual(response.get_json()["error_code"], "INVALID_RULES")
                self.assertIn(
                    "reglas.descanso_minimo_horas",
                    response.get_json()["message"],
                )

    def test_reglas_rechazan_booleanos_invalidos(self):
        self._requerimiento()

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                reglas={
                    **default_generation_rules(),
                    "considerar_preferencias": "true",
                }
            ),
        )

        self.assertEqual(response.status_code, 400, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "INVALID_RULES")
        self.assertIn("reglas.considerar_preferencias", response.get_json()["message"])

    def test_requerimiento_global_se_expande_por_rango_sin_duplicar_fechas(self):
        db.session.add(
            RequerimientoTurno(
                fecha=None,
                tipo_requerimiento="GLOBAL",
                id_turno=self.turno_manana.id_turno,
                id_cargo=self.cargo.id_cargo,
                id_area=self.area.id_area,
                cantidad_requerida=1,
                activo=True,
            )
        )
        db.session.commit()
        requerimientos_antes = RequerimientoTurno.query.count()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        fechas = {item["fecha"] for item in data["asignaciones"]}
        self.assertEqual(len(fechas), 7)
        self.assertEqual(data["metricas"]["requerimientos_totales"], 7)
        self.assertEqual(RequerimientoTurno.query.count(), requerimientos_antes)

    def test_registra_generacion_exitosa_con_metricas_y_tiempo(self):
        self._requerimiento()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200, response.get_json())
        generacion = GeneracionIA.query.one()
        self.assertEqual(generacion.estado, "EXITOSA")
        self.assertEqual(generacion.id_usuario, self.admin.id_usuario)
        self.assertEqual(generacion.id_area, self.area.id_area)
        self.assertIsNone(generacion.id_horario)
        self.assertIsNotNone(generacion.fecha_generacion)
        self.assertIsNotNone(generacion.tiempo_ejecucion_ms)
        self.assertGreaterEqual(generacion.tiempo_ejecucion_ms, 0)
        self.assertEqual(generacion.total_empleados, 2)
        self.assertEqual(generacion.total_turnos, 2)
        self.assertEqual(generacion.total_requerimientos, 1)
        self.assertEqual(generacion.total_asignaciones, 1)
        self.assertEqual(generacion.total_conflictos, 0)
        self.assertEqual(float(generacion.cobertura_porcentaje), 100.0)
        parametros = json.loads(generacion.parametros)
        resultado = json.loads(generacion.resultado)
        self.assertEqual(parametros["id_area"], self.area.id_area)
        self.assertIn("pesos_fitness", parametros)
        self.assertNotIn("password", json.dumps(parametros).lower())
        self.assertFalse(resultado["guardado"])

    def test_historial_generaciones_vacio_devuelve_lista_sin_error(self):
        response = self.client.get("/api/ia/generaciones")

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["generaciones"], [])
        self.assertEqual(data["total"], 0)

    def test_historial_generaciones_serializa_nulos_y_json_antiguo(self):
        generacion = GeneracionIA(
            id_usuario=None,
            id_area=None,
            id_horario=None,
            algoritmo="LegacyScheduler",
            fecha_inicio=None,
            fecha_fin=None,
            parametros="{json invalido",
            resultado="resultado plano antiguo",
            fecha_generacion=date(2026, 7, 1),
            estado="FALLIDA",
            mensaje=None,
        )
        db.session.add(generacion)
        db.session.commit()

        response = self.client.get("/api/ia/generaciones")

        self.assertEqual(response.status_code, 200, response.get_json())
        item = response.get_json()["data"]["generaciones"][0]
        self.assertIsNone(item["id_usuario"])
        self.assertIsNone(item["id_area"])
        self.assertIsNone(item["id_horario"])
        self.assertIsNone(item["area_nombre"])
        self.assertEqual(item["parametros"], "{json invalido")
        self.assertNotIn("resultado", item)

    def test_registra_generacion_fallida_por_falta_de_requerimientos(self):
        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 400, response.get_json())
        generacion = GeneracionIA.query.one()
        self.assertEqual(generacion.estado, "FALLIDA")
        self.assertEqual(generacion.id_area, self.area.id_area)
        self.assertEqual(generacion.total_asignaciones, 0)
        resultado = json.loads(generacion.resultado)
        self.assertEqual(resultado["error_code"], "NO_ACTIVE_REQUIREMENTS_FOR_AREA")
        self.assertFalse(resultado["guardado"])

    def test_registra_generacion_con_conflictos(self):
        self._requerimiento(cantidad=3)

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200, response.get_json())
        generacion = GeneracionIA.query.one()
        self.assertEqual(generacion.estado, "CONFLICTOS")
        self.assertGreater(generacion.total_conflictos, 0)
        self.assertLess(float(generacion.cobertura_porcentaje), 100.0)
        resultado = json.loads(generacion.resultado)
        self.assertTrue(resultado["requerimientos_no_cubiertos"])

    def test_registra_generacion_duplicada_bloqueada(self):
        self._requerimiento()
        primero = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )
        segundo = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        self.assertEqual(primero.status_code, 200, primero.get_json())
        self.assertEqual(segundo.status_code, 409, segundo.get_json())
        estados = [item.estado for item in GeneracionIA.query.order_by(GeneracionIA.id_generacion).all()]
        self.assertEqual(estados, ["EXITOSA", "DUPLICADA"])
        duplicada = GeneracionIA.query.filter_by(estado="DUPLICADA").one()
        self.assertEqual(duplicada.id_horario, primero.get_json()["data"]["id_horario"])

    def test_endpoint_historial_generaciones_responde_y_esta_protegido(self):
        self._requerimiento()
        self.client.post("/api/ia/generar-horario", json=self._body())

        listado = self.client.get("/api/ia/generaciones")
        self.assertEqual(listado.status_code, 200, listado.get_json())
        generaciones = listado.get_json()["data"]["generaciones"]
        self.assertEqual(len(generaciones), 1)
        self.assertNotIn("resultado", generaciones[0])
        id_generacion = generaciones[0]["id_generacion"]

        detalle = self.client.get(f"/api/ia/generaciones/{id_generacion}")
        self.assertEqual(detalle.status_code, 200, detalle.get_json())
        self.assertIn("resultado", detalle.get_json()["data"])

        rol_empleado = Rol(nombre="Empleado", activo=True)
        empleado_user = Usuario(
            nombre_usuario="empleado_historial",
            correo="empleado.historial@example.com",
            rol=rol_empleado,
            activo=True,
        )
        empleado_user.set_password("EmpleadoPass123")
        db.session.add_all([rol_empleado, empleado_user])
        db.session.commit()
        with self.client.session_transaction() as session:
            session["_user_id"] = empleado_user.get_id()
            session["_fresh"] = True

        protegido = self.client.get("/api/ia/generaciones")
        self.assertEqual(protegido.status_code, 403)

    def test_generacion_filtra_requerimientos_por_area(self):
        self._requerimiento()
        db.session.add(
            RequerimientoTurno(
                fecha=date(2026, 7, 1),
                id_turno=self.turno_manana.id_turno,
                id_cargo=self.cargo.id_cargo,
                id_area=self.otra_area.id_area,
                cantidad_requerida=1,
                activo=True,
            )
        )
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["metricas"]["requerimientos_totales"], 1)
        self.assertTrue(
            all(item["id_area"] == self.area.id_area for item in data["asignaciones"])
        )

    def test_sin_disponibilidad_registrada_empleado_compatible_es_asignable(self):
        self.empleado_b.activo = False
        self._requerimiento()
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 1)
        self.assertEqual(asignaciones[0]["id_empleado"], self.empleado_a.id_empleado)

    def test_disponibilidad_false_bloquea_asignacion(self):
        self._requerimiento()
        db.session.add(
            Disponibilidad(
                id_empleado=self.empleado_a.id_empleado,
                fecha=date(2026, 7, 1),
                id_turno=self.turno_manana.id_turno,
                disponible=False,
                motivo="Bloqueo administrativo",
            )
        )
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 1)
        self.assertEqual(asignaciones[0]["id_empleado"], self.empleado_b.id_empleado)

    def test_preferencia_evitar_penaliza_pero_no_bloquea_cobertura(self):
        self.empleado_b.activo = False
        self._requerimiento()
        db.session.add(
            PreferenciaTurno(
                id_empleado=self.empleado_a.id_empleado,
                id_turno=self.turno_manana.id_turno,
                tipo_preferencia="EVITAR",
                peso=3,
                activo=True,
            )
        )
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(len(data["asignaciones"]), 1)
        self.assertEqual(data["asignaciones"][0]["id_empleado"], self.empleado_a.id_empleado)
        self.assertEqual(data["metricas"]["cobertura_porcentaje"], 100)
        self.assertTrue(
            any(conflicto["tipo"] == "preferencia_ignorada" for conflicto in data["conflictos"])
        )

    def test_desactivar_preferencias_evita_penalizacion(self):
        self.empleado_b.activo = False
        self._requerimiento()
        db.session.add(
            PreferenciaTurno(
                id_empleado=self.empleado_a.id_empleado,
                id_turno=self.turno_manana.id_turno,
                tipo_preferencia="EVITAR",
                peso=3,
                activo=True,
            )
        )
        db.session.commit()

        con_preferencias = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(),
        )
        sin_preferencias = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                reglas={
                    **default_generation_rules(),
                    "considerar_preferencias": False,
                }
            ),
        )

        self.assertEqual(con_preferencias.status_code, 200, con_preferencias.get_json())
        self.assertEqual(sin_preferencias.status_code, 200, sin_preferencias.get_json())
        data_on = con_preferencias.get_json()["data"]
        data_off = sin_preferencias.get_json()["data"]
        self.assertTrue(
            any(conflicto["tipo"] == "preferencia_ignorada" for conflicto in data_on["conflictos"])
        )
        self.assertFalse(
            any(conflicto["tipo"] == "preferencia_ignorada" for conflicto in data_off["conflictos"])
        )
        self.assertLess(data_off["metricas"]["fitness"], data_on["metricas"]["fitness"])

    def test_horas_maximas_no_se_superan_si_hay_alternativa(self):
        self.empleado_a.horas_maximas_semana = Decimal("8.00")
        self.empleado_b.horas_maximas_semana = Decimal("8.00")
        self._requerimiento(fecha=date(2026, 7, 1))
        self._requerimiento(fecha=date(2026, 7, 2))
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        conteo = {}
        for asignacion in asignaciones:
            conteo[asignacion["id_empleado"]] = conteo.get(asignacion["id_empleado"], 0) + 1
        self.assertEqual(len(asignaciones), 2)
        self.assertTrue(all(cantidad <= 1 for cantidad in conteo.values()))

    def test_endpoint_guarda_resultado_cuando_se_solicita(self):
        self._requerimiento()

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertTrue(data["guardado"])
        self.assertIsInstance(data["id_horario"], int)

        horario = db.session.get(Horario, data["id_horario"])
        self.assertIsNotNone(horario)
        self.assertEqual(horario.estado, "GENERADO")
        self.assertEqual(horario.id_area, self.area.id_area)
        detalles = HorarioDetalle.query.filter_by(
            id_horario=data["id_horario"]
        ).all()
        self.assertEqual(len(detalles), len(data["asignaciones"]))

    def test_reglas_quedan_guardadas_en_generacion_y_horario(self):
        self._requerimiento()
        reglas = {
            **default_generation_rules(),
            "descanso_minimo_horas": 10,
            "max_noches_semana": 3,
            "max_turnos_fin_semana": 2,
        }

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True, reglas=reglas),
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["reglas"], reglas)
        generacion = GeneracionIA.query.order_by(GeneracionIA.id_generacion.desc()).first()
        parametros = json.loads(generacion.parametros)
        self.assertEqual(parametros["reglas"], reglas)
        self.assertIn("fecha_inicio", parametros)
        self.assertIn("fecha_fin", parametros)
        self.assertIn("id_area", parametros)
        self.assertIn("tamano_poblacion", parametros)
        self.assertIn("generaciones", parametros)
        self.assertIn("probabilidad_mutacion", parametros)
        self.assertIn("elite_size", parametros)
        self.assertIn("pesos_fitness", parametros)
        horario = db.session.get(Horario, data["id_horario"])
        penalizaciones = json.loads(horario.penalizaciones)
        self.assertEqual(penalizaciones["reglas"], reglas)
        self.assertIn("metricas", penalizaciones)
        self.assertIn("conflictos", penalizaciones)
        self.assertIn("componentes", penalizaciones)

    def test_horarios_antiguos_sin_reglas_siguen_funcionando(self):
        horario = Horario(
            nombre="Horario legado",
            fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 7, 7),
            id_area=self.area.id_area,
            estado="GENERADO",
            fitness_score=0,
            penalizaciones=json.dumps({"metricas": {}, "conflictos": []}),
            activo=True,
        )
        db.session.add(horario)
        db.session.commit()

        self.assertEqual(
            HorarioIAService.reglas_desde_horario(horario),
            default_generation_rules(),
        )

    def test_reglas_rechazan_intentos_de_desactivar_restricciones_criticas(self):
        self._requerimiento()

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                reglas={
                    **default_generation_rules(),
                    "empleado_activo": False,
                }
            ),
        )

        self.assertEqual(response.status_code, 400, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "INVALID_RULES")
        self.assertIn("Campos no permitidos en reglas", response.get_json()["message"])

    def test_permiso_aprobado_bloquea_asignacion_si_hay_alternativa(self):
        self._requerimiento(fecha=date(2026, 7, 1))
        self._permiso(self.empleado_a, fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 1))

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 1)
        self.assertEqual(asignaciones[0]["id_empleado"], self.empleado_b.id_empleado)
        self.assertEqual(asignaciones[0]["fecha"], "2026-07-01")

    def test_permiso_aprobado_bloquea_todo_su_rango(self):
        self._requerimiento(fecha=date(2026, 7, 1))
        self._requerimiento(fecha=date(2026, 7, 2))
        self._permiso(self.empleado_a, fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 2))

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 2)
        self.assertTrue(
            all(item["id_empleado"] == self.empleado_b.id_empleado for item in asignaciones)
        )

    def test_permiso_pendiente_o_rechazado_no_bloquea_ia(self):
        self.empleado_b.activo = False
        self._requerimiento(fecha=date(2026, 7, 1))
        self._requerimiento(fecha=date(2026, 7, 2))
        self._permiso(self.empleado_a, estado="PENDIENTE", fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 1))
        self._permiso(self.empleado_a, estado="RECHAZADO", fecha_inicio=date(2026, 7, 2), fecha_fin=date(2026, 7, 2))
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 2)
        self.assertTrue(
            all(item["id_empleado"] == self.empleado_a.id_empleado for item in asignaciones)
        )

    def test_permiso_aprobado_fuera_del_rango_no_afecta_generacion(self):
        self.empleado_b.activo = False
        self._requerimiento(fecha=date(2026, 7, 1))
        self._permiso(self.empleado_a, fecha_inicio=date(2026, 8, 1), fecha_fin=date(2026, 8, 2))
        db.session.commit()

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        asignaciones = response.get_json()["data"]["asignaciones"]
        self.assertEqual(len(asignaciones), 1)
        self.assertEqual(asignaciones[0]["id_empleado"], self.empleado_a.id_empleado)

    def test_reporta_conflicto_si_todos_los_elegibles_tienen_permiso_aprobado(self):
        self._requerimiento(fecha=date(2026, 7, 1))
        self._permiso(self.empleado_a, fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 1))
        self._permiso(self.empleado_b, fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 1))

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["asignaciones"], [])
        self.assertTrue(
            any(
                conflicto["tipo"] == "PERMISO_APROBADO_CONFLICT"
                and conflicto["severidad"] == "CRITICA"
                for conflicto in data["conflictos"]
            )
        )

    def test_guardar_resultado_no_persiste_asignacion_con_permiso_si_hay_alternativa(self):
        self._requerimiento(fecha=date(2026, 7, 1))
        self._permiso(self.empleado_a, fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 7, 1))

        response = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        detalles = HorarioDetalle.query.filter_by(id_horario=data["id_horario"]).all()
        self.assertEqual(len(detalles), 1)
        self.assertEqual(detalles[0].id_empleado, self.empleado_b.id_empleado)
        self.assertNotEqual(detalles[0].id_empleado, self.empleado_a.id_empleado)

    def test_guardar_bloquea_duplicado_misma_area_y_semana(self):
        self._requerimiento()
        primero = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )
        self.assertEqual(primero.status_code, 200, primero.get_json())

        segundo = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        self.assertEqual(segundo.status_code, 409)
        self.assertEqual(
            segundo.get_json()["error_code"],
            "SCHEDULE_ALREADY_EXISTS",
        )
        self.assertIn("id_horario", segundo.get_json()["data"])

    def test_guardar_borrador_usa_propuesta_sin_regenerar_y_registra_trazabilidad(self):
        self._requerimiento()
        preview = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=False),
        )
        self.assertEqual(preview.status_code, 200, preview.get_json())
        propuesta = preview.get_json()["data"]

        with patch.object(
            HorarioIAService,
            "generar_poblacion_inicial",
            side_effect=AssertionError("No debe regenerar al guardar"),
        ):
            response = self.client.post(
                "/api/ia/guardar-borrador",
                json={
                    "fecha_inicio": propuesta["fecha_inicio"],
                    "fecha_fin": propuesta["fecha_fin"],
                    "id_area": propuesta["id_area"],
                    "asignaciones": propuesta["asignaciones"],
                    "metricas": propuesta["metricas"],
                    "conflictos": propuesta["conflictos"],
                },
            )

        self.assertEqual(response.status_code, 201, response.get_json())
        data = response.get_json()["data"]
        self.assertTrue(data["guardado"])
        self.assertIn("guardado_ms", data["tiempos"])
        self.assertEqual(Horario.query.count(), 1)
        self.assertEqual(
            HorarioDetalle.query.filter_by(id_horario=data["id_horario"]).count(),
            len(propuesta["asignaciones"]),
        )
        self.assertEqual(GeneracionIA.query.count(), 2)

        duplicado = self.client.post(
            "/api/ia/guardar-borrador",
            json={
                "fecha_inicio": propuesta["fecha_inicio"],
                "fecha_fin": propuesta["fecha_fin"],
                "id_area": propuesta["id_area"],
                "asignaciones": propuesta["asignaciones"],
            },
        )
        self.assertEqual(duplicado.status_code, 409)
        self.assertEqual(duplicado.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")

    def test_misma_semana_en_area_diferente_no_bloquea(self):
        self._requerimiento()
        db.session.add(
            RequerimientoTurno(
                fecha=date(2026, 7, 1),
                id_turno=self.turno_manana.id_turno,
                id_cargo=self.cargo.id_cargo,
                id_area=self.otra_area.id_area,
                cantidad_requerida=1,
                activo=True,
            )
        )
        empleado_c = self._empleado("empleado_ia_horarios_c", "51000003")
        empleado_c.area = self.otra_area
        db.session.add(empleado_c)
        db.session.commit()

        primero = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )
        segundo = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(id_area=self.otra_area.id_area, guardar_resultado=True),
        )

        self.assertEqual(primero.status_code, 200, primero.get_json())
        self.assertEqual(segundo.status_code, 200, segundo.get_json())

    def test_misma_area_en_semana_diferente_no_bloquea(self):
        self._requerimiento(fecha=date(2026, 7, 1))
        self._requerimiento(fecha=date(2026, 7, 8))

        primero = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )
        segundo = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                fecha_inicio="2026-07-08",
                fecha_fin="2026-07-14",
                guardar_resultado=True,
            ),
        )

        self.assertEqual(primero.status_code, 200, primero.get_json())
        self.assertEqual(segundo.status_code, 200, segundo.get_json())

    def test_generar_bloquea_si_existe_horario_area_semana(self):
        self._requerimiento()
        guardado = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        preview = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=False),
        )

        self.assertEqual(guardado.status_code, 200, guardado.get_json())
        self.assertEqual(preview.status_code, 409, preview.get_json())
        self.assertEqual(preview.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(
            preview.get_json()["data"]["horario"]["id_horario"],
            guardado.get_json()["data"]["id_horario"],
        )

    def test_generar_bloquea_si_existe_solapamiento_parcial(self):
        db.session.add(
            RequerimientoTurno(
                fecha=None,
                tipo_requerimiento="GLOBAL",
                id_turno=self.turno_manana.id_turno,
                id_cargo=self.cargo.id_cargo,
                id_area=self.area.id_area,
                cantidad_requerida=1,
                activo=True,
            )
        )
        db.session.commit()
        guardado = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        preview = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(
                fecha_inicio="2026-07-05",
                fecha_fin="2026-07-11",
                guardar_resultado=False,
            ),
        )

        self.assertEqual(guardado.status_code, 200, guardado.get_json())
        self.assertEqual(preview.status_code, 409, preview.get_json())
        self.assertEqual(preview.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(
            preview.get_json()["data"]["horario"]["id_horario"],
            guardado.get_json()["data"]["id_horario"],
        )

    def test_cancelar_horario_libera_area_semana(self):
        self._requerimiento()
        primero = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )
        id_horario = primero.get_json()["data"]["id_horario"]

        cancelado = self.client.patch(f"/api/horarios/{id_horario}/cancelar")
        segundo = self.client.post(
            "/api/ia/generar-horario",
            json=self._body(guardar_resultado=True),
        )

        self.assertEqual(cancelado.status_code, 200, cancelado.get_json())
        self.assertEqual(cancelado.get_json()["data"]["estado"], "CANCELADO")
        self.assertEqual(segundo.status_code, 200, segundo.get_json())

    def test_listar_candidatos_para_conflicto(self):
        requerimiento = self._requerimiento()
        horario = Horario(
            nombre="Horario con conflicto",
            fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 7, 7),
            id_area=self.area.id_area,
            estado="GENERADO",
            activo=True,
        )
        db.session.add(horario)
        db.session.commit()

        response = self.client.get(
            f"/api/horarios/{horario.id_horario}/conflictos/candidatos"
            f"?id_requerimiento={requerimiento.id_requerimiento}"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertGreaterEqual(len(data["empleados_elegibles"]), 1)
        self.assertEqual(
            data["requerimiento"]["id_requerimiento"],
            requerimiento.id_requerimiento,
        )

    def test_resolver_conflicto_asigna_empleado_elegible(self):
        requerimiento = self._requerimiento()
        horario = Horario(
            nombre="Horario con conflicto",
            fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 7, 7),
            id_area=self.area.id_area,
            estado="GENERADO",
            activo=True,
        )
        db.session.add(horario)
        db.session.commit()

        response = self.client.post(
            f"/api/horarios/{horario.id_horario}/resolver-conflicto",
            json={
                "id_requerimiento": requerimiento.id_requerimiento,
                "id_empleado": self.empleado_a.id_empleado,
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario
        ).all()
        self.assertEqual(len(detalles), 1)
        self.assertEqual(detalles[0].id_empleado, self.empleado_a.id_empleado)

    def test_resolver_conflicto_rechaza_empleado_no_elegible(self):
        requerimiento = self._requerimiento()
        empleado_otra_area = self._empleado("empleado_ia_horarios_d", "51000004")
        empleado_otra_area.area = self.otra_area
        db.session.add(empleado_otra_area)
        db.session.flush()
        horario = Horario(
            nombre="Horario con conflicto",
            fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 7, 7),
            id_area=self.area.id_area,
            estado="GENERADO",
            activo=True,
        )
        db.session.add(horario)
        db.session.commit()

        response = self.client.post(
            f"/api/horarios/{horario.id_horario}/resolver-conflicto",
            json={
                "id_requerimiento": requerimiento.id_requerimiento,
                "id_empleado": empleado_otra_area.id_empleado,
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")

    def test_algoritmo_no_asigna_doble_turno_al_mismo_empleado_mismo_dia(self):
        self.empleado_b.activo = False
        self._requerimiento(self.turno_manana)
        self._requerimiento(self.turno_tarde)
        db.session.commit()

        service = HorarioIAService(
            "2026-07-01",
            "2026-07-07",
            self.area.id_area,
            tamano_poblacion=6,
            generaciones=3,
            probabilidad_mutacion=0.2,
            elite_size=1,
            semilla_random=19,
        )
        resultado = service.ejecutar()
        claves = [
            (item["id_empleado"], item["fecha"])
            for item in resultado["asignaciones"]
        ]

        self.assertEqual(len(claves), len(set(claves)))
        self.assertEqual(len(resultado["asignaciones"]), 1)
        self.assertTrue(
            any(c["tipo"] == "turno_sin_cubrir" for c in resultado["conflictos"])
        )

    def test_algoritmo_cubre_requerimientos_de_todos_los_turnos(self):
        turno_noche = Turno(
            nombre="Noche",
            hora_inicio=time(22),
            hora_fin=time(6),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=True,
            activo=True,
        )
        empleado_c = self._empleado("empleado_ia_horarios_c", "51000003")
        db.session.add_all([turno_noche, empleado_c])
        db.session.commit()
        self._requerimiento(self.turno_manana)
        self._requerimiento(self.turno_tarde)
        self._requerimiento(turno_noche)

        service = HorarioIAService(
            "2026-07-01",
            "2026-07-07",
            self.area.id_area,
            tamano_poblacion=8,
            generaciones=4,
            probabilidad_mutacion=0.2,
            elite_size=1,
            semilla_random=23,
        )
        resultado = service.ejecutar()
        turnos_generados = {item["id_turno"] for item in resultado["asignaciones"]}

        self.assertEqual(
            turnos_generados,
            {
                self.turno_manana.id_turno,
                self.turno_tarde.id_turno,
                turno_noche.id_turno,
            },
        )
        self.assertEqual(resultado["metricas"]["cobertura_porcentaje"], 100.0)

    def test_reporta_conflictos_cuando_no_puede_cubrir_todo(self):
        self._requerimiento(cantidad=3)

        response = self.client.post("/api/ia/generar-horario", json=self._body())

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertLess(data["metricas"]["cobertura_porcentaje"], 100)
        self.assertGreater(data["metricas"]["conflictos_total"], 0)
        self.assertTrue(
            any(c["tipo"] == "turno_sin_cubrir" for c in data["conflictos"])
        )

    def test_estado_modulo_explica_requisitos(self):
        response = self.client.get(
            f"/api/ia/estado?fecha_inicio=2026-07-01&fecha_fin=2026-07-07&id_area={self.area.id_area}"
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertTrue(data["ia_activa"])
        self.assertTrue(data["empleados_suficientes"])
        self.assertTrue(data["turnos_cargados"])
        self.assertFalse(data["requerimientos_cargados"])
        self.assertTrue(data["recomendaciones"])
        self.assertIn("requerimientos", data)
        self.assertIn("turnos", data)
        self.assertIn("empleados_compatibles", data)
        self.assertIsNone(data["id_horario_existente"])


if __name__ == "__main__":
    unittest.main()
