import numpy as np

from aquarium.config import Species, WorldConfig
from aquarium.world import Fish, Food, height_above_floor

SECTORS = 5
WALL_DIRECTIONS = np.array([-np.pi / 2, 0, np.pi / 2])
INPUT_COUNT = 3 * SECTORS + len(WALL_DIRECTIONS) + 5


def sense(fish: Fish, food: Food, species: Species, world: WorldConfig) -> np.ndarray:
    seen_food = look(fish, food.position, food.available[..., None, :], species)
    return assemble(fish, seen_food, np.zeros_like(seen_food), species, world)


def assemble(
    fish: Fish,
    seen_food: np.ndarray,
    seen_threats: np.ndarray,
    species: Species,
    world: WorldConfig,
) -> np.ndarray:
    others = fish.alive[..., None, :] & ~np.eye(fish.energy.shape[-1], dtype=bool)
    seen_kin = look(fish, fish.position, others, species)
    body = np.stack(
        [
            fish.energy / species.max_energy,
            fish.speed / species.max_speed,
            height_above_floor(fish, species, world),
            np.sin(fish.heading),
            np.cos(fish.heading),
        ],
        axis=-1,
    )

    return np.concatenate(
        [seen_food, seen_threats, seen_kin, feel_walls(fish, species, world), body], axis=-1
    )


def look(fish: Fish, targets: np.ndarray, visible: np.ndarray, species: Species) -> np.ndarray:
    offsets = targets[..., None, :, :] - fish.position[..., :, None, :]
    distance = np.sqrt((offsets**2).sum(axis=-1))
    closeness = np.where(visible, np.maximum(1 - distance / species.vision_range, 0), 0)

    bearing = np.arctan2(offsets[..., 1], offsets[..., 0]) - fish.heading[..., None]
    bearing = np.mod(bearing + np.pi, 2 * np.pi) - np.pi
    sector_angle = species.vision_angle / SECTORS
    sector = np.floor((bearing + species.vision_angle / 2) / sector_angle)

    return np.stack(
        [np.where(sector == i, closeness, 0).max(axis=-1) for i in range(SECTORS)], axis=-1
    )


def feel_walls(fish: Fish, species: Species, world: WorldConfig) -> np.ndarray:
    angle = fish.heading[..., None] + WALL_DIRECTIONS
    direction = np.stack([np.cos(angle), np.sin(angle)], axis=-1)

    tank = np.array([world.width, world.height])
    limit = np.where(direction > 0, tank - species.radius, species.radius)
    gap = np.abs(limit - fish.position[..., None, :])
    approach = np.abs(direction)
    parallel = approach < 1e-9
    distance = np.where(parallel, np.inf, gap / np.where(parallel, 1, approach)).min(axis=-1)

    return np.maximum(1 - distance / species.vision_range, 0)
