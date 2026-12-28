import { type BrainShape, inputWeight, outputWeight, type Thought } from "../sim/brain";
import { describeOutputs, INPUT_GROUPS, OUTPUT_LABELS } from "./brainLabels";
import { element } from "./dom";

export interface Reading {
  readonly alive: boolean;
  readonly energy: number;
  readonly speed: number;
  readonly genome: readonly number[];
  readonly inputs: readonly number[];
  readonly thought: Thought;
}

const POSITIVE = [255, 170, 70];
const NEGATIVE = [90, 170, 255];
const TEXT = "#c9dbe6";
const MUTED = "#7f98a8";
const LABELS_WIDTH = 120;
const TOP = 26;
const ROW = 16;
const GROUP_GAP = 5;
const REDRAW_EVERY = 0.1;
const FOLDED_KEY = "closeup-folded";

export class Inspector {
  private readonly panel = element<HTMLElement>("#inspector");
  private readonly title = element<HTMLElement>("#inspector-title");
  private readonly status = element<HTMLElement>("#inspector-status");
  private readonly canvas = element<HTMLCanvasElement>("#brain");
  private readonly context = this.canvas.getContext("2d")!;
  private readonly closeup = element<HTMLElement>(".closeup");
  private readonly closeupToggle = element<HTMLButtonElement>("#closeup-toggle");
  private sinceDrawn = Infinity;

  constructor(
    private readonly shape: BrainShape,
    onClose: () => void,
  ) {
    element<HTMLButtonElement>("#inspector-close").addEventListener("click", onClose);
    this.fold(localStorage.getItem(FOLDED_KEY) === "1");
    this.closeupToggle.addEventListener("click", () => {
      this.fold(this.closeupShown);
      localStorage.setItem(FOLDED_KEY, this.closeupShown ? "0" : "1");
    });
  }

  private fold(folded: boolean): void {
    this.closeup.classList.toggle("folded", folded);
    this.closeupToggle.setAttribute("aria-expanded", String(!folded));
  }

  get closeupShown(): boolean {
    return !this.closeup.classList.contains("folded");
  }

  get open(): boolean {
    return this.panel.classList.contains("open");
  }

  show(title: string): void {
    this.title.textContent = title;
    this.panel.classList.add("open");
    this.panel.inert = false;
    this.sinceDrawn = Infinity;
  }

  hide(): void {
    this.panel.classList.remove("open");
    this.panel.inert = true;
  }

  update(reading: Reading, seconds: number): void {
    this.sinceDrawn += seconds;
    if (this.sinceDrawn < REDRAW_EVERY) return;
    this.sinceDrawn = 0;
    this.status.textContent = reading.alive
      ? `Energy ${percent(reading.energy)} · Speed ${percent(reading.speed)}`
      : "This fish has died. Pick another one.";
    this.draw(reading);
  }

