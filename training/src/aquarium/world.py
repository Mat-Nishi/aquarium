from dataclasses import dataclass, replace

import numpy as np

from aquarium.config import Species, WorldConfig


@dataclass(frozen=True)
class Fish:
    position: np.ndarray
    heading: np.ndarray
    speed: np.ndarray
    energy: np.ndarray

    @property
    def alive(self) -> np.ndarray:
        return self.energy > 0


@dataclass(frozen=True)
class Food:
    position: np.ndarray
    age: np.ndarray

    @property
    def available(self) -> np.ndarray:
        return self.age >= 0


def random_fish(
    size: tuple[int, ...], species: Species, world: WorldConfig, rng: np.random.Generator
) -> Fish:
    tank = np.array([world.width, world.height])
    return Fish(
        position=rng.uniform(species.radius, tank - species.radius, size=(*size, 2)),
        heading=rng.uniform(0, 2 * np.pi, size=size),
        speed=np.zeros(size),
        energy=np.full(size, species.max_energy),
    )


def random_food(size: tuple[int, ...], world: WorldConfig, rng: np.random.Generator) -> Food:
    age = rng.uniform(-world.food.regrow_time, world.food.lifetime, size=(*size, world.food.count))
    x = random_spawn_x(size, world, rng)
    y = np.clip(age * world.food.sink_speed, 0, world.height - world.food.radius)
    return Food(np.stack([x, y], axis=-1), age)


def random_spawn_x(
    size: tuple[int, ...], world: WorldConfig, rng: np.random.Generator
) -> np.ndarray:
    radius = world.food.radius
    return rng.uniform(radius, world.width - radius, size=(*size, world.food.count))


def step(
    fish: Fish,
    food: Food,
    actions: np.ndarray,
    spawn_x: np.ndarray,
    species: Species,
    world: WorldConfig,
) -> tuple[Fish, Food, np.ndarray]:
    fish = burn_energy(swim(fish, actions, species, world), species, world)
    food = sink(food, world)
    fish, eaten, meals = eat(fish, food, species, world)
    food = regrow(food, eaten | (food.age >= world.food.lifetime), spawn_x, world)
    return fish, food, meals


def swim(fish: Fish, actions: np.ndarray, species: Species, world: WorldConfig) -> Fish:
    turn, thrust = actions[..., 0], actions[..., 1]
    throttle = (thrust + 1) / 2

    heading = fish.heading + turn * species.turn_rate * world.time_step
    target_speed = throttle * species.max_speed
    speed = fish.speed + (target_speed - fish.speed) * species.drag * world.time_step

    direction = np.stack([np.cos(heading), np.sin(heading)], axis=-1)
    position = fish.position + direction * speed[..., None] * world.time_step
    tank = np.array([world.width, world.height])
    position = np.clip(position, species.radius, tank - species.radius)

    return replace(
        fish,
        position=np.where(fish.alive[..., None], position, fish.position),
        heading=np.where(fish.alive, heading, fish.heading),
        speed=np.where(fish.alive, speed, 0.0),
    )


def height_above_floor(fish: Fish, species: Species, world: WorldConfig) -> np.ndarray:
    floor = world.height - species.radius
    return np.clip((floor - fish.position[..., 1]) / (floor - species.radius), 0, 1)


def burn_energy(fish: Fish, species: Species, world: WorldConfig) -> Fish:
    effort = (fish.speed / species.max_speed) ** 2
    height = height_above_floor(fish, species, world)
    tilt = np.sin(fish.heading) ** 2
    cost = (
        species.resting_cost
        + species.swimming_cost * effort
        + species.height_cost * height**2
        + species.tilt_cost * tilt
    ) * world.time_step
    return replace(fish, energy=np.maximum(fish.energy - cost, 0.0))


def sink(food: Food, world: WorldConfig, speed: np.ndarray | None = None) -> Food:
    speed = world.food.sink_speed if speed is None else speed
    x, y = food.position[..., 0], food.position[..., 1]
    sunk = np.minimum(y + speed * world.time_step, world.height - world.food.radius)
    y = np.where(food.available, sunk, y)
    return Food(np.stack([x, y], axis=-1), food.age + world.time_step)


def eat(
    fish: Fish,
    food: Food,
    species: Species,
    world: WorldConfig,
    edible: np.ndarray | None = None,
) -> tuple[Fish, np.ndarray, np.ndarray]:
    offsets = fish.position[..., :, None, :] - food.position[..., None, :, :]
    distance = np.sqrt((offsets**2).sum(axis=-1))
    edible = food.available if edible is None else edible
    possible = fish.alive[..., :, None] & edible[..., None, :]
    distance = np.where(possible, distance, np.inf)

    fish_index = np.arange(distance.shape[-2])[:, None]
    nearest = fish_index == distance.argmin(axis=-2, keepdims=True)
    caught = nearest & (distance <= species.radius + world.food.radius)

    meals = caught.sum(axis=-1)
    energy = np.minimum(fish.energy + meals * world.food.energy, species.max_energy)
    return replace(fish, energy=energy), caught.any(axis=-2), meals


def regrow(
    food: Food,
    gone: np.ndarray,
    spawn_x: np.ndarray,
    world: WorldConfig,
    spawn_y: np.ndarray | None = None,
) -> Food:
    spawn_y = np.zeros_like(spawn_x) if spawn_y is None else spawn_y
    spawned = np.stack([spawn_x, spawn_y], axis=-1)
    return Food(
        position=np.where(gone[..., None], spawned, food.position),
        age=np.where(gone, -world.food.regrow_time, food.age),
    )
