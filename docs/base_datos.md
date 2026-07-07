# Base de datos

La estructura se administra con migraciones en `database/migrations/`.

## Inicialización

```powershell
flask db upgrade
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

Alternativa sin migraciones:

```powershell
mysql -u <usuario> -p <base_datos> < database/schema.sql
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

`seed.sql` contiene solo datos mínimos: roles, cargos, áreas y turnos base.

## Administrador Inicial

Configurar variables `OPTISHIFT_ADMIN_USERNAME`, `OPTISHIFT_ADMIN_EMAIL` y
`OPTISHIFT_ADMIN_PASSWORD`, y ejecutar:

```powershell
python scripts/create_admin.py
```

## Datos Opcionales

Para cargar datos ficticios realistas de desarrollo local:

```powershell
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py
```

`scripts/seed_initial_data.py` no se ejecuta automáticamente. El sistema puede
arrancar sólo con migraciones, seed mínimo y el administrador local.