  private draw(reading: Reading): void {
    const { canvas, context, shape } = this;
    const rows = shape.inputs * ROW + (INPUT_GROUPS.length - 1) * GROUP_GAP;
    const width = canvas.clientWidth;
    const height = TOP + rows + 10;
    const ratio = window.devicePixelRatio || 1;
    if (
      canvas.width !== Math.round(width * ratio) ||
      canvas.height !== Math.round(height * ratio)
    ) {
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.height = `${height}px`;
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, width, height);
    context.font = "11px system-ui, sans-serif";
    context.textBaseline = "middle";

    const inputY: number[] = [];
    let y = TOP + ROW / 2;
    INPUT_GROUPS.forEach((group) => {
      group.labels.forEach(() => {
        inputY.push(y);
        y += ROW;
      });
      y += GROUP_GAP;
    });
    const inputX = LABELS_WIDTH + 8;
    const outputX = width - 76;
    const hiddenX = (inputX + outputX) / 2;
    const hiddenY = spread(shape.hidden, TOP + 4, TOP + rows - 4);
    const outputY = spread(shape.outputs, TOP + rows * 0.35, TOP + rows * 0.65);
    const { hidden, outputs } = reading.thought;

    const inbound = (n: number, i: number) =>
      inputWeight(shape, reading.genome, n, i) * reading.inputs[i]!;
    const outbound = (o: number, n: number) =>
      outputWeight(shape, reading.genome, o, n) * hidden[n]!;
    const strongestIn = strongest(shape.hidden, shape.inputs, inbound);
    const strongestOut = strongest(shape.outputs, shape.hidden, outbound);
    for (let n = 0; n < shape.hidden; n++) {
      for (let i = 0; i < shape.inputs; i++) {
        link(context, inputX, inputY[i]!, hiddenX, hiddenY[n]!, inbound(n, i) / strongestIn);
      }
    }
    for (let o = 0; o < shape.outputs; o++) {
      for (let n = 0; n < shape.hidden; n++) {
        link(context, hiddenX, hiddenY[n]!, outputX, outputY[o]!, outbound(o, n) / strongestOut);
      }
    }

    context.fillStyle = MUTED;
    context.textAlign = "left";
    context.fillText("Senses", 0, 10);
    context.textAlign = "center";
    context.fillText("Hidden", hiddenX, 10);
    context.textAlign = "right";
    context.fillText("Actions", width, 10);

    let row = 0;
    for (const group of INPUT_GROUPS) {
      context.textAlign = "left";
      context.fillStyle = TEXT;
      context.fillText(group.name, 0, inputY[row]!);
      context.textAlign = "right";
      group.labels.forEach((label) => {
        context.fillStyle = MUTED;
        context.fillText(label, LABELS_WIDTH - 4, inputY[row]!);
        neuron(context, inputX, inputY[row]!, reading.inputs[row]!, 5);
        row += 1;
      });
    }
    hiddenY.forEach((at, n) => neuron(context, hiddenX, at, hidden[n]!, 6));
    const described = describeOutputs(outputs);
    outputY.forEach((at, o) => {
      neuron(context, outputX, at, outputs[o]!, 8);
      context.textAlign = "left";
      context.fillStyle = TEXT;
      context.fillText(OUTPUT_LABELS[o]!, outputX + 13, at - 7);
      context.fillStyle = MUTED;
      context.fillText(described[o]!, outputX + 13, at + 7);
    });
  }
}

function link(
  context: CanvasRenderingContext2D,
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  strength: number,
): void {
  const size = Math.abs(strength);
  if (size < 0.04) return;
  context.strokeStyle = colour(strength, 0.15 + 0.75 * size);
  context.lineWidth = 0.4 + 2.6 * size;
  context.beginPath();
  context.moveTo(x1, y1);
  context.lineTo(x2, y2);
  context.stroke();
}

function neuron(
  context: CanvasRenderingContext2D,
  x: number,
  y: number,
  value: number,
  radius: number,
): void {
  context.fillStyle = "#06192a";
  context.beginPath();
  context.arc(x, y, radius, 0, Math.PI * 2);
  context.fill();
  context.fillStyle = colour(value, Math.min(1, Math.abs(value)));
  context.fill();
  context.strokeStyle = "rgba(201, 219, 230, 0.5)";
  context.lineWidth = 1;
  context.stroke();
}

function colour(value: number, alpha: number): string {
  const [r, g, b] = value >= 0 ? POSITIVE : NEGATIVE;
  return `rgba(${r}, ${g}, ${b}, ${alpha.toFixed(3)})`;
}

function strongest(
  rows: number,
  columns: number,
  value: (row: number, column: number) => number,
): number {
  let most = 1e-6;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < columns; c++) most = Math.max(most, Math.abs(value(r, c)));
  }
  return most;
}

function spread(count: number, from: number, to: number): number[] {
  if (count === 1) return [(from + to) / 2];
  return Array.from({ length: count }, (_, i) => from + ((to - from) * i) / (count - 1));
}

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}
