import { Container, Graphics, type Renderer, type Sprite } from "pixi.js";
import type { WorldConfig } from "../sim/config";
import type { EcosystemTank } from "../sim/ecosystemTank";
import { isAlive, isAvailable } from "../sim/world";
import { carcassSprite, type FishArt, FishSprite, lookOf, paintFish, vary } from "./fishArt";
import { hash, seeded } from "./random";

const WATER = 0x0b4f71;
const FLOOR = 0x5c4a32;
const FOOD = 0xe8b04a;
const FOOD_GLOW = 0xfff1c4;

export class Scene {
  readonly root = new Container();
  private readonly fish: Record<string, FishSprite[]> = {};
  private readonly carcasses: Record<string, Sprite[]> = {};
  private readonly food = new Graphics();

  constructor(
    private readonly tank: EcosystemTank,
    private readonly config: WorldConfig,
    renderer: Renderer,
  ) {
    const water = new Graphics()
      .rect(0, 0, config.width, config.height)
      .fill(WATER)
      .rect(0, config.height - 12, config.width, 12)
      .fill(FLOOR);
    const fishLayer = new Container();
    const carcassLayer = new Container();
    const arts: Record<string, FishArt> = {};
    for (const [name, fish] of Object.entries(tank.state.fish)) {
      const art = (arts[name] = paintFish(renderer, tank.species[name]!.radius, lookOf(name)));
      const looks = seeded(hash(name));
      this.fish[name] = fish.map(() => {
        const sprite = new FishSprite(art, vary(looks), looks);
        fishLayer.addChild(sprite.view);
        return sprite;
      });
    }
    for (const [name, carcasses] of Object.entries(tank.state.carcasses)) {
      this.carcasses[name] = carcasses.map(() => carcassSprite(arts[name]!));
      carcassLayer.addChild(...this.carcasses[name]);
    }
    this.root.addChild(water, carcassLayer, this.food, fishLayer);
  }

  update(blend: number, simulated: number): void {
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      const body = this.tank.species[name]!;
      fish.forEach((one, i) => {
        const sprite = this.fish[name]![i]!;
        const before = this.tank.previous[name]![i]!;
        sprite.view.visible = isAlive(one);
        sprite.swim(one.speed / body.max_speed, simulated);
        sprite.place(
          mix(before.x, one.x, blend),
          mix(before.y, one.y, blend),
          mix(before.heading, one.heading, blend),
        );
      });
    }

    const lifetime = this.tank.rules.carcass.lifetime;
    for (const [name, carcasses] of Object.entries(this.tank.state.carcasses)) {
      carcasses.forEach((carcass, i) => {
        const sprite = this.carcasses[name]![i]!;
        sprite.visible = carcass.energy > 0;
        sprite.position.set(carcass.x, carcass.y);
        sprite.scale.y = -1;
        sprite.alpha = 0.7 * (1 - carcass.age / lifetime);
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
    this.tank.state.food.forEach((pellet) => {
      if (isAvailable(pellet))
        this.food.circle(pellet.x - radius * 0.3, pellet.y - radius * 0.3, radius * 0.35);
    });
    this.food.fill({ color: FOOD_GLOW, alpha: 0.7 });
  }

  fit(width: number, height: number): void {
    const { config } = this;
    const scale = Math.min(width / config.width, height / config.height);
    this.root.scale.set(scale);
    this.root.position.set(
      (width - config.width * scale) / 2,
      (height - config.height * scale) / 2,
    );
  }
}

function mix(from: number, to: number, blend: number): number {
  return from + (to - from) * blend;
}
