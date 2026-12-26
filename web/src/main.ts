import { Application } from "pixi.js";
import { loadModel, populations } from "./model";
import { Scene } from "./render/scene";
import { ecosystemRules, species, worldConfig } from "./sim/config";
import { EcosystemTank } from "./sim/ecosystemTank";
import { createControls } from "./ui/controls";

const MAX_STEPS_PER_FRAME = 8;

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
  new ResizeObserver(() => app.resize()).observe(host);
  app.canvas.style.touchAction = "manipulation";
  app.renderer.events.autoPreventDefault = false;

  const scene = new Scene(tank, worldConfig, app.renderer);
  app.stage.addChild(scene.root);
  const fit = () => scene.fit(app.screen.width, app.screen.height);
  app.renderer.on("resize", fit);
  fit();

  const controls = createControls(model.generations, (snapshot) =>
    tank.restock(populations(snapshot)),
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
    scene.update(pending / worldConfig.time_step, simulated, seconds);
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
