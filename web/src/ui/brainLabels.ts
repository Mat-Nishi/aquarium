import { SECTORS } from "../sim/sensors";

export interface InputGroup {
  readonly name: string;
  readonly labels: readonly string[];
}

const SECTOR_LABELS = ["far left", "left", "ahead", "right", "far right"];

export const INPUT_GROUPS: readonly InputGroup[] = [
  { name: "Food", labels: SECTOR_LABELS.slice(0, SECTORS) },
  { name: "Threats", labels: SECTOR_LABELS.slice(0, SECTORS) },
  { name: "Own kind", labels: SECTOR_LABELS.slice(0, SECTORS) },
  { name: "Walls", labels: ["left", "ahead", "right"] },
  { name: "Body", labels: ["energy", "speed", "height"] },
  { name: "Facing", labels: ["down", "right"] },
];

export const OUTPUT_LABELS = ["Turn", "Thrust"] as const;

export function describeOutputs([turn, thrust]: readonly number[]): string[] {
  const steer =
    Math.abs(turn!) < 0.05
      ? "straight"
      : `${turn! > 0 ? "right" : "left"} ${Math.abs(turn!).toFixed(2)}`;
  return [steer, `${(((thrust! + 1) / 2) * 100).toFixed(0)}%`];
}
