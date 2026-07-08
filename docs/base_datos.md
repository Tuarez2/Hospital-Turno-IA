# Base de datos

La estructura se administra con migraciones en `database/migrations/`. El flujo
recomendado para la aplicación es `flask db upgrade`; `database/schema.sql` se
mantiene como referencia SQL sincronizada para reconstrucciones manuales.

## Inicialización

```powershell
flask db upgrade
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

Alternativa de referencia sin migraciones:

```powershell
mysql -u <usuario> -p <base_datos> < database/schema.sql
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

`seed.sql` contiene solo datos mínimos: roles, cargos, áreas y turnos base. Los
nombres de cargos y áreas usan la convención canónica con tildes en español.

## Administrador Inicial

Ejecutar:

```powershell
python scripts/create_admin.py
```

Credenciales locales oficiales:

```text
Correo: admin@optishift.local
Contraseña: Admin123!
```

Estas credenciales son fijas para la inicialización local/académica y la
contraseña se guarda hasheada.

## Datos Opcionales

Para cargar datos ficticios realistas de desarrollo local:

```powershell
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py
```

`scripts/seed_initial_data.py` no se ejecuta automáticamente. El sistema puede
arrancar sólo con migraciones, seed mínimo y el administrador local.
