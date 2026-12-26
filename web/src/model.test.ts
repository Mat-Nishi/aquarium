import { expect, test } from "vitest";
import model from "../public/models/ecosystem.json";
import { species } from "./sim/config";
import { checkModel, populations } from "./model";
import { genomeSize } from "./sim/brain";
import { FISH_BRAIN } from "./sim/fishBrain";

test("the bundled model matches the simulation", () => {
  expect(() => checkModel(model)).not.toThrow();
  const latest = populations(model.generations.at(-1)!);
  for (const [name, count] of Object.entries(model.counts)) {
    expect(species[name]).toBeDefined();
    expect(latest[name]!.length).toBeGreaterThanOrEqual(count);
    expect(latest[name]![0]).toHaveLength(genomeSize(FISH_BRAIN));
  }
});

test("models from a different format or brain are rejected", () => {
  expect(() => checkModel({ ...model, version: 1 })).toThrow("version");
  expect(() => checkModel({ ...model, brain: { ...model.brain, hidden: 8 } })).toThrow("8");
});
