"""Representación de una solución candidata del planificador genético."""

from copy import deepcopy
from dataclasses import dataclass, field


@dataclass
class Chromosome:
    """Una solución compuesta por asignaciones empleado-requerimiento."""

    asignaciones: list[dict] = field(default_factory=list)
    fitness_score: float | None = None
    penalizaciones: dict = field(default_factory=dict)

    def clone(self):
        """Crea una copia independiente para cruce, mutación y elitismo."""

        return Chromosome(
            asignaciones=deepcopy(self.asignaciones),
            fitness_score=self.fitness_score,
            penalizaciones=deepcopy(self.penalizaciones),
        )

    def to_dict(self):
        return {
            "asignaciones": deepcopy(self.asignaciones),
            "fitness_score": self.fitness_score,
            "penalizaciones": deepcopy(self.penalizaciones),
        }
