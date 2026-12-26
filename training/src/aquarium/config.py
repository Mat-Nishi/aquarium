import json
from dataclasses import dataclass
from pathlib import Path

SHARED_DIR = Path(__file__).resolve().parents[3] / "shared"


@dataclass(frozen=True)
class FoodConfig:
    count: int
    radius: float
    energy: float
    sink_speed: float
    lifetime: float
    regrow_time: float


@dataclass(frozen=True)
class WorldConfig:
    width: float
    height: float
    time_step: float
    food: FoodConfig


@dataclass(frozen=True)
class Species:
    radius: float
    max_speed: float
    turn_rate: float
    drag: float
    resting_cost: float
    swimming_cost: float
    vision_angle: float
    vision_range: float
    eats: str = "food"
    meal_energy: float = 0.0
    catch_cooldown: float = 0.0
    confusion: float = 0.0
    confusion_radius: float = 0.0
    max_energy: float = 1.0
    height_cost: float = 0.0
    tilt_cost: float = 0.0


@dataclass(frozen=True)
class CarcassConfig:
    energy_per_mass: float
    sink_speed: float
    lifetime: float


@dataclass(frozen=True)
class PelletConfig:
    count: int
    max_energy: float
    energy_scale: float
    slowest_sink: float
    fastest_sink: float


@dataclass(frozen=True)
class EcosystemRules:
    food_appears: str
    pellets: PelletConfig
    carcass: CarcassConfig


def load_world_config(path: Path = SHARED_DIR / "world.json") -> WorldConfig:
    values = json.loads(path.read_text(encoding="utf-8"))
    return WorldConfig(**{**values, "food": FoodConfig(**values["food"])})


def load_species(path: Path = SHARED_DIR / "species.json") -> dict[str, Species]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    return {name: Species(**values) for name, values in entries.items()}


def load_ecosystem_rules(path: Path = SHARED_DIR / "ecosystem.json") -> EcosystemRules:
    values = json.loads(path.read_text(encoding="utf-8"))
    return EcosystemRules(
        values["food_appears"],
        PelletConfig(**values["pellets"]),
        CarcassConfig(**values["carcass"]),
    )
