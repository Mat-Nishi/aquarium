import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from aquarium.brain import forward, random_genomes
from aquarium.config import SHARED_DIR, load_ecosystem_rules, load_species, load_world_config
from aquarium.ecosystem import (
    Carcasses,
    Spawn,
    Tank,
    random_spawn,
    random_tank,
    sense_ecosystem,
    step_ecosystem,
)
from aquarium.sensors import sense
from aquarium.simulation import FISH_BRAIN
from aquarium.world import Fish, Food, random_spawn_x, step

GOLDEN_DIR = SHARED_DIR / "golden"
RUN_STEPS = 100
ECOSYSTEM = {"minnow": 6, "barracuda": 2, "catfish": 2}


def make_golden() -> dict[str, dict]:
    rng = np.random.default_rng(2026)
    return {
        "brain": brain_case(rng),
        "sensors": sensors_case(rng),
        "step": step_case(rng),
        "run": run_case(rng),
        "ecosystem_step": ecosystem_step_case(rng),
        "ecosystem_run": ecosystem_run_case(rng),
    }


def write_golden(folder: Path = GOLDEN_DIR) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, case in make_golden().items():
        (folder / f"{name}.json").write_text(json.dumps(case) + "\n")


def brain_case(rng: np.random.Generator) -> dict:
    genomes = random_genomes(FISH_BRAIN, (3,), rng)
    inputs = rng.uniform(0, 1, size=(3, FISH_BRAIN.inputs))
    return {
        "genomes": genomes.tolist(),
        "inputs": inputs.tolist(),
        "outputs": forward(FISH_BRAIN, genomes, inputs).tolist(),
    }


def sensors_case(rng: np.random.Generator) -> dict:
    fish, food = crowded_corner(rng)
    return {
        "fish": fish_to_json(fish),
        "food": food_to_json(food),
        "senses": sense(fish, food, MINNOW, WORLD).tolist(),
    }


def step_case(rng: np.random.Generator) -> dict:
    fish, food = crowded_corner(rng)
    hungry = int(np.argmax(fish.alive))
    food.position[:2] = fish.position[hungry]
    food.age[:2] = 5.0
    actions = rng.uniform(-1, 1, size=(len(fish.energy), 2))
    spawn_x = random_spawn_x((), WORLD, rng)
    after_fish, after_food, meals = step(fish, food, actions, spawn_x, MINNOW, WORLD)
    return {
        "fish": fish_to_json(fish),
        "food": food_to_json(food),
        "actions": actions.tolist(),
        "spawn_x": spawn_x.tolist(),
        "after": {
            "fish": fish_to_json(after_fish),
            "food": food_to_json(after_food),
            "meals": meals.tolist(),
        },
    }


def run_case(rng: np.random.Generator) -> dict:
    fish, food = crowded_corner(rng)
    genomes = random_genomes(FISH_BRAIN, (len(fish.energy),), rng) * 3
    spawn_x = random_spawn_x((RUN_STEPS,), WORLD, rng)
    start_fish, start_food = fish, food
    meals = np.zeros(len(fish.energy))
    for spawn in spawn_x:
        actions = forward(FISH_BRAIN, genomes, sense(fish, food, MINNOW, WORLD))
        fish, food, eaten = step(fish, food, actions, spawn, MINNOW, WORLD)
        meals += eaten
    return {
        "genomes": genomes.tolist(),
        "fish": fish_to_json(start_fish),
        "food": food_to_json(start_food),
        "spawn_x": spawn_x.tolist(),
        "after": {"fish": fish_to_json(fish), "food": food_to_json(food), "meals": meals.tolist()},
    }


def ecosystem_step_case(rng: np.random.Generator) -> dict:
    tank = eventful_tank(rng)
    actions = {name: rng.uniform(-1, 1, size=(count, 2)) * 0.2 for name, count in ECOSYSTEM.items()}
    spawn = random_spawn((), WORLD, RULES, rng)
    rolls = {"minnow": rng.random(ECOSYSTEM["minnow"])}
    after, meals = step_ecosystem(tank, actions, spawn, rolls, SPECIES, WORLD, RULES)
    return {
        "tank": tank_to_json(tank),
        "senses": {
            name: value.tolist() for name, value in sense_ecosystem(tank, SPECIES, WORLD).items()
        },
        "actions": {name: value.tolist() for name, value in actions.items()},
        "spawn": spawn_to_json(spawn),
        "rolls": {name: value.tolist() for name, value in rolls.items()},
        "after": {
            "tank": tank_to_json(after),
            "meals": {name: value.tolist() for name, value in meals.items()},
        },
    }


