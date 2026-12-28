import { Application } from "pixi.js";
import { loadModel, populations } from "./model";
import { Closeup } from "./render/closeup";
import { Scene, type Target } from "./render/scene";
import { ecosystemRules, species, worldConfig } from "./sim/config";
import { EcosystemTank } from "./sim/ecosystemTank";
import { think } from "./sim/brain";
import { FISH_BRAIN } from "./sim/fishBrain";
import { isAlive } from "./sim/world";
import { createControls } from "./ui/controls";
import { element } from "./ui/dom";
import { Inspector } from "./ui/inspector";

const MAX_STEPS_PER_FRAME = 8;
const RESIZE_SETTLE_MS = 120;

async function start(): Promise<void> {
  const model = await loadModel(`${import.meta.env.BASE_URL}models/ecosystem.json`);
  const latest = model.generations.at(-1)!;
  const tank = new EcosystemTank(
    species,
    worldConfig,
    ecosystemRules,
    model.counts,
    populations(latest),
  );

  const host = document.querySelector<HTMLElement>("#tank")!;
  const app = new Application();
  await app.init({
    resizeTo: host,
    backgroundAlpha: 0,
    antialias: true,
    resolution: Math.min(window.devicePixelRatio, 2),
    autoDensity: true,
  });
  host.appendChild(app.canvas);
  let settle = 0;
  new ResizeObserver(() => {
    clearTimeout(settle);
    settle = window.setTimeout(() => app.resize(), RESIZE_SETTLE_MS);
  }).observe(host);
  app.canvas.style.touchAction = "manipulation";
  app.renderer.events.autoPreventDefault = false;

  const scene = new Scene(tank, worldConfig, app.renderer);
  app.stage.addChild(scene.root);
  const fit = () => scene.fit(app.screen.width, app.screen.height);
  app.renderer.on("resize", fit);
  fit();

  let target: Target | null = null;
  let lost = false;
  let closeup: Closeup | null = null;
  const choose = (picked: Target | null) => {
    target = picked;
    lost = false;
    scene.select(picked);
    controls.mark(picked?.name ?? null);
    if (picked) inspector.show(`${picked.name} #${picked.index + 1}`);
    else inspector.hide();
    if (picked && !closeup) {
      closeup = new Closeup(element<HTMLElement>("#closeup"), tank, worldConfig);
      void closeup.start();
    }
  };
  const cycle = (name: string, step: number) => {
    const fish = tank.state.fish[name]!;
    const from = target?.name === name ? target.index : -step;
    for (let k = 1; k <= fish.length; k++) {
      const index = (((from + step * k) % fish.length) + fish.length) % fish.length;
      if (isAlive(fish[index]!)) return choose({ name, index });
    }
  };
  const inspector = new Inspector(FISH_BRAIN, () => choose(null));
  scene.listen((picked) => {
    if (picked || inspector.open) choose(picked);
  });

  const controls = createControls(
    model.generations,
    (snapshot) => {
      tank.restock(populations(snapshot));
      choose(null);
    },
    cycle,
  );

  let pending = 0;
  app.ticker.add((ticker) => {
    const seconds = Math.min(ticker.deltaMS / 1000, 0.1);
    const simulated = controls.paused ? 0 : seconds * controls.speed;
    if (!controls.paused) {
      pending += simulated;
      let steps = 0;
      while (pending >= worldConfig.time_step && steps < MAX_STEPS_PER_FRAME) {
        tank.advance();
        pending -= worldConfig.time_step;
        steps += 1;
      }
      pending = Math.min(pending, worldConfig.time_step);
    }
    const blend = pending / worldConfig.time_step;
    scene.update(blend, simulated, controls.paused ? 0 : seconds);
    if (target && !lost) {
      const one = tank.state.fish[target.name]![target.index]!;
      const inputs = tank.senses[target.name]?.[target.index];
      if (!isAlive(one)) {
        lost = true;
        scene.select(null);
      }
      if (!lost && closeup && inspector.closeupShown) closeup.render(target, blend, simulated);
      if (inputs) {
        const genome = tank.brainOf(target.name, target.index);
        const body = tank.species[target.name]!;
        inspector.update(
          {
            alive: !lost,
            energy: one.energy / body.max_energy,
            speed: one.speed / body.max_speed,
            genome,
            inputs,
            thought: think(FISH_BRAIN, genome, inputs),
          },
          lost ? Infinity : seconds,
        );
      }
    }
    controls.show(
      Object.entries(model.counts).map(([name, count]) => ({
        name,
        count,
        alive: tank.alive(name),
        meals: tank.meals[name] ?? 0,
      })),
    );
  });
}

start().catch((error: unknown) => {
  document.querySelector("#tank")!.textContent = `Could not start the aquarium: ${String(error)}`;
  throw error;
});
