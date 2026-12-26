import ecosystemJson from "../../../shared/ecosystem.json";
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
  readonly eats: string;
  readonly max_energy: number;
  readonly height_cost: number;
  readonly tilt_cost: number;
  readonly meal_energy: number;
  readonly catch_cooldown: number;
  readonly confusion: number;
  readonly confusion_radius: number;
}

export interface EcosystemRules {
  readonly food_appears: string;
  readonly pellets: {
    readonly count: number;
    readonly max_energy: number;
    readonly energy_scale: number;
    readonly slowest_sink: number;
    readonly fastest_sink: number;
  };
  readonly carcass: {
    readonly energy_per_mass: number;
    readonly sink_speed: number;
    readonly lifetime: number;
  };
}

export const SPECIES_DEFAULTS = {
  eats: "food",
  max_energy: 1,
  height_cost: 0,
  tilt_cost: 0,
  meal_energy: 0,
  catch_cooldown: 0,
  confusion: 0,
  confusion_radius: 0,
} as const;

export const worldConfig: WorldConfig = worldJson;
export const ecosystemRules: EcosystemRules = ecosystemJson;
export const species: Readonly<Record<string, Species>> = Object.fromEntries(
  Object.entries(speciesJson).map(([name, values]) => [name, { ...SPECIES_DEFAULTS, ...values }]),
);
