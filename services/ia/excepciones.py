"""Excepciones controladas del módulo de IA.

Este módulo pertenece a la capa de IA. Estandariza errores de validación,
capacidad, duplicados y persistencia para que controladores y rutas respondan
con códigos consistentes.
"""


class HorarioIAServiceError(Exception):
    """Error de generación de horarios con código de negocio y estado HTTP."""

    def __init__(self, message, error_code, status_code=400, data=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.data = data
