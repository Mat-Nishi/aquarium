import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from aquarium.brain import forward, random_genomes
from aquarium.coevolution import Genomes
from aquarium.config import EcosystemRules, Species, WorldConfig
from aquarium.ecosystem import random_spawn, random_tank, sense_ecosystem, step_ecosystem
from aquarium.simulation import FISH_BRAIN

SCHOOL_RADIUS = 40


@dataclass(frozen=True)
class Report:
    meals: dict[str, float]
    survival: dict[str, float]
    neighbours: float
    fallen_food: float
    minnow_depth: float


def run_counts(folder: Path) -> dict[str, int]:
    return json.loads((folder / "run.json").read_text())["ecosystem"]["counts"]


def ecosystem_champions(checkpoint: Path, counts: dict[str, int]) -> Genomes:
    saved = np.load(checkpoint)
    return {
        name: saved[f"{name}_population"][np.argsort(-saved[f"{name}_fitness"])[:count]]
        for name, count in counts.items()
    }


def observe(
    teams: Genomes,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    tanks: int,
    steps: int,
    seed: int,
) -> Report:
    rng = np.random.default_rng(seed)
    counts = {name: team.shape[-2] for name, team in teams.items()}
    genomes = {
        name: np.broadcast_to(team, (tanks, *team.shape[-2:])) for name, team in teams.items()
    }
    tank = random_tank((tanks,), counts, species, world, rules, rng)
    prey = [body.eats for body in species.values() if body.eats in counts]
    floor = world.height - world.food.radius
    meals = {name: np.zeros((tanks, count)) for name, count in counts.items()}
    alive = {name: np.zeros((tanks, count)) for name, count in counts.items()}
    neighbours, fallen, depth = [], [], []

    for _ in range(steps):
        senses = sense_ecosystem(tank, species, world)
        actions = {name: forward(FISH_BRAIN, genomes[name], senses[name]) for name in counts}
        rolls = {name: rng.random((tanks, counts[name])) for name in prey}
        spawn = random_spawn((tanks,), world, rules, rng)
        tank, eaten = step_ecosystem(tank, actions, spawn, rolls, species, world, rules)
        for name in counts:
            meals[name] += eaten[name]
            alive[name] += tank.fish[name].alive

        minnows = tank.fish["minnow"]
        if minnows.alive.any():
            gaps = minnows.position[..., :, None, :] - minnows.position[..., None, :, :]
            close = np.sqrt((gaps**2).sum(axis=-1)) <= SCHOOL_RADIUS
            others = minnows.alive[..., None, :] & ~np.eye(counts["minnow"], dtype=bool)
            neighbours.append((close & others).sum(axis=-1)[minnows.alive].mean())
            depth.append(minnows.position[..., 1][minnows.alive].mean())
        landed = tank.food.position[..., 1] >= floor
        fallen.append((landed & tank.food.available).sum(axis=-1).mean())

    return Report(
        meals={name: float(total.mean()) for name, total in meals.items()},
        survival={name: float(total.mean() / steps) for name, total in alive.items()},
        neighbours=float(np.mean(neighbours)) if neighbours else 0.0,
        fallen_food=float(np.mean(fallen)),
        minnow_depth=float(np.mean(depth)) if depth else float("nan"),
    )


def swap_tests(
    evolved: Genomes,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    tanks: int,
    steps: int,
    seed: int,
) -> dict[str, Report]:
    rng = np.random.default_rng(seed + 1)
    random_team = {
        name: random_genomes(FISH_BRAIN, (tanks, len(team)), rng) for name, team in evolved.items()
    }
    lineups = {"all evolved": evolved, "all random": random_team}
    for name in evolved:
        lineups[f"random {name}"] = {**evolved, name: random_team[name]}
    return {
        label: observe(teams, species, world, rules, tanks, steps, seed)
        for label, teams in lineups.items()
    }
