import speciesJson from "../../../shared/species.json";
import worldJson from "../../../shared/world.json";

export interface FoodConfig {
  readonly count: number;
  readonly radius: number;
  readonly energy: number;
  readonly sink_speed: number;
  readonly lifetime: number;
  readonly regrow_time: number;
}

export interface WorldConfig {
  readonly width: number;
  readonly height: number;
  readonly time_step: number;
  readonly food: FoodConfig;
}

export interface Species {
  readonly radius: number;
  readonly max_speed: number;
  readonly turn_rate: number;
  readonly drag: number;
  readonly resting_cost: number;
  readonly swimming_cost: number;
  readonly vision_angle: number;
  readonly vision_range: number;
}

export const worldConfig: WorldConfig = worldJson;
export const species: Readonly<Record<string, Species>> = speciesJson;
