import { Container, Graphics } from "pixi.js";
import type { WorldConfig } from "../sim/config";
import type { EcosystemTank } from "../sim/ecosystemTank";
import { isAlive, isAvailable } from "../sim/world";

const WATER = 0x0b4f71;
const FLOOR = 0x5c4a32;
const EYE = 0x10202a;
const FOOD = 0xe8b04a;

interface Look {
  body: number;
  length: number;
  height: number;
  whiskers?: boolean;
}

const LOOKS: Record<string, Look> = {
  minnow: { body: 0xc9dde8, length: 1.6, height: 0.75 },
  barracuda: { body: 0x7f9a8c, length: 2.6, height: 0.5 },
  catfish: { body: 0x9a7b55, length: 1.7, height: 0.85, whiskers: true },
};
const FALLBACK: Look = { body: 0xd0d0d0, length: 1.6, height: 0.75 };

export class Scene {
  readonly root = new Container();
  private readonly fish: Record<string, Graphics[]> = {};
  private readonly carcasses: Record<string, Graphics[]> = {};
  private readonly food = new Graphics();

  constructor(
    private readonly tank: EcosystemTank,
    world: WorldConfig,
  ) {
    const water = new Graphics()
      .rect(0, 0, world.width, world.height)
      .fill(WATER)
      .rect(0, world.height - 12, world.width, 12)
      .fill(FLOOR);
    this.root.addChild(water);
    for (const [name, carcasses] of Object.entries(tank.state.carcasses)) {
      const radius = tank.species[name]!.radius;
      this.carcasses[name] = carcasses.map(() => drawFish(radius, LOOKS[name] ?? FALLBACK));
      this.root.addChild(...this.carcasses[name]);
    }
    this.root.addChild(this.food);
    for (const [name, fish] of Object.entries(tank.state.fish)) {
      const radius = tank.species[name]!.radius;
      this.fish[name] = fish.map(() => drawFish(radius, LOOKS[name] ?? FALLBACK));
      this.root.addChild(...this.fish[name]);
    }
  }

  update(blend: number): void {
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      fish.forEach((one, i) => {
        const sprite = this.fish[name]![i]!;
        const before = this.tank.previous[name]![i]!;
        const heading = mix(before.heading, one.heading, blend);
        sprite.visible = isAlive(one);
        sprite.position.set(mix(before.x, one.x, blend), mix(before.y, one.y, blend));
        sprite.rotation = heading;
        sprite.scale.y = Math.cos(heading) < 0 ? -1 : 1;
      });
    }

    const lifetime = this.tank.rules.carcass.lifetime;
    for (const [name, carcasses] of Object.entries(this.tank.state.carcasses)) {
      carcasses.forEach((carcass, i) => {
        const sprite = this.carcasses[name]![i]!;
        sprite.visible = carcass.energy > 0;
        sprite.position.set(carcass.x, carcass.y);
        sprite.scale.y = -1;
        sprite.alpha = 0.6 * (1 - carcass.age / lifetime);
      });
    }

    const radius = this.tank.world.food.radius;
    this.food.clear();
    this.tank.state.food.forEach((pellet, j) => {
      if (!isAvailable(pellet)) return;
      const energy = Math.max(this.tank.state.pellets[j]!, 0);
      this.food.circle(pellet.x, pellet.y, radius * (0.6 + 0.5 * Math.sqrt(energy)));
    });
    this.food.fill(FOOD);
  }

  fit(width: number, height: number, world: WorldConfig): void {
    const scale = Math.min(width / world.width, height / world.height);
    this.root.scale.set(scale);
    this.root.position.set((width - world.width * scale) / 2, (height - world.height * scale) / 2);
  }
}

function drawFish(radius: number, look: Look): Graphics {
  const half = radius * look.length;
  const tall = radius * look.height;
  const fish = new Graphics()
    .poly([-half * 0.75, 0, -half * 1.4, -tall, -half * 1.4, tall])
    .fill(look.body)
    .ellipse(0, 0, half, tall)
    .fill(look.body)
    .circle(half * 0.55, -tall * 0.3, radius * 0.18)
    .fill(EYE);
  if (look.whiskers) {
    fish
      .moveTo(half * 0.9, tall * 0.2)
      .lineTo(half * 1.4, tall * 0.7)
      .moveTo(half * 0.9, tall * 0.2)
      .lineTo(half * 1.5, tall * 0.1)
      .stroke({ width: 1.5, color: look.body });
  }
  return fish;
}

function mix(from: number, to: number, blend: number): number {
  return from + (to - from) * blend;
}
