from flask_login import current_user

from services.algoritmo_service import AlgoritmoService, AlgoritmoServiceError
from services.horario_borrador_service import HorarioBorradorService
from services.horario_service import HorarioService, HorarioServiceError
from utils.response import error_response, success_response


class HorariosController:
    @staticmethod
    def generar_horario(data):
        try:
            resultado = AlgoritmoService.generar_horario(
                data, current_user.id_usuario
            )
            return success_response(
                "Horario generado correctamente", resultado, 201
            )
        except AlgoritmoServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def listar_horarios(filtros=None):
        try:
            horarios = HorarioService.listar_horarios(filtros or {})
            return success_response(
                "Horarios obtenidos correctamente",
                {
                    "horarios": [
                        HorarioService.horario_list_item_to_dict(horario)
                        for horario in horarios
                    ],
                    "total": len(horarios),
                },
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def obtener_horario(id_horario):
        try:
            return success_response(
                "Horario obtenido correctamente",
                HorarioService.obtener_horario_completo(id_horario),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def crear_horario(data):
        try:
            horario = HorarioService.crear_horario(
                data, current_user.id_usuario
            )
            return success_response(
                "Horario creado correctamente", horario.to_dict(), 201
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def actualizar_horario(id_horario, data):
        try:
            horario = HorarioService.actualizar_horario(
                id_horario, data, current_user.id_usuario
            )
            return success_response(
                "Horario actualizado correctamente", horario.to_dict(), 200
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def desactivar_horario(id_horario):
        try:
            horario = HorarioService.desactivar_horario(
                id_horario, current_user.id_usuario
            )
            return success_response(
                "Horario desactivado correctamente", horario.to_dict(), 200
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def cancelar_horario(id_horario):
        try:
            horario = HorarioService.cancelar_horario(
                id_horario, current_user.id_usuario
            )
            return success_response(
                "Horario eliminado/cancelado correctamente",
                horario.to_dict(),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def listar_detalles(id_horario, filtros=None):
        try:
            detalles = HorarioService.listar_detalles_horario(
                id_horario, filtros or {}
            )
            return success_response(
                "Detalles de horario obtenidos correctamente",
                {
                    "detalles": [detalle.to_dict() for detalle in detalles],
                    "total": len(detalles),
                },
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def agregar_detalle(id_horario, data):
        try:
            detalle = HorarioService.agregar_detalle_horario(
                id_horario, data, current_user.id_usuario
            )
            return success_response(
                "Detalle de horario creado correctamente",
                detalle.to_dict(),
                201,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def eliminar_detalle(id_horario, id_detalle):
        try:
            detalle = HorarioService.eliminar_detalle_horario(
                id_horario, id_detalle
            )
            return success_response(
                "Detalle de horario eliminado correctamente",
                detalle.to_dict(),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def listar_candidatos_conflicto(id_horario, filtros=None):
        try:
            return success_response(
                "Candidatos para conflicto obtenidos correctamente",
                HorarioService.listar_candidatos_conflicto(
                    id_horario, filtros or {}
                ),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def resolver_conflicto(id_horario, data):
        try:
            return success_response(
                "Conflicto resuelto correctamente",
                HorarioService.resolver_conflicto(
                    id_horario, data, current_user.id_usuario
                ),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def borrador_actual():
        try:
            data = HorarioBorradorService.borrador_actual(
                current_user.id_usuario
            )
            return success_response(
                "Borrador actual obtenido correctamente",
                data,
                200,
            )
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def guardar_borrador(id_horario):
        try:
            horario = HorarioBorradorService.guardar_borrador(id_horario)
            if horario is None:
                raise HorarioServiceError(
                    "El horario no existe",
                    "HORARIO_NOT_FOUND",
                    404,
                )
            return success_response(
                "Borrador guardado correctamente",
                horario.to_dict(),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def descartar_borrador(id_horario):
        try:
            horario = HorarioBorradorService.descartar(id_horario)
            if horario is None:
                raise HorarioServiceError(
                    "El horario no existe",
                    "HORARIO_NOT_FOUND",
                    404,
                )
            return success_response(
                "Borrador descartado correctamente",
                horario.to_dict(),
                200,
            )
        except HorarioServiceError as exc:
            return HorariosController._service_error(exc)
        except Exception:
            return HorariosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(
            exc.message,
            exc.error_code,
            exc.status_code,
            getattr(exc, "data", None),
        )

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el horario", "INTERNAL_ERROR", 500
        )
