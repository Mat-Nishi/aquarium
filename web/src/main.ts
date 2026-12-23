import { Application } from "pixi.js";
import { loadModel } from "./model";
import { Scene } from "./render/scene";
import { species, worldConfig } from "./sim/config";
import { Tank } from "./sim/tank";
import { createControls } from "./ui/controls";

const FISH_COUNT = 10;
const MAX_STEPS_PER_FRAME = 8;

async function start(): Promise<void> {
  const model = await loadModel(`${import.meta.env.BASE_URL}models/minnow.json`);
  const latest = model.generations.at(-1)!;
  const tank = new Tank(species[model.species]!, worldConfig, latest.genomes, FISH_COUNT);

  const host = document.querySelector<HTMLElement>("#tank")!;
  const app = new Application();
  await app.init({ resizeTo: host, backgroundAlpha: 0, antialias: true });
  host.appendChild(app.canvas);

  const scene = new Scene(tank, worldConfig);
  app.stage.addChild(scene.root);
  const fit = () => scene.fit(app.screen.width, app.screen.height, worldConfig);
  app.renderer.on("resize", fit);
  fit();

  const controls = createControls(model.generations, (snapshot) => tank.restock(snapshot.genomes));

  let pending = 0;
  app.ticker.add((ticker) => {
    if (!controls.paused) {
      pending += (ticker.deltaMS / 1000) * controls.speed;
      let steps = 0;
      while (pending >= worldConfig.time_step && steps < MAX_STEPS_PER_FRAME) {
        tank.advance();
        pending -= worldConfig.time_step;
        steps += 1;
      }
      pending = Math.min(pending, worldConfig.time_step);
    }
    scene.update(pending / worldConfig.time_step);
    controls.showMeals(tank.meals);
  });
}

start().catch((error: unknown) => {
  document.querySelector("#tank")!.textContent = `Could not start the aquarium: ${String(error)}`;
  throw error;
});
