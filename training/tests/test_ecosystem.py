from dataclasses import replace

import numpy as np
import pytest

from aquarium.config import load_ecosystem_rules, load_species, load_world_config
from aquarium.ecosystem import (
    Carcasses,
    Spawn,
    Tank,
    graze,
    hunt,
    pellet_energy,
    pellet_sinking,
    random_spawn,
    random_tank,
    scavenge,
    sense_ecosystem,
    step_ecosystem,
)
from aquarium.sensors import INPUT_COUNT
from aquarium.world import Fish, Food

WORLD = load_world_config()
SPECIES = load_species()
RULES = load_ecosystem_rules()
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
    count = len(tank.food.age)
    spawn = Spawn(
        np.tile([800.0, 0.0], (count, 1)),
        np.full(count, WORLD.food.energy),
        np.full(count, RULES.pellets.fastest_sink),
    )
    return step_ecosystem(tank, actions, spawn, rolls, SPECIES, WORLD, RULES)


def no_carcasses(fish):
    return {
        name: Carcasses(
            np.zeros((len(g.energy), 2)), np.zeros(len(g.energy)), np.zeros(len(g.energy))
        )
        for name, g in fish.items()
    }


def make_tank(fish, food):
    return Tank(
        fish,
        food,
        np.full(len(food.age), WORLD.food.energy),
        np.full(len(food.age), RULES.pellets.fastest_sink),
        {"barracuda": np.zeros(len(fish["barracuda"].energy))},
        no_carcasses(fish),
    )


def pellets(positions, age=5.0):
    return Food(np.array(positions, dtype=float), np.full(len(positions), age))


def test_minnows_eat_sinking_food_and_catfish_eat_fallen_food():
    tank = make_tank(
        {
            "minnow": school([[300, 400], [600, FLOOR]]),
            "catfish": school([[300, 400], [600, FLOOR]]),
            "barracuda": school([[1500, 100]]),
        },
        pellets([[300, 400], [600, FLOOR]]),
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


@pytest.mark.parametrize("neighbours", [0, 1, 4])
def test_neighbours_confuse_the_barracuda(neighbours):
    chance = 1 / (1 + BARRACUDA.confusion * neighbours)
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
    tank = random_tank((3,), counts, SPECIES, WORLD, RULES, rng)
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
    spawn = random_spawn((3,), WORLD, RULES, rng)
    rolls = {"minnow": rng.random((3, 6))}

    after, meals = step_ecosystem(tank, actions, spawn, rolls, SPECIES, WORLD, RULES)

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
            tank.pellets[i],
            tank.sinking[i],
            {name: value[i] for name, value in tank.cooldown.items()},
            {
                name: Carcasses(*(getattr(c, f)[i] for f in ("position", "energy", "age")))
                for name, c in tank.carcasses.items()
            },
        )
        alone, alone_meals = step_ecosystem(
            one,
            {name: value[i] for name, value in actions.items()},
            Spawn(spawn.position[i], spawn.energy[i], spawn.sinking[i]),
            {"minnow": rolls["minnow"][i]},
            SPECIES,
            WORLD,
            RULES,
        )
        for name in counts:
            np.testing.assert_allclose(after.fish[name].energy[i], alone.fish[name].energy)
            np.testing.assert_array_equal(meals[name][i], alone_meals[name])


FOOD, THREATS, KIN = slice(0, 5), slice(5, 10), slice(10, 15)
ENERGY = -5
AHEAD = 2


def tank_of(minnows, barracudas, catfish, food):
    return make_tank({"minnow": minnows, "barracuda": barracudas, "catfish": catfish}, food)


def test_each_species_sees_its_own_food():
    tank = tank_of(
        minnows=school([[400, 600]]),
        barracudas=school([[100, 600]]),
        catfish=school([[1200, FLOOR - 20]]),
        food=pellets([[450, 600], [1250, FLOOR]]),
    )

    senses = sense_ecosystem(tank, SPECIES, WORLD)

    assert senses["minnow"][0, FOOD][AHEAD] > 0
    assert senses["barracuda"][0, FOOD].max() > 0
    assert senses["catfish"][0, FOOD].max() > 0
    far_minnow = sense_ecosystem(
        tank_of(
            school([[1200, FLOOR - 20]]),
            school([[100, 100]]),
            school([[300, 300]]),
            pellets([[1250, FLOOR]]),
        ),
        SPECIES,
        WORLD,
    )
    assert not far_minnow["minnow"][0, FOOD].any()


