import {
  BlurFilter,
  Container,
  FillGradient,
  Graphics,
  Mesh,
  Point,
  Rectangle,
  type Renderer,
  RopeGeometry,
  type Texture,
} from "pixi.js";
import { between, type Random } from "./random";

const BLADE_POINTS = 9;

interface Blade {
  readonly geometry: RopeGeometry;
  readonly points: Point[];
  readonly base: Point;
  readonly length: number;
  readonly lean: number;
  readonly sway: number;
  readonly speed: number;
  readonly phase: number;
}

export interface PlantStyle {
  readonly count: number;
  readonly height: readonly [number, number];
  readonly width: readonly [number, number];
  readonly colors: readonly [number, number];
  readonly alpha: number;
  readonly blur: number;
  readonly spots: readonly number[];
}

export const BACK_PLANTS: PlantStyle = {
  count: 14,
  height: [90, 260],
  width: [7, 13],
  colors: [0x1d4f5a, 0x3d7d74],
  alpha: 0.55,
  blur: 0,
  spots: [],
};

export const FRONT_PLANTS: PlantStyle = {
  count: 5,
  height: [260, 460],
  width: [26, 40],
  colors: [0x04140d, 0x173d27],
  alpha: 1,
  blur: 2,
  spots: [50, 230, 790, 1370, 1550],
};

export class Plants {
  readonly view = new Container();
  private readonly blades: Blade[] = [];

  constructor(renderer: Renderer, style: PlantStyle, floor: number, width: number, random: Random) {
    const texture = leaf(renderer, style.colors);
    const bases = new Graphics();
    for (let p = 0; p < style.count; p++) {
      const x = style.spots[p] ?? between(random, 30, width - 30);
      const tall = between(random, ...style.height);
      const blades = 3 + Math.floor(random() * 4);
      for (let b = 0; b < blades; b++) {
        const length = tall * between(random, 0.55, 1);
        const base = new Point(x + between(random, -18, 18), floor + between(random, 0, 6));
        const points = Array.from({ length: BLADE_POINTS }, () => base.clone());
        const geometry = new RopeGeometry({ width: between(random, ...style.width), points });
        this.view.addChild(new Mesh({ geometry, texture }));
        this.blades.push({
          geometry,
          points,
          base,
          length,
          lean: inward(x, width, between(random, -0.35, 0.35)),
          sway: between(random, 0.08, 0.16) * length,
          speed: between(random, 0.5, 0.9),
          phase: random() * Math.PI * 2,
        });
      }
      bases.ellipse(x, floor + 6, 34, 7);
    }
    bases.fill({ color: 0x000000, alpha: 0.25 });
    this.view.addChildAt(bases, 0);
    this.view.alpha = style.alpha;
    if (style.blur > 0) this.view.filters = [new BlurFilter({ strength: style.blur, quality: 1 })];
    this.sway(0);
  }

  sway(time: number): void {
    for (const blade of this.blades) {
      blade.points.forEach((point, i) => {
        const along = i / (BLADE_POINTS - 1);
        const bend =
          blade.lean * along ** 2 +
          (blade.sway / blade.length) *
            along ** 1.7 *
            Math.sin(time * blade.speed + blade.phase - along * 1.4);
        point.x = blade.base.x + blade.length * along * Math.sin(bend);
        point.y = blade.base.y - blade.length * along * Math.cos(bend);
      });
      blade.geometry.update();
    }
  }
}

function inward(x: number, width: number, lean: number): number {
  if (x < width * 0.2) return Math.abs(lean);
  if (x > width * 0.8) return -Math.abs(lean);
  return lean;
}

function leaf(renderer: Renderer, [dark, light]: readonly [number, number]): Texture {
  const length = 256;
  const width = 32;
  const shading = new FillGradient({
    type: "linear",
    start: { x: 0, y: 0 },
    end: { x: 1, y: 0 },
    colorStops: [
      { offset: 0, color: dark },
      { offset: 1, color: light },
    ],
    textureSpace: "local",
  });
  const shape = new Graphics()
    .moveTo(0, 0)
    .quadraticCurveTo(length * 0.45, -width * 0.5, length, -width * 0.02)
    .lineTo(length, width * 0.02)
    .quadraticCurveTo(length * 0.45, width * 0.5, 0, width * 0.32)
    .lineTo(0, -width * 0.32)
    .fill(shading)
    .moveTo(0, 0)
    .lineTo(length * 0.95, 0)
    .stroke({ width: 1.5, color: dark, alpha: 0.6 });
  const texture = renderer.generateTexture({
    target: shape,
    frame: new Rectangle(0, -width / 2, length, width),
    resolution: 2,
    antialias: true,
  });
  shape.destroy();
  return texture;
}
