import world from "../../../shared/world.json";

export interface WorldConfig {
  readonly width: number;
  readonly height: number;
}

export const worldConfig: WorldConfig = world;
