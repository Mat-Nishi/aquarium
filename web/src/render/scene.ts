import {
  Container,
  type FederatedPointerEvent,
  Graphics,
  Rectangle,
  type Renderer,
  Sprite,
  type Texture,
} from "pixi.js";
import type { WorldConfig } from "../sim/config";
import type { EcosystemTank } from "../sim/ecosystemTank";
import { SECTORS } from "../sim/sensors";
import { isAlive, isAvailable } from "../sim/world";
import { carcassSprite, type FishArt, FishSprite, lookOf, paintFish, vary } from "./fishArt";
import { BACK_PLANTS, FRONT_PLANTS, Plants } from "./plants";
import { hash, seeded } from "./random";
import { dartStrength, Ripples } from "./ripples";
import {
  Bubbles,
  Caustics,
  LIGHT_SLANT,
  LightRays,
  paintSand,
  paintWater,
  SAND_DEPTH,
  softSpot,
} from "./water";

const PAGE = 0x04121f;
const FOOD = 0xe8b04a;
const FOOD_GLOW = 0xfff1c4;
const THREAT = 0xff5a4a;
const WALL = 0x7fe3ff;
const TAP_REACH = 34;
const BODY_REACH = 3;
const TRAIL_SECONDS = 0.3;
const LEAD_SECONDS = 0.1;
const WALL_FEELERS = [-Math.PI / 2, 0, Math.PI / 2];

export interface Target {
  readonly name: string;
  readonly index: number;
}

export interface Pose {
  readonly x: number;
  readonly y: number;
  readonly heading: number;
}

export function poseOf(tank: EcosystemTank, target: Target, blend: number): Pose {
  const one = tank.state.fish[target.name]![target.index]!;
  const before = tank.previous[target.name]![target.index]!;
  return {
    x: mix(before.x, one.x, blend),
    y: mix(before.y, one.y, blend),
    heading: mix(before.heading, one.heading, blend),
  };
}

interface Swimmer {
  readonly sprite: FishSprite;
  readonly shadow: Sprite;
  lastSpeed: number;
  since: number;
}

export class Scene {
  readonly root = new Container();
  private readonly world = new Container();
  private readonly swimmers: Record<string, Swimmer[]> = {};
  private readonly carcasses: Record<string, Sprite[]> = {};
  private readonly food = new Graphics();
  private readonly rays: LightRays;
  private readonly caustics: Caustics;
  private readonly bubbles: Bubbles;
  private readonly plants: Plants[];
  private readonly ripples: Ripples;
  private readonly focus = new Graphics();
  private readonly halo: Sprite;
  private selected: Target | null = null;
  private pressed: Target | null = null;
  private blend = 0;
  private onPick: (target: Target | null) => void = () => {};
  private time = 0;

  constructor(
    private readonly tank: EcosystemTank,
    private readonly config: WorldConfig,
    renderer: Renderer,
  ) {
    const random = seeded(7);
    const floor = config.height - SAND_DEPTH + 4;
    const shade = softSpot(renderer, 0x000000);
    const glow = softSpot(renderer, 0xfff6d8);
    this.halo = new Sprite(softSpot(renderer, 0xd6f4ff));
    this.halo.anchor.set(0.5);
    this.halo.blendMode = "add";
    this.halo.visible = false;

    const back = new Plants(renderer, BACK_PLANTS, floor - 4, config.width, random);
    const front = new Plants(renderer, FRONT_PLANTS, config.height + 6, config.width, random);
    this.plants = [back, front];
    this.rays = new LightRays(config, random);
    this.caustics = new Caustics(glow, config, random);
    this.bubbles = new Bubbles(config, [190, 760, 1390], random);
    this.ripples = new Ripples(renderer, config);

    const shadows = new Container();
    const fishLayer = new Container();
    const carcassLayer = new Container();
    const arts: Record<string, FishArt> = {};
    for (const [name, fish] of Object.entries(tank.state.fish)) {
      const art = (arts[name] = paintFish(renderer, tank.species[name]!.radius, lookOf(name)));
      const looks = seeded(hash(name));
      this.swimmers[name] = fish.map(() => {
        const sprite = new FishSprite(art, vary(looks), looks);
        const shadow = shadowSprite(shade);
        fishLayer.addChild(sprite.view);
        shadows.addChild(shadow);
        return { sprite, shadow, lastSpeed: 0, since: 0 };
      });
    }
    for (const [name, carcasses] of Object.entries(tank.state.carcasses)) {
      this.carcasses[name] = carcasses.map(() => carcassSprite(arts[name]!));
      carcassLayer.addChild(...this.carcasses[name]);
    }

    this.world.addChild(
      paintWater(config),
      this.rays.view,
      back.view,
      paintSand(config, random),
      this.caustics.view,
      shadows,
      carcassLayer,
      this.food,
      this.halo,
      fishLayer,
      this.bubbles.view,
      front.view,
      this.focus,
    );
    this.world.eventMode = "static";
    this.world.hitArea = new Rectangle(0, 0, config.width, config.height);
    this.world.on("pointerdown", (event) => {
      this.pressed = this.pickAt(event);
    });
    this.world.on("pointertap", (event) => {
      this.onPick(this.pressed ?? this.pickAt(event));
      this.pressed = null;
    });
    this.world.filters = [this.ripples.filter];
    this.root.addChild(this.world, frame(config), this.ripples.map);
  }

