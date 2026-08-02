"""Controlador HTTP para usuarios administrativos.

Este módulo pertenece a la capa de controladores. Gestiona cuentas, roles,
activación y restablecimiento de contraseñas.
"""

from flask_login import current_user

from services.usuario_service import UsuarioService, UsuarioServiceError
from utils.response import error_response, success_response


class UsuariosController:
    """Adaptador entre rutas de usuarios y UsuarioService."""

    @staticmethod
    def listar_usuarios():
        try:
            usuarios = UsuarioService.listar_usuarios()
            return success_response(
                "Usuarios obtenidos correctamente",
                {
                    "usuarios": [UsuarioService.serialize(usuario) for usuario in usuarios],
                    "total": len(usuarios),
                },
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def obtener_usuario(id_usuario):
        try:
            usuario = UsuarioService.obtener_usuario(id_usuario)
            return success_response(
                "Usuario obtenido correctamente",
                UsuarioService.serialize(usuario),
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def crear_usuario(data):
        try:
            usuario = UsuarioService.crear_usuario(data)
            return success_response(
                "Usuario creado correctamente",
                UsuarioService.serialize(usuario),
                201,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def actualizar_usuario(id_usuario, data):
        try:
            usuario = UsuarioService.actualizar_usuario(
                id_usuario,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Usuario actualizado correctamente",
                UsuarioService.serialize(usuario),
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def activar_usuario(id_usuario):
        try:
            usuario = UsuarioService.activar_usuario(id_usuario)
            return success_response(
                "Usuario activado correctamente",
                UsuarioService.serialize(usuario),
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def desactivar_usuario(id_usuario):
        try:
            usuario = UsuarioService.desactivar_usuario(
                id_usuario,
                current_user.id_usuario,
            )
            return success_response(
                "Usuario desactivado correctamente",
                UsuarioService.serialize(usuario),
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def reset_password(id_usuario, data):
        try:
            usuario = UsuarioService.reset_password(id_usuario, data)
            return success_response(
                "Contraseña actualizada correctamente",
                UsuarioService.serialize(usuario),
                200,
            )
        except UsuarioServiceError as exc:
            return UsuariosController._service_error(exc)
        except Exception:
            return UsuariosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el usuario",
            "INTERNAL_ERROR",
            500,
        )
