import type { Snapshot } from "../model";
import { element } from "./dom";

export interface Tally {
  readonly name: string;
  readonly alive: number;
  readonly count: number;
  readonly meals: number;
}

export interface Controls {
  readonly speed: number;
  readonly paused: boolean;
  show(tallies: readonly Tally[]): void;
}

const MEAL_WORDS: Record<string, string> = { barracuda: "caught" };

export function createControls(
  generations: readonly Snapshot[],
  onGeneration: (snapshot: Snapshot) => void,
): Controls {
  const slider = element<HTMLInputElement>("#generation");
  const shown = element<HTMLOutputElement>("#generation-shown");
  const speeds = [...document.querySelectorAll<HTMLButtonElement>("[data-speed]")];
  const pauseButton = element<HTMLButtonElement>("#pause");
  const badge = element<HTMLElement>("#paused-badge");
  const stats = element<HTMLElement>("#stats");

  slider.max = String(generations.length - 1);
  slider.value = slider.max;
  const marks = element<HTMLDataListElement>("#generation-marks");
  generations.forEach((snapshot, i) =>
    marks.append(new Option(String(snapshot.generation), String(i))),
  );
  const label = () => {
    shown.value = String(generations[Number(slider.value)]!.generation);
  };
  label();
  slider.addEventListener("input", label);
  slider.addEventListener("change", () => onGeneration(generations[Number(slider.value)]!));

  const tallies = new Map<string, HTMLElement>();
  const state = {
    speed: 1,
    paused: false,
    show: (counts: readonly Tally[]) => {
      for (const { name, alive, count, meals } of counts) {
        let tally = tallies.get(name);
        if (!tally) {
          tally = document.createElement("span");
          tally.className = `tally ${name}`;
          tally.append(document.createElement("b"), document.createElement("span"));
          tally.firstChild!.textContent = name;
          stats.append(tally);
          tallies.set(name, tally);
        }
        const text = `${alive}/${count} alive · ${Math.floor(meals)} ${MEAL_WORDS[name] ?? "eaten"}`;
        if (tally.lastChild!.textContent !== text) tally.lastChild!.textContent = text;
      }
    },
  };
  for (const button of speeds) {
    button.addEventListener("click", () => {
      state.speed = Number(button.dataset.speed);
      for (const other of speeds) other.setAttribute("aria-pressed", String(other === button));
    });
  }
  pauseButton.addEventListener("click", () => {
    state.paused = !state.paused;
    pauseButton.textContent = state.paused ? "Play" : "Pause";
    badge.hidden = !state.paused;
  });
  createMenu();
  return state;
}

function createMenu(): void {
  const menu = element<HTMLElement>(".menu");
  const toggle = element<HTMLButtonElement>("#menu-toggle");
  const panel = element<HTMLElement>("#menu-panel");
  const setOpen = (open: boolean) => {
    menu.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", String(open));
    panel.inert = !open;
  };
  toggle.addEventListener("click", () => setOpen(!menu.classList.contains("open")));
  document.addEventListener("pointerdown", (event) => {
    if (!menu.contains(event.target as Node)) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setOpen(false);
  });
}
