from dataclasses import replace

import numpy as np
import pytest

from aquarium.config import FoodConfig, Species, WorldConfig
from aquarium.world import (
    Fish,
    Food,
    burn_energy,
    eat,
    random_fish,
    random_food,
    random_spawn_x,
    sink,
    step,
    swim,
)

WORLD = WorldConfig(
    width=1000,
    height=500,
    time_step=0.05,
    food=FoodConfig(count=2, radius=3, energy=0.25, sink_speed=20, lifetime=30, regrow_time=5),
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


def make_fish(position=(500.0, 250.0), heading=0.0, speed=0.0, energy=1.0):
    return Fish(np.array(position), np.array(heading), np.array(speed), np.array(energy))


def make_school(positions, energy):
    count = len(positions)
    return Fish(np.array(positions), np.zeros(count), np.zeros(count), np.array(energy))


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


def test_dead_fish_do_not_move():
    fish = make_fish(speed=50.0, energy=0.0)

    moved = run(fish, turn=1, thrust=1, steps=10)

    np.testing.assert_array_equal(moved.position, fish.position)
    assert moved.heading == fish.heading


def test_swimming_fast_costs_more_than_resting():
    resting = burn_energy(make_fish(speed=0.0), SPECIES, WORLD)
    sprinting = burn_energy(make_fish(speed=100.0), SPECIES, WORLD)

    assert resting.energy == pytest.approx(1 - 0.02 * 0.05)
    assert sprinting.energy == pytest.approx(1 - 0.06 * 0.05)


def test_energy_never_drops_below_zero():
    fish = burn_energy(make_fish(energy=1e-6), SPECIES, WORLD)

    assert fish.energy == 0
    assert not fish.alive


def test_food_sinks_and_rests_on_the_floor():
    food = Food(np.array([[100.0, 0.0], [200.0, 496.9]]), np.zeros(2))

    food = sink(food, WORLD)

    np.testing.assert_allclose(food.position, [[100, 1], [200, 497]])


def test_eating_restores_energy_up_to_full():
    fish = make_school([[100.0, 100.0], [300.0, 100.0]], energy=[0.5, 0.9])
    food = Food(np.array([[105.0, 100.0], [305.0, 100.0]]), np.zeros(2))

    fish, eaten, meals = eat(fish, food, SPECIES, WORLD)

    np.testing.assert_allclose(fish.energy, [0.75, 1.0])
    np.testing.assert_array_equal(eaten, [True, True])
    np.testing.assert_array_equal(meals, [1, 1])


def test_only_the_nearest_living_fish_eats():
    fish = make_school([[100.0, 100.0], [103.0, 100.0], [108.0, 100.0]], energy=[0.0, 0.5, 0.5])
    food = Food(np.array([[100.0, 100.0], [800.0, 100.0]]), np.zeros(2))

    _, eaten, meals = eat(fish, food, SPECIES, WORLD)

    np.testing.assert_array_equal(meals, [0, 1, 0])
    np.testing.assert_array_equal(eaten, [True, False])


def test_tied_fish_do_not_share_one_pellet():
    fish = make_school([[10.0, 490.0], [10.0, 490.0]], energy=[0.5, 0.5])
    food = Food(np.array([[10.0, 490.0], [800.0, 100.0]]), np.zeros(2))

    _, _, meals = eat(fish, food, SPECIES, WORLD)

    assert meals.sum() == 1


def test_eaten_and_expired_food_regrows_at_the_surface():
    fish = make_school([[100.0, 100.0]], energy=[0.5])
    food = Food(np.array([[100.0, 100.0], [800.0, 497.0]]), np.array([5.0, 29.99]))
    still = np.array([[0.0, -1.0]])

    _, food, _ = step(fish, food, still, np.array([400.0, 600.0]), SPECIES, WORLD)

    np.testing.assert_allclose(food.position, [[400, 0], [600, 0]])
    np.testing.assert_array_equal(food.age, [-5, -5])


def test_regrowing_food_cannot_be_eaten_and_does_not_sink():
    fish = make_school([[100.0, 10.0]], energy=[0.5])
    food = Food(np.array([[100.0, 0.0], [800.0, 0.0]]), np.array([-1.0, 0.0]))

    food = sink(food, WORLD)
    _, eaten, _ = eat(fish, food, SPECIES, WORLD)

    np.testing.assert_allclose(food.position[:, 1], [0, 1])
    assert not eaten.any()


def test_batched_tanks_run_independently():
    rng = np.random.default_rng(0)
    fish = random_fish((3, 4), SPECIES, WORLD, rng)
    food = random_food((3,), WORLD, rng)
    actions = rng.uniform(-1, 1, size=(3, 4, 2))
    spawn_x = random_spawn_x((3,), WORLD, rng)

    moved, drifted, meals = step(fish, food, actions, spawn_x, SPECIES, WORLD)

    for i in range(3):
        one_fish = Fish(fish.position[i], fish.heading[i], fish.speed[i], fish.energy[i])
        one_food = Food(food.position[i], food.age[i])
        alone, alone_food, alone_meals = step(
            one_fish, one_food, actions[i], spawn_x[i], SPECIES, WORLD
        )
        np.testing.assert_allclose(moved.position[i], alone.position)
        np.testing.assert_allclose(moved.energy[i], alone.energy)
        np.testing.assert_allclose(drifted.position[i], alone_food.position)
        np.testing.assert_array_equal(meals[i], alone_meals)


DWELLER = replace(SPECIES, height_cost=0.06, tilt_cost=0.03)


def cost_at(species, y, heading=0.0):
    fish = Fish(np.array([[500.0, y]]), np.array([heading]), np.zeros(1), np.ones(1))
    return (1 - burn_energy(fish, species, WORLD).energy[0]) / WORLD.time_step


def test_height_costs_nothing_on_the_floor_and_most_at_the_top():
    floor = WORLD.height - DWELLER.radius
    middle = (floor + DWELLER.radius) / 2

    assert cost_at(DWELLER, floor) == pytest.approx(DWELLER.resting_cost)
    assert cost_at(DWELLER, DWELLER.radius) == pytest.approx(DWELLER.resting_cost + 0.06)
    assert cost_at(DWELLER, middle) == pytest.approx(DWELLER.resting_cost + 0.06 / 4)


def test_facing_up_or_down_costs_more_than_swimming_level():
    floor = WORLD.height - DWELLER.radius

    assert cost_at(DWELLER, floor, np.pi) == pytest.approx(DWELLER.resting_cost)
    assert cost_at(DWELLER, floor, np.pi / 2) == pytest.approx(DWELLER.resting_cost + 0.03)
    assert cost_at(DWELLER, floor, -np.pi / 4) == pytest.approx(DWELLER.resting_cost + 0.015)


def test_species_without_these_costs_pay_the_same_everywhere():
    assert cost_at(SPECIES, SPECIES.radius, np.pi / 2) == pytest.approx(SPECIES.resting_cost)
