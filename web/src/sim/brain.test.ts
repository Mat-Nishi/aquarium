import { expect, test } from "vitest";
import { forward, genomeSize, inputWeight, outputWeight, think } from "./brain";

const tiny = { inputs: 2, hidden: 2, outputs: 1 };

test("genome size counts weights and biases", () => {
  expect(genomeSize({ inputs: 20, hidden: 12, outputs: 2 })).toBe(278);
});

const genome = [
  ...[1, -1], // weights into hidden neuron 1
  ...[0.5, 0.5], // weights into hidden neuron 2
  ...[0, 0.25], // hidden biases
  ...[1, -1], // weights into the output neuron
  0.1, // output bias
];

test("forward matches the hand-worked example", () => {
  expect(forward(tiny, genome, [1, 0.5])[0]).toBeCloseTo(-0.1969, 4);
});

test("wrong genome sizes are rejected", () => {
  expect(() => forward(tiny, [0, 0], [1, 0.5])).toThrow("genes");
});

test("thinking exposes the hidden neurons behind the output", () => {
  const thought = think(tiny, genome, [1, 0.5]);

  expect(thought.hidden[0]).toBeCloseTo(Math.tanh(0.5));
  expect(thought.hidden[1]).toBeCloseTo(Math.tanh(1));
  expect(thought.outputs).toEqual(forward(tiny, genome, [1, 0.5]));
});

test("weights are found by neuron and input", () => {
  expect(inputWeight(tiny, genome, 0, 1)).toBe(-1);
  expect(inputWeight(tiny, genome, 1, 0)).toBe(0.5);
  expect(outputWeight(tiny, genome, 0, 1)).toBe(-1);
});
