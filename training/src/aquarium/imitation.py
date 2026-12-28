from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from aquarium.backprop import Adam, gradients, mean_squared_error, trace
from aquarium.brain import BrainShape, forward, random_genomes
from aquarium.coevolution import Genomes
from aquarium.config import EcosystemRules, Species, WorldConfig
from aquarium.ecosystem import random_spawn, random_tank, sense_ecosystem, step_ecosystem
from aquarium.ecosystem_evaluation import Report, observe


@dataclass(frozen=True)
class Lessons:
    inputs: np.ndarray
    targets: np.ndarray


@dataclass(frozen=True)
class Course:
    epochs: int = 30
    batch: int = 256
    learning_rate: float = 0.003
    held_out: float = 0.1
    seed: int = 0


@dataclass(frozen=True)
class Epoch:
    number: int
    training_error: float
    held_out_error: float


def champion_teams(champions: Genomes, counts: dict[str, int]) -> Genomes:
    return {name: np.repeat(champions[name][:1], counts[name], axis=0) for name in counts}


def record(
    teams: Genomes,
    shape: BrainShape,
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    tanks: int,
    steps: int,
    seed: int,
) -> dict[str, Lessons]:
    rng = np.random.default_rng(seed)
    counts = {name: team.shape[-2] for name, team in teams.items()}
    genomes = {
        name: np.broadcast_to(team, (tanks, *team.shape[-2:])) for name, team in teams.items()
    }
    tank = random_tank((tanks,), counts, species, world, rules, rng)
    prey = [body.eats for body in species.values() if body.eats in counts]
    seen: dict[str, list[np.ndarray]] = {name: [] for name in counts}
    done: dict[str, list[np.ndarray]] = {name: [] for name in counts}

    for _ in range(steps):
        senses = sense_ecosystem(tank, species, world)
        actions = {name: forward(shape, genomes[name], senses[name]) for name in counts}
        for name in counts:
            alive = tank.fish[name].alive
            seen[name].append(senses[name][alive])
            done[name].append(actions[name][alive])
        rolls = {name: rng.random((tanks, counts[name])) for name in prey}
        spawn = random_spawn((tanks,), world, rules, rng)
        tank, _ = step_ecosystem(tank, actions, spawn, rolls, species, world, rules)

    return {
        name: Lessons(np.concatenate(seen[name]), np.concatenate(done[name])) for name in counts
    }


def imitate(
    lessons: Lessons,
    shape: BrainShape,
    course: Course,
    on_epoch: Callable[[Epoch], None] = lambda _: None,
) -> tuple[np.ndarray, list[Epoch]]:
    rng = np.random.default_rng(course.seed)
    order = rng.permutation(len(lessons.inputs))
    cut = int(len(order) * (1 - course.held_out))
    train, held = order[:cut], order[cut:]
    genome = random_genomes(shape, (), rng)
    optimiser = Adam(learning_rate=course.learning_rate)
    history = []

    for number in range(1, course.epochs + 1):
        rng.shuffle(train)
        for start in range(0, len(train), course.batch):
            batch = train[start : start + course.batch]
            _, slope = gradients(shape, genome, lessons.inputs[batch], lessons.targets[batch])
            genome = optimiser.step(genome, slope)
        epoch = Epoch(
            number,
            error(shape, genome, lessons, train),
            error(shape, genome, lessons, held),
        )
        history.append(epoch)
        on_epoch(epoch)
    return genome, history


def error(shape: BrainShape, genome: np.ndarray, lessons: Lessons, rows: np.ndarray) -> float:
    if len(rows) == 0:
        return float("nan")
    outputs = trace(shape, genome, lessons.inputs[rows]).outputs
    return mean_squared_error(outputs, lessons.targets[rows])


def compare_students(
    teachers: Genomes,
    students: dict[str, np.ndarray],
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    tanks: int,
    steps: int,
    seed: int,
) -> dict[str, Report]:
    lineups = {"teachers": teachers}
    for name, genome in students.items():
        team = np.broadcast_to(genome, teachers[name].shape)
        lineups[f"student {name}"] = {**teachers, name: team}
    return {
        label: observe(teams, species, world, rules, tanks, steps, seed)
        for label, teams in lineups.items()
    }
