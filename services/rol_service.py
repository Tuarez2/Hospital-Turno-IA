from models.rol import Rol


class RolService:
    @staticmethod
    def listar_roles(activo=None):
        query = Rol.query
        if activo is not None:
            query = query.filter(Rol.activo.is_(activo))
        return query.order_by(Rol.id_rol.asc()).all()