def test_minnows_see_living_barracudas_as_threats():
    minnows = school([[500, 500]])
    tank = tank_of(minnows, school([[550, 500]]), school([[100, 800]]), pellets([[1500, 50]]))
    dead_hunter = tank_of(
        minnows, school([[550, 500]], energy=[0.0]), school([[100, 800]]), pellets([[1500, 50]])
    )

    assert sense_ecosystem(tank, SPECIES, WORLD)["minnow"][0, THREATS][AHEAD] == pytest.approx(0.75)
    assert not sense_ecosystem(dead_hunter, SPECIES, WORLD)["minnow"][0, THREATS].any()


def test_barracudas_and_catfish_see_no_threats():
    tank = tank_of(
        school([[500, 500]]),
        school([[520, 500], [560, 500]]),
        school([[530, 510]]),
        pellets([[1500, 50]]),
    )

    senses = sense_ecosystem(tank, SPECIES, WORLD)

    assert not senses["barracuda"][:, THREATS].any()
    assert not senses["catfish"][:, THREATS].any()
    assert senses["barracuda"][0, KIN].max() > 0


def test_ecosystem_senses_have_the_usual_shape_and_range():
    tank = random_tank(
        (4,),
        {"minnow": 10, "barracuda": 2, "catfish": 3},
        SPECIES,
        WORLD,
        RULES,
        np.random.default_rng(0),
    )

    senses = sense_ecosystem(tank, SPECIES, WORLD)

    for name, count in {"minnow": 10, "barracuda": 2, "catfish": 3}.items():
        assert senses[name].shape == (4, count, INPUT_COUNT)
        assert 0 <= senses[name][..., :-2].min() and senses[name][..., :-2].max() <= 1
        assert np.abs(senses[name][..., -2:]).max() <= 1


def test_ecosystem_tanks_use_their_own_pellet_count():
    tank = random_tank(
        (2,),
        {"minnow": 3, "barracuda": 1, "catfish": 1},
        SPECIES,
        WORLD,
        RULES,
        np.random.default_rng(0),
    )

    assert tank.food.age.shape == (2, RULES.pellets.count)
    assert tank.pellets.shape == (2, RULES.pellets.count)
    assert random_spawn((2,), WORLD, RULES, np.random.default_rng(1)).energy.shape == (
        2,
        RULES.pellets.count,
    )


def test_food_can_appear_anywhere_in_the_water():
    spawn = random_spawn((2000,), WORLD, RULES, np.random.default_rng(0))

    assert spawn.position[..., 1].min() < 0.1 * WORLD.height
    assert spawn.position[..., 1].max() > 0.9 * WORLD.height


def test_a_starved_fish_becomes_a_carcass_worth_its_mass():
    starving = school([[300, 400]], energy=[1e-6])
    tank = make_tank(
        {"minnow": school([[900, 100]]), "barracuda": school([[1500, 100]]), "catfish": starving},
        pellets([[50, 50]]),
    )

    after, _ = advance(tank)

    carcass = after.carcasses["catfish"]
    assert carcass.energy[0] == pytest.approx(RULES.carcass.energy_per_mass * CATFISH.radius**3)
    assert carcass.position[0, 1] > 400
    assert not after.carcasses["minnow"].energy.any()


def test_minnows_caught_by_barracudas_leave_no_carcass():
    tank = make_tank(
        {
            "minnow": school([[510, 500]]),
            "barracuda": school([[500, 500]]),
            "catfish": school([[100, 800]]),
        },
        pellets([[50, 50]]),
    )

    after, meals = advance(tank)

    np.testing.assert_array_equal(meals["barracuda"], [1])
    assert not after.carcasses["minnow"].energy.any()


