import type { BrainShape } from "./sim/brain";
import { FISH_BRAIN } from "./sim/fishBrain";

export interface Champions {
  readonly fitness: readonly number[];
  readonly genomes: readonly (readonly number[])[];
}

export interface Snapshot {
  readonly generation: number;
  readonly species: Readonly<Record<string, Champions>>;
}

export interface Model {
  readonly version: number;
  readonly counts: Readonly<Record<string, number>>;
  readonly brain: BrainShape;
  readonly generations: readonly Snapshot[];
}

const SUPPORTED_VERSION = 2;

export async function loadModel(url: string): Promise<Model> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`could not load ${url}: ${response.status}`);
  return checkModel(await response.json());
}

export function checkModel(model: Model): Model {
  if (model.version !== SUPPORTED_VERSION) {
    throw new Error(`unsupported model version ${model.version}`);
  }
  const { inputs, hidden, outputs } = model.brain;
  if (
    inputs !== FISH_BRAIN.inputs ||
    hidden !== FISH_BRAIN.hidden ||
    outputs !== FISH_BRAIN.outputs
  ) {
    throw new Error(`model brain ${inputs}-${hidden}-${outputs} does not match the simulation`);
  }
  return model;
}

export function populations(snapshot: Snapshot): Record<string, Champions["genomes"]> {
  return Object.fromEntries(
    Object.entries(snapshot.species).map(([name, champions]) => [name, champions.genomes]),
  );
}
