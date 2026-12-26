import numpy as np
import pytest

from aquarium.config import FoodConfig, Species, WorldConfig
from aquarium.sensors import INPUT_COUNT, feel_walls, look, sense
from aquarium.world import Fish, Food, random_fish, random_food

WORLD = WorldConfig(
    width=1000,
    height=500,
    time_step=0.05,
    food=FoodConfig(count=8, radius=3, energy=0.25, sink_speed=20, lifetime=30, regrow_time=5),
)
SPECIES = Species(
    radius=10,
    max_speed=100,
    turn_rate=4,
    drag=2,
    resting_cost=0.02,
    swimming_cost=0.04,
    vision_angle=5,
    vision_range=200,
)


def make_school(positions, headings, energy=None):
    count = len(positions)
    return Fish(
        np.array(positions, dtype=float),
        np.array(headings, dtype=float),
        np.zeros(count),
        np.ones(count) if energy is None else np.array(energy),
    )


def look_at(bearing, distance, heading=0.0):
    fish = make_school([[500, 250]], [heading])
    angle = heading + bearing
    target = fish.position + distance * np.array([np.cos(angle), np.sin(angle)])
    return look(fish, target, np.array([[True]]), SPECIES)[0]


@pytest.mark.parametrize("heading", [0.0, 2.0, -3.0, 40.0])
@pytest.mark.parametrize("sector", range(5))
def test_targets_appear_in_the_sector_they_are_in(sector, heading):
    seen = look_at(bearing=sector - 2, distance=50, heading=heading)

    expected = np.zeros(5)
    expected[sector] = 0.75
    np.testing.assert_allclose(seen, expected)


def test_targets_behind_or_out_of_range_are_invisible():
    assert not look_at(bearing=np.pi, distance=50).any()
    assert not look_at(bearing=0, distance=201).any()


def test_nearest_target_wins_within_a_sector():
    fish = make_school([[500, 250]], [0])
    targets = np.array([[650.0, 250.0], [550.0, 250.0]])

    seen = look(fish, targets, np.ones((1, 2), dtype=bool), SPECIES)

    assert seen[0, 2] == pytest.approx(0.75)


def test_walls_are_felt_left_ahead_and_right():
    facing_wall = make_school([[940, 250]], [0])
    in_corner = make_school([[10, 10]], [0])

    np.testing.assert_allclose(feel_walls(facing_wall, SPECIES, WORLD), [[0, 0.75, 0]], atol=1e-9)
    np.testing.assert_allclose(feel_walls(in_corner, SPECIES, WORLD), [[1, 0, 0]], atol=1e-9)


def test_fish_see_living_kin_but_not_themselves():
    fish = make_school([[500, 250], [550, 250], [450, 250]], [0, 0, 0], energy=[1, 1, 0])
    food = random_food((), WORLD, np.random.default_rng(0))

    kin = sense(fish, food, SPECIES, WORLD)[:, 10:15]

    np.testing.assert_allclose(kin[0], [0, 0, 0.75, 0, 0])
    np.testing.assert_allclose(kin[1], np.zeros(5))


def test_regrowing_food_is_invisible():
    fish = make_school([[500, 250]], [0])
    position = np.array([[550.0, 250.0]])

    ready = sense(fish, Food(position, np.array([0.0])), SPECIES, WORLD)
    regrowing = sense(fish, Food(position, np.array([-1.0])), SPECIES, WORLD)

    assert ready[0, 2] == pytest.approx(0.75)
    assert not regrowing[0, :5].any()


def test_batched_senses_match_single_tanks_and_stay_in_range():
    rng = np.random.default_rng(0)
    fish = random_fish((3, 4), SPECIES, WORLD, rng)
    food = random_food((3,), WORLD, rng)

    senses = sense(fish, food, SPECIES, WORLD)

    assert senses.shape == (3, 4, INPUT_COUNT)
    assert senses[..., :-2].min() >= 0
    assert senses[..., :-2].max() <= 1
    assert np.abs(senses[..., -2:]).max() <= 1
    for i in range(3):
        one_fish = type(fish)(fish.position[i], fish.heading[i], fish.speed[i], fish.energy[i])
        one_food = type(food)(food.position[i], food.age[i])
        np.testing.assert_allclose(senses[i], sense(one_fish, one_food, SPECIES, WORLD))


def test_fish_sense_how_high_they_are():
    floor = WORLD.height - SPECIES.radius
    school = make_school([[500, floor], [500, (floor + SPECIES.radius) / 2], [500, 0]], [0, 0, 0])
    food = Food(np.array([[900.0, 50.0]]), np.array([-1.0]))

    depth = sense(school, food, SPECIES, WORLD)[:, -3]

    np.testing.assert_allclose(depth, [0, 0.5, 1])


def test_fish_sense_which_way_is_down():
    school = make_school([[500, 400]] * 4, [np.pi / 2, 0, -np.pi / 2, np.pi])
    food = Food(np.array([[900.0, 50.0]]), np.array([-1.0]))

    down = sense(school, food, SPECIES, WORLD)[:, -2:]

    np.testing.assert_allclose(down, [[1, 0], [0, 1], [-1, 0], [0, -1]], atol=1e-12)
