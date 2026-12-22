import { expect, test } from "vitest";
import { forward, genomeSize } from "./brain";

const tiny = { inputs: 2, hidden: 2, outputs: 1 };

test("genome size counts weights and biases", () => {
  expect(genomeSize({ inputs: 20, hidden: 12, outputs: 2 })).toBe(278);
});

test("forward matches the hand-worked example", () => {
  const genome = [
    ...[1, -1], // weights into hidden neuron 1
    ...[0.5, 0.5], // weights into hidden neuron 2
    ...[0, 0.25], // hidden biases
    ...[1, -1], // weights into the output neuron
    0.1, // output bias
  ];

  expect(forward(tiny, genome, [1, 0.5])[0]).toBeCloseTo(-0.1969, 4);
});

test("wrong genome sizes are rejected", () => {
  expect(() => forward(tiny, [0, 0], [1, 0.5])).toThrow("genes");
});
