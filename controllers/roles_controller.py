from services.rol_service import RolService
from utils.response import success_response


class RolesController:
    @staticmethod
    def listar_roles(activo=None):
        roles = RolService.listar_roles(activo)
        return success_response(
            "Roles obtenidos correctamente",
            {
                "roles": [rol.to_dict() for rol in roles],
                "total": len(roles),
            },
            200,
        )