def test_carcasses_feed_catfish_in_bites_until_used_up():
    resting = WORLD.height - BARRACUDA.radius
    carcass = Carcasses(np.array([[600.0, resting]]), np.array([1.5]), np.array([5.0]))
    catfish = school([[605, resting], [610, resting]], energy=[0.2, 0.9])

    fed, left, meals = scavenge(catfish, carcass, CATFISH, BARRACUDA, WORLD)

    assert fed.energy == pytest.approx([1.0, 0.9])
    assert left.energy == pytest.approx([0.7])
    assert meals == pytest.approx([0.8 / WORLD.food.energy, 0])


def test_sinking_carcasses_cannot_be_eaten_yet():
    carcass = Carcasses(np.array([[600.0, 300.0]]), np.array([1.0]), np.array([5.0]))

    _, left, meals = scavenge(school([[600, 300]]), carcass, CATFISH, MINNOW, WORLD)

    assert left.energy[0] == 1.0
    assert meals[0] == 0


def test_old_carcasses_rot_away():
    tank = make_tank(
        {
            "minnow": school([[900, 100]]),
            "barracuda": school([[1500, 100]]),
            "catfish": school([[100, 100]]),
        },
        pellets([[50, 50]]),
    )
    old = Carcasses(np.array([[600.0, FLOOR]]), np.array([1.0]), np.array([59.99]))
    tank = replace(tank, carcasses={**tank.carcasses, "minnow": old})

    after, _ = advance(tank)

    assert not after.carcasses["minnow"].energy.any()


def test_catfish_see_carcasses_on_the_floor_as_food():
    resting = WORLD.height - MINNOW.radius
    tank = make_tank(
        {
            "minnow": school([[100, 100]]),
            "barracuda": school([[1500, 100]]),
            "catfish": school([[600, resting - 20]]),
        },
        pellets([[50, 50]]),
    )
    tank = replace(
        tank,
        carcasses={
            **tank.carcasses,
            "minnow": Carcasses(np.array([[640.0, resting]]), np.array([0.5]), np.array([3.0])),
        },
    )

    assert sense_ecosystem(tank, SPECIES, WORLD)["catfish"][0, FOOD].max() > 0


def test_a_barracuda_attacks_only_the_nearest_of_the_minnows_it_touches():
    barracuda = school([[500, 500]])
    minnows = school([[510, 500], [492, 500], [500, 515]])

    _, prey, cooldown, meals = hunt(
        barracuda, minnows, np.zeros(1), np.zeros(3), BARRACUDA, MINNOW, WORLD
    )

    np.testing.assert_array_equal(meals, [1])
    np.testing.assert_array_equal(prey.alive, [True, False, True])
    assert cooldown[0] == BARRACUDA.catch_cooldown


def test_only_the_nearest_barracuda_attacks_a_shared_minnow():
    barracudas = school([[500, 500], [520, 500]])
    minnow = school([[505, 500]])

    _, _, cooldown, meals = hunt(
        barracudas, minnow, np.zeros(2), np.zeros(1), BARRACUDA, MINNOW, WORLD
    )

    np.testing.assert_array_equal(meals, [1, 0])
    np.testing.assert_array_equal(cooldown, [BARRACUDA.catch_cooldown, 0])


def test_barracudas_hold_more_energy_and_sense_it_as_a_fraction():
    tank = random_tank(
        (2,),
        {"minnow": 3, "barracuda": 2, "catfish": 1},
        SPECIES,
        WORLD,
        RULES,
        np.random.default_rng(0),
    )
    assert (tank.fish["barracuda"].energy == BARRACUDA.max_energy).all()
    assert sense_ecosystem(tank, SPECIES, WORLD)["barracuda"][..., ENERGY] == pytest.approx(1)

    hungry = school([[500, 500]], energy=[2.8])
    fed, _, _, _ = hunt(
        hungry, school([[510, 500]]), np.zeros(1), np.zeros(1), BARRACUDA, MINNOW, WORLD
    )
    assert fed.energy[0] == BARRACUDA.max_energy


def test_pellet_energy_falls_off_from_the_smallest_to_the_largest():
    energy = pellet_energy(np.random.default_rng(0).random(200_000), WORLD, RULES)

    assert energy.min() >= WORLD.food.energy
    assert energy.max() <= RULES.pellets.max_energy
    assert energy.mean() == pytest.approx(2.0, abs=0.02)
    counts, _ = np.histogram(energy, bins=5)
    assert (np.diff(counts) < 0).all()


