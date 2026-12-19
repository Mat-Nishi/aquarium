from aquarium.config import load_world_config


def test_shared_world_config_loads():
    world = load_world_config()

    assert world.width > 0
    assert world.height > 0
