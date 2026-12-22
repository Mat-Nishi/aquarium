import json
from pathlib import Path

import numpy as np

from aquarium.brain import forward, random_genomes
from aquarium.config import SHARED_DIR, load_species, load_world_config
from aquarium.sensors import sense
from aquarium.simulation import FISH_BRAIN
from aquarium.world import Fish, Food, random_spawn_x, step

GOLDEN_DIR = SHARED_DIR / "golden"
RUN_STEPS = 100


def make_golden() -> dict[str, dict]:
    rng = np.random.default_rng(2026)
    return {
        "brain": brain_case(rng),
        "sensors": sensors_case(rng),
        "step": step_case(rng),
        "run": run_case(rng),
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
MINNOW = load_species()["minnow"]
