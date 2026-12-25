import { expect, test } from "vitest";
import { SPECIES_DEFAULTS, type Species, type WorldConfig } from "./config";
import { feelWalls } from "./sensors";
import { type Fish, type Food, eat, limitPitch, step, swim } from "./world";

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

const level: Species = { ...species, max_pitch: 0.35 };

test("fish without a tilt limit can point anywhere", () => {
  for (const heading of [0, 1.5, 3, -1.5, 7]) expect(limitPitch(heading, species)).toBe(heading);
});

test("turning past the tilt limit turns the fish around", () => {
  const turned = limitPitch(-0.45, level);

  expect(Math.cos(turned)).toBeLessThan(0);
  expect(Math.sin(turned)).toBeCloseTo(-Math.sin(0.35), 12);
});

test("a level fish never points steeper than its limit", () => {
  const fish = fishAt(500, 250, 1.4);
  for (let i = 0; i < 200; i++) {
    swim(fish, [Math.sin(i), 0.5], level, world);
    const pitch = Math.atan2(Math.sin(fish.heading), Math.abs(Math.cos(fish.heading)));
    expect(Math.abs(pitch)).toBeLessThanOrEqual(0.35 + 1e-12);
  }
});
