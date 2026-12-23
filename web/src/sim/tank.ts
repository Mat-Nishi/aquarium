import { forward } from "./brain";
import type { Species, WorldConfig } from "./config";
import { FISH_BRAIN } from "./fishBrain";
import { sense } from "./sensors";
import { type Fish, type Food, isAlive, step } from "./world";

export type Random = () => number;
type Genomes = readonly (readonly number[])[];

export const RESPAWN_DELAY = 3;

export interface Pose {
  x: number;
  y: number;
  heading: number;
}

export class Tank {
  fish: Fish[] = [];
  food: Food[];
  previous: Pose[] = [];
  meals = 0;
  private brains: (readonly number[])[] = [];
  private stepsDead: number[] = [];

  constructor(
    readonly species: Species,
    readonly world: WorldConfig,
    private population: Genomes,
    readonly fishCount: number,
    private readonly random: Random = Math.random,
  ) {
    this.food = Array.from({ length: world.food.count }, () => this.newFood());
    this.restock(population);
  }

  restock(population: Genomes): void {
    this.population = population;
    this.fish = Array.from({ length: this.fishCount }, () => this.newFish());
    this.brains = this.fish.map(() => this.pickBrain());
    this.stepsDead = this.fish.map(() => 0);
    this.previous = this.fish.map(pose);
    this.meals = 0;
  }

  advance(): void {
    this.previous = this.fish.map(pose);
    const senses = sense(this.fish, this.food, this.species, this.world);
    const actions = this.brains.map((brain, i) => forward(FISH_BRAIN, brain, senses[i]!));
    const spawnX = this.food.map(() => this.spawnX());
    const meals = step(this.fish, this.food, actions, spawnX, this.species, this.world);
    this.meals += meals.reduce((total, eaten) => total + eaten, 0);
    this.replaceDeadFish();
  }

  private replaceDeadFish(): void {
    this.fish.forEach((one, i) => {
      if (isAlive(one)) return;
      this.stepsDead[i]! += 1;
      if (this.stepsDead[i]! >= Math.round(RESPAWN_DELAY / this.world.time_step)) {
        this.fish[i] = this.newFish();
        this.brains[i] = this.pickBrain();
        this.stepsDead[i] = 0;
        this.previous[i] = pose(this.fish[i]);
      }
    });
  }

  private newFish(): Fish {
    const { radius } = this.species;
    return {
      x: this.between(radius, this.world.width - radius),
      y: this.between(radius, this.world.height - radius),
      heading: this.between(0, 2 * Math.PI),
      speed: 0,
      energy: 1,
    };
  }

  private newFood(): Food {
    const { food, height } = this.world;
    const age = this.between(-food.regrow_time, food.lifetime);
    const y = Math.min(Math.max(age * food.sink_speed, 0), height - food.radius);
    return { x: this.spawnX(), y, age };
  }

  private spawnX(): number {
    return this.between(this.world.food.radius, this.world.width - this.world.food.radius);
  }

  private pickBrain(): readonly number[] {
    return this.population[Math.floor(this.random() * this.population.length)]!;
  }

  private between(low: number, high: number): number {
    return low + this.random() * (high - low);
  }
}

function pose(fish: Fish): Pose {
  return { x: fish.x, y: fish.y, heading: fish.heading };
}
