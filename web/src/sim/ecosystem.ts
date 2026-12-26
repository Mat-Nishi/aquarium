import type { EcosystemRules, Species, WorldConfig } from "./config";
import { SECTORS, assemble, look } from "./sensors";
import {
  type Fish,
  type Food,
  burnEnergy,
  isAlive,
  isAvailable,
  regrow,
  sink,
  swim,
} from "./world";

const FOOD_DIETS = new Set(["food", "sinking_food", "fallen_food"]);
const EMPTY = 1e-9;

type Actions = Readonly<Record<string, readonly (readonly number[])[]>>;
type Rolls = Readonly<Record<string, readonly number[]>>;
type SpeciesTable = Readonly<Record<string, Species>>;

export interface Carcass {
  x: number;
  y: number;
  energy: number;
  age: number;
}

export interface Spawn {
  x: number;
  y: number;
  energy: number;
  sinking: number;
}

export interface EcosystemState {
  fish: Record<string, Fish[]>;
  food: Food[];
  pellets: number[];
  sinking: number[];
  cooldown: Record<string, number[]>;
  carcasses: Record<string, Carcass[]>;
}

export const isPredator = (body: Species): boolean => !FOOD_DIETS.has(body.eats);

export function stepEcosystem(
  state: EcosystemState,
  actions: Actions,
  spawn: readonly Spawn[],
  rolls: Rolls,
  species: SpeciesTable,
  world: WorldConfig,
  rules: EcosystemRules,
): Record<string, number[]> {
  const names = Object.keys(state.fish);
  for (const name of names) {
    const body = species[name]!;
    state.fish[name]!.forEach((one, i) => {
      const wasAlive = isAlive(one);
      swim(one, actions[name]![i]!, body, world);
      burnEnergy(one, body, world);
      const carcass = state.carcasses[name]![i]!;
      if (wasAlive && !isAlive(one)) dropCarcass(carcass, one, body, rules);
      decay(carcass, body, world, rules);
    });
  }
  state.food.forEach((pellet, j) => sink(pellet, world, state.sinking[j]));

  const meals: Record<string, number[]> = {};
  for (const name of [...names].sort()) {
    const body = species[name]!;
    if (isPredator(body)) continue;
    const fish = state.fish[name]!;
    const edible = state.food.map((pellet) => isEdible(pellet, body.eats, world));
    meals[name] = graze(fish, state.food, state.pellets, edible, body, world);
    if (body.eats !== "fallen_food") continue;
    for (const dead of Object.keys(state.carcasses).sort()) {
      scavenge(fish, state.carcasses[dead]!, body, species[dead]!, world).forEach((eaten, i) => {
        meals[name]![i]! += eaten;
      });
    }
  }

  state.food.forEach((pellet, j) => {
    const eaten = isAvailable(pellet) && state.pellets[j]! <= EMPTY;
    if (eaten || pellet.age >= world.food.lifetime) {
      regrow(pellet, spawn[j]!.x, world, spawn[j]!.y);
      state.pellets[j] = spawn[j]!.energy;
      state.sinking[j] = spawn[j]!.sinking;
    }
  });

  for (const name of Object.keys(state.cooldown).sort()) {
    const prey = species[name]!.eats;
    meals[name] = hunt(
      state.fish[name]!,
      state.fish[prey]!,
      state.cooldown[name]!,
      rolls[prey]!,
      species[name]!,
      species[prey]!,
      world,
    );
  }
  return meals;
}

export function graze(
  eaters: Fish[],
  food: readonly Food[],
  pellets: number[],
  edible: readonly boolean[],
  body: Species,
  world: WorldConfig,
): number[] {
  const reach = body.radius + world.food.radius;
  const choice = eaters.map((eater) => {
    if (!isAlive(eater)) return -1;
    return nearest(food, eater, (pellet, j) => edible[j]! && distance(eater, pellet) <= reach);
  });
  const wanted = eaters.map((eater, i) => (choice[i]! >= 0 ? body.max_energy - eater.energy : 0));
  const demand = food.map(() => 0);
  choice.forEach((j, i) => {
    if (j >= 0) demand[j]! += wanted[i]!;
  });
  const share = demand.map((total, j) => (total > 0 ? Math.min(1, pellets[j]! / total) : 0));

  return eaters.map((eater, i) => {
    const j = choice[i]!;
    if (j < 0) return 0;
    const bite = wanted[i]! * share[j]!;
    eater.energy = Math.min(eater.energy + bite, body.max_energy);
    pellets[j]! -= bite;
    return bite / world.food.energy;
  });
}

export function scavenge(
  eaters: Fish[],
  carcasses: Carcass[],
  eater: Species,
  dead: Species,
  world: WorldConfig,
): number[] {
  const meals = eaters.map(() => 0);
  const ready = carcasses.map((carcass) => hasLanded(carcass, dead, world));
  carcasses.forEach((carcass, slot) => {
    if (!ready[slot]) return;
    const i = nearest(eaters, carcass, (one) => isAlive(one));
    if (i < 0 || distance(eaters[i]!, carcass) > eater.radius + dead.radius) return;
    const bite = Math.min(carcass.energy, eater.max_energy - eaters[i]!.energy);
    eaters[i]!.energy += bite;
    meals[i]! += bite / world.food.energy;
    carcass.energy -= bite;
  });
  return meals;
}

