import { describe, expect, it } from "vitest";
import { projectUV } from "@/lib/uv";
import type { SceneObject } from "@/lib/scene3d";

function obj(over: Partial<SceneObject> = {}): SceneObject {
  return {
    id: "o1",
    name: "Cube",
    kind: "mesh",
    transform: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [1, 1, 1] },
    color: "#fff",
    visible: true,
    ...over,
  };
}

describe("projectUV", () => {
  it("returns null when the object has no mesh", () => {
    expect(projectUV(obj())).toBeNull();
    expect(projectUV(obj({ mesh: { vertices: [], faces: [] } }))).toBeNull();
  });

  it("maps every vertex into the [0,1] square and keeps faces", () => {
    const cube = obj({
      mesh: {
        vertices: [
          [-1, -1, -1],
          [1, -1, -1],
          [1, 1, -1],
          [-1, 1, 1],
        ],
        faces: [[0, 1, 2], [0, 2, 3]],
      },
    });
    const uv = projectUV(cube);
    expect(uv).not.toBeNull();
    expect(uv!.points).toHaveLength(4);
    expect(uv!.faces).toEqual([
      [0, 1, 2],
      [0, 2, 3],
    ]);
    for (const [u, v] of uv!.points) {
      expect(u).toBeGreaterThanOrEqual(0);
      expect(u).toBeLessThanOrEqual(1);
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThanOrEqual(1);
    }
    // Corners should hit the extremes of the square.
    const us = uv!.points.map((p) => p[0]);
    expect(Math.min(...us)).toBeCloseTo(0);
    expect(Math.max(...us)).toBeCloseTo(1);
  });

  it("picks the two widest axes for a flat plane", () => {
    const plane = obj({
      mesh: {
        vertices: [
          [-2, 0, -1],
          [2, 0, -1],
          [2, 0, 1],
        ],
        faces: [[0, 1, 2]],
      },
    });
    const uv = projectUV(plane);
    expect(uv!.axes).toEqual({ u: 0, v: 2 });
  });
});
