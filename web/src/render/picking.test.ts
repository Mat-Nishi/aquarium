import { describe, expect, it } from "vitest";
import { toSegment } from "./scene";

describe("toSegment", () => {
  it("measures straight to the nearest point along the trail", () => {
    expect(toSegment(5, 3, 0, 0, 10, 0)).toBeCloseTo(3);
  });

  it("measures to the closest end when the point is past it", () => {
    expect(toSegment(13, 4, 0, 0, 10, 0)).toBeCloseTo(5);
    expect(toSegment(-3, -4, 0, 0, 10, 0)).toBeCloseTo(5);
  });

  it("treats a still fish as a single point", () => {
    expect(toSegment(3, 4, 0, 0, 0, 0)).toBeCloseTo(5);
  });
});
