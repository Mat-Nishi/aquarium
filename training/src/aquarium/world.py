from dataclasses import dataclass

import numpy as np

from aquarium.config import Species, WorldConfig


@dataclass(frozen=True)
class Fish:
    position: np.ndarray
    heading: np.ndarray
    speed: np.ndarray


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

    return Fish(position, heading, speed)
