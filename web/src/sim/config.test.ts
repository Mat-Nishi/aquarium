import { expect, test } from "vitest";
import { species, worldConfig } from "./config";

test("shared config loads", () => {
  expect(worldConfig.width).toBeGreaterThan(0);
  expect(worldConfig.food.count).toBeGreaterThan(0);
  expect(species.minnow?.max_speed).toBeGreaterThan(0);
});
