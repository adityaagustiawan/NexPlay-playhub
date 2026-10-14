// GraphEditor.tsx — a real F-Curve editor for the Animation workspace.
//
// It plots the selected scene's keyframe tracks as curves (X red / Y green /
// Z blue, Blender-style), with value + frame gridlines, keyframe dots and a
// draggable playhead that scrubs the shared timeline. It is read-only geometry
// (editing happens via the timeline / gizmo), but it visualises exactly the
// animation data the viewport evaluates.
import { useMemo, useRef, useState } from "react";
import { LineChart } from "lucide-react";
import type { Scene } from "@/lib/scene3d";
import { buildCurveGroups, countCurves, curveValueRange } from "@/lib/animationCurves";

interface Props {
  scene: Scene;
  frame: number;
  endFrame: number;
  onFrameChange: (frame: number) => void;
}

const W = 640;
const H = 220;
const PAD_L = 44;
const PAD_R = 12;
const PAD_T = 12;
const PAD_B = 20;

/** Sample a smooth (smoothstep) or linear segment, matching `evaluateTrack`. */
function segmentPoint(t: number, va: number, vb: number, interpolation: "linear" | "smooth"): number {
  const e = interpolation === "smooth" ? t * t * (3 - 2 * t) : t;
  return va + (vb - va) * e;
}

