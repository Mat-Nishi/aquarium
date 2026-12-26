import { forward } from "./brain";
import type { EcosystemRules, Species, WorldConfig } from "./config";
import {
  type EcosystemState,
  type Spawn,
  isPredator,
  pelletEnergy,
  pelletSinking,
  senseEcosystem,
  stepEcosystem,
} from "./ecosystem";
import { FISH_BRAIN } from "./fishBrain";
import { type Fish, isAlive } from "./world";

export type Random = () => number;
export type Populations = Readonly<Record<string, readonly (readonly number[])[]>>;

export const RESPAWN_DELAY = 3;

export interface Pose {
  x: number;
  y: number;
  heading: number;
}

export class EcosystemTank {
  state: EcosystemState;
  previous: Record<string, Pose[]> = {};
  meals: Record<string, number> = {};
  senses: Record<string, number[][]> = {};
  private brains: Record<string, (readonly number[])[]> = {};
  private stepsDead: Record<string, number[]> = {};

  constructor(
    readonly species: Readonly<Record<string, Species>>,
    readonly world: WorldConfig,
    readonly rules: EcosystemRules,
    readonly counts: Readonly<Record<string, number>>,
    private populations: Populations,
    private readonly random: Random = Math.random,
  ) {
    const names = Object.keys(counts);
    this.state = {
      fish: {},
      food: [],
      pellets: [],
      sinking: [],
      cooldown: {},
      carcasses: Object.fromEntries(
        names.map((name) => [
          name,
          Array.from({ length: counts[name]! }, () => ({ x: 0, y: 0, energy: 0, age: 0 })),
        ]),
      ),
    };
    for (let j = 0; j < rules.pellets.count; j++) {
      const { food } = world;
      const spawn = this.spawn();
      this.state.food.push({
        x: spawn.x,
        y: spawn.y,
        age: this.between(-food.regrow_time, food.lifetime),
      });
      this.state.pellets.push(spawn.energy);
      this.state.sinking.push(spawn.sinking);
    }
    this.restock(populations);
  }

  restock(populations: Populations): void {
    this.populations = populations;
    for (const [name, count] of Object.entries(this.counts)) {
      this.state.fish[name] = Array.from({ length: count }, () => this.newFish(name));
      this.brains[name] = this.state.fish[name].map(() => this.pickBrain(name));
      this.stepsDead[name] = this.state.fish[name].map(() => 0);
      this.meals[name] = 0;
      if (isPredator(this.species[name]!)) {
        this.state.cooldown[name] = this.state.fish[name].map(() => 0);
      }
    }
    this.rememberPoses();
  }

  advance(): void {
    this.rememberPoses();
    const senses = (this.senses = senseEcosystem(this.state, this.species, this.world));
    const actions = Object.fromEntries(
      Object.entries(this.brains).map(([name, brains]) => [
        name,
        brains.map((brain, i) => forward(FISH_BRAIN, brain, senses[name]![i]!)),
      ]),
    );
    const spawn = this.state.food.map(() => this.spawn());
    const rolls = Object.fromEntries(
      Object.keys(this.state.cooldown).map((name) => {
        const prey = this.species[name]!.eats;
        return [prey, this.state.fish[prey]!.map(() => this.random())];
      }),
    );
    const eaten = stepEcosystem(
      this.state,
      actions,
      spawn,
      rolls,
      this.species,
      this.world,
      this.rules,
    );
    for (const [name, values] of Object.entries(eaten)) {
      this.meals[name]! += values.reduce((total, value) => total + value, 0);
    }
    this.replaceDeadFish();
  }

  brainOf(name: string, index: number): readonly number[] {
    return this.brains[name]![index]!;
  }

  alive(name: string): number {
    return this.state.fish[name]!.filter(isAlive).length;
  }

  private replaceDeadFish(): void {
    const delay = Math.round(RESPAWN_DELAY / this.world.time_step);
    for (const [name, fish] of Object.entries(this.state.fish)) {
      fish.forEach((one, i) => {
        if (isAlive(one)) return;
        this.stepsDead[name]![i]! += 1;
        if (this.stepsDead[name]![i]! < delay) return;
        fish[i] = this.newFish(name);
        this.brains[name]![i] = this.pickBrain(name);
        this.stepsDead[name]![i] = 0;
        this.previous[name]![i] = pose(fish[i]);
      });
    }
  }

  private rememberPoses(): void {
    this.previous = Object.fromEntries(
      Object.entries(this.state.fish).map(([name, fish]) => [name, fish.map(pose)]),
    );
  }

  private newFish(name: string): Fish {
    const { radius, max_energy } = this.species[name]!;
    return {
      x: this.between(radius, this.world.width - radius),
      y: this.between(radius, this.world.height - radius),
      heading: this.between(0, 2 * Math.PI),
      speed: 0,
      energy: max_energy,
    };
  }

  private spawn(): Spawn {
    const { width, height, food } = this.world;
    const anywhere = this.rules.food_appears === "anywhere";
    return {
      x: this.between(food.radius, width - food.radius),
      y: anywhere ? this.between(food.radius, height - food.radius) : 0,
      energy: pelletEnergy(this.random(), this.world, this.rules),
      sinking: pelletSinking(this.random(), this.rules),
    };
  }

  private pickBrain(name: string): readonly number[] {
    const population = this.populations[name]!;
    return population[Math.floor(this.random() * population.length)]!;
  }

  private between(low: number, high: number): number {
    return low + this.random() * (high - low);
  }
}

function pose(fish: Fish): Pose {
  return { x: fish.x, y: fish.y, heading: fish.heading };
}
