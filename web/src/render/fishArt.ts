import {
  Container,
  FillGradient,
  Graphics,
  MeshRope,
  Point,
  Rectangle,
  type Renderer,
  Sprite,
  type Texture,
} from "pixi.js";
import { between, hash, type Random, seeded } from "./random";

type Pattern = "stripe" | "bars" | "spots";

export interface Look {
  readonly back: number;
  readonly body: number;
  readonly belly: number;
  readonly fin: number;
  readonly mark: number;
  readonly length: number;
  readonly height: number;
  readonly snout: number;
  readonly pattern: Pattern;
  readonly forked: boolean;
  readonly whiskers: boolean;
}

const LOOKS: Record<string, Look> = {
  minnow: {
    back: 0x557f99,
    body: 0xb9d3e0,
    belly: 0xf1f6f8,
    fin: 0x8fb3c7,
    mark: 0x3e6c88,
    length: 1.6,
    height: 0.72,
    snout: 0.1,
    pattern: "stripe",
    forked: true,
    whiskers: false,
  },
  barracuda: {
    back: 0x40594e,
    body: 0x93ab9f,
    belly: 0xdfe8e2,
    fin: 0x5d7a6c,
    mark: 0x2e4239,
    length: 2.6,
    height: 0.46,
    snout: 0.35,
    pattern: "bars",
    forked: true,
    whiskers: false,
  },
  catfish: {
    back: 0x4f3a26,
    body: 0x8c6a46,
    belly: 0xd2b48a,
    fin: 0x6b5035,
    mark: 0x3b2a1b,
    length: 1.7,
    height: 0.8,
    snout: 0,
    pattern: "spots",
    forked: false,
    whiskers: true,
  },
};
const FALLBACK = LOOKS.minnow!;
const EYE = 0x0d1a22;
const SPINE_POINTS = 10;
const RESOLUTION = 3;

export interface FishArt {
  readonly texture: Texture;
  readonly tail: number;
  readonly head: number;
}

export function lookOf(name: string): Look {
  return LOOKS[name] ?? FALLBACK;
}

export function paintFish(
  renderer: Renderer,
  radius: number,
  look: Look,
  resolution = RESOLUTION,
): FishArt {
  const half = radius * look.length;
  const tall = radius * look.height;
  const tail = half * 1.45;
  const head = half * (1 + look.snout) + (look.whiskers ? half * 0.55 : 0);
  const body = new Graphics();
  const random = seeded(hash(`${radius}-${look.back}`));

  const tailFin = look.forked
    ? [-half * 0.8, 0, -tail, -tall * 1.05, -half * 1.15, 0, -tail, tall * 1.05]
    : [
        -half * 0.8,
        -tall * 0.25,
        -tail,
        -tall * 0.75,
        -tail * 1.02,
        tall * 0.75,
        -half * 0.8,
        tall * 0.3,
      ];
  body.poly(tailFin).fill(look.fin);
  body
    .poly([-half * 0.1, -tall * 0.8, half * 0.25, -tall * 1.45, half * 0.4, -tall * 0.75])
    .fill(look.fin);
  if (look.pattern === "bars") {
    body
      .poly([-half * 0.6, -tall * 0.6, -half * 0.45, -tall * 1.2, -half * 0.35, -tall * 0.6])
      .fill(look.fin);
  }
  body
    .poly([-half * 0.35, tall * 0.7, -half * 0.15, tall * 1.25, half * 0.05, tall * 0.65])
    .fill(look.fin);

  const shading = new FillGradient({
    type: "linear",
    start: { x: 0, y: 0 },
    end: { x: 0, y: 1 },
    colorStops: [
      { offset: 0, color: look.back },
      { offset: 0.5, color: look.body },
      { offset: 1, color: look.belly },
    ],
    textureSpace: "local",
  });
  const outline: number[] = [];
  for (let i = 0; i <= 40; i++) {
    const angle = (i / 40) * Math.PI * 2;
    const front = Math.cos(angle) > 0 ? 1 + look.snout * Math.cos(angle) ** 6 : 1;
    const flat = look.whiskers && Math.sin(angle) > 0 ? 0.8 : 1;
    outline.push(Math.cos(angle) * half * front, Math.sin(angle) * tall * flat);
  }
  body.poly(outline).fill(shading);

  if (look.pattern === "stripe") {
    body
      .moveTo(-half * 0.85, -tall * 0.05)
      .quadraticCurveTo(0, -tall * 0.2, half * 0.75, -tall * 0.15);
    body.stroke({ width: radius * 0.14, color: look.mark, alpha: 0.55 });
  }
  if (look.pattern === "bars") {
    for (let i = 0; i < 7; i++) {
      const x = -half * 0.75 + i * half * 0.24;
      body.poly([
        x,
        -tall * 0.85,
        x + half * 0.08,
        -tall * 0.85,
        x - half * 0.02,
        -tall * 0.05,
        x - half * 0.09,
        -tall * 0.1,
      ]);
    }
    body.fill({ color: look.mark, alpha: 0.6 });
  }
  if (look.pattern === "spots") {
    for (let i = 0; i < 9; i++) {
      body.circle(
        between(random, -half * 0.7, half * 0.5),
        between(random, -tall * 0.6, tall * 0.1),
        radius * between(random, 0.07, 0.13),
      );
    }
    body.fill({ color: look.mark, alpha: 0.7 });
  }

  body.moveTo(half * 0.55, -tall * 0.55).quadraticCurveTo(half * 0.4, 0, half * 0.55, tall * 0.55);
  body.stroke({ width: radius * 0.06, color: look.back, alpha: 0.5 });
  body.circle(half * 0.7, -tall * 0.25, radius * 0.2).fill(0xf4f7f6);
  body.circle(half * 0.73, -tall * 0.25, radius * 0.12).fill(EYE);

  if (look.whiskers) {
    const tip = half * 0.98;
    for (const [x, y] of [
      [half * 1.5, tall * 0.85],
      [half * 1.55, tall * 0.2],
      [half * 1.3, tall * 1.1],
    ] as const) {
      body.moveTo(tip, tall * 0.15).quadraticCurveTo(half * 1.2, tall * 0.1, x, y);
    }
    body.stroke({ width: radius * 0.09, color: look.back, cap: "round" });
  }

  const reach = tall * 1.5;
  const texture = renderer.generateTexture({
    target: body,
    frame: new Rectangle(-tail, -reach, tail + head, reach * 2),
    resolution,
    antialias: true,
  });
  body.destroy();
  return { texture, tail, head };
}

