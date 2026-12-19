import numpy as np
import pytest

from aquarium.config import Species, WorldConfig
from aquarium.world import Fish, swim

WORLD = WorldConfig(width=1000, height=500, time_step=0.05)
SPECIES = Species(radius=10, max_speed=100, turn_rate=4, drag=2)


def make_fish(position=(500.0, 250.0), heading=0.0, speed=0.0):
    return Fish(np.array(position), np.array(heading), np.array(speed))


def run(fish, turn, thrust, steps):
    for _ in range(steps):
        fish = swim(fish, np.array([turn, thrust]), SPECIES, WORLD)
    return fish


def test_full_thrust_approaches_max_speed_in_a_straight_line():
    fish = run(make_fish(), turn=0, thrust=1, steps=80)

    assert 99 < fish.speed < SPECIES.max_speed
    assert fish.position[0] > 500
    assert fish.position[1] == 250


def test_no_thrust_slows_to_a_stop():
    fish = run(make_fish(speed=100.0), turn=0, thrust=-1, steps=100)

    assert fish.speed == pytest.approx(0, abs=0.01)


def test_fish_can_face_every_direction():
    fish = make_fish()
    headings = []
    for _ in range(40):
        fish = run(fish, turn=1, thrust=0, steps=1)
        headings.append(fish.heading)

    quadrants = np.floor(np.mod(headings, 2 * np.pi) / (np.pi / 2))
    assert set(quadrants) == {0, 1, 2, 3}


@pytest.mark.parametrize("heading", np.linspace(0, 2 * np.pi, 8, endpoint=False))
def test_fish_stay_inside_the_tank(heading):
    fish = run(make_fish(heading=heading), turn=0, thrust=1, steps=400)

    assert SPECIES.radius <= fish.position[0] <= WORLD.width - SPECIES.radius
    assert SPECIES.radius <= fish.position[1] <= WORLD.height - SPECIES.radius


def test_fish_slide_along_walls():
    fish = run(make_fish(position=(500.0, 480.0), heading=np.pi / 4), turn=0, thrust=1, steps=40)

    assert fish.position[1] == WORLD.height - SPECIES.radius
    assert fish.position[0] > 550


def test_batched_fish_move_independently():
    rng = np.random.default_rng(0)
    fish = Fish(
        position=rng.uniform(50, 450, size=(3, 4, 2)),
        heading=rng.uniform(0, 2 * np.pi, size=(3, 4)),
        speed=rng.uniform(0, 100, size=(3, 4)),
    )
    actions = rng.uniform(-1, 1, size=(3, 4, 2))

    moved = swim(fish, actions, SPECIES, WORLD)

    for i in np.ndindex(3, 4):
        alone = swim(
            Fish(fish.position[i], fish.heading[i], fish.speed[i]), actions[i], SPECIES, WORLD
        )
        np.testing.assert_allclose(moved.position[i], alone.position)
        np.testing.assert_allclose(moved.heading[i], alone.heading)
        np.testing.assert_allclose(moved.speed[i], alone.speed)
