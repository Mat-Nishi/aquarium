import json
from pathlib import Path

import numpy as np

from aquarium.simulation import FISH_BRAIN

FORMAT_VERSION = 1


def export_model(
    folder: Path, destination: Path, generations: list[int], fish: int, digits: int = 4
) -> dict:
    species = json.loads((folder / "run.json").read_text())["species"]
    model = {
        "version": FORMAT_VERSION,
        "species": species,
        "brain": {
            "inputs": FISH_BRAIN.inputs,
            "hidden": FISH_BRAIN.hidden,
            "outputs": FISH_BRAIN.outputs,
        },
        "generations": [snapshot(folder, number, fish, digits) for number in generations],
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(model, separators=(",", ":")) + "\n")
    return model


def snapshot(folder: Path, number: int, fish: int, digits: int) -> dict:
    saved = np.load(folder / f"generation_{number:04d}.npz")
    best = np.argsort(-saved["fitness"])[:fish]
    return {
        "generation": number,
        "fitness": np.round(saved["fitness"][best], 3).tolist(),
        "genomes": np.round(saved["population"][best], digits).tolist(),
    }
