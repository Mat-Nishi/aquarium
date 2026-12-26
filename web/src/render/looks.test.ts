import { expect, test } from "vitest";
import { dim, vary } from "./fishArt";
import { seeded } from "./random";
import { dartStrength } from "./ripples";

test("fish of one species vary slightly in size and colour", () => {
  const random = seeded(1);
  const looks = Array.from({ length: 200 }, () => vary(random));
  const sizes = looks.map((look) => look.size);
  const reds = looks.map((look) => look.tint >> 16);

  expect(Math.min(...sizes)).toBeGreaterThanOrEqual(0.88);
  expect(Math.max(...sizes)).toBeLessThanOrEqual(1.12);
  expect(Math.max(...sizes) - Math.min(...sizes)).toBeGreaterThan(0.15);
  expect(Math.min(...reds)).toBeGreaterThan(200);
  expect(new Set(looks.map((look) => look.tint)).size).toBeGreaterThan(100);
});

test("the same seed gives the same fish", () => {
  expect(vary(seeded(5))).toEqual(vary(seeded(5)));
});

test("dimming scales every channel", () => {
  expect(dim(0xff8040, 0.5)).toBe(0x804020);
  expect(dim(0xff8040, 2)).toBe(0xff8040);
});

test("only sudden bursts of speed make ripples", () => {
  const step = 0.05;
  expect(dartStrength(160 * 1 * step, 160, step)).toBe(0);
  expect(dartStrength(160 * 1.6 * step, 160, step)).toBeCloseTo(0.5);
  expect(dartStrength(160 * 3 * step, 160, step)).toBe(1);
  expect(dartStrength(-160, 160, step)).toBe(0);
  expect(dartStrength(160, 160, 0)).toBe(0);
});
