import { worldConfig } from "./sim/config";

const canvas = document.querySelector<HTMLCanvasElement>("#tank");
if (!canvas) throw new Error("Missing #tank canvas");

canvas.width = worldConfig.width;
canvas.height = worldConfig.height;
