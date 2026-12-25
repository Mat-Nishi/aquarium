import type { Species, WorldConfig } from "./config";

export interface Fish {
  x: number;
  y: number;
  heading: number;
  speed: number;
  energy: number;
}

export interface Food {
  x: number;
  y: number;
  age: number;
}

export const isAlive = (fish: Fish): boolean => fish.energy > 0;
export const isAvailable = (food: Food): boolean => food.age >= 0;

export function step(
  fish: Fish[],
  food: Food[],
  actions: readonly (readonly number[])[],
  spawnX: readonly number[],
  species: Species,
  world: WorldConfig,
): number[] {
  fish.forEach((one, i) => {
    swim(one, actions[i]!, species, world);
    burnEnergy(one, species, world);
  });
  food.forEach((pellet) => sink(pellet, world));
  const { meals, eaten } = eat(fish, food, species, world);
  food.forEach((pellet, j) => {
    if (eaten[j] || pellet.age >= world.food.lifetime) {
      regrow(pellet, spawnX[j]!, world);
    }
  });
  return meals;
}

export function swim(
  fish: Fish,
  action: readonly number[],
  species: Species,
  world: WorldConfig,
): void {
  if (!isAlive(fish)) {
    fish.speed = 0;
    return;
  }
  const [turn, thrust] = action as [number, number];
  const throttle = (thrust + 1) / 2;
  fish.heading = limitPitch(fish.heading + turn * species.turn_rate * world.time_step, species);
  fish.speed += (throttle * species.max_speed - fish.speed) * species.drag * world.time_step;
  fish.x = clamp(
    fish.x + Math.cos(fish.heading) * fish.speed * world.time_step,
    species.radius,
    world.width - species.radius,
  );
  fish.y = clamp(
    fish.y + Math.sin(fish.heading) * fish.speed * world.time_step,
    species.radius,
    world.height - species.radius,
  );
}

export function burnEnergy(fish: Fish, species: Species, world: WorldConfig): void {
  const effort = (fish.speed / species.max_speed) ** 2;
  const cost = (species.resting_cost + species.swimming_cost * effort) * world.time_step;
  fish.energy = Math.max(fish.energy - cost, 0);
}

export function sink(food: Food, world: WorldConfig): void {
  if (isAvailable(food)) {
    food.y = Math.min(
      food.y + world.food.sink_speed * world.time_step,
      world.height - world.food.radius,
    );
  }
  food.age += world.time_step;
}

export function eat(
  fish: Fish[],
  food: readonly Food[],
  species: Species,
  world: WorldConfig,
): { meals: number[]; eaten: boolean[] } {
  const meals = fish.map(() => 0);
  const eaten = food.map((pellet) => {
    if (!isAvailable(pellet)) return false;
    let nearest = -1;
    let nearestDistance = Infinity;
    fish.forEach((one, i) => {
      const distance = Math.sqrt((one.x - pellet.x) ** 2 + (one.y - pellet.y) ** 2);
      if (isAlive(one) && distance < nearestDistance) {
        nearest = i;
        nearestDistance = distance;
      }
    });
    if (nearest < 0 || nearestDistance > species.radius + world.food.radius) return false;
    meals[nearest]! += 1;
    return true;
  });
  fish.forEach((one, i) => {
    one.energy = Math.min(one.energy + meals[i]! * world.food.energy, species.max_energy);
  });
  return { meals, eaten };
}

export function regrow(food: Food, spawnX: number, world: WorldConfig, spawnY = 0): void {
  food.x = spawnX;
  food.y = spawnY;
  food.age = -world.food.regrow_time;
}

export function limitPitch(heading: number, species: Species): number {
  if (species.max_pitch >= Math.PI / 2) return heading;
  let facingRight = Math.cos(heading) >= 0;
  let pitch = Math.atan2(Math.sin(heading), Math.abs(Math.cos(heading)));
  if (Math.abs(pitch) > species.max_pitch) facingRight = !facingRight;
  pitch = clamp(pitch, -species.max_pitch, species.max_pitch);
  return facingRight ? pitch : Math.PI - pitch;
}

function clamp(value: number, low: number, high: number): number {
  return Math.min(Math.max(value, low), high);
}
