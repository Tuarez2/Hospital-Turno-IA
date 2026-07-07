from werkzeug.security import generate_password_hash, check_password_hash


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return check_password_hash(password_hash or "", password or "")
    except (TypeError, ValueError):
        return False
