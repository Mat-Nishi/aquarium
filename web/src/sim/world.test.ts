import { expect, test } from "vitest";
import { SPECIES_DEFAULTS, type Species, type WorldConfig } from "./config";
import { feelWalls } from "./sensors";
import { type Fish, type Food, burnEnergy, eat, step } from "./world";

const world: WorldConfig = {
  width: 1000,
  height: 500,
  time_step: 0.25,
  food: { count: 2, radius: 3, energy: 0.25, sink_speed: 20, lifetime: 30, regrow_time: 5 },
};
const species: Species = {
  radius: 10,
  max_speed: 100,
  turn_rate: 4,
  drag: 2,
  resting_cost: 0.02,
  swimming_cost: 0.04,
  vision_angle: 5,
  vision_range: 200,
  ...SPECIES_DEFAULTS,
};

const fishAt = (x: number, y: number, heading = 0): Fish => ({
  x,
  y,
  heading,
  speed: 0,
  energy: 0.5,
});

test("a tie goes to the first fish, as in NumPy's argmin", () => {
  const fish = [fishAt(10, 490), fishAt(10, 490)];
  const food: Food[] = [{ x: 10, y: 490, age: 1 }];

  expect(eat(fish, food, species, world).meals).toEqual([1, 0]);
});

test("food expires when its age reaches the lifetime exactly", () => {
  const food: Food[] = [
    { x: 800, y: 497, age: 29.75 },
    { x: 900, y: 497, age: 29.5 },
  ];

  step([fishAt(100, 100)], food, [[0, -1]], [400, 600], species, world);

  expect(food.map((pellet) => pellet.age)).toEqual([-5, 29.75]);
});

test("a wall alongside the fish is not felt ahead", () => {
  expect(feelWalls(fishAt(10, 10), species, world)).toEqual([1, 0, 0]);
});

const dweller: Species = { ...species, height_cost: 0.06, tilt_cost: 0.03 };
const floor = world.height - dweller.radius;

function costAt(body: Species, y: number, heading = 0): number {
  const fish = { ...fishAt(500, y, heading), energy: 1 };
  burnEnergy(fish, body, world);
  return (1 - fish.energy) / world.time_step;
}

test("height costs nothing on the floor and most at the top", () => {
  expect(costAt(dweller, floor)).toBeCloseTo(dweller.resting_cost, 12);
  expect(costAt(dweller, dweller.radius)).toBeCloseTo(dweller.resting_cost + 0.06, 12);
  expect(costAt(dweller, (floor + dweller.radius) / 2)).toBeCloseTo(
    dweller.resting_cost + 0.015,
    12,
  );
});

test("facing up or down costs more than swimming level", () => {
  expect(costAt(dweller, floor, Math.PI)).toBeCloseTo(dweller.resting_cost, 12);
  expect(costAt(dweller, floor, Math.PI / 2)).toBeCloseTo(dweller.resting_cost + 0.03, 12);
});

test("species without these costs pay the same everywhere", () => {
  expect(costAt(species, species.radius, Math.PI / 2)).toBeCloseTo(species.resting_cost, 12);
});
