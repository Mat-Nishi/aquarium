import { expect, test } from "vitest";
import { species, worldConfig } from "./config";
import { genomeSize } from "./brain";
import { FISH_BRAIN } from "./fishBrain";
import { RESPAWN_DELAY, type Random, Tank } from "./tank";

const minnow = species.minnow!;

function seeded(seed: number): Random {
  return () => {
    seed = (seed * 1664525 + 1013904223) % 2 ** 32;
    return seed / 2 ** 32;
  };
}

const population = [0.5, -0.5].map((value) =>
  new Array<number>(genomeSize(FISH_BRAIN)).fill(value),
);

test("a new tank is stocked with fish and food", () => {
  const tank = new Tank(minnow, worldConfig, population, 10, seeded(1));

  expect(tank.fish).toHaveLength(10);
  expect(tank.food).toHaveLength(worldConfig.food.count);
  for (const fish of tank.fish) {
    expect(fish.x).toBeGreaterThanOrEqual(minnow.radius);
    expect(fish.x).toBeLessThanOrEqual(worldConfig.width - minnow.radius);
    expect(fish.energy).toBe(1);
  }
});

test("advancing remembers the previous pose for smooth drawing", () => {
  const tank = new Tank(minnow, worldConfig, population, 3, seeded(2));
  const before = tank.fish.map((fish) => fish.x);

  tank.advance();

  expect(tank.previous.map((pose) => pose.x)).toEqual(before);
});

test("dead fish are replaced after a delay", () => {
  const tank = new Tank(minnow, worldConfig, population, 3, seeded(3));
  tank.fish[0]!.energy = 0;
  const steps = Math.round(RESPAWN_DELAY / worldConfig.time_step);

  for (let i = 0; i < steps - 1; i++) tank.advance();
  expect(tank.fish[0]!.energy).toBe(0);

  tank.advance();
  expect(tank.fish[0]!.energy).toBe(1);
});

test("restocking replaces every fish and resets the meal count", () => {
  const tank = new Tank(minnow, worldConfig, population, 4, seeded(4));
  tank.meals = 7;
  const old = tank.fish;

  tank.restock(population.slice(0, 1));

  expect(tank.fish.every((fish) => !old.includes(fish))).toBe(true);
  expect(tank.meals).toBe(0);
});
