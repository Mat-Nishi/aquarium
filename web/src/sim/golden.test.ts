import { describe, expect, test } from "vitest";
import brainCase from "../../../shared/golden/brain.json";
import runCase from "../../../shared/golden/run.json";
import sensorsCase from "../../../shared/golden/sensors.json";
import stepCase from "../../../shared/golden/step.json";
import { forward } from "./brain";
import { species, worldConfig } from "./config";
import { FISH_BRAIN } from "./fishBrain";
import { sense } from "./sensors";
import { type Fish, type Food, step } from "./world";

const minnow = species.minnow!;

function expectClose(actual: unknown, expected: unknown, tolerance: number, path = "") {
  if (typeof expected === "number") {
    expect(Math.abs((actual as number) - expected), path).toBeLessThanOrEqual(tolerance);
  } else if (Array.isArray(expected)) {
    expect((actual as unknown[]).length, path).toBe(expected.length);
    expected.forEach((value, i) => {
      expectClose((actual as unknown[])[i], value, tolerance, `${path}[${i}]`);
    });
  } else {
    for (const [key, value] of Object.entries(expected as object)) {
      expectClose((actual as Record<string, unknown>)[key], value, tolerance, `${path}.${key}`);
    }
  }
}

const copy = <T>(value: T): T => structuredClone(value);

describe("matches the Python simulation", () => {
  test("brain", () => {
    const outputs = brainCase.genomes.map((genome, i) =>
      forward(FISH_BRAIN, genome, brainCase.inputs[i]!),
    );
    expectClose(outputs, brainCase.outputs, 1e-12);
  });

  test("senses", () => {
    expectClose(
      sense(sensorsCase.fish, sensorsCase.food, minnow, worldConfig),
      sensorsCase.senses,
      1e-9,
    );
  });

  test("one step", () => {
    const fish: Fish[] = copy(stepCase.fish);
    const food: Food[] = copy(stepCase.food);

    const meals = step(fish, food, stepCase.actions, stepCase.spawn_x, minnow, worldConfig);

    expectClose({ fish, food, meals }, stepCase.after, 1e-9);
  });

  test(`${runCase.spawn_x.length} steps with neural network brains`, () => {
    const fish: Fish[] = copy(runCase.fish);
    const food: Food[] = copy(runCase.food);
    const meals = fish.map(() => 0);

    for (const spawnX of runCase.spawn_x) {
      const senses = sense(fish, food, minnow, worldConfig);
      const actions = runCase.genomes.map((genome, i) => forward(FISH_BRAIN, genome, senses[i]!));
      step(fish, food, actions, spawnX, minnow, worldConfig).forEach((eaten, i) => {
        meals[i]! += eaten;
      });
    }

    expectClose({ fish, food, meals }, runCase.after, 1e-6);
  });
});
