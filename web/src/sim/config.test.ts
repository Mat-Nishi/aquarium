import { expect, test } from "vitest";
import { worldConfig } from "./config";

test("shared world config loads", () => {
  expect(worldConfig.width).toBeGreaterThan(0);
  expect(worldConfig.height).toBeGreaterThan(0);
});
