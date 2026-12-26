import type { Species, WorldConfig } from "./config";
import { type Fish, type Food, heightAboveFloor, isAlive, isAvailable } from "./world";

export const SECTORS = 5;
const WALL_DIRECTIONS = [-Math.PI / 2, 0, Math.PI / 2];
export const INPUT_COUNT = 3 * SECTORS + WALL_DIRECTIONS.length + 5;

export function sense(
  fish: readonly Fish[],
  food: readonly Food[],
  species: Species,
  world: WorldConfig,
): number[][] {
  const readyFood = food.filter(isAvailable);
  const noThreats = new Array<number>(SECTORS).fill(0);
  return fish.map((self) =>
    assemble(self, fish, look(self, readyFood, species), noThreats, species, world),
  );
}

export function assemble(
  self: Fish,
  group: readonly Fish[],
  seenFood: readonly number[],
  seenThreats: readonly number[],
  species: Species,
  world: WorldConfig,
): number[] {
  return [
    ...seenFood,
    ...seenThreats,
    ...look(
      self,
      group.filter((other) => other !== self && isAlive(other)),
      species,
    ),
    ...feelWalls(self, species, world),
    self.energy / species.max_energy,
    self.speed / species.max_speed,
    heightAboveFloor(self, species, world),
    Math.sin(self.heading),
    Math.cos(self.heading),
  ];
}

export function look(
  self: Fish,
  targets: readonly { x: number; y: number }[],
  species: Species,
): number[] {
  const seen = new Array<number>(SECTORS).fill(0);
  const sectorAngle = species.vision_angle / SECTORS;
  for (const target of targets) {
    const dx = target.x - self.x;
    const dy = target.y - self.y;
    const closeness = Math.max(1 - Math.sqrt(dx * dx + dy * dy) / species.vision_range, 0);
    const bearing = wrapAngle(Math.atan2(dy, dx) - self.heading);
    const sector = Math.floor((bearing + species.vision_angle / 2) / sectorAngle);
    if (sector >= 0 && sector < SECTORS) {
      seen[sector] = Math.max(seen[sector]!, closeness);
    }
  }
  return seen;
}

export function feelWalls(self: Fish, species: Species, world: WorldConfig): number[] {
  return WALL_DIRECTIONS.map((offset) => {
    const angle = self.heading + offset;
    const distance = Math.min(
      wallDistance(self.x, Math.cos(angle), world.width - species.radius, species.radius),
      wallDistance(self.y, Math.sin(angle), world.height - species.radius, species.radius),
    );
    return Math.max(1 - distance / species.vision_range, 0);
  });
}

function wallDistance(position: number, direction: number, far: number, near: number): number {
  if (Math.abs(direction) < 1e-9) return Infinity;
  const limit = direction > 0 ? far : near;
  return Math.abs(limit - position) / Math.abs(direction);
}

function wrapAngle(angle: number): number {
  const turn = 2 * Math.PI;
  return ((((angle + Math.PI) % turn) + turn) % turn) - Math.PI;
}