def test_a_school_shares_a_pellet_and_leaves_the_rest():
    minnows = school([[300, 400], [303, 400], [297, 400]], energy=[0.5, 0.5, 0.9])
    food = pellets([[300, 400]])

    fed, left, meals = graze(minnows, food, np.array([2.0]), np.ones(1, bool), MINNOW, WORLD)

    assert fed.energy == pytest.approx([1, 1, 1])
    assert left == pytest.approx([0.9])
    assert meals == pytest.approx(np.array([0.5, 0.5, 0.1]) / WORLD.food.energy)


def test_a_small_pellet_is_split_by_how_hungry_each_fish_is():
    minnows = school([[300, 400], [303, 400]], energy=[0.2, 0.6])
    food = pellets([[300, 400]])

    fed, left, _ = graze(minnows, food, np.array([0.6]), np.ones(1, bool), MINNOW, WORLD)

    assert fed.energy == pytest.approx([0.2 + 0.4, 0.6 + 0.2])
    assert left == pytest.approx([0])


def test_a_full_fish_leaves_the_pellet_alone():
    full = school([[300, 400]], energy=[1.0])

    _, left, meals = graze(
        full, pellets([[300, 400]]), np.array([2.0]), np.ones(1, bool), MINNOW, WORLD
    )

    assert left[0] == 2.0
    assert meals[0] == 0


def test_an_emptied_pellet_regrows_with_new_energy():
    tank = make_tank(
        {
            "minnow": school([[300, 400]], energy=[0.5]),
            "barracuda": school([[1500, 100]]),
            "catfish": school([[100, 100]]),
        },
        pellets([[300, 400], [900, 400]]),
    )
    tank = replace(tank, pellets=np.array([0.3, 2.0]))

    after, _ = advance(tank)

    assert not after.food.available[0]
    assert after.pellets[0] == WORLD.food.energy
    assert after.pellets[1] == 2.0


def test_dead_minnows_do_not_confuse_a_barracuda():
    minnows = school([[510, 500], [520, 500]], energy=[0.5, 0.0])

    _, _, _, meals = hunt(
        school([[500, 500]]), minnows, np.zeros(1), np.array([0.99, 0]), BARRACUDA, MINNOW, WORLD
    )

    np.testing.assert_array_equal(meals, [1])


def test_a_scavenger_with_a_large_tank_eats_past_one():
    glutton = replace(CATFISH, max_energy=3.0)
    resting = WORLD.height - MINNOW.radius
    carcass = Carcasses(np.array([[600.0, resting]]), np.array([4.0]), np.array([1.0]))

    fed, left, _ = scavenge(school([[605, resting]]), carcass, glutton, MINNOW, WORLD)

    assert fed.energy[0] == pytest.approx(3.0)
    assert left.energy[0] == pytest.approx(1.5)


def test_pellets_sink_at_speeds_between_the_slowest_and_fastest():
    speed = pellet_sinking(np.random.default_rng(0).random(200_000), RULES)

    assert speed.min() >= RULES.pellets.slowest_sink
    assert speed.max() <= RULES.pellets.fastest_sink
    assert speed.mean() == pytest.approx(25, abs=0.05)
    counts, _ = np.histogram(speed, bins=5)
    assert (np.diff(counts) > 0).all()


def test_each_pellet_sinks_at_its_own_speed_and_gets_a_new_one_when_it_regrows():
    tank = make_tank(
        {
            "minnow": school([[100, 100]]),
            "barracuda": school([[1500, 100]]),
            "catfish": school([[100, 800]]),
        },
        pellets([[600, 300], [900, 300], [1200, 300]]),
    )
    tank = replace(
        tank,
        sinking=np.array([15.0, 30.0, 20.0]),
        food=replace(tank.food, age=np.array([5.0, 5.0, WORLD.food.lifetime])),
    )

    after, _ = advance(tank)

    np.testing.assert_allclose(
        after.food.position[:2, 1], 300 + np.array([15, 30]) * WORLD.time_step
    )
    assert after.sinking[2] == RULES.pellets.fastest_sink
    np.testing.assert_array_equal(after.sinking[:2], [15, 30])
