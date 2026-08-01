"""Diagnóstico de solo lectura para cobertura del seed académico.

Este script pertenece a herramientas operativas. Calcula si los datos semilla
tienen capacidad suficiente para cubrir los requerimientos de la semana base.
"""

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from scripts.seed_initial_data import (
    ACADEMIC_WEEK_START,
    ACADEMIC_WEEK_START_ENV,
    calcular_cobertura_seed,
    clasificar_cobertura,
)


def parse_fecha_inicio(value):
    """Valida la fecha base recibida por CLI."""

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError(
            "La fecha base debe usar formato YYYY-MM-DD"
        ) from exc


def parse_args():
    """Define argumentos de línea de comandos del diagnóstico."""

    parser = argparse.ArgumentParser(
        description="Diagnostica la cobertura del seed académico sin modificar datos."
    )
    parser.add_argument(
        "--fecha-inicio",
        default=os.getenv(
            ACADEMIC_WEEK_START_ENV,
            ACADEMIC_WEEK_START.isoformat(),
        ),
        type=parse_fecha_inicio,
        help=(
            "Fecha base de la semana academica en formato YYYY-MM-DD. "
            f"Tambien puede definirse con {ACADEMIC_WEEK_START_ENV}. "
            f"Valor por defecto: {ACADEMIC_WEEK_START.isoformat()}."
        ),
    )
    return parser.parse_args()


def main():
    """Imprime el diagnóstico de cobertura sin modificar la base de datos."""

    args = parse_args()
    fecha_fin = args.fecha_inicio + timedelta(days=6)
    app = create_app()
    with app.app_context():
        rows = calcular_cobertura_seed(args.fecha_inicio)
        print("Diagnóstico de cobertura del seed académico")
        print(f"Semana base: {args.fecha_inicio.isoformat()} a {fecha_fin.isoformat()}")
        print("")
        print("Área / cargo: empleados | disponibles | requeridas | balance")
        for row in rows:
            if row["horas_requeridas"] <= 0:
                continue
            balance = row["horas_disponibles"] - row["horas_requeridas"]
            print(
                f"{row['area']} / {row['cargo']}: "
                f"{row['empleados']} empleados | "
                f"{row['horas_disponibles']:.0f}h | "
                f"{row['horas_requeridas']:.0f}h | "
                f"{balance:+.0f}h"
            )
        print("")
        print(clasificar_cobertura(rows))


if __name__ == "__main__":
    main()
