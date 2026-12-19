"""Load the constants shared with the browser viewer."""

import json
from dataclasses import dataclass
from pathlib import Path

SHARED_DIR = Path(__file__).resolve().parents[3] / "shared"


@dataclass(frozen=True)
class WorldConfig:
    """Tank dimensions, in world units."""

    width: float
    height: float


def load_world_config(path: Path = SHARED_DIR / "world.json") -> WorldConfig:
    return WorldConfig(**json.loads(path.read_text(encoding="utf-8")))
