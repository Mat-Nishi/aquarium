import {
  Container,
  FillGradient,
  Graphics,
  Mesh,
  PlaneGeometry,
  Rectangle,
  type Renderer,
  Sprite,
  Texture,
} from "pixi.js";
import type { WorldConfig } from "../sim/config";
import { between, type Random } from "./random";

export const LIGHT_SLANT = 0.22;
export const SAND_DEPTH = 18;

const DEEP = 0x05253a;
const SHALLOW = 0x1a6f8e;
const SAND_TOP = 0xb59a6c;
const SAND = 0x6e5a3c;
const RAYS = 7;
const RAY_ROWS = 16;
const BUBBLES = 36;

export function paintWater(world: WorldConfig): Graphics {
  const { width, height } = world;
  const water = new FillGradient({
    type: "linear",
    start: { x: 0, y: 0 },
    end: { x: 0, y: 1 },
    colorStops: [
      { offset: 0, color: SHALLOW },
      { offset: 1, color: DEEP },
    ],
    textureSpace: "local",
  });
  const scene = new Graphics().rect(0, 0, width, height).fill(water);
  for (const [x, size] of [
    [180, 260],
    [620, 180],
    [1050, 320],
    [1480, 220],
  ] as const) {
    scene.ellipse(x, height, size, size * 0.45);
  }
  return scene.fill({ color: 0x031a2a, alpha: 0.35 });
}

export function paintSand(world: WorldConfig, random: Random): Graphics {
  const { width, height } = world;
  const top = height - SAND_DEPTH;
  const sand = new FillGradient({
    type: "linear",
    start: { x: 0, y: 0 },
    end: { x: 0, y: 1 },
    colorStops: [
      { offset: 0, color: SAND_TOP },
      { offset: 1, color: SAND },
    ],
    textureSpace: "local",
  });
  const floor = new Graphics().moveTo(0, top);
  for (let x = 0; x <= width; x += 40)
    floor.lineTo(x, top + Math.sin(x * 0.013) * 2.5 + random() * 1.5);
  floor.lineTo(width, height).lineTo(0, height).closePath().fill(sand);
  for (let i = 0; i < 60; i++) {
    floor.ellipse(
      random() * width,
      between(random, top + 5, height - 2),
      between(random, 1.5, 4),
      between(random, 1, 2.5),
    );
  }
  floor.fill({ color: 0x4a3c28, alpha: 0.5 });
  for (let i = 0; i < 10; i++) {
    const x = random() * width;
    const size = between(random, 10, 26);
    floor.ellipse(x, top + 3, size, size * 0.55).fill({ color: 0x5f6a6e, alpha: 0.9 });
    floor
      .ellipse(x - size * 0.25, top - size * 0.15, size * 0.45, size * 0.2)
      .fill({ color: 0xa9b4b6, alpha: 0.25 });
  }
  return floor;
}

interface Ray {
  readonly view: Mesh;
  readonly x: number;
  readonly drift: number;
  readonly speed: number;
  readonly phase: number;
}

export class LightRays {
  readonly view = new Container();
  private readonly rays: Ray[] = [];

  constructor(world: WorldConfig, random: Random) {
    const { width, height } = world;
    const texture = rayTexture();
    for (let i = 0; i < RAYS; i++) {
      const top = between(random, 30, 90);
      const bottom = top * between(random, 2.2, 3.4);
      const reach = height * between(random, 0.75, 1);
      const geometry = new PlaneGeometry({
        width: 1,
        height: 1,
        verticesX: 2,
        verticesY: RAY_ROWS,
      });
      const positions = new Float32Array(RAY_ROWS * 4);
      for (let row = 0; row < RAY_ROWS; row++) {
        const along = row / (RAY_ROWS - 1);
        const y = reach * along;
        const half = (top + (bottom - top) * along) / 2;
        positions.set([y * LIGHT_SLANT - half, y, y * LIGHT_SLANT + half, y], row * 4);
      }
      geometry.positions = positions;
      const view = new Mesh({ geometry, texture });
      view.blendMode = "add";
      const x = ((i + between(random, 0.1, 0.9)) / RAYS) * width * 1.05 - width * 0.15;
      this.rays.push({
        view,
        x,
        drift: between(random, 15, 40),
        speed: between(random, 0.08, 0.2),
        phase: random() * 7,
      });
      this.view.addChild(view);
    }
  }

  shimmer(time: number): void {
    for (const ray of this.rays) {
      ray.view.x = ray.x + ray.drift * Math.sin(time * ray.speed + ray.phase);
      ray.view.alpha = 0.55 + 0.45 * Math.sin(time * ray.speed * 2.3 + ray.phase * 1.7) ** 2;
    }
  }

