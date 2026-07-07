# Flujo de pruebas del backend

La suite automatizada usa SQLite en memoria y no requiere cargar datos externos.

```powershell
pytest
```

Para validar manualmente contra MySQL local:

```powershell
flask db upgrade
mysql -u <usuario> -p <base_datos> < database/seed.sql
python scripts/create_admin.py
```

Opcionalmente, en una base local de desarrollo académico:

```powershell
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py
```

Autenticación:

```powershell
curl -X POST http://localhost:5000/api/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"%OPTISHIFT_ADMIN_EMAIL%\",\"password\":\"%OPTISHIFT_ADMIN_PASSWORD%\"}" ^
  -c cookies.txt
```

Generación IA:

```powershell
curl -X POST http://localhost:5000/api/ia/generar-horario ^
  -H "Content-Type: application/json" ^
  -b cookies.txt ^
  -d "{\"fecha_inicio\":\"2026-07-01\",\"fecha_fin\":\"2026-07-07\",\"id_area\":1,\"guardar_resultado\":false}"
```

Si faltan empleados, turnos o requerimientos, el endpoint debe responder con un
error controlado indicando el dato faltante.
