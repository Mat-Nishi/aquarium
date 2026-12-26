import json

import numpy as np

from aquarium.export import (
    ECOSYSTEM_FORMAT_VERSION,
    FORMAT_VERSION,
    SPARES,
    export_ecosystem,
    export_model,
    is_ecosystem_run,
)
from aquarium.simulation import FISH_BRAIN


def save_run(folder):
    folder.mkdir()
    (folder / "run.json").write_text(json.dumps({"species": "minnow"}))
    rng = np.random.default_rng(0)
    for number in (0, 10):
        population = rng.normal(size=(6, FISH_BRAIN.genome_size))
        fitness = np.array([1.0, 5.0, 3.0, 0.5, 4.0, 2.0]) + number
        np.savez(folder / f"generation_{number:04d}.npz", population=population, fitness=fitness)


def test_export_keeps_the_fittest_fish_of_each_generation(tmp_path):
    save_run(tmp_path / "run")
    destination = tmp_path / "models" / "minnow.json"

    export_model(tmp_path / "run", destination, generations=[0, 10], fish=3)

    model = json.loads(destination.read_text())
    assert model["version"] == FORMAT_VERSION
    assert model["species"] == "minnow"
    assert model["brain"] == {"inputs": FISH_BRAIN.inputs, "hidden": 12, "outputs": 2}
    assert [snapshot["generation"] for snapshot in model["generations"]] == [0, 10]
    assert model["generations"][1]["fitness"] == [15, 14, 13]

    saved = np.load(tmp_path / "run" / "generation_0000.npz")
    best = saved["population"][1]
    np.testing.assert_allclose(model["generations"][0]["genomes"][0], best, atol=5e-5)


def save_ecosystem_run(folder, counts):
    folder.mkdir()
    (folder / "run.json").write_text(json.dumps({"ecosystem": {"counts": counts}}))
    rng = np.random.default_rng(0)
    for number in (0, 10):
        arrays = {}
        for name, count in counts.items():
            size = 4 * count
            arrays[f"{name}_population"] = rng.normal(size=(size, FISH_BRAIN.genome_size))
            arrays[f"{name}_fitness"] = np.arange(size, dtype=float) + number
        np.savez(folder / f"generation_{number:04d}.npz", **arrays)


def test_ecosystem_export_keeps_the_fittest_of_every_species(tmp_path):
    counts = {"minnow": 3, "barracuda": 1}
    save_ecosystem_run(tmp_path / "run", counts)
    destination = tmp_path / "models" / "ecosystem.json"

    export_ecosystem(tmp_path / "run", destination, generations=[0, 10])

    model = json.loads(destination.read_text())
    assert model["version"] == ECOSYSTEM_FORMAT_VERSION
    assert model["counts"] == counts
    assert model["brain"] == {"inputs": FISH_BRAIN.inputs, "hidden": 12, "outputs": 2}
    last = model["generations"][1]
    assert last["generation"] == 10
    assert len(last["species"]["minnow"]["genomes"]) == SPARES * 3
    assert last["species"]["barracuda"]["fitness"] == [13, 12]

    saved = np.load(tmp_path / "run" / "generation_0010.npz")
    best = saved["barracuda_population"][3]
    np.testing.assert_allclose(last["species"]["barracuda"]["genomes"][0], best, atol=5e-5)


def test_runs_are_told_apart_by_their_settings(tmp_path):
    save_run(tmp_path / "single")
    save_ecosystem_run(tmp_path / "together", {"minnow": 2})

    assert not is_ecosystem_run(tmp_path / "single")
    assert is_ecosystem_run(tmp_path / "together")
