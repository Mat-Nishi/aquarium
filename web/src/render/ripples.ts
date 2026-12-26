import {
  Container,
  DisplacementFilter,
  Graphics,
  type Renderer,
  RenderTexture,
  Sprite,
  Texture,
} from "pixi.js";
import type { WorldConfig } from "../sim/config";

const MAP_SCALE = 0.25;
const LENS_SIZE = 64;
const STRENGTH = 16;
const FADE = 1.6;

export function dartStrength(speedChange: number, maxSpeed: number, seconds: number): number {
  if (seconds <= 0) return 0;
  const surge = speedChange / (maxSpeed * seconds);
  return Math.min(1, Math.max(0, (surge - 1.2) / 0.8));
}

interface Ripple {
  readonly lens: Sprite;
  strength: number;
  age: number;
}

export class Ripples {
  readonly map: Sprite;
  readonly filter: DisplacementFilter;
  private readonly lenses = new Container();
  private readonly target: RenderTexture;
  private readonly ripples: Ripple[] = [];
  private readonly lensTexture = lensTexture();

  constructor(
    private readonly renderer: Renderer,
    world: WorldConfig,
  ) {
    this.target = RenderTexture.create({
      width: Math.ceil(world.width * MAP_SCALE),
      height: Math.ceil(world.height * MAP_SCALE),
    });
    this.map = new Sprite(this.target);
    this.map.scale.set(1 / MAP_SCALE);
    this.map.renderable = false;
    this.filter = new DisplacementFilter({
      sprite: this.map,
      scale: STRENGTH,
      resolution: "inherit",
    });
    this.filter.enabled = false;
    this.lenses.scale.set(MAP_SCALE);
    const neutral = new Graphics().rect(0, 0, world.width, world.height).fill(0x808080);
    this.lenses.addChild(neutral);
  }

  follow(index: number, x: number, y: number, radius: number, kick: number, seconds: number): void {
    let ripple = this.ripples[index];
    if (!ripple) {
      const lens = new Sprite(this.lensTexture);
      lens.anchor.set(0.5);
      lens.visible = false;
      this.lenses.addChild(lens);
      ripple = this.ripples[index] = { lens, strength: 0, age: 1 };
    }
    if (kick > ripple.strength * 0.6) {
      ripple.strength = Math.max(ripple.strength, kick);
      ripple.age = 0;
    }
    ripple.age += seconds * FADE;
    ripple.strength = Math.max(0, ripple.strength - seconds * FADE);
    ripple.lens.visible = ripple.strength > 0.01;
    ripple.lens.position.set(x, y);
    ripple.lens.width = ripple.lens.height = radius * (4 + 6 * Math.min(ripple.age, 1));
    ripple.lens.alpha = ripple.strength;
  }

  render(zoom: number): void {
    const active = this.ripples.some((ripple) => ripple.lens.visible);
    this.filter.enabled = active;
    if (!active) return;
    this.filter.scale.x = this.filter.scale.y = STRENGTH * zoom;
    this.renderer.render({ container: this.lenses, target: this.target, clear: true });
  }
}

function lensTexture(): Texture {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = LENS_SIZE;
  const context = canvas.getContext("2d")!;
  const image = context.createImageData(LENS_SIZE, LENS_SIZE);
  for (let y = 0; y < LENS_SIZE; y++) {
    for (let x = 0; x < LENS_SIZE; x++) {
      const dx = (x + 0.5) / (LENS_SIZE / 2) - 1;
      const dy = (y + 0.5) / (LENS_SIZE / 2) - 1;
      const bulge = Math.max(0, 1 - dx * dx - dy * dy) ** 2;
      const pixel = (y * LENS_SIZE + x) * 4;
      image.data[pixel] = Math.round(128 - 127 * dx * bulge);
      image.data[pixel + 1] = Math.round(128 - 127 * dy * bulge);
      image.data[pixel + 2] = 128;
      image.data[pixel + 3] = 255;
    }
  }
  context.putImageData(image, 0, 0);
  return Texture.from(canvas);
}