export interface Variation {
  readonly size: number;
  readonly tint: number;
}

export function vary(random: Random): Variation {
  const shade = between(random, 0.86, 1);
  const channel = () => Math.round(255 * Math.min(1, shade * between(random, 0.93, 1.07)));
  return {
    size: between(random, 0.88, 1.12),
    tint: (channel() << 16) | (channel() << 8) | channel(),
  };
}

export function school(art: FishArt, name: string, count: number): FishSprite[] {
  const looks = seeded(hash(name));
  return Array.from({ length: count }, () => new FishSprite(art, vary(looks), looks));
}

export class FishSprite {
  readonly view = new Container();
  private readonly spine: Point[];
  private readonly rope: MeshRope;
  private readonly amplitude: number;
  private phase: number;

  constructor(
    art: FishArt,
    readonly variation: Variation,
    random: Random,
  ) {
    this.spine = Array.from({ length: SPINE_POINTS }, (_, i) => {
      return new Point(-art.tail + ((art.tail + art.head) * i) / (SPINE_POINTS - 1), 0);
    });
    this.rope = new MeshRope({ texture: art.texture, points: this.spine });
    this.rope.tint = variation.tint;
    this.view.addChild(this.rope);
    this.phase = random() * Math.PI * 2;
    this.amplitude = (art.tail + art.head) * 0.05;
  }

  swim(effort: number, seconds: number): void {
    this.phase += seconds * (5 + 13 * effort);
    const sway = this.amplitude * (0.35 + 0.65 * effort);
    this.spine.forEach((point, i) => {
      const fromHead = 1 - i / (SPINE_POINTS - 1);
      point.y = sway * fromHead ** 1.6 * Math.sin(this.phase + i * 0.7);
    });
  }

  light(level: number): void {
    this.rope.tint = dim(this.variation.tint, level);
  }

  place(x: number, y: number, heading: number): void {
    const { size } = this.variation;
    this.view.position.set(x, y);
    this.view.rotation = heading;
    this.view.scale.set(size, Math.cos(heading) < 0 ? -size : size);
  }
}

export function dim(color: number, level: number): number {
  const scale = Math.min(1, Math.max(0, level));
  const channel = (shift: number) => Math.round(((color >> shift) & 0xff) * scale);
  return (channel(16) << 16) | (channel(8) << 8) | channel(0);
}

export function carcassSprite(art: FishArt): Sprite {
  const sprite = new Sprite(art.texture);
  sprite.anchor.set(art.tail / (art.tail + art.head), 0.5);
  sprite.tint = 0x9a9890;
  return sprite;
}
