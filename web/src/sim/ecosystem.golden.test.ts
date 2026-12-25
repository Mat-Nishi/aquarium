import { describe, expect, test } from "vitest";
import runCase from "../../../shared/golden/ecosystem_run.json";
import stepCase from "../../../shared/golden/ecosystem_step.json";
import { forward } from "./brain";
import { ecosystemRules, species, worldConfig } from "./config";
import { type EcosystemState, senseEcosystem, stepEcosystem } from "./ecosystem";
import { FISH_BRAIN } from "./fishBrain";
import { expectClose } from "./expectClose";

const copy = <T>(value: T): T => structuredClone(value);

describe("matches the Python ecosystem", () => {
  test("senses", () => {
    expectClose(senseEcosystem(copy(stepCase.tank), species, worldConfig), stepCase.senses, 1e-9);
  });

  test("one step with every rule in play", () => {
    const state: EcosystemState = copy(stepCase.tank);

    const meals = stepEcosystem(
      state,
      stepCase.actions,
      stepCase.spawn,
      stepCase.rolls,
      species,
      worldConfig,
      ecosystemRules,
    );

    expectClose({ tank: state, meals }, stepCase.after, 1e-9);
  });

  test(`${runCase.spawns.length} steps with neural network brains`, () => {
    const state: EcosystemState = copy(runCase.tank);
    const genomes: Record<string, number[][]> = runCase.genomes;
    const meals: Record<string, number[]> = {};

    runCase.spawns.forEach((spawn, step) => {
      const senses = senseEcosystem(state, species, worldConfig);
      const actions = Object.fromEntries(
        Object.entries(genomes).map(([name, group]) => [
          name,
          group.map((genome, i) => forward(FISH_BRAIN, genome, senses[name]![i]!)),
        ]),
      );
      const eaten = stepEcosystem(
        state,
        actions,
        spawn,
        runCase.rolls[step]!,
        species,
        worldConfig,
        ecosystemRules,
      );
      for (const [name, values] of Object.entries(eaten)) {
        meals[name] = values.map((value, i) => (meals[name]?.[i] ?? 0) + value);
      }
    });

    expect(Object.keys(meals).sort()).toEqual(Object.keys(runCase.after.meals).sort());
    expectClose({ tank: state, meals }, runCase.after, 1e-6);
  });
});
