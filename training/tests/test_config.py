from aquarium.config import load_species, load_world_config


def test_shared_world_config_loads():
    world = load_world_config()

    assert world.width > 0
    assert world.height > 0
    assert world.time_step > 0
    assert world.food.count > 0


def test_shared_species_have_stable_drag():
    world = load_world_config()
    species = load_species()

    assert "minnow" in species
    for body in species.values():
        assert 0 < body.drag * world.time_step < 1