export function hunt(
  predators: Fish[],
  prey: Fish[],
  cooldown: number[],
  rolls: readonly number[],
  predatorSpecies: Species,
  preySpecies: Species,
  world: WorldConfig,
): number[] {
  const reach = predatorSpecies.radius + preySpecies.radius;
  const target = predators.map((hunter, p) => {
    if (!isAlive(hunter) || cooldown[p]! > 0) return -1;
    return nearest(prey, hunter, (one) => isAlive(one) && distance(hunter, one) <= reach);
  });
  const attacker = prey.map((one, q) => nearest(predators, one, (_, p) => target[p] === q));
  const caught = prey.map((one, q) => {
    if (attacker[q]! < 0) return false;
    const neighbours = prey.filter(
      (other, k) =>
        k !== q && isAlive(other) && distance(one, other) <= predatorSpecies.confusion_radius,
    ).length;
    return rolls[q]! < 1 / (1 + predatorSpecies.confusion * neighbours);
  });

  const meals = predators.map((_, p) => caught.filter((hit, q) => hit && attacker[q] === p).length);
  predators.forEach((hunter, p) => {
    const attacked = attacker.includes(p);
    cooldown[p] = attacked
      ? predatorSpecies.catch_cooldown
      : Math.max(cooldown[p]! - world.time_step, 0);
    hunter.energy = Math.min(
      hunter.energy + meals[p]! * predatorSpecies.meal_energy,
      predatorSpecies.max_energy,
    );
  });
  prey.forEach((one, q) => {
    if (caught[q]) one.energy = 0;
  });
  return meals;
}

export function senseEcosystem(
  state: EcosystemState,
  species: SpeciesTable,
  world: WorldConfig,
): Record<string, number[][]> {
  const remains = Object.entries(state.carcasses).flatMap(([name, carcasses]) =>
    carcasses.filter((carcass) => hasLanded(carcass, species[name]!, world)),
  );
  const senses: Record<string, number[][]> = {};
  for (const [name, group] of Object.entries(state.fish)) {
    const body = species[name]!;
    let targets: readonly { x: number; y: number }[];
    if (isPredator(body)) {
      targets = state.fish[body.eats]!.filter(isAlive);
    } else {
      targets = state.food.filter((pellet) => isEdible(pellet, body.eats, world));
      if (body.eats === "fallen_food") targets = [...targets, ...remains];
    }
    const hunters = Object.entries(state.fish)
      .filter(([hunter]) => species[hunter]!.eats === name)
      .flatMap(([, fish]) => fish.filter(isAlive));
    senses[name] = group.map((self) =>
      assemble(
        self,
        group,
        look(self, targets, body),
        hunters.length ? look(self, hunters, body) : new Array<number>(SECTORS).fill(0),
        body,
        world,
      ),
    );
  }
  return senses;
}

export function isEdible(pellet: Food, diet: string, world: WorldConfig): boolean {
  if (!isAvailable(pellet)) return false;
  const landed = pellet.y >= world.height - world.food.radius;
  if (diet === "sinking_food") return !landed;
  if (diet === "fallen_food") return landed;
  return true;
}

export function pelletEnergy(uniform: number, world: WorldConfig, rules: EcosystemRules): number {
  const lowest = world.food.energy;
  const scale = rules.pellets.energy_scale;
  const span = rules.pellets.max_energy - lowest;
  return lowest - scale * Math.log(1 - uniform * (1 - Math.exp(-span / scale)));
}

export function pelletSinking(uniform: number, rules: EcosystemRules): number {
  const { slowest_sink, fastest_sink } = rules.pellets;
  return slowest_sink + (fastest_sink - slowest_sink) * Math.sqrt(uniform);
}

function dropCarcass(carcass: Carcass, fish: Fish, body: Species, rules: EcosystemRules): void {
  carcass.x = fish.x;
  carcass.y = fish.y;
  carcass.energy = rules.carcass.energy_per_mass * body.radius ** 3;
  carcass.age = 0;
}

function decay(carcass: Carcass, body: Species, world: WorldConfig, rules: EcosystemRules): void {
  if (carcass.energy > 0) {
    carcass.y = Math.min(
      carcass.y + rules.carcass.sink_speed * world.time_step,
      world.height - body.radius,
    );
    carcass.age += world.time_step;
  }
  if (carcass.age >= rules.carcass.lifetime) carcass.energy = 0;
}

function hasLanded(carcass: Carcass, body: Species, world: WorldConfig): boolean {
  return carcass.energy > 0 && carcass.y >= world.height - body.radius;
}

function nearest<T extends { x: number; y: number }>(
  candidates: readonly T[],
  from: { x: number; y: number },
  allowed: (candidate: T, index: number) => boolean,
): number {
  let best = -1;
  let bestDistance = Infinity;
  candidates.forEach((candidate, index) => {
    if (!allowed(candidate, index)) return;
    const gap = distance(from, candidate);
    if (gap < bestDistance) {
      best = index;
      bestDistance = gap;
    }
  });
  return best;
}

function distance(a: { x: number; y: number }, b: { x: number; y: number }): number {
  return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2);
}
