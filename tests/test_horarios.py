"""Pruebas API del módulo de horarios.

Este módulo pertenece a la capa de pruebas. Cubre cabeceras, detalles,
duplicados, filtros y baja lógica de horarios.
"""

import json
import os
import sys
import unittest
from datetime import date, time
from decimal import Decimal

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario


class HorarioApiTestCase(unittest.TestCase):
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

        rol = Rol(nombre="Administrador", descripcion="Rol para pruebas")
        self.admin = self._usuario(rol, "admin_horarios", "admin.horarios@example.com")
        usuario = self._usuario(rol, "empleado_horarios", "empleado.horarios@example.com")
        self.cargo = Cargo(nombre="Enfermería", activo=True)
        self.otro_cargo = Cargo(nombre="Medicina", activo=True)
        self.area = Area(nombre="Emergencia", activo=True)
        self.otra_area = Area(nombre="UCI", activo=True)
        self.empleado = Empleado(
            usuario=usuario,
            cargo=self.cargo,
            area=self.area,
            cedula="20000001",
            nombres="Ana",
            apellidos="Pérez",
            activo=True,
        )
        self.turno = Turno(
            nombre="Mañana",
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
        self.turno_diez_horas_descanso = Turno(
            nombre="Diurno 08",
            hora_inicio=time(8),
            hora_fin=time(16),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.turno_catorce_horas_descanso = Turno(
            nombre="Diurno 12",
            hora_inicio=time(12),
            hora_fin=time(20),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                usuario,
                self.cargo,
                self.otro_cargo,
                self.area,
                self.otra_area,
                self.empleado,
                self.turno,
                self.turno_tarde,
                self.turno_diez_horas_descanso,
                self.turno_catorce_horas_descanso,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = self.admin.get_id()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @staticmethod
    def _usuario(rol, nombre, correo):
        usuario = Usuario(
            nombre_usuario=nombre,
            correo=correo,
            rol=rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        return usuario

    def crear_horario(self, **changes):
        body = {
            "nombre": "Horario semana 1 julio 2026",
            "fecha_inicio": "2026-07-01",
            "fecha_fin": "2026-07-07",
            "estado": "BORRADOR",
        }
        body.update(changes)
        return self.client.post("/api/horarios", json=body)

    def crear_detalle(self, id_horario, **changes):
        body = {
            "fecha": "2026-07-01",
            "id_turno": self.turno.id_turno,
            "id_empleado": self.empleado.id_empleado,
            "id_cargo": self.cargo.id_cargo,
        }
        body.update(changes)
        return self.client.post(
            f"/api/horarios/{id_horario}/detalles", json=body
        )

    def _permiso_aprobado(
        self,
        *,
        fecha_inicio=date(2026, 7, 1),
        fecha_fin=date(2026, 7, 1),
    ):
        permiso = SolicitudPermiso(
            id_empleado=self.empleado.id_empleado,
            tipo="Permiso personal",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            motivo="Prueba",
            estado="APROBADO",
        )
        db.session.add(permiso)
        db.session.commit()
        return permiso

    def _guardar_reglas_horario(self, id_horario, descanso_minimo_horas=None, legacy=False):
        horario = db.session.get(Horario, id_horario)
        payload = {"metricas": {"cobertura_porcentaje": 100}, "conflictos": []}
        if not legacy:
            payload["reglas"] = {"descanso_minimo_horas": descanso_minimo_horas}
        horario.penalizaciones = json.dumps(payload)
        db.session.commit()
        return horario

    def _crear_requerimiento_fecha(self, fecha, turno):
        requerimiento = RequerimientoTurno(
            fecha=fecha,
            id_turno=turno.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
            tipo_requerimiento="FECHA",
        )
        db.session.add(requerimiento)
        db.session.commit()
        return requerimiento

    def test_crear_horario_valido(self):
        response = self.crear_horario()
        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Horario semana 1 julio 2026")
        self.assertEqual(data["estado"], "BORRADOR")
        self.assertTrue(data["activo"])
        self.assertEqual(data["creado_por"], int(self.user_id))
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_rechaza_horario_sin_nombre(self):
        response = self.client.post(
            "/api/horarios",
            json={"fecha_inicio": "2026-07-01", "fecha_fin": "2026-07-07", "estado": "BORRADOR"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_horario_sin_fecha_inicio(self):
        response = self.client.post(
            "/api/horarios",
            json={"nombre": "Semana", "fecha_fin": "2026-07-07", "estado": "BORRADOR"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_horario_sin_fecha_fin(self):
        response = self.client.post(
            "/api/horarios",
            json={"nombre": "Semana", "fecha_inicio": "2026-07-01", "estado": "BORRADOR"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_rango_invalido(self):
        response = self.crear_horario(
            fecha_inicio="2026-07-07", fecha_fin="2026-07-01"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_DATE_RANGE")

    def test_rechaza_estado_invalido(self):
        response = self.crear_horario(estado="PUBLICADO")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_STATUS")

    def test_listar_horarios(self):
        primero = self.crear_horario().get_json()["data"]
        self.crear_detalle(primero["id_horario"])
        segundo = self.crear_horario(
            nombre="Horario semana 2",
            fecha_inicio="2026-07-08",
            fecha_fin="2026-07-14",
        ).get_json()["data"]
        response = self.client.get("/api/horarios")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["horarios"][0]["id_horario"], segundo["id_horario"])
        primero_listado = next(
            item for item in data["horarios"]
            if item["id_horario"] == primero["id_horario"]
        )
        self.assertEqual(primero_listado["total_detalles"], 1)
        self.assertEqual(primero_listado["cantidad_asignaciones"], 1)
        self.assertIn("fecha_creacion", primero_listado)
        self.assertIn("fecha_actualizacion", primero_listado)

    def test_filtrar_horarios(self):
        self.crear_horario()
        self.crear_horario(nombre="Aprobado", estado="APROBADO")
        data = self.client.get("/api/horarios?estado=APROBADO").get_json()["data"]
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["horarios"][0]["nombre"], "Aprobado")

    def test_consultar_horario_existente_para_area_y_semana(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.crear_detalle(creado["id_horario"])

        response = self.client.get(
            "/api/horarios/existente"
            f"?id_area={self.area.id_area}"
            "&fecha_inicio=2026-07-01"
            "&fecha_fin=2026-07-07"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertTrue(data["existe"])
        self.assertEqual(data["horario"]["id_horario"], creado["id_horario"])
        self.assertEqual(data["horario"]["area"], "Emergencia")
        self.assertEqual(data["horario"]["estado"], "GENERADO")
        self.assertEqual(data["horario"]["total_asignaciones"], 1)

    def test_consultar_horario_existente_ignora_cancelados(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.client.patch(f"/api/horarios/{creado['id_horario']}/cancelar")

        response = self.client.get(
            "/api/horarios/existente"
            f"?id_area={self.area.id_area}"
            "&fecha_inicio=2026-07-01"
            "&fecha_fin=2026-07-07"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertFalse(response.get_json()["data"]["existe"])
        self.assertIsNone(response.get_json()["data"]["horario"])

    def test_consultar_horario_existente_detecta_solapamiento_parcial(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.get(
            "/api/horarios/existente"
            f"?id_area={self.area.id_area}"
            "&fecha_inicio=2026-07-05"
            "&fecha_fin=2026-07-11"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertTrue(data["existe"])
        self.assertEqual(data["horario"]["id_horario"], creado["id_horario"])

    def test_obtener_horario_por_id(self):
        creado = self.crear_horario().get_json()["data"]
        response = self.client.get(f"/api/horarios/{creado['id_horario']}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["id_horario"], creado["id_horario"])

    def test_obtener_horario_por_id_incluye_detalles_y_asignaciones(self):
        creado = self.crear_horario(estado="GENERADO").get_json()["data"]
        self.crear_detalle(creado["id_horario"])

        response = self.client.get(f"/api/horarios/{creado['id_horario']}")

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["estado"], "GENERADO")
        self.assertEqual(data["total_detalles"], 1)
        self.assertEqual(len(data["detalles"]), 1)
        self.assertEqual(len(data["asignaciones"]), 1)
        self.assertEqual(data["asignaciones"][0]["empleado"], "Ana Pérez")
        self.assertEqual(data["asignaciones"][0]["turno"], "Mañana")
        self.assertEqual(data["asignaciones"][0]["hora_inicio"], "06:00")
        self.assertEqual(data["asignaciones"][0]["hora_fin"], "14:00")
        self.assertEqual(data["asignaciones"][0]["cargo"], "Enfermería")
        self.assertEqual(data["asignaciones"][0]["area"], "Emergencia")
        self.assertEqual(
            data["detalles"][0]["empleado"]["nombre_completo"], "Ana Pérez"
        )
        self.assertEqual(len(data["dias"]), 1)
        self.assertEqual(data["dias"][0]["fecha"], "2026-07-01")
        self.assertEqual(data["dias"][0]["nombre_dia"], "Miércoles")
        self.assertEqual(data["dias"][0]["turnos"][0]["turno"], "Mañana")
        self.assertEqual(data["dias"][0]["turnos"][0]["hora_inicio"], "06:00")
        self.assertEqual(data["dias"][0]["turnos"][0]["total_asignados"], 1)
        self.assertEqual(data["dias"][0]["turnos"][0]["total_cargos"], 1)
        self.assertEqual(
            data["dias"][0]["turnos"][0]["cargos"][0],
            {"cargo": "Enfermería", "empleados": ["Ana Pérez"]},
        )

    def test_actualizar_horario(self):
        creado = self.crear_horario().get_json()["data"]
        response = self.client.put(
            f"/api/horarios/{creado['id_horario']}",
            json={"nombre": "Horario aprobado", "estado": "APROBADO", "fitness_score": 95.5},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Horario aprobado")
        self.assertEqual(data["estado"], "APROBADO")
        self.assertEqual(data["fitness_score"], 95.5)

    def test_actualizar_horario_no_se_detecta_a_si_mismo(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.put(
            f"/api/horarios/{creado['id_horario']}",
            json={
                "nombre": "Horario mismo rango",
                "fecha_inicio": "2026-07-01",
                "fecha_fin": "2026-07-07",
                "estado": "GENERADO",
                "id_area": self.area.id_area,
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["id_horario"], creado["id_horario"])

    def test_actualizar_horario_rechaza_solapamiento_con_otro(self):
        primero = self.crear_horario(
            nombre="Horario 1",
            fecha_inicio="2026-07-01",
            fecha_fin="2026-07-07",
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        segundo = self.crear_horario(
            nombre="Horario 2",
            fecha_inicio="2026-07-08",
            fecha_fin="2026-07-14",
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.put(
            f"/api/horarios/{segundo['id_horario']}",
            json={
                "nombre": "Horario 2",
                "fecha_inicio": "2026-07-05",
                "fecha_fin": "2026-07-11",
                "estado": "GENERADO",
                "id_area": self.area.id_area,
            },
        )

        self.assertEqual(response.status_code, 409, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(
            response.get_json()["data"]["id_horario_existente"],
            primero["id_horario"],
        )
        self.assertEqual(response.get_json()["data"]["reason"], "RANGE_OVERLAP")

    def test_actualizar_horario_no_permite_publicado(self):
        creado = self.crear_horario().get_json()["data"]

        response = self.client.put(
            f"/api/horarios/{creado['id_horario']}",
            json={"estado": "PUBLICADO"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_STATUS")

    def test_desactivar_horario_con_baja_logica(self):
        creado = self.crear_horario().get_json()["data"]
        response = self.client.patch(f"/api/horarios/{creado['id_horario']}/desactivar")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["activo"])
        self.assertIsNotNone(db.session.get(Horario, creado["id_horario"]))
        self.assertEqual(self.client.get("/api/horarios").get_json()["data"]["total"], 0)

    def test_misma_area_y_solapamiento_parcial_se_rechaza(self):
        self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        )

        response = self.crear_horario(
            nombre="Solapado parcial",
            fecha_inicio="2026-07-05",
            fecha_fin="2026-07-11",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 409, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(response.get_json()["data"]["reason"], "RANGE_OVERLAP")

    def test_misma_area_y_rango_identico_se_rechaza(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.crear_horario(
            nombre="Rango idéntico",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 409, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(
            response.get_json()["data"]["id_horario_existente"],
            creado["id_horario"],
        )
        self.assertEqual(response.get_json()["data"]["reason"], "RANGE_OVERLAP")

    def test_misma_area_y_rango_contiguo_se_permite(self):
        self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        )

        response = self.crear_horario(
            nombre="Semana siguiente",
            fecha_inicio="2026-07-08",
            fecha_fin="2026-07-14",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 201, response.get_json())

    def test_areas_diferentes_mismo_rango_se_permite(self):
        self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        )

        response = self.crear_horario(
            nombre="Otra área",
            estado="BORRADOR",
            id_area=self.otra_area.id_area,
        )

        self.assertEqual(response.status_code, 201, response.get_json())

    def test_horario_cancelado_no_bloquea_nuevo(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.client.patch(f"/api/horarios/{creado['id_horario']}/cancelar")

        response = self.crear_horario(
            nombre="Nuevo tras cancelación",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 201, response.get_json())

    def test_horario_inactivo_no_bloquea_nuevo(self):
        creado = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.client.patch(f"/api/horarios/{creado['id_horario']}/desactivar")

        response = self.crear_horario(
            nombre="Nuevo tras baja lógica",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 201, response.get_json())

    def test_publicado_legacy_activo_si_bloquea(self):
        legacy = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]
        db.session.execute(text("PRAGMA ignore_check_constraints = 1"))
        db.session.execute(
            text(
                "UPDATE horarios SET estado = 'PUBLICADO' WHERE id_horario = :id_horario"
            ),
            {"id_horario": legacy["id_horario"]},
        )
        db.session.commit()
        db.session.execute(text("PRAGMA ignore_check_constraints = 0"))

        response = self.crear_horario(
            nombre="Nuevo rango legado",
            fecha_inicio="2026-07-05",
            fecha_fin="2026-07-11",
            estado="BORRADOR",
            id_area=self.area.id_area,
        )

        self.assertEqual(response.status_code, 409, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")

    def test_agregar_detalle_valido(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(horario["id_horario"])
        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["fecha"], "2026-07-01")
        self.assertEqual(data["id_area"], self.area.id_area)
        self.assertEqual(data["area_nombre"], self.area.nombre)
        self.assertEqual(data["creado_por"], int(self.user_id))

    def test_rechaza_detalle_con_horario_inexistente(self):
        response = self.crear_detalle(9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "HORARIO_NOT_FOUND")

    def test_rechaza_detalle_fuera_del_rango(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(horario["id_horario"], fecha="2026-07-08")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "DETAIL_DATE_OUT_OF_RANGE")

    def test_rechaza_turno_inexistente(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(horario["id_horario"], id_turno=9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "TURNO_NOT_FOUND")

    def test_rechaza_empleado_inexistente(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(horario["id_horario"], id_empleado=9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "EMPLEADO_NOT_FOUND")

    def test_rechaza_cargo_inexistente(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(horario["id_horario"], id_cargo=9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "CARGO_NOT_FOUND")

    def test_rechaza_empleado_de_otro_cargo(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(
            horario["id_horario"], id_cargo=self.otro_cargo.id_cargo
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_POSITION_MISMATCH")

    def test_rechaza_empleado_de_otra_area(self):
        horario = self.crear_horario().get_json()["data"]
        response = self.crear_detalle(
            horario["id_horario"], id_area=self.otra_area.id_area
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_AREA_MISMATCH")

    def test_rechaza_detalle_duplicado(self):
        horario = self.crear_horario().get_json()["data"]
        self.assertEqual(self.crear_detalle(horario["id_horario"]).status_code, 201)
        response = self.crear_detalle(horario["id_horario"])
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error_code"], "HORARIO_DETALLE_ALREADY_EXISTS")

    def test_rechaza_detalle_con_permiso_aprobado(self):
        horario = self.crear_horario().get_json()["data"]
        self._permiso_aprobado()

        response = self.crear_detalle(horario["id_horario"])

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("permiso aprobado", response.get_json()["message"])

    def test_rechaza_detalle_con_segundo_turno_mismo_dia(self):
        horario = self.crear_horario().get_json()["data"]
        self.assertEqual(self.crear_detalle(horario["id_horario"]).status_code, 201)

        response = self.crear_detalle(
            horario["id_horario"],
            id_turno=self.turno_tarde.id_turno,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("doble turno mismo día", response.get_json()["message"])

    def test_rechaza_detalle_con_descanso_insuficiente(self):
        horario = self.crear_horario().get_json()["data"]
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )

        response = self.crear_detalle(
            horario["id_horario"],
            fecha="2026-07-02",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("descanso mínimo", response.get_json()["message"])

    def test_descanso_guardado_de_8_horas_permite_asignacion_manual_con_10_horas(self):
        horario = self.crear_horario(estado="GENERADO").get_json()["data"]
        self._guardar_reglas_horario(horario["id_horario"], descanso_minimo_horas=8)
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )

        response = self.crear_detalle(
            horario["id_horario"],
            fecha="2026-07-02",
            id_turno=self.turno_diez_horas_descanso.id_turno,
        )

        self.assertEqual(response.status_code, 201, response.get_json())

    def test_descanso_guardado_de_16_horas_rechaza_asignacion_manual_con_14_horas(self):
        horario = self.crear_horario(estado="GENERADO").get_json()["data"]
        self._guardar_reglas_horario(horario["id_horario"], descanso_minimo_horas=16)
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )

        response = self.crear_detalle(
            horario["id_horario"],
            fecha="2026-07-02",
            id_turno=self.turno_catorce_horas_descanso.id_turno,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("descanso mínimo", response.get_json()["message"])

    def test_horario_antiguo_sin_reglas_usa_12_horas_en_asignacion_manual(self):
        horario = self.crear_horario(estado="GENERADO").get_json()["data"]
        self._guardar_reglas_horario(horario["id_horario"], legacy=True)
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )

        response = self.crear_detalle(
            horario["id_horario"],
            fecha="2026-07-02",
            id_turno=self.turno_diez_horas_descanso.id_turno,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("descanso mínimo", response.get_json()["message"])

    def test_rechaza_detalle_por_exceso_de_horas(self):
        horario = self.crear_horario().get_json()["data"]
        self.empleado.horas_maximas_semana = Decimal("8.00")
        db.session.commit()
        self.assertEqual(self.crear_detalle(horario["id_horario"]).status_code, 201)

        response = self.crear_detalle(
            horario["id_horario"],
            fecha="2026-07-02",
            id_turno=self.turno_tarde.id_turno,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("horas máximas", response.get_json()["message"])

    def test_resolver_conflicto_desde_payload_frontend_para_plantilla_global_expandida(self):
        horario = self.crear_horario(id_area=self.area.id_area).get_json()["data"]
        requerimiento = RequerimientoTurno(
            fecha=None,
            tipo_requerimiento="GLOBAL",
            dia_semana=3,
            id_turno=self.turno.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        db.session.add(requerimiento)
        db.session.commit()
        id_expandido = int(
            f"{date(2026, 7, 1).strftime('%Y%m%d')}{requerimiento.id_requerimiento:06d}"
        )

        candidatos = self.client.get(
            f"/api/horarios/{horario['id_horario']}/conflictos/candidatos"
            f"?id_requerimiento={id_expandido}"
            "&fecha=2026-07-01"
            f"&id_turno={self.turno.id_turno}"
            f"&id_cargo={self.cargo.id_cargo}"
            f"&id_area={self.area.id_area}"
        )

        self.assertEqual(candidatos.status_code, 200, candidatos.get_json())
        data_candidatos = candidatos.get_json()["data"]
        self.assertEqual(data_candidatos["requerimiento"]["fecha"], "2026-07-01")
        self.assertEqual(len(data_candidatos["empleados_elegibles"]), 1)

        response = self.client.post(
            f"/api/horarios/{horario['id_horario']}/resolver-conflicto",
            json={
                "id_requerimiento": str(id_expandido),
                "fecha": "2026-07-01",
                "id_turno": str(self.turno.id_turno),
                "id_cargo": str(self.cargo.id_cargo),
                "id_area": str(self.area.id_area),
                "id_empleado": self.empleado.id_empleado,
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["detalle"]["fecha"], "2026-07-01")
        self.assertEqual(data["detalle"]["id_empleado"], self.empleado.id_empleado)
        self.assertEqual(data["cobertura"]["cupos_cubiertos"], 1)
        self.assertEqual(data["cobertura"]["faltantes"], 0)

    def test_consulta_candidatos_usa_descanso_guardado_en_horario(self):
        horario = self.crear_horario(estado="GENERADO", id_area=self.area.id_area).get_json()["data"]
        self._guardar_reglas_horario(horario["id_horario"], descanso_minimo_horas=16)
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )
        requerimiento = self._crear_requerimiento_fecha(
            date(2026, 7, 2),
            self.turno_catorce_horas_descanso,
        )

        response = self.client.get(
            f"/api/horarios/{horario['id_horario']}/conflictos/candidatos"
            f"?id_requerimiento={requerimiento.id_requerimiento}"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["empleados_elegibles"], [])
        self.assertEqual(len(data["empleados_bloqueados"]), 1)
        self.assertIn("descanso mínimo", data["empleados_bloqueados"][0]["razones"])

    def test_resolver_conflicto_usa_descanso_guardado_en_horario(self):
        horario = self.crear_horario(estado="GENERADO", id_area=self.area.id_area).get_json()["data"]
        self._guardar_reglas_horario(horario["id_horario"], descanso_minimo_horas=16)
        self.assertEqual(
            self.crear_detalle(
                horario["id_horario"],
                fecha="2026-07-01",
                id_turno=self.turno_tarde.id_turno,
            ).status_code,
            201,
        )
        requerimiento = self._crear_requerimiento_fecha(
            date(2026, 7, 2),
            self.turno_catorce_horas_descanso,
        )

        response = self.client.post(
            f"/api/horarios/{horario['id_horario']}/resolver-conflicto",
            json={
                "id_requerimiento": requerimiento.id_requerimiento,
                "id_empleado": self.empleado.id_empleado,
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLOYEE_NOT_ELIGIBLE")
        self.assertIn("descanso mínimo", response.get_json()["message"])

    def test_generado_a_borrador_funciona_sin_conflicto(self):
        horario = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "BORRADOR")
        self.assertTrue(response.get_json()["data"]["activo"])

    def test_borrador_a_borrador_es_idempotente(self):
        horario = self.crear_horario(
            estado="BORRADOR",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "BORRADOR")
        self.assertTrue(response.get_json()["data"]["activo"])

    def test_reactivar_borrador_sin_conflicto_se_permite(self):
        horario = self.crear_horario(
            estado="BORRADOR",
            id_area=self.area.id_area,
            fecha_inicio="2026-07-08",
            fecha_fin="2026-07-14",
        ).get_json()["data"]
        horario_model = db.session.get(Horario, horario["id_horario"])
        horario_model.activo = False
        db.session.commit()

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "BORRADOR")
        self.assertTrue(response.get_json()["data"]["activo"])

    def test_reactivar_borrador_con_solapamiento_se_rechaza(self):
        self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        )
        horario = self.crear_horario(
            nombre="Borrador inactivo",
            estado="BORRADOR",
            id_area=self.area.id_area,
            fecha_inicio="2026-07-08",
            fecha_fin="2026-07-14",
        ).get_json()["data"]
        horario_model = db.session.get(Horario, horario["id_horario"])
        horario_model.fecha_inicio = date(2026, 7, 5)
        horario_model.fecha_fin = date(2026, 7, 11)
        horario_model.activo = False
        db.session.commit()

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 409, response.get_json())
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_ALREADY_EXISTS")
        self.assertEqual(response.get_json()["data"]["reason"], "RANGE_OVERLAP")

    def test_cancelado_a_borrador_se_rechaza(self):
        horario = self.crear_horario(
            estado="BORRADOR",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.client.patch(f"/api/horarios/{horario['id_horario']}/cancelar")

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_SAVE_DRAFT_NOT_ALLOWED")

    def test_aprobado_a_borrador_se_rechaza(self):
        horario = self.crear_horario(
            estado="APROBADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/guardar-borrador"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_SAVE_DRAFT_NOT_ALLOWED")

    def test_descartar_borrador_lo_deja_cancelado_e_inactivo(self):
        horario = self.crear_horario(
            estado="BORRADOR",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/descartar"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "CANCELADO")
        self.assertFalse(response.get_json()["data"]["activo"])

    def test_descartar_generado_lo_cancela(self):
        horario = self.crear_horario(
            estado="GENERADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/descartar"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "CANCELADO")
        self.assertFalse(response.get_json()["data"]["activo"])

    def test_descartar_cancelado_es_idempotente(self):
        horario = self.crear_horario(
            estado="BORRADOR",
            id_area=self.area.id_area,
        ).get_json()["data"]
        self.client.patch(f"/api/horarios/{horario['id_horario']}/descartar")

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/descartar"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["data"]["estado"], "CANCELADO")
        self.assertFalse(response.get_json()["data"]["activo"])

    def test_descartar_no_puede_cancelar_aprobado(self):
        horario = self.crear_horario(
            estado="APROBADO",
            id_area=self.area.id_area,
        ).get_json()["data"]

        response = self.client.patch(
            f"/api/horarios/{horario['id_horario']}/descartar"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "SCHEDULE_DISCARD_NOT_ALLOWED")

    def test_listar_detalles(self):
        horario = self.crear_horario().get_json()["data"]
        self.crear_detalle(horario["id_horario"])
        data = self.client.get(
            f"/api/horarios/{horario['id_horario']}/detalles"
        ).get_json()["data"]
        self.assertEqual(data["total"], 1)

    def test_filtrar_detalles_por_fecha(self):
        horario = self.crear_horario().get_json()["data"]
        self.crear_detalle(horario["id_horario"])
        data = self.client.get(
            f"/api/horarios/{horario['id_horario']}/detalles?fecha=2026-07-01"
        ).get_json()["data"]
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["detalles"][0]["fecha"], "2026-07-01")

    def test_eliminar_detalle(self):
        horario = self.crear_horario().get_json()["data"]
        detalle = self.crear_detalle(horario["id_horario"]).get_json()["data"]
        response = self.client.delete(
            f"/api/horarios/{horario['id_horario']}/detalles/{detalle['id_detalle']}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(db.session.get(HorarioDetalle, detalle["id_detalle"]))


if __name__ == "__main__":
    unittest.main()
