from dataclasses import dataclass

import numpy as np

from aquarium.brain import BrainShape, forward
from aquarium.config import Species, WorldConfig
from aquarium.sensors import INPUT_COUNT, sense
from aquarium.world import random_fish, random_food, random_spawn_x, step

FISH_BRAIN = BrainShape(inputs=INPUT_COUNT, hidden=12, outputs=2)


@dataclass(frozen=True)
class Outcome:
    meals: np.ndarray
    survival: np.ndarray


def simulate(
    genomes: np.ndarray,
    species: Species,
    world: WorldConfig,
    steps: int,
    rng: np.random.Generator,
) -> Outcome:
    size = genomes.shape[:-1]
    tanks = size[:-1]
    fish = random_fish(size, species, world, rng)
    food = random_food(tanks, world, rng)
    meals = np.zeros(size)
    steps_alive = np.zeros(size)

    for _ in range(steps):
        actions = forward(FISH_BRAIN, genomes, sense(fish, food, species, world))
        spawn_x = random_spawn_x(tanks, world, rng)
        fish, food, eaten = step(fish, food, actions, spawn_x, species, world)
        meals += eaten
        steps_alive += fish.alive

    return Outcome(meals, steps_alive / steps)
