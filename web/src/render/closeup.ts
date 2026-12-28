import { Application, Container, Graphics } from "pixi.js";
import type { WorldConfig } from "../sim/config";
import type { EcosystemTank } from "../sim/ecosystemTank";
import { isAlive, isAvailable } from "../sim/world";
import { type FishSprite, lookOf, paintFish, school } from "./fishArt";
import { seeded } from "./random";
import { poseOf, type Target } from "./scene";
import { paintSand, paintWater } from "./water";

const VIEW_RADII = 22;
const ART_RESOLUTION = 6;

export class Closeup {
  private readonly app = new Application();
  private readonly camera = new Container();
  private readonly food = new Graphics();
  private readonly swimmers: Record<string, FishSprite[]> = {};
  private ready = false;

  constructor(
    private readonly host: HTMLElement,
    private readonly tank: EcosystemTank,
    private readonly config: WorldConfig,
  ) {}

  async start(): Promise<void> {
    await this.app.init({
      resizeTo: this.host,
      backgroundAlpha: 0,
      antialias: true,
      resolution: Math.min(window.devicePixelRatio, 2),
      autoDensity: true,
      autoStart: false,
    });
    this.app.ticker.stop();
    this.host.appendChild(this.app.canvas);
    const renderer = this.app.renderer;
    const fishLayer = new Container();
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      const radius = this.tank.species[name]!.radius;
      const art = paintFish(renderer, radius, lookOf(name), ART_RESOLUTION);
      this.swimmers[name] = school(art, name, fish.length);
      fishLayer.addChild(...this.swimmers[name].map((sprite) => sprite.view));
    }
    this.camera.addChild(
      paintWater(this.config),
      paintSand(this.config, seeded(7)),
      this.food,
      fishLayer,
    );
    this.app.stage.addChild(this.camera);
    this.ready = true;
  }

  render(target: Target, blend: number, simulated: number): void {
    if (!this.ready) return;
    const { width, height } = this.app.screen;
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      const body = this.tank.species[name]!;
      fish.forEach((one, index) => {
        const sprite = this.swimmers[name]![index]!;
        sprite.view.visible = isAlive(one);
        if (!sprite.view.visible) return;
        const pose = poseOf(this.tank, { name, index }, blend);
        sprite.swim(one.speed / body.max_speed, simulated);
        sprite.place(pose.x, pose.y, pose.heading);
      });
    }

    const radius = this.tank.world.food.radius;
    this.food.clear();
    this.tank.state.food.forEach((pellet) => {
      if (isAvailable(pellet)) this.food.circle(pellet.x, pellet.y, radius * 0.9);
    });
    this.food.fill(0xe8b04a);

    const span = this.tank.species[target.name]!.radius * VIEW_RADII;
    const scale = width / span;
    const seenWidth = width / scale;
    const seenHeight = height / scale;
    const { x, y } = poseOf(this.tank, target, blend);
    const left = clamp(x - seenWidth / 2, 0, this.config.width - seenWidth);
    const top = clamp(y - seenHeight / 2, 0, this.config.height - seenHeight);
    this.camera.scale.set(scale);
    this.camera.position.set(-left * scale, -top * scale);
    this.app.render();
  }
}

function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}
