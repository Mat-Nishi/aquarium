import type { Snapshot } from "../model";

export interface Controls {
  readonly speed: number;
  readonly paused: boolean;
  showMeals(meals: number): void;
}

export function createControls(
  generations: readonly Snapshot[],
  onGeneration: (snapshot: Snapshot) => void,
): Controls {
  const generationPicker = element<HTMLSelectElement>("#generation");
  const speedPicker = element<HTMLSelectElement>("#speed");
  const pauseButton = element<HTMLButtonElement>("#pause");
  const meals = element<HTMLOutputElement>("#meals");

  generations.forEach((snapshot, i) => {
    generationPicker.add(new Option(`Generation ${snapshot.generation}`, String(i)));
  });
  generationPicker.value = String(generations.length - 1);
  generationPicker.addEventListener("change", () => {
    onGeneration(generations[Number(generationPicker.value)]!);
  });

  const state = {
    speed: Number(speedPicker.value),
    paused: false,
    showMeals: (count: number) => {
      meals.value = String(count);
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
