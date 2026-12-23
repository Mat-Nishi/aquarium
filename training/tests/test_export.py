import json

import numpy as np

from aquarium.export import FORMAT_VERSION, export_model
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
    assert model["brain"] == {"inputs": 20, "hidden": 12, "outputs": 2}
    assert [snapshot["generation"] for snapshot in model["generations"]] == [0, 10]
    assert model["generations"][1]["fitness"] == [15, 14, 13]

    saved = np.load(tmp_path / "run" / "generation_0000.npz")
    best = saved["population"][1]
    np.testing.assert_allclose(model["generations"][0]["genomes"][0], best, atol=5e-5)
