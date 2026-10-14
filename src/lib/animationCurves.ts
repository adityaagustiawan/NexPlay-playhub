// animationCurves.ts — pure helpers that turn a 3D scene's keyframe tracks into
// plottable F-curves for the Graph Editor. No React/canvas so it is unit-tested.
import type { Scene, SceneAnimation } from "./scene3d";

export type Channel = "pos" | "rot" | "scl";
export type Axis = "X" | "Y" | "Z";

export interface CurveKey {
  frame: number;
  value: number;
}

/** One animated value over time (a single axis of a single channel). */
export interface GraphCurve {
  /** Stable id, e.g. "obj-3:pos:X". */
  id: string;
  axis: Axis;
  /** Plot colour (X red, Y green, Z blue — Blender's convention). */
  color: string;
  keys: CurveKey[];
}

/** All curves for one channel of one object, grouped for the legend. */
export interface CurveGroup {
  id: string;
  objectId: string;
  objectName: string;
  channel: Channel;
  /** "Location" / "Rotation" / "Scale". */
  channelLabel: string;
  /** How key segments are drawn between points. */
  interpolation: "linear" | "smooth";
  curves: GraphCurve[];
}

export const AXIS_COLOR: Record<Axis, string> = {
  X: "#f06a6a",
  Y: "#84d47a",
  Z: "#5aa0f0",
};

const AXES: Axis[] = ["X", "Y", "Z"];
const AXIS_INDEX: Record<Axis, 0 | 1 | 2> = { X: 0, Y: 1, Z: 2 };

const CHANNEL_LABEL: Record<Channel, string> = {
  pos: "Location",
  rot: "Rotation",
  scl: "Scale",
};

const CHANNELS: Channel[] = ["pos", "rot", "scl"];

/** Build every plottable curve in the scene (empty when nothing is animated). */
export function buildCurveGroups(scene: Scene): CurveGroup[] {
  const groups: CurveGroup[] = [];
  for (const obj of scene.objects) {
    const anim: SceneAnimation | undefined = obj.anim;
    if (!anim) continue;
    CHANNELS.forEach((channel) => {
      const track = anim[channel];
      if (!track || track.frames.length === 0) return;
      const curves: GraphCurve[] = AXES.map((axis) => {
        const idx = AXIS_INDEX[axis];
        return {
          id: `${obj.id}:${channel}:${axis}`,
          axis,
          color: AXIS_COLOR[axis],
          keys: track.frames
            .map((frame, i) => ({ frame, value: track.values[i]?.[idx] ?? 0 }))
            .sort((a, b) => a.frame - b.frame),
        };
      });
      groups.push({
        id: `${obj.id}:${channel}`,
        objectId: obj.id,
        objectName: obj.name,
        channel,
        channelLabel: CHANNEL_LABEL[channel],
        interpolation: track.interpolation ?? "smooth",
        curves,
      });
    });
  }
  return groups;
}

/**
 * Min/max across every key value in the groups. When there are no keys (or a
 * flat line) a symmetric fallback range is returned so the plot still renders.
 */
export function curveValueRange(groups: CurveGroup[]): { min: number; max: number } {
  let min = Infinity;
  let max = -Infinity;
  for (const g of groups) {
    for (const c of g.curves) {
      for (const k of c.keys) {
        if (k.value < min) min = k.value;
        if (k.value > max) max = k.value;
      }
    }
  }
  if (!Number.isFinite(min) || !Number.isFinite(max)) return { min: -1, max: 1 };
  if (max - min < 1e-6) {
    const pad = Math.max(1, Math.abs(max) * 0.5);
    return { min: min - pad, max: max + pad };
  }
  const pad = (max - min) * 0.12;
  return { min: min - pad, max: max + pad };
}

/** Number of curves currently drawn (for the legend / empty state). */
export function countCurves(groups: CurveGroup[]): number {
  return groups.reduce((n, g) => n + g.curves.length, 0);
}