def ecosystem_run_case(rng: np.random.Generator) -> dict:
    tank = random_tank((), ECOSYSTEM, SPECIES, WORLD, RULES, rng)
    corner = {
        name: replace(fish, position=fish.position * 0.3 + [100, 100])
        for name, fish in tank.fish.items()
        if name != "catfish"
    }
    catfish = replace(tank.fish["catfish"], energy=np.array([0.03, 1.0]))
    tank = replace(tank, fish={**tank.fish, **corner, "catfish": catfish})
    genomes = {
        name: random_genomes(FISH_BRAIN, (count,), rng) * 3 for name, count in ECOSYSTEM.items()
    }
    start = tank
    spawns, rolls = [], []
    meals = {name: np.zeros(count) for name, count in ECOSYSTEM.items()}
    for _ in range(RUN_STEPS):
        senses = sense_ecosystem(tank, SPECIES, WORLD)
        actions = {name: forward(FISH_BRAIN, genomes[name], senses[name]) for name in ECOSYSTEM}
        spawn = random_spawn((), WORLD, RULES, rng)
        roll = {"minnow": rng.random(ECOSYSTEM["minnow"])}
        tank, eaten = step_ecosystem(tank, actions, spawn, roll, SPECIES, WORLD, RULES)
        spawns.append(spawn_to_json(spawn))
        rolls.append({name: value.tolist() for name, value in roll.items()})
        for name in ECOSYSTEM:
            meals[name] += eaten[name]
    return {
        "genomes": {name: value.tolist() for name, value in genomes.items()},
        "tank": tank_to_json(start),
        "spawns": spawns,
        "rolls": rolls,
        "after": {
            "tank": tank_to_json(tank),
            "meals": {name: value.tolist() for name, value in meals.items()},
        },
    }


def eventful_tank(rng: np.random.Generator) -> Tank:
    tank = random_tank((), ECOSYSTEM, SPECIES, WORLD, RULES, rng)
    floor = WORLD.height - WORLD.food.radius
    minnows = tank.fish["minnow"]
    position = minnows.position.copy()
    position[1:3] = position[0] + [[3, 0], [0, -3]]
    position[3] = [700, 400]
    position[4] = [690, 395]
    minnows = replace(minnows, position=position, energy=np.array([0.4, 0.5, 0.95, 0.6, 0.7, 0.0]))
    barracudas = replace(
        tank.fish["barracuda"],
        position=np.array([[712, 400], [1200, 300]]),
        energy=np.array([2.0, 1.5]),
    )
    catfish = replace(
        tank.fish["catfish"],
        position=np.array([[400, 600], [1000, WORLD.height - 12]]),
        energy=np.array([1e-6, 0.3]),
    )
    food_position = tank.food.position.copy()
    food_age = tank.food.age.copy()
    pellets = tank.pellets.copy()
    food_position[0], food_age[0], pellets[0] = position[0], 5.0, 2.0
    food_position[1], food_age[1], pellets[1] = [1010, floor], 20.0, 0.4
    food_age[2] = WORLD.food.lifetime - 0.01
    carcasses = dict(tank.carcasses)
    dead = carcasses["minnow"]
    carcasses["minnow"] = Carcasses(
        np.where(np.arange(6)[:, None] == 5, [990, WORLD.height - MINNOW.radius], dead.position),
        np.where(np.arange(6) == 5, 0.51, dead.energy),
        np.where(np.arange(6) == 5, 10.0, dead.age),
    )
    return Tank(
        {"minnow": minnows, "barracuda": barracudas, "catfish": catfish},
        Food(food_position, food_age),
        pellets,
        tank.sinking,
        {"barracuda": np.array([0.0, 0.5])},
        carcasses,
    )


def tank_to_json(tank: Tank) -> dict:
    return {
        "fish": {name: fish_to_json(fish) for name, fish in tank.fish.items()},
        "food": food_to_json(tank.food),
        "pellets": tank.pellets.tolist(),
        "sinking": tank.sinking.tolist(),
        "cooldown": {name: value.tolist() for name, value in tank.cooldown.items()},
        "carcasses": {
            name: [
                {"x": x, "y": y, "energy": energy, "age": age}
                for (x, y), energy, age in zip(
                    dead.position.tolist(), dead.energy.tolist(), dead.age.tolist(), strict=True
                )
            ]
            for name, dead in tank.carcasses.items()
        },
    }


def spawn_to_json(spawn: Spawn) -> list[dict]:
    return [
        {"x": x, "y": y, "energy": energy, "sinking": sinking}
        for (x, y), energy, sinking in zip(
            spawn.position.tolist(), spawn.energy.tolist(), spawn.sinking.tolist(), strict=True
        )
    ]


def crowded_corner(rng: np.random.Generator) -> tuple[Fish, Food]:
    fish_count = 10
    fish = Fish(
        position=rng.uniform(MINNOW.radius, 300, size=(fish_count, 2)),
        heading=rng.uniform(-np.pi, np.pi, size=fish_count),
        speed=rng.uniform(0, MINNOW.max_speed, size=fish_count),
        energy=np.where(rng.random(fish_count) < 0.2, 0.0, rng.uniform(0.05, 1, fish_count)),
    )
    food = Food(
        position=rng.uniform(WORLD.food.radius, 300, size=(WORLD.food.count, 2)),
        age=rng.uniform(-WORLD.food.regrow_time, WORLD.food.lifetime, size=WORLD.food.count),
    )
    return fish, food


def fish_to_json(fish: Fish) -> list[dict]:
    return [
        {"x": x, "y": y, "heading": heading, "speed": speed, "energy": energy}
        for (x, y), heading, speed, energy in zip(
            fish.position.tolist(),
            fish.heading.tolist(),
            fish.speed.tolist(),
            fish.energy.tolist(),
            strict=True,
        )
    ]


def food_to_json(food: Food) -> list[dict]:
    return [
        {"x": x, "y": y, "age": age}
        for (x, y), age in zip(food.position.tolist(), food.age.tolist(), strict=True)
    ]


WORLD = load_world_config()
SPECIES = load_species()
RULES = load_ecosystem_rules()
MINNOW = SPECIES["minnow"]
