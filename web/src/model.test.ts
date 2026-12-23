import { expect, test } from "vitest";
import model from "../public/models/minnow.json";
import { checkModel } from "./model";

test("the bundled model matches the simulation", () => {
  expect(() => checkModel(model)).not.toThrow();
  expect(model.generations[0]!.genomes[0]).toHaveLength(278);
});

test("models from a different format or brain are rejected", () => {
  expect(() => checkModel({ ...model, version: 2 })).toThrow("version");
  expect(() => checkModel({ ...model, brain: { ...model.brain, hidden: 8 } })).toThrow("8");
});
