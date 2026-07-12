"""Excepciones propias de la generacion inteligente de horarios."""


class HorarioIAServiceError(Exception):
    def __init__(self, message, error_code, status_code=400, data=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.data = data
