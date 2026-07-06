from typing import Optional, Dict, Any


def success_response(message: str, data: Optional[Dict[str, Any]] = None, status_code: int = 200) -> tuple:
    return {
        "success": True,
        "message": message,
        "data": data
    }, status_code


def error_response(
    message: str,
    error_code: str = "ERROR",
    status_code: int = 400,
    data: Optional[Dict[str, Any]] = None,
) -> tuple:
    return {
        "success": False,
        "message": message,
        "error_code": error_code,
        "data": data
    }, status_code
