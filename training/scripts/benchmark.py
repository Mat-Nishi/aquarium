import argparse
from time import perf_counter

import numpy as np

from aquarium.brain import BrainShape, forward, random_genomes
from aquarium.config import load_species, load_world_config
from aquarium.sensors import INPUT_COUNT, sense
from aquarium.world import random_fish, random_food, random_spawn_x, step


def measure(tanks: int, fish_per_tank: int, steps: int) -> dict[str, float]:
    world = load_world_config()
    species = load_species()["minnow"]
    shape = BrainShape(INPUT_COUNT, hidden=12, outputs=2)
    rng = np.random.default_rng(0)
    genomes = random_genomes(shape, (tanks, fish_per_tank), rng)
    fish = random_fish((tanks, fish_per_tank), species, world, rng)
    food = random_food((tanks,), world, rng)

    seconds = {"sense": 0.0, "think": 0.0, "act": 0.0}
    for _ in range(steps):
        start = perf_counter()
        senses = sense(fish, food, species, world)
        sensed = perf_counter()
        actions = forward(shape, genomes, senses)
        thought = perf_counter()
        fish, food, _ = step(
            fish, food, actions, random_spawn_x((tanks,), world, rng), species, world
        )
        acted = perf_counter()
        seconds["sense"] += sensed - start
        seconds["think"] += thought - sensed
        seconds["act"] += acted - thought
    return seconds


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tanks", type=int, nargs="+", default=[1, 10, 50, 100, 200])
    parser.add_argument("--fish", type=int, default=10)
    parser.add_argument("--steps", type=int, default=300)
    args = parser.parse_args()

    print(f"{'tanks':>6} {'fish-steps/s':>13} {'sense':>6} {'think':>6} {'act':>6}")
    for tanks in args.tanks:
        seconds = measure(tanks, args.fish, args.steps)
        total = sum(seconds.values())
        rate = tanks * args.fish * args.steps / total
        shares = " ".join(f"{value / total:>6.0%}" for value in seconds.values())
        print(f"{tanks:>6} {rate:>13,.0f} {shares}")
