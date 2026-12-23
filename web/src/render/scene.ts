import { Container, Graphics } from "pixi.js";
import type { WorldConfig } from "../sim/config";
import type { Tank } from "../sim/tank";
import { isAlive, isAvailable } from "../sim/world";

const WATER = 0x0b4f71;
const FLOOR = 0x5c4a32;
const MINNOW = 0xc9dde8;
const EYE = 0x10202a;
const FOOD = 0xe8b04a;

export class Scene {
  readonly root = new Container();
  private readonly fish: Graphics[];
  private readonly food = new Graphics();

  constructor(
    private readonly tank: Tank,
    world: WorldConfig,
  ) {
    const water = new Graphics()
      .rect(0, 0, world.width, world.height)
      .fill(WATER)
      .rect(0, world.height - 12, world.width, 12)
      .fill(FLOOR);
    this.fish = tank.fish.map(() => drawFish(tank.species.radius));
    this.root.addChild(water, this.food, ...this.fish);
  }

  update(blend: number): void {
    this.tank.fish.forEach((fish, i) => {
      const sprite = this.fish[i]!;
      const before = this.tank.previous[i]!;
      const heading = mix(before.heading, fish.heading, blend);
      sprite.visible = isAlive(fish);
      sprite.position.set(mix(before.x, fish.x, blend), mix(before.y, fish.y, blend));
      sprite.rotation = heading;
      sprite.scale.y = Math.cos(heading) < 0 ? -1 : 1;
    });

    const radius = this.tank.world.food.radius;
    this.food.clear();
    for (const pellet of this.tank.food) {
      if (isAvailable(pellet)) this.food.circle(pellet.x, pellet.y, radius);
    }
    this.food.fill(FOOD);
  }

  fit(width: number, height: number, world: WorldConfig): void {
    const scale = Math.min(width / world.width, height / world.height);
    this.root.scale.set(scale);
    this.root.position.set((width - world.width * scale) / 2, (height - world.height * scale) / 2);
  }
}

function drawFish(radius: number): Graphics {
  return new Graphics()
    .poly([-radius * 1.2, 0, -radius * 2.3, -radius * 0.8, -radius * 2.3, radius * 0.8])
    .fill(MINNOW)
    .ellipse(0, 0, radius * 1.6, radius * 0.75)
    .fill(MINNOW)
    .circle(radius * 0.8, -radius * 0.2, radius * 0.18)
    .fill(EYE);
}

function mix(from: number, to: number, blend: number): number {
  return from + (to - from) * blend;
}
