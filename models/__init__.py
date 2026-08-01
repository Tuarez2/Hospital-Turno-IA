
"""Modelos SQLAlchemy activos de OptiShift AI.

Este paquete importa las entidades persistentes para que Flask-Migrate y la
fábrica de aplicación registren todas las tablas y relaciones.
"""

from .rol import Rol
from .usuario import Usuario
from .area import Area
from .cargo import Cargo
from .empleado import Empleado
from .turno import Turno
from .disponibilidad import Disponibilidad
from .preferencia_turno import PreferenciaTurno
from .requerimiento_turno import RequerimientoTurno
from .generacion_ia import GeneracionIA
from .horario import Horario
from .horario_detalle import HorarioDetalle
from .solicitud_permiso import SolicitudPermiso
