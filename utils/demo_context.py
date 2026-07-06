from datetime import date


DEMO_EMAIL_DOMAIN = "@optishift.local"
DEMO_EMAIL_PREFIXES = ("admin.demo", "ia.demo.")
DEMO_USERNAME_PREFIXES = ("admin_demo", "ia_demo_")
DEMO_DATA_PREFIXES = ("IA Demo", "IA Demo Ligero")
DEMO_WEEK_LABEL = "2026-W30"
DEMO_WEEK_START = date(2026, 7, 20)
DEMO_WEEK_END = date(2026, 7, 26)


def is_demo_user(user):
    correo = (getattr(user, "correo", "") or "").strip().lower()
    nombre = (getattr(user, "nombre_usuario", "") or "").strip().lower()
    return (
        correo.endswith(DEMO_EMAIL_DOMAIN)
        and correo.startswith(DEMO_EMAIL_PREFIXES)
    ) or nombre.startswith(DEMO_USERNAME_PREFIXES)


def is_demo_name(value):
    text = (value or "").strip()
    return text.startswith(DEMO_DATA_PREFIXES)


def demo_week_payload():
    return {
        "semana": DEMO_WEEK_LABEL,
        "fecha_inicio": DEMO_WEEK_START.isoformat(),
        "fecha_fin": DEMO_WEEK_END.isoformat(),
    }
