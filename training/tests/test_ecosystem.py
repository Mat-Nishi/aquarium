from dataclasses import replace

import numpy as np
import pytest

from aquarium.config import load_species, load_world_config
from aquarium.ecosystem import Tank, hunt, random_tank, step_ecosystem
from aquarium.world import Fish, Food

WORLD = load_world_config()
SPECIES = load_species()
MINNOW, BARRACUDA, CATFISH = SPECIES["minnow"], SPECIES["barracuda"], SPECIES["catfish"]
FLOOR = WORLD.height - WORLD.food.radius


def school(positions, energy=None, heading=0.0):
    count = len(positions)
    return Fish(
        np.array(positions, dtype=float),
        np.full(count, heading),
        np.zeros(count),
        np.full(count, 0.5) if energy is None else np.array(energy, dtype=float),
    )


def still(group):
    return np.tile([0.0, -1.0], (len(group.energy), 1))


def advance(tank, rolls=None):
    actions = {name: still(group) for name, group in tank.fish.items()}
    rolls = rolls or {"minnow": np.zeros(len(tank.fish["minnow"].energy))}
    spawn_x = np.full(len(tank.food.age), 800.0)
    return step_ecosystem(tank, actions, spawn_x, rolls, SPECIES, WORLD)


def pellets(positions, age=5.0):
    return Food(np.array(positions, dtype=float), np.full(len(positions), age))


def test_minnows_eat_sinking_food_and_catfish_eat_fallen_food():
    tank = Tank(
        fish={
            "minnow": school([[300, 400], [600, FLOOR]]),
            "catfish": school([[300, 400], [600, FLOOR]]),
            "barracuda": school([[1500, 100]]),
        },
        food=pellets([[300, 400], [600, FLOOR]]),
        cooldown={"barracuda": np.zeros(1)},
    )

    _, meals = advance(tank)

    np.testing.assert_array_equal(meals["minnow"], [1, 0])
    np.testing.assert_array_equal(meals["catfish"], [0, 1])
    np.testing.assert_array_equal(meals["barracuda"], [0])


def test_a_barracuda_that_catches_a_minnow_gains_energy_and_the_minnow_dies():
    predators, prey, cooldown, meals = hunt(
        school([[500, 500]], energy=[0.3]),
        school([[510, 500], [900, 500]]),
        np.zeros(1),
        np.zeros(2),
        BARRACUDA,
        MINNOW,
        WORLD,
    )

    np.testing.assert_array_equal(meals, [1])
    assert predators.energy == pytest.approx([0.3 + BARRACUDA.meal_energy])
    np.testing.assert_array_equal(prey.alive, [False, True])
    np.testing.assert_array_equal(cooldown, [BARRACUDA.catch_cooldown])


@pytest.mark.parametrize("neighbours, chance", [(0, 1.0), (1, 2 / 3), (4, 1 / 3)])
def test_neighbours_confuse_the_barracuda(neighbours, chance):
    friends = [[515 + 2 * i, 500] for i in range(neighbours)]
    prey = school([[510, 500], *friends])

    def caught(roll):
        rolls = np.full(len(prey.energy), 0.99)
        rolls[0] = roll
        _, after, _, _ = hunt(
            school([[500, 500]]), prey, np.zeros(1), rolls, BARRACUDA, MINNOW, WORLD
        )
        return not after.alive[0]

    assert caught(chance - 0.01)
    if chance < 1:
        assert not caught(chance + 0.01)


def test_a_failed_attack_still_needs_a_rest_before_the_next():
    prey = school([[510, 500], [515, 500]])
    rolls = np.full(2, 0.99)

    _, prey, cooldown, meals = hunt(
        school([[500, 500]]), prey, np.zeros(1), rolls, BARRACUDA, MINNOW, WORLD
    )
    _, _, _, again = hunt(
        school([[500, 500]]), prey, cooldown, np.zeros(2), BARRACUDA, MINNOW, WORLD
    )

    np.testing.assert_array_equal(meals, [0])
    np.testing.assert_array_equal(again, [0])


def test_dead_minnows_are_not_hunted():
    _, _, cooldown, meals = hunt(
        school([[500, 500]]),
        school([[510, 500]], energy=[0.0]),
        np.zeros(1),
        np.zeros(1),
        BARRACUDA,
        MINNOW,
        WORLD,
    )

    np.testing.assert_array_equal(meals, [0])
    np.testing.assert_array_equal(cooldown, [0])


def test_batched_tanks_run_independently():
    rng = np.random.default_rng(0)
    counts = {"minnow": 6, "barracuda": 2, "catfish": 3}
    tank = random_tank((3,), counts, SPECIES, WORLD, rng)
    tank = replace(
        tank,
        fish={
            **tank.fish,
            "barracuda": replace(
                tank.fish["barracuda"], position=tank.fish["minnow"].position[:, :2] + 5
            ),
        },
    )
    actions = {name: rng.uniform(-1, 1, size=(3, n, 2)) for name, n in counts.items()}
    spawn_x = rng.uniform(0, WORLD.width, size=(3, WORLD.food.count))
    rolls = {"minnow": rng.random((3, 6))}

    after, meals = step_ecosystem(tank, actions, spawn_x, rolls, SPECIES, WORLD)

    assert meals["barracuda"].sum() > 0
    for i in range(3):
        one = Tank(
            {
                name: Fish(
                    *(getattr(group, f)[i] for f in ("position", "heading", "speed", "energy"))
                )
                for name, group in tank.fish.items()
            },
            Food(tank.food.position[i], tank.food.age[i]),
            {name: value[i] for name, value in tank.cooldown.items()},
        )
        alone, alone_meals = step_ecosystem(
            one,
            {name: value[i] for name, value in actions.items()},
            spawn_x[i],
            {"minnow": rolls["minnow"][i]},
            SPECIES,
            WORLD,
        )
        for name in counts:
            np.testing.assert_allclose(after.fish[name].energy[i], alone.fish[name].energy)
            np.testing.assert_array_equal(meals[name][i], alone_meals[name])
