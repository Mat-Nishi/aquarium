import json
from pathlib import Path

import numpy as np

from aquarium.simulation import FISH_BRAIN

FORMAT_VERSION = 1
ECOSYSTEM_FORMAT_VERSION = 2
SPARES = 2
BRAIN = {"inputs": FISH_BRAIN.inputs, "hidden": FISH_BRAIN.hidden, "outputs": FISH_BRAIN.outputs}


def export_model(
    folder: Path, destination: Path, generations: list[int], fish: int, digits: int = 4
) -> dict:
    species = json.loads((folder / "run.json").read_text())["species"]
    model = {
        "version": FORMAT_VERSION,
        "species": species,
        "brain": BRAIN,
        "generations": [
            {"generation": number, **fittest(folder, number, fish, digits)}
            for number in generations
        ],
    }
    write(model, destination)
    return model


def export_ecosystem(
    folder: Path, destination: Path, generations: list[int], digits: int = 4
) -> dict:
    counts = json.loads((folder / "run.json").read_text())["ecosystem"]["counts"]
    model = {
        "version": ECOSYSTEM_FORMAT_VERSION,
        "counts": counts,
        "brain": BRAIN,
        "generations": [
            {
                "generation": number,
                "species": {
                    name: fittest(folder, number, SPARES * count, digits, f"{name}_")
                    for name, count in counts.items()
                },
            }
            for number in generations
        ],
    }
    write(model, destination)
    return model


def is_ecosystem_run(folder: Path) -> bool:
    return "ecosystem" in json.loads((folder / "run.json").read_text())


def fittest(folder: Path, number: int, fish: int, digits: int, prefix: str = "") -> dict:
    saved = np.load(folder / f"generation_{number:04d}.npz")
    fitness, population = saved[f"{prefix}fitness"], saved[f"{prefix}population"]
    best = np.argsort(-fitness)[:fish]
    return {
        "fitness": np.round(fitness[best], 3).tolist(),
        "genomes": np.round(population[best], digits).tolist(),
    }


def write(model: dict, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(model, separators=(",", ":")) + "\n")
