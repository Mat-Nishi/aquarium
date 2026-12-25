import type { Snapshot } from "../model";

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
  const generationPicker = element<HTMLSelectElement>("#generation");
  const speedPicker = element<HTMLSelectElement>("#speed");
  const pauseButton = element<HTMLButtonElement>("#pause");
  const stats = element<HTMLOutputElement>("#stats");

  generations.forEach((snapshot, i) => {
    generationPicker.add(new Option(`Generation ${snapshot.generation}`, String(i)));
  });
  generationPicker.value = String(generations.length - 1);
  generationPicker.addEventListener("change", () => {
    onGeneration(generations[Number(generationPicker.value)]!);
  });

  let shown = "";
  const state = {
    speed: Number(speedPicker.value),
    paused: false,
    show: (tallies: readonly Tally[]) => {
      const text = tallies
        .map(({ name, alive, count, meals }) => {
          const word = MEAL_WORDS[name] ?? "eaten";
          return `${name} ${alive}/${count} alive, ${Math.floor(meals)} ${word}`;
        })
        .join(" · ");
      if (text !== shown) stats.value = shown = text;
    },
  };
  speedPicker.addEventListener("change", () => {
    state.speed = Number(speedPicker.value);
  });
  pauseButton.addEventListener("click", () => {
    state.paused = !state.paused;
    pauseButton.textContent = state.paused ? "Play" : "Pause";
  });
  return state;
}

function element<T extends Element>(selector: string): T {
  const found = document.querySelector<T>(selector);
  if (!found) throw new Error(`missing ${selector}`);
  return found;
}
