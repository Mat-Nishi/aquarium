import { expect, test } from "vitest";
import { type EcosystemRules, SPECIES_DEFAULTS, type Species, type WorldConfig } from "./config";
import {
  type Carcass,
  type EcosystemState,
  hunt,
  pelletSinking,
  scavenge,
  stepEcosystem,
} from "./ecosystem";
import type { Fish } from "./world";

const world: WorldConfig = {
  width: 1000,
  height: 500,
  time_step: 0.25,
  food: { count: 1, radius: 3, energy: 0.25, sink_speed: 20, lifetime: 30, regrow_time: 5 },
};
const rules: EcosystemRules = {
  food_appears: "anywhere",
  pellets: { count: 1, max_energy: 5, energy_scale: 2.9, slowest_sink: 15, fastest_sink: 30 },
  carcass: { energy_per_mass: 0.001, sink_speed: 30, lifetime: 60 },
};
const body = {
  ...SPECIES_DEFAULTS,
  max_speed: 100,
  turn_rate: 4,
  drag: 2,
  resting_cost: 0.01,
  swimming_cost: 0.02,
  vision_angle: 5,
  vision_range: 200,
};
const minnow: Species = { ...body, radius: 8, eats: "sinking_food" };
const catfish: Species = { ...body, radius: 12, eats: "fallen_food" };
const barracuda: Species = {
  ...body,
  radius: 16,
  eats: "minnow",
  max_energy: 3,
  meal_energy: 0.5,
  catch_cooldown: 1,
  confusion: 1.5,
  confusion_radius: 60,
};
const species = { minnow, catfish, barracuda };

const fishAt = (x: number, y: number, energy = 0.5): Fish => ({
  x,
  y,
  heading: 0,
  speed: 0,
  energy,
});

test("a barracuda attacks only the nearest minnow it touches", () => {
  const minnows = [fishAt(510, 300), fishAt(492, 300), fishAt(500, 315)];
  const cooldown = [0];

  const meals = hunt([fishAt(500, 300)], minnows, cooldown, [0, 0, 0], barracuda, minnow, world);

  expect(meals).toEqual([1]);
  expect(minnows.map((one) => one.energy > 0)).toEqual([true, false, true]);
  expect(cooldown).toEqual([1]);
});

test("only the nearer barracuda attacks a shared minnow", () => {
  const cooldown = [0, 0];

  const meals = hunt(
    [fishAt(500, 300), fishAt(520, 300)],
    [fishAt(505, 300)],
    cooldown,
    [0],
    barracuda,
    minnow,
    world,
  );

  expect(meals).toEqual([1, 0]);
  expect(cooldown).toEqual([1, 0]);
});

test("dead minnows do not confuse a barracuda", () => {
  const minnows = [fishAt(510, 300), fishAt(520, 300, 0)];

  const meals = hunt([fishAt(500, 300)], minnows, [0], [0.99, 0], barracuda, minnow, world);

  expect(meals).toEqual([1]);
});

test("a scavenger with a large tank eats past 1", () => {
  const glutton: Species = { ...catfish, max_energy: 3 };
  const eaters = [fishAt(500, 492, 0.5)];
  const carcass: Carcass = { x: 505, y: 492, energy: 4, age: 1 };

  scavenge(eaters, [carcass], glutton, minnow, world);

  expect(eaters[0]!.energy).toBeCloseTo(3);
  expect(carcass.energy).toBeCloseTo(1.5);
});

test("a carcass rots exactly at the end of its lifetime", () => {
  const state: EcosystemState = {
    fish: { minnow: [fishAt(100, 100, 0)], catfish: [fishAt(900, 100)] },
    food: [{ x: 50, y: 50, age: 1 }],
    pellets: [1],
    sinking: [20],
    cooldown: {},
    carcasses: {
      minnow: [{ x: 300, y: world.height - minnow.radius, energy: 0.5, age: 59.75 }],
      catfish: [{ x: 0, y: 0, energy: 0, age: 0 }],
    },
  };
  const still = { minnow: [[0, -1]], catfish: [[0, -1]] };

  stepEcosystem(state, still, [{ x: 0, y: 0, energy: 1, sinking: 20 }], {}, species, world, rules);

  expect(state.carcasses.minnow![0]!.energy).toBe(0);
});

test("pellets sink faster more often than slower", () => {
  expect([0, 0.25, 1].map((u) => pelletSinking(u, rules))).toEqual([15, 22.5, 30]);
});
