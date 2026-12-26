import { expect, test } from "vitest";
import { genomeSize } from "./brain";
import { ecosystemRules, species, worldConfig } from "./config";
import { EcosystemTank, type Populations, RESPAWN_DELAY, type Random } from "./ecosystemTank";
import { FISH_BRAIN } from "./fishBrain";

function seeded(seed: number): Random {
  return () => {
    seed = (seed * 1664525 + 1013904223) % 2 ** 32;
    return seed / 2 ** 32;
  };
}

const counts = { minnow: 4, barracuda: 2, catfish: 2 };
const brains = [0.5, -0.5].map((value) => new Array<number>(genomeSize(FISH_BRAIN)).fill(value));
const populations: Populations = { minnow: brains, barracuda: brains, catfish: brains };

const newTank = (seed: number) =>
  new EcosystemTank(species, worldConfig, ecosystemRules, counts, populations, seeded(seed));

test("a new tank is stocked with every species and shareable food", () => {
  const tank = newTank(1);

  for (const [name, count] of Object.entries(counts)) {
    expect(tank.state.fish[name]).toHaveLength(count);
    expect(tank.state.carcasses[name]).toHaveLength(count);
    for (const fish of tank.state.fish[name]!) expect(fish.energy).toBe(species[name]!.max_energy);
  }
  expect(tank.state.cooldown).toEqual({ barracuda: [0, 0] });
  expect(tank.state.food).toHaveLength(ecosystemRules.pellets.count);
  for (const energy of tank.state.pellets) {
    expect(energy).toBeGreaterThanOrEqual(worldConfig.food.energy);
    expect(energy).toBeLessThanOrEqual(ecosystemRules.pellets.max_energy);
  }
  expect(tank.state.sinking).toHaveLength(ecosystemRules.pellets.count);
  for (const speed of tank.state.sinking) {
    expect(speed).toBeGreaterThanOrEqual(ecosystemRules.pellets.slowest_sink);
    expect(speed).toBeLessThanOrEqual(ecosystemRules.pellets.fastest_sink);
  }
});

test("advancing remembers the previous poses for smooth drawing", () => {
  const tank = newTank(2);
  const before = tank.state.fish.barracuda!.map((fish) => fish.x);

  tank.advance();

  expect(tank.previous.barracuda!.map((pose) => pose.x)).toEqual(before);
});

test("dead fish are replaced after a delay", () => {
  const tank = newTank(3);
  tank.state.fish.catfish![0]!.energy = 0;
  const steps = Math.round(RESPAWN_DELAY / worldConfig.time_step);

  for (let i = 0; i < steps - 1; i++) tank.advance();
  expect(tank.state.fish.catfish![0]!.energy).toBe(0);

  tank.advance();
  expect(tank.state.fish.catfish![0]!.energy).toBe(species.catfish!.max_energy);
});

test("restocking replaces every fish and resets the counts", () => {
  const tank = newTank(4);
  tank.meals.minnow = 7;
  const old = tank.state.fish.minnow!;

  tank.restock(populations);

  expect(tank.state.fish.minnow!.every((fish) => !old.includes(fish))).toBe(true);
  expect(tank.meals).toEqual({ minnow: 0, barracuda: 0, catfish: 0 });
  expect(tank.alive("minnow")).toBe(4);
});