  brightness(x: number, y: number): number {
    let light = 0;
    for (const ray of this.rays) {
      const centre = ray.view.x + y * LIGHT_SLANT;
      const reach = Math.abs(x - centre) / (40 + y * 0.09);
      light = Math.max(light, ray.view.alpha * Math.max(0, 1 - reach));
    }
    return light;
  }
}

function rayTexture(): Texture {
  const width = 64;
  const height = 256;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d")!;
  const image = context.createImageData(width, height);
  for (let y = 0; y < height; y++) {
    const fade = 0.17 * (1 - y / (height - 1)) ** 1.5;
    for (let x = 0; x < width; x++) {
      const u = x / (width - 1);
      const edge = smooth(Math.min(u, 1 - u) / 0.3);
      const pixel = (y * width + x) * 4;
      image.data.set([210, 240, 255, Math.round(255 * fade * edge)], pixel);
    }
  }
  context.putImageData(image, 0, 0);
  return Texture.from(canvas);
}

function smooth(t: number): number {
  const clamped = Math.min(1, Math.max(0, t));
  return clamped * clamped * (3 - 2 * clamped);
}

export function softSpot(renderer: Renderer, color: number): Texture {
  const size = 64;
  const spot = new Graphics();
  for (let i = 12; i >= 1; i--)
    spot.circle(0, 0, (size / 2) * (i / 12)).fill({ color, alpha: 0.09 });
  const texture = renderer.generateTexture({
    target: spot,
    frame: new Rectangle(-size / 2, -size / 2, size, size),
    resolution: 1,
  });
  spot.destroy();
  return texture;
}

interface Caustic {
  readonly sprite: Sprite;
  readonly x: number;
  readonly drift: number;
  readonly speed: number;
  readonly phase: number;
}

export class Caustics {
  readonly view = new Container();
  private readonly patches: Caustic[] = [];

  constructor(texture: Texture, world: WorldConfig, random: Random) {
    const y = world.height - SAND_DEPTH + 6;
    for (let i = 0; i < 26; i++) {
      const sprite = new Sprite(texture);
      sprite.anchor.set(0.5);
      sprite.position.set(0, y + between(random, -3, 6));
      sprite.scale.set(between(random, 0.8, 1.8), between(random, 0.15, 0.3));
      sprite.blendMode = "add";
      const x = random() * world.width;
      this.patches.push({
        sprite,
        x,
        drift: between(random, 10, 30),
        speed: between(random, 0.3, 0.8),
        phase: random() * 7,
      });
      this.view.addChild(sprite);
    }
  }

  dance(time: number, rays: LightRays): void {
    for (const patch of this.patches) {
      patch.sprite.x = patch.x + patch.drift * Math.sin(time * patch.speed + patch.phase);
      const flicker = 0.5 + 0.5 * Math.sin(time * patch.speed * 3 + patch.phase * 2);
      patch.sprite.alpha =
        (0.15 + 0.85 * rays.brightness(patch.sprite.x, patch.sprite.y)) * flicker * 0.6;
    }
  }
}

interface Bubble {
  x: number;
  y: number;
  size: number;
  speed: number;
  phase: number;
}

export class Bubbles {
  readonly view = new Graphics();
  private readonly bubbles: Bubble[];

  constructor(
    private readonly world: WorldConfig,
    private readonly sources: readonly number[],
    private readonly random: Random,
  ) {
    this.bubbles = Array.from({ length: BUBBLES }, () => this.spawn(random() * world.height));
  }

  rise(seconds: number, time: number): void {
    this.view.clear();
    for (const [i, bubble] of this.bubbles.entries()) {
      bubble.y -= bubble.speed * seconds;
      if (bubble.y < -10) this.bubbles[i] = this.spawn(this.world.height - SAND_DEPTH);
      const x = bubble.x + Math.sin(time * 2.5 + bubble.phase) * bubble.size * 1.5;
      this.view.circle(x, bubble.y, bubble.size);
    }
    this.view
      .stroke({ width: 1, color: 0xd8f2ff, alpha: 0.55 })
      .fill({ color: 0xd8f2ff, alpha: 0.12 });
  }

  private spawn(y: number): Bubble {
    const source = this.sources[Math.floor(this.random() * this.sources.length)]!;
    return {
      x: source + between(this.random, -10, 10),
      y,
      size: between(this.random, 1.2, 3.6),
      speed: between(this.random, 35, 70),
      phase: this.random() * 7,
    };
  }
}
