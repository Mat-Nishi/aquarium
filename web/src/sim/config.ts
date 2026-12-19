import world from "../../../shared/world.json";

/** Tank dimensions, in world units. */
export interface WorldConfig {
  readonly width: number;
  readonly height: number;
}

export const worldConfig: WorldConfig = world;
