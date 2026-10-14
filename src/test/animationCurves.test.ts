import { describe, expect, it } from "vitest";
import {
  buildCurveGroups,
  countCurves,
  curveValueRange,
  type CurveGroup,
} from "@/lib/animationCurves";
import type { Scene, SceneObject } from "@/lib/scene3d";

function meshObject(over: Partial<SceneObject> = {}): SceneObject {
  return {
    id: "obj-1",
    name: "Cube",
    kind: "mesh",
    transform: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [1, 1, 1] },
    color: "#ffffff",
    visible: true,
    ...over,
  };
}

function scene(objects: SceneObject[]): Scene {
  return { objects, activeCameraId: "" };
}

describe("buildCurveGroups", () => {
  it("splits each animated channel into X/Y/Z curves", () => {
    const obj = meshObject({
      anim: {
        pos: {
          frames: [0, 24],
          values: [
            [0, 1, 2],
            [10, 11, 12],
          ],
          interpolation: "linear",
        },
      },
    });
    const groups = buildCurveGroups(scene([obj]));
    expect(groups).toHaveLength(1);
    expect(groups[0].objectName).toBe("Cube");
    expect(groups[0].channelLabel).toBe("Location");
    expect(groups[0].curves).toHaveLength(3);
    expect(groups[0].curves[0].axis).toBe("X");
    expect(groups[0].curves[0].keys).toEqual([
      { frame: 0, value: 0 },
      { frame: 24, value: 10 },
    ]);
    expect(groups[0].curves[2].keys[1].value).toBe(12);
    expect(groups[0].interpolation).toBe("linear");
  });

  it("ignores objects without animation and empty tracks", () => {
    const plain = meshObject({ id: "obj-2", name: "Empty" });
    const emptyTrack = meshObject({
      id: "obj-3",
      anim: { rot: { frames: [], values: [], interpolation: "smooth" } },
    });
    expect(buildCurveGroups(scene([plain, emptyTrack]))).toEqual([]);
  });

  it("keeps keys sorted even if the track is out of order", () => {
    const obj = meshObject({
      anim: {
        scl: {
          frames: [48, 0, 24],
          values: [
            [3, 3, 3],
            [1, 1, 1],
            [2, 2, 2],
          ],
          interpolation: "smooth" as const,
        },
      },
    });
    const groups = buildCurveGroups(scene([obj]));
    expect(groups[0].curves[0].keys.map((k) => k.frame)).toEqual([0, 24, 48]);
  });
});

describe("curveValueRange", () => {
  it("pads the min/max of all key values", () => {
    const obj = meshObject({
      anim: {
        pos: {
          frames: [0, 24],
          values: [
            [0, -5, 0],
            [10, 5, 0],
          ],
          interpolation: "linear" as const,
        },
      },
    });
    const range = curveValueRange(buildCurveGroups(scene([obj])));
    expect(range.min).toBeLessThan(-5);
    expect(range.max).toBeGreaterThan(10);
  });

  it("returns a symmetric fallback for a flat/empty range", () => {
    expect(curveValueRange([])).toEqual({ min: -1, max: 1 });
    const flat = buildCurveGroups(
      scene([
        meshObject({
          anim: {
            pos: {
              frames: [0, 10],
              values: [
                [4, 4, 4],
                [4, 4, 4],
              ],
              interpolation: "linear" as const,
            },
          },
        }),
      ]),
    );
    const range = curveValueRange(flat);
    expect(range.min).toBeLessThan(4);
    expect(range.max).toBeGreaterThan(4);
  });
});

describe("countCurves", () => {
  it("counts every axis curve in every group", () => {
    const groups: CurveGroup[] = buildCurveGroups(
      scene([
        meshObject({
          anim: {
            pos: { frames: [0], values: [[1, 2, 3]], interpolation: "linear" as const },
            rot: { frames: [0], values: [[1, 2, 3]], interpolation: "linear" as const },
          },
        }),
      ]),
    );
    expect(countCurves(groups)).toBe(6);
  });
});
