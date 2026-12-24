from dataclasses import dataclass, replace

import numpy as np

from aquarium.config import EcosystemRules, Species, WorldConfig
from aquarium.sensors import SECTORS, assemble, look
from aquarium.world import (
    Fish,
    Food,
    burn_energy,
    eat,
    random_fish,
    random_food,
    regrow,
    sink,
    swim,
)

FOOD_DIETS = ("food", "sinking_food", "fallen_food")


@dataclass(frozen=True)
class Tank:
    fish: dict[str, Fish]
    food: Food
    cooldown: dict[str, np.ndarray]


def random_tank(
    size: tuple[int, ...],
    counts: dict[str, int],
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
    rng: np.random.Generator,
) -> Tank:
    fish = {
        name: random_fish((*size, count), species[name], world, rng)
        for name, count in counts.items()
    }
    cooldown = {
        name: np.zeros((*size, count))
        for name, count in counts.items()
        if species[name].eats not in FOOD_DIETS
    }
    food = random_food(size, world, rng)
    if rules.food_appears == "anywhere":
        spawn = random_spawn(size, world, rules, rng)
        food = Food(spawn, food.age)
    return Tank(fish, food, cooldown)


def random_spawn(
    size: tuple[int, ...], world: WorldConfig, rules: EcosystemRules, rng: np.random.Generator
) -> np.ndarray:
    radius = world.food.radius
    shape = (*size, world.food.count)
    x = rng.uniform(radius, world.width - radius, size=shape)
    if rules.food_appears == "anywhere":
        y = rng.uniform(radius, world.height - radius, size=shape)
    else:
        y = np.zeros(shape)
    return np.stack([x, y], axis=-1)


def step_ecosystem(
    tank: Tank,
    actions: dict[str, np.ndarray],
    spawn: np.ndarray,
    catch_rolls: dict[str, np.ndarray],
    species: dict[str, Species],
    world: WorldConfig,
    rules: EcosystemRules,
) -> tuple[Tank, dict[str, np.ndarray]]:
    fish = {
        name: burn_energy(swim(group, actions[name], species[name], world), species[name], world)
        for name, group in tank.fish.items()
    }
    food = sink(tank.food, world)
    meals = {}

    eaten = np.zeros_like(food.available)
    for name in sorted(fish):
        diet = species[name].eats
        if diet not in FOOD_DIETS:
            continue
        edible = edible_food(food, diet, world) & ~eaten
        fish[name], caught, meals[name] = eat(fish[name], food, species[name], world, edible)
        eaten |= caught
    gone = eaten | (food.age >= world.food.lifetime)
    food = regrow(food, gone, spawn[..., 0], world, spawn[..., 1])

    cooldown = dict(tank.cooldown)
    for name in sorted(cooldown):
        prey = species[name].eats
        fish[name], fish[prey], cooldown[name], meals[name] = hunt(
            fish[name],
            fish[prey],
            cooldown[name],
            catch_rolls[prey],
            species[name],
            species[prey],
            world,
        )

    return Tank(fish, food, cooldown), meals


def edible_food(food: Food, diet: str, world: WorldConfig) -> np.ndarray:
    landed = food.position[..., 1] >= world.height - world.food.radius
    return food.available & {"food": True, "sinking_food": ~landed, "fallen_food": landed}[diet]


def sense_ecosystem(
    tank: Tank, species: dict[str, Species], world: WorldConfig
) -> dict[str, np.ndarray]:
    senses = {}
    for name, fish in tank.fish.items():
        body = species[name]
        if body.eats in FOOD_DIETS:
            visible = edible_food(tank.food, body.eats, world)
            seen_food = look(fish, tank.food.position, visible[..., None, :], body)
        else:
            prey = tank.fish[body.eats]
            seen_food = look(fish, prey.position, prey.alive[..., None, :], body)

        seen_threats = np.zeros((*fish.energy.shape, SECTORS))
        for hunter, group in tank.fish.items():
            if species[hunter].eats == name:
                threats = look(fish, group.position, group.alive[..., None, :], body)
                seen_threats = np.maximum(seen_threats, threats)

        senses[name] = assemble(fish, seen_food, seen_threats, body, world)
    return senses


def hunt(
    predators: Fish,
    prey: Fish,
    cooldown: np.ndarray,
    rolls: np.ndarray,
    predator_species: Species,
    prey_species: Species,
    world: WorldConfig,
) -> tuple[Fish, Fish, np.ndarray, np.ndarray]:
    offsets = predators.position[..., :, None, :] - prey.position[..., None, :, :]
    distance = np.sqrt((offsets**2).sum(axis=-1))
    ready = predators.alive & (cooldown <= 0)
    possible = ready[..., :, None] & prey.alive[..., None, :]
    distance = np.where(possible, distance, np.inf)

    predator_index = np.arange(distance.shape[-2])[:, None]
    nearest = predator_index == distance.argmin(axis=-2, keepdims=True)
    attacks = nearest & (distance <= predator_species.radius + prey_species.radius)

    gaps = prey.position[..., :, None, :] - prey.position[..., None, :, :]
    close = np.sqrt((gaps**2).sum(axis=-1)) <= predator_species.confusion_radius
    others = prey.alive[..., None, :] & ~np.eye(prey.energy.shape[-1], dtype=bool)
    neighbours = (close & others).sum(axis=-1)
    success = rolls < 1 / (1 + predator_species.confusion * neighbours)
    catches = attacks & success[..., None, :]

    meals = catches.sum(axis=-1)
    attacked = attacks.any(axis=-1)
    cooldown = np.where(
        attacked,
        predator_species.catch_cooldown,
        np.maximum(cooldown - world.time_step, 0),
    )
    predators = replace(
        predators,
        energy=np.minimum(predators.energy + meals * predator_species.meal_energy, 1.0),
    )
    prey = replace(prey, energy=np.where(catches.any(axis=-2), 0.0, prey.energy))
    return predators, prey, cooldown, meals
