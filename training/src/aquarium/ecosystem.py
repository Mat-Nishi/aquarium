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
class Carcasses:
    position: np.ndarray
    energy: np.ndarray
    age: np.ndarray


@dataclass(frozen=True)
class Tank:
    fish: dict[str, Fish]
    food: Food
    cooldown: dict[str, np.ndarray]
    carcasses: dict[str, Carcasses]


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
    carcasses = {
        name: Carcasses(
            np.zeros((*size, count, 2)), np.zeros((*size, count)), np.zeros((*size, count))
        )
        for name, count in counts.items()
    }
    food = random_food(size, world, rng)
    if rules.food_appears == "anywhere":
        spawn = random_spawn(size, world, rules, rng)
        food = Food(spawn, food.age)
    return Tank(fish, food, cooldown, carcasses)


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
    carcasses = {
        name: decay(
            drop_carcasses(
                tank.carcasses[name],
                fish[name],
                tank.fish[name].alive & ~fish[name].alive,
                species[name],
                rules,
            ),
            species[name],
            world,
            rules,
        )
        for name in fish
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
        if diet == "fallen_food":
            for dead in sorted(carcasses):
                fish[name], carcasses[dead], scavenged = scavenge(
                    fish[name], carcasses[dead], species[name], species[dead], world
                )
                meals[name] = meals[name] + scavenged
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

    return Tank(fish, food, cooldown, carcasses), meals


def drop_carcasses(
    carcasses: Carcasses, fish: Fish, starved: np.ndarray, body: Species, rules: EcosystemRules
) -> Carcasses:
    energy = rules.carcass.energy_per_mass * body.radius**3
    return Carcasses(
        position=np.where(starved[..., None], fish.position, carcasses.position),
        energy=np.where(starved, energy, carcasses.energy),
        age=np.where(starved, 0.0, carcasses.age),
    )


def decay(
    carcasses: Carcasses, body: Species, world: WorldConfig, rules: EcosystemRules
) -> Carcasses:
    present = carcasses.energy > 0
    x, y = carcasses.position[..., 0], carcasses.position[..., 1]
    sunk = np.minimum(y + rules.carcass.sink_speed * world.time_step, world.height - body.radius)
    age = np.where(present, carcasses.age + world.time_step, carcasses.age)
    return Carcasses(
        position=np.stack([x, np.where(present, sunk, y)], axis=-1),
        energy=np.where(age >= rules.carcass.lifetime, 0.0, carcasses.energy),
        age=age,
    )


def landed_carcasses(carcasses: Carcasses, body: Species, world: WorldConfig) -> np.ndarray:
    return (carcasses.energy > 0) & (carcasses.position[..., 1] >= world.height - body.radius)


def scavenge(
    eaters: Fish, carcasses: Carcasses, eater: Species, dead: Species, world: WorldConfig
) -> tuple[Fish, Carcasses, np.ndarray]:
    energy = eaters.energy.copy()
    remaining = carcasses.energy.copy()
    meals = np.zeros_like(energy)
    ready = landed_carcasses(carcasses, dead, world)
    eater_index = np.arange(energy.shape[-1])

    for slot in range(remaining.shape[-1]):
        offsets = eaters.position - carcasses.position[..., slot, None, :]
        distance = np.sqrt((offsets**2).sum(axis=-1))
        distance = np.where(eaters.alive & ready[..., slot, None], distance, np.inf)
        nearest = distance.argmin(axis=-1)
        reached = np.take_along_axis(distance, nearest[..., None], axis=-1)[..., 0] <= (
            eater.radius + dead.radius
        )
        chosen = (eater_index == nearest[..., None]) & reached[..., None]
        room = np.take_along_axis(eater.max_energy - energy, nearest[..., None], axis=-1)[..., 0]
        bite = np.where(reached, np.minimum(remaining[..., slot], room), 0.0)
        energy = energy + chosen * bite[..., None]
        meals = meals + chosen * (bite / world.food.energy)[..., None]
        remaining[..., slot] -= bite

    return replace(eaters, energy=energy), replace(carcasses, energy=remaining), meals


def edible_food(food: Food, diet: str, world: WorldConfig) -> np.ndarray:
    landed = food.position[..., 1] >= world.height - world.food.radius
    return food.available & {"food": True, "sinking_food": ~landed, "fallen_food": landed}[diet]


def sense_ecosystem(
    tank: Tank, species: dict[str, Species], world: WorldConfig
) -> dict[str, np.ndarray]:
    remains = [
        (
            tank.carcasses[name].position,
            landed_carcasses(tank.carcasses[name], species[name], world),
        )
        for name in tank.carcasses
    ]
    senses = {}
    for name, fish in tank.fish.items():
        body = species[name]
        if body.eats in FOOD_DIETS:
            targets = [(tank.food.position, edible_food(tank.food, body.eats, world))]
            if body.eats == "fallen_food":
                targets += remains
            positions = np.concatenate([position for position, _ in targets], axis=-2)
            visible = np.concatenate([mask for _, mask in targets], axis=-1)
            seen_food = look(fish, positions, visible[..., None, :], body)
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
    possible &= distance <= predator_species.radius + prey_species.radius
    distance = np.where(possible, distance, np.inf)

    target = distance.argmin(axis=-1)
    found = np.isfinite(distance.min(axis=-1))
    chosen = (np.arange(distance.shape[-1]) == target[..., None]) & found[..., None]
    contested = np.where(chosen, distance, np.inf)
    predator_index = np.arange(distance.shape[-2])[:, None]
    attacks = chosen & (predator_index == contested.argmin(axis=-2, keepdims=True))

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
        energy=np.minimum(
            predators.energy + meals * predator_species.meal_energy, predator_species.max_energy
        ),
    )
    prey = replace(prey, energy=np.where(catches.any(axis=-2), 0.0, prey.energy))
    return predators, prey, cooldown, meals