export function GraphEditor({ scene, frame, endFrame, onFrameChange }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [scrubbing, setScrubbing] = useState(false);
  const [hidden, setHidden] = useState<Set<string>>(new Set());

  const groups = useMemo(() => buildCurveGroups(scene), [scene]);
  const range = useMemo(() => curveValueRange(groups), [groups]);
  const total = countCurves(groups);

  const plotW = W - PAD_L - PAD_R;
  const plotH = H - PAD_T - PAD_B;
  const span = range.max - range.min || 1;

  const xOf = (f: number) => PAD_L + (endFrame > 0 ? Math.max(0, Math.min(1, f / endFrame)) : 0) * plotW;
  const yOf = (v: number) => PAD_T + (1 - (v - range.min) / span) * plotH;

  const scrubTo = (clientX: number) => {
    const el = svgRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const frac = (clientX - rect.left) / rect.width;
    // Account for horizontal padding so the mapping matches the grid.
    const plotFrac = (frac * W - PAD_L) / plotW;
    onFrameChange(Math.round(Math.max(0, Math.min(1, plotFrac)) * endFrame));
  };

  const toggle = (id: string) =>
    setHidden((h) => {
      const next = new Set(h);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  // Value gridlines (4 rows) + frame gridlines (about every 24 frames).
  const valueLines: { v: number; y: number }[] = [];
  for (let i = 0; i <= 4; i++) {
    const v = range.min + (span * i) / 4;
    valueLines.push({ v, y: yOf(v) });
  }
  const frameStep = endFrame > 240 ? 48 : 24;
  const frameLines: { f: number; x: number }[] = [];
  for (let f = 0; f <= endFrame; f += frameStep) frameLines.push({ f, x: xOf(f) });

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-[#282828] text-[11px] text-[#d0d0d0] select-none">
      <div className="flex h-7 shrink-0 items-center gap-2 border-b border-[#1d1d1d] bg-[#303030] px-3 font-heading uppercase tracking-wide text-[#b8b8b8]">
        <LineChart size={12} className="text-[#5aa0f0]" />
        Graph Editor
        <span className="ml-auto normal-case tracking-normal text-[10px] text-[#7a7a7a]">
          frame {Math.round(frame)}
        </span>
      </div>

      {total === 0 ? (
        <div className="flex flex-1 items-center justify-center px-6 text-center text-[#8f8f8f]">
          No F-curves yet. Select a 3D object and press{" "}
          <kbd className="mx-1 rounded border border-[#4a4a4a] px-1 text-[#b8b8b8]">I</kbd> to insert
          Location / Rotation / Scale keys.
        </div>
      ) : (
        <div className="flex min-h-0 flex-1">
          {/* Legend */}
          <div className="w-44 shrink-0 overflow-y-auto border-r border-[#1d1d1d] bg-[#2b2b2b] px-2 py-1.5">
            {groups.map((g) => (
              <div key={g.id} className="mb-1.5">
                <div className="truncate px-1 text-[10px] font-medium text-[#c8c8c8]">
                  {g.objectName} · {g.channelLabel}
                </div>
                {g.curves.map((c) => {
                  const off = hidden.has(c.id);
                  return (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => toggle(c.id)}
                      title={`${c.axis} — click to ${off ? "show" : "hide"}`}
                      className={`ml-2 flex w-[calc(100%-0.5rem)] items-center gap-1.5 rounded-[3px] px-1 py-0.5 text-left ${
                        off ? "text-[#5f5f5f]" : "text-[#b0b0b0] hover:bg-[#3a3a3a]"
                      }`}
                    >
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ backgroundColor: off ? "#4a4a4a" : c.color }}
                      />
                      <span className={off ? "line-through" : ""}>
                        {g.channelLabel} {c.axis}
                      </span>
                      <span className="ml-auto tabular-nums text-[9px] text-[#6f6f6f]">
                        {c.keys.length}
                      </span>
                    </button>
                  );
                })}
              </div>
            ))}
          </div>

          {/* Plot */}
          <div className="relative min-h-0 flex-1 overflow-hidden bg-[#262626]">
            <svg
              ref={svgRef}
              viewBox={`0 0 ${W} ${H}`}
              preserveAspectRatio="none"
              className="h-full w-full cursor-ew-resize"
              onPointerDown={(e) => {
                e.currentTarget.setPointerCapture(e.pointerId);
                setScrubbing(true);
                scrubTo(e.clientX);
              }}
              onPointerMove={(e) => scrubbing && scrubTo(e.clientX)}
              onPointerUp={(e) => {
                e.currentTarget.releasePointerCapture(e.pointerId);
                setScrubbing(false);
              }}
            >
              {/* value gridlines + labels */}
              {valueLines.map((l, i) => (
                <g key={`v${i}`}>
                  <line x1={PAD_L} x2={W - PAD_R} y1={l.y} y2={l.y} stroke="#3a3a3a" strokeWidth={1} />
                  <text x={4} y={l.y + 3} fontSize={9} fill="#7a7a7a">
                    {l.v.toFixed(1)}
                  </text>
                </g>
              ))}
              {/* frame gridlines + labels */}
              {frameLines.map((l) => (
                <g key={`f${l.f}`}>
                  <line x1={l.x} x2={l.x} y1={PAD_T} y2={H - PAD_B} stroke="#343434" strokeWidth={1} />
                  <text x={l.x + 2} y={H - 6} fontSize={9} fill="#6f6f6f">
                    {l.f}
                  </text>
                </g>
              ))}

              {/* curves */}
              {groups.map((g) =>
                g.curves.map((c) => {
                  if (hidden.has(c.id)) return null;
                  const pts: string[] = [];
                  c.keys.forEach((k, i) => {
                    pts.push(`${xOf(k.frame).toFixed(2)},${yOf(k.value).toFixed(2)}`);
                    const next = c.keys[i + 1];
                    if (!next) return;
                    // A few sampled points give the smoothstep its rounded look.
                    for (let s = 1; s < 8; s++) {
                      const t = s / 8;
                      const v = segmentPoint(t, k.value, next.value, g.interpolation);
                      const f = k.frame + (next.frame - k.frame) * t;
                      pts.push(`${xOf(f).toFixed(2)},${yOf(v).toFixed(2)}`);
                    }
                  });
                  return (
                    <polyline
                      key={c.id}
                      points={pts.join(" ")}
                      fill="none"
                      stroke={c.color}
                      strokeWidth={1.6}
                      vectorEffect="non-scaling-stroke"
                    />
                  );
                }),
              )}

              {/* keyframe dots */}
              {groups.map((g) =>
                g.curves.map((c) =>
                  hidden.has(c.id)
                    ? null
                    : c.keys.map((k) => (
                        <circle
                          key={`${c.id}:${k.frame}`}
                          cx={xOf(k.frame)}
                          cy={yOf(k.value)}
                          r={2.4}
                          fill="#1d1d1d"
                          stroke={c.color}
                          strokeWidth={1.5}
                          vectorEffect="non-scaling-stroke"
                        />
                      )),
                ),
              )}

              {/* playhead */}
              <line
                x1={xOf(frame)}
                x2={xOf(frame)}
                y1={PAD_T}
                y2={H - PAD_B}
                stroke="#e6cd5b"
                strokeWidth={1}
                vectorEffect="non-scaling-stroke"
              />
            </svg>
          </div>
        </div>
      )}
    </div>
  );
}