  update(blend: number, simulated: number, seconds: number): void {
    this.time += seconds;
    this.blend = blend;
    this.rays.shimmer(this.time);
    this.caustics.dance(this.time, this.rays);
    this.bubbles.rise(seconds, this.time);
    for (const plants of this.plants) plants.sway(this.time);

    const sandTop = this.config.height - SAND_DEPTH + 5;
    let index = 0;
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      const body = this.tank.species[name]!;
      fish.forEach((one, i) => {
        const swimmer = this.swimmers[name]![i]!;
        const before = this.tank.previous[name]![i]!;
        const alive = isAlive(one);
        const x = mix(before.x, one.x, blend);
        const y = mix(before.y, one.y, blend);
        const effort = one.speed / body.max_speed;
        swimmer.sprite.view.visible = swimmer.shadow.visible = alive;
        swimmer.sprite.swim(effort, simulated);
        swimmer.sprite.place(x, y, mix(before.heading, one.heading, blend));
        const chosen = this.selected?.name === name && this.selected.index === i;
        swimmer.sprite.light(
          0.8 +
            0.25 * this.rays.brightness(x, y) -
            0.1 * (y / this.config.height) +
            (chosen ? 0.15 : 0),
        );
        placeShadow(swimmer.shadow, x, y, body.radius * swimmer.sprite.variation.size, sandTop);
        swimmer.shadow.alpha *=
          0.35 + 0.65 * Math.min(1, 1.6 * this.rays.brightness(swimmer.shadow.x, sandTop));
        const kick = alive ? this.dart(swimmer, one.speed, body.max_speed, simulated) : 0;
        this.ripples.follow(index++, x, y, body.radius, kick, simulated);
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

    this.drawFocus(blend);
    this.ripples.render(this.root.scale.x);
  }

  listen(onPick: (target: Target | null) => void): void {
    this.onPick = onPick;
  }

  select(target: Target | null): void {
    this.selected = target;
  }

  private pickAt(event: FederatedPointerEvent): Target | null {
    const point = this.world.toLocal(event.global);
    let best: Target | null = null;
    let closest = Infinity;
    for (const [name, fish] of Object.entries(this.tank.state.fish)) {
      const body = this.tank.species[name]!;
      fish.forEach((one, index) => {
        if (!isAlive(one)) return;
        const size = this.swimmers[name]![index]!.sprite.variation.size;
        const reach = Math.max(body.radius * size * BODY_REACH, TAP_REACH / this.root.scale.x);
        const pose = poseOf(this.tank, { name, index }, this.blend);
        const dx = Math.cos(pose.heading) * one.speed;
        const dy = Math.sin(pose.heading) * one.speed;
        const distance = toSegment(
          point.x,
          point.y,
          pose.x - dx * TRAIL_SECONDS,
          pose.y - dy * TRAIL_SECONDS,
          pose.x + dx * LEAD_SECONDS,
          pose.y + dy * LEAD_SECONDS,
        );
        if (distance < reach && distance / reach < closest) {
          closest = distance / reach;
          best = { name, index };
        }
      });
    }
    return best;
  }

  private drawFocus(blend: number): void {
    this.focus.clear();
    this.halo.visible = false;
    const target = this.selected;
    if (!target) return;
    const one = this.tank.state.fish[target.name]![target.index]!;
    const senses = this.tank.senses[target.name]?.[target.index];
    if (!isAlive(one) || !senses) return;
    const body = this.tank.species[target.name]!;
    const { x, y, heading } = poseOf(this.tank, target, blend);
    const size = this.swimmers[target.name]![target.index]!.sprite.variation.size;
    this.halo.visible = true;
    this.halo.position.set(x, y);
    this.halo.width = this.halo.height = body.radius * size * 7;
    this.halo.alpha = 0.5 + 0.12 * Math.sin(this.time * 3);
    const range = body.vision_range;
    const slice = body.vision_angle / SECTORS;

    this.focus
      .moveTo(x, y)
      .arc(x, y, range, heading - body.vision_angle / 2, heading + body.vision_angle / 2)
      .closePath();
    this.focus.fill({ color: 0xffffff, alpha: 0.04 });
    for (let s = 0; s < SECTORS; s++) {
      const start = heading - body.vision_angle / 2 + s * slice;
      const seen: [number, number][] = [
        [senses[s]!, FOOD],
        [senses[SECTORS + s]!, THREAT],
      ];
      for (const [value, color] of seen) {
        if (value <= 0) continue;
        this.focus
          .moveTo(x, y)
          .arc(x, y, range, start, start + slice)
          .closePath();
        this.focus.fill({ color, alpha: 0.12 + 0.3 * value });
      }
    }
    for (let s = 0; s <= SECTORS; s++) {
      const edge = heading - body.vision_angle / 2 + s * slice;
      this.focus.moveTo(x, y).lineTo(x + Math.cos(edge) * range, y + Math.sin(edge) * range);
    }
    const end = heading + body.vision_angle / 2;
    this.focus
      .moveTo(x + Math.cos(end) * range, y + Math.sin(end) * range)
      .arc(x, y, range, end, end - body.vision_angle, true);
    this.focus.stroke({ width: 1, color: 0xffffff, alpha: 0.25 });

    WALL_FEELERS.forEach((turn, w) => {
      const wall = senses[3 * SECTORS + w]!;
      const angle = heading + turn;
      this.focus.moveTo(x, y).lineTo(x + Math.cos(angle) * range, y + Math.sin(angle) * range);
      this.focus.stroke({ width: 1 + 2 * wall, color: WALL, alpha: 0.25 + 0.6 * wall });
    });
    this.focus
      .circle(x, y, body.radius * size * 2.2)
      .stroke({ width: 1.5, color: 0xffffff, alpha: 0.6 });
  }

  private dart(swimmer: Swimmer, speed: number, maxSpeed: number, simulated: number): number {
    swimmer.since += simulated;
    if (speed === swimmer.lastSpeed) return 0;
    const span = Math.max(swimmer.since, this.config.time_step);
    const kick = dartStrength(speed - swimmer.lastSpeed, maxSpeed, span);
    swimmer.lastSpeed = speed;
    swimmer.since = 0;
    return kick;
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

function frame({ width, height }: WorldConfig): Graphics {
  const margin = 4000;
  return new Graphics()
    .rect(-margin, -margin, width + margin * 2, margin)
    .rect(-margin, height, width + margin * 2, margin)
    .rect(-margin, 0, margin, height)
    .rect(width, 0, margin, height)
    .fill(PAGE);
}

function shadowSprite(texture: Texture): Sprite {
  const shadow = new Sprite(texture);
  shadow.anchor.set(0.5);
  return shadow;
}

function placeShadow(shadow: Sprite, x: number, y: number, radius: number, sandTop: number): void {
  const drop = Math.max(0, sandTop - y);
  const height = Math.min(1, drop / 700);
  shadow.position.set(x + drop * LIGHT_SLANT, sandTop);
  shadow.width = radius * (4 + 5 * height);
  shadow.height = radius * (0.9 + 0.6 * height);
  shadow.alpha = 0.8 * (1 - height) ** 1.5 + 0.08;
}

export function toSegment(
  px: number,
  py: number,
  ax: number,
  ay: number,
  bx: number,
  by: number,
): number {
  const vx = bx - ax;
  const vy = by - ay;
  const length = vx * vx + vy * vy;
  const t = length > 0 ? Math.min(1, Math.max(0, ((px - ax) * vx + (py - ay) * vy) / length)) : 0;
  return Math.hypot(px - (ax + vx * t), py - (ay + vy * t));
}

function mix(from: number, to: number, blend: number): number {
  return from + (to - from) * blend;
}
