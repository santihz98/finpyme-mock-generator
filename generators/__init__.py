from .base import MockFinancialGenerator
from .restaurante import RestauranteGenerator
from .distribuidora import DistribuidoraGenerator
from .clinica import ClinicaGenerator

__all__ = [
    "MockFinancialGenerator",
    "RestauranteGenerator",
    "DistribuidoraGenerator",
    "ClinicaGenerator",
]

REGISTRY: dict[str, type] = {
    "restaurante": RestauranteGenerator,
    "distribuidora": DistribuidoraGenerator,
    "clinica": ClinicaGenerator,
}
