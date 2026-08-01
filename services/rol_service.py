"""Servicios de consulta de roles.

Este módulo pertenece a la capa de servicios. Expone el catálogo de roles usado
por administración y validaciones de autorización.
"""

from models.rol import Rol


class RolService:
    """Operaciones de lectura del catálogo de roles."""

    @staticmethod
    def listar_roles(activo=None):
        """Lista roles, opcionalmente filtrados por estado activo."""

        query = Rol.query
        if activo is not None:
            query = query.filter(Rol.activo.is_(activo))
        return query.order_by(Rol.id_rol.asc()).all()
