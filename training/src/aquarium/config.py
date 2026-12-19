import json
from dataclasses import dataclass
from pathlib import Path

SHARED_DIR = Path(__file__).resolve().parents[3] / "shared"


@dataclass(frozen=True)
class WorldConfig:
    width: float
    height: float
    time_step: float


@dataclass(frozen=True)
class Species:
    radius: float
    max_speed: float
    turn_rate: float
    drag: float


def load_world_config(path: Path = SHARED_DIR / "world.json") -> WorldConfig:
    return WorldConfig(**json.loads(path.read_text(encoding="utf-8")))


def load_species(path: Path = SHARED_DIR / "species.json") -> dict[str, Species]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    return {name: Species(**values) for name, values in entries.items()}
