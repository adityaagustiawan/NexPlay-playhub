// uv.ts — pure planar UV unwrap for the Image/UV editor.
//
// NexPlay meshes carry no authored UVs, so a "box" projection onto the two
// widest local axes is used to lay a mesh out inside the [0,1] UV square. Pure
// and deterministic so it can be unit-tested and reused by any viewer.
import type { SceneObject, Vec3 } from "./scene3d";

export interface UvUnwrap {
  /** Per-vertex UV in [0,1], parallel to the mesh's vertices. */
  points: [number, number][];
  /** Faces as vertex-index lists (same as the source mesh). */
  faces: number[][];
  /** The local axis indices mapped to U and V. */
  axes: { u: 0 | 1 | 2; v: 0 | 1 | 2 };
}

/** Planar-unwrap a mesh's local vertices into the [0,1] UV square. */
export function projectUV(obj: SceneObject): UvUnwrap | null {
  const mesh = obj.mesh;
  if (!mesh || mesh.vertices.length === 0) return null;
  let minX = Infinity,
    minY = Infinity,
    minZ = Infinity,
    maxX = -Infinity,
    maxY = -Infinity,
    maxZ = -Infinity;
  for (const v of mesh.vertices) {
    minX = Math.min(minX, v[0]);
    maxX = Math.max(maxX, v[0]);
    minY = Math.min(minY, v[1]);
    maxY = Math.max(maxY, v[1]);
    minZ = Math.min(minZ, v[2]);
    maxZ = Math.max(maxZ, v[2]);
  }
  // Pick the two widest axes so the unwrap fills the square (box projection).
  const extents: { span: number; axis: 0 | 1 | 2 }[] = [
    { span: maxX - minX, axis: 0 },
    { span: maxY - minY, axis: 1 },
    { span: maxZ - minZ, axis: 2 },
  ];
  extents.sort((a, b) => b.span - a.span);
  const u = extents[0];
  const v = extents[1];
  const spanU = u.span || 1;
  const spanV = v.span || 1;
  const mins = [minX, minY, minZ];
  const points = mesh.vertices.map((vert: Vec3) => {
    const uu = (vert[u.axis] - mins[u.axis]) / spanU;
    const vv = (vert[v.axis] - mins[v.axis]) / spanV;
    return [uu, 1 - vv] as [number, number];
  });
  return { points, faces: mesh.faces, axes: { u: u.axis, v: v.axis } };
}
