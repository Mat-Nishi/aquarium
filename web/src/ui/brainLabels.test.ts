import { expect, test } from "vitest";
import { INPUT_COUNT } from "../sim/sensors";
import { describeOutputs, INPUT_GROUPS } from "./brainLabels";

test("every brain input has a label", () => {
  const labels = INPUT_GROUPS.flatMap((group) => group.labels);
  expect(labels).toHaveLength(INPUT_COUNT);
});

test("outputs read as a direction and a throttle", () => {
  expect(describeOutputs([0.5, 1])).toEqual(["right 0.50", "100%"]);
  expect(describeOutputs([-0.25, -1])).toEqual(["left 0.25", "0%"]);
  expect(describeOutputs([0.01, 0])).toEqual(["straight", "50%"]);
});
