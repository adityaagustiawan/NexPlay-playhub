// NodeEditor.tsx — a real material node graph for the Shading workspace.
//
// NexPlay games are styled with a 6-colour theme; this editor exposes each
// theme slot as an output node wired into a "Game Output" node, Blender-style.
// Colours are editable inline, nodes can be dragged, and links can be muted.
// Edits write straight back to the studio config (the same data the viewport
// and the exported game use), so it is a true material editor, not a mock.
import { useRef, useState } from "react";
import { Workflow, RotateCcw, EyeOff, Eye } from "lucide-react";
import type { StudioConfig } from "@/lib/studioConfig";

type ThemeKey = keyof StudioConfig["theme"];

interface Props {
  config: StudioConfig;
  setConfig?: (config: StudioConfig) => void;
}

const SLOTS: { key: ThemeKey; label: string }[] = [
  { key: "bg", label: "Background" },
  { key: "player", label: "Player" },
  { key: "good", label: "Collectible" },
  { key: "bad", label: "Hazard" },
  { key: "accent", label: "Accent" },
  { key: "text", label: "Text" },
];

const NODE_W = 150;
const NODE_H = 30;
const OUT_W = 132;
const OUT_H = 168;
const CANVAS_W = 500;
const CANVAS_H = 236;

interface XY {
  x: number;
  y: number;
}

const defaultLayout = (): Record<string, XY> => {
  const layout: Record<string, XY> = {};
  SLOTS.forEach((s, i) => {
    layout[s.key] = { x: 18, y: 10 + i * 34 };
  });
  layout.output = { x: CANVAS_W - OUT_W - 18, y: Math.round((CANVAS_H - OUT_H) / 2) };
  return layout;
};

/** Cubic bezier path between two sockets. */
function linkPath(x1: number, y1: number, x2: number, y2: number): string {
  const dx = Math.max(24, Math.abs(x2 - x1) / 2);
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
}

export function NodeEditor({ config, setConfig }: Props) {
  const [layout, setLayout] = useState<Record<string, XY>>(defaultLayout);
  const [muted, setMuted] = useState<Set<ThemeKey>>(new Set());
  const drag = useRef<{ id: string; startX: number; startY: number; ox: number; oy: number } | null>(null);

  const setColor = (key: ThemeKey, value: string) => {
    if (!setConfig) return;
    setConfig({ ...config, theme: { ...config.theme, [key]: value } });
  };

  const toggleMuted = (key: ThemeKey) =>
    setMuted((m) => {
      const next = new Set(m);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });

  const outPos = layout.output;
  const outSocket = { x: outPos.x, y: outPos.y + NODE_H / 2 };

  // Link endpoints follow the node positions; cheap to recompute each render.
  const links = SLOTS.map((s) => {
    const p = layout[s.key];
    return {
      key: s.key,
      x1: p.x + NODE_W,
      y1: p.y + NODE_H / 2,
      x2: outSocket.x,
      y2: outSocket.y,
    };
  });

  const onNodePointerDown = (id: string) => (e: React.PointerEvent<HTMLDivElement>) => {
    // Ignore drags that start on interactive controls (colour picker, mute).
    if ((e.target as HTMLElement).closest("input,button")) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const pos = layout[id];
    drag.current = { id, startX: e.clientX, startY: e.clientY, ox: pos.x, oy: pos.y };
  };
  const onNodePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = drag.current;
    if (!d) return;
    const nx = Math.max(0, Math.min(CANVAS_W - NODE_W, d.ox + (e.clientX - d.startX)));
    const ny = Math.max(0, Math.min(CANVAS_H - NODE_H, d.oy + (e.clientY - d.startY)));
    setLayout((l) => ({ ...l, [d.id]: { x: nx, y: ny } }));
  };
  const endDrag = () => {
    drag.current = null;
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-[#282828] text-[11px] text-[#d0d0d0] select-none">
      <div className="flex h-7 shrink-0 items-center gap-2 border-b border-[#1d1d1d] bg-[#303030] px-3 font-heading uppercase tracking-wide text-[#b8b8b8]">
        <Workflow size={12} className="text-[#7bd88f]" />
        Shader Nodes
        <span className="normal-case tracking-normal text-[10px] text-[#6f6f6f]">
          theme material
        </span>
        <button
          type="button"
          onClick={() => {
            setLayout(defaultLayout());
            setMuted(new Set());
          }}
          className="ml-auto flex h-6 items-center gap-1 rounded-[3px] px-2 text-[10px] normal-case tracking-normal text-[#b0b0b0] hover:bg-[#3a3a3a]"
          title="Reset node layout and links"
        >
          <RotateCcw size={11} /> Reset
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-auto bg-[#232323]">
        <div className="relative" style={{ width: CANVAS_W, height: CANVAS_H }}>
          {/* Links */}
          <svg width={CANVAS_W} height={CANVAS_H} className="pointer-events-none absolute inset-0">
            {links.map((l) => {
              const off = muted.has(l.key);
              return (
                <path
                  key={l.key}
                  d={linkPath(l.x1, l.y1, l.x2, l.y2)}
                  fill="none"
                  stroke={off ? "#3a3a3a" : config.theme[l.key]}
                  strokeWidth={off ? 1.5 : 2.5}
                  strokeDasharray={off ? "4 4" : undefined}
                  opacity={off ? 0.7 : 0.9}
                />
              );
            })}
          </svg>

          {/* Colour output nodes */}
          {SLOTS.map((s) => {
            const p = layout[s.key];
            const off = muted.has(s.key);
            return (
              <div
                key={s.key}
                onPointerDown={onNodePointerDown(s.key)}
                onPointerMove={onNodePointerMove}
                onPointerUp={endDrag}
                className={`absolute cursor-grab rounded-[5px] border bg-[#333333] shadow-md active:cursor-grabbing ${
                  off ? "border-[#3a3a3a] opacity-60" : "border-[#4a4a4a]"
                }`}
                style={{ left: p.x, top: p.y, width: NODE_W, height: NODE_H }}
                title="Drag to move"
              >
                <div className="flex h-full items-center gap-1.5 px-2">
                  <span
                    className="h-3 w-3 shrink-0 rounded-full border border-black/50"
                    style={{ backgroundColor: config.theme[s.key] }}
                  />
                  <span className="truncate text-[10px] text-[#cfcfcf]">{s.label}</span>
                  <input
                    type="color"
                    value={config.theme[s.key]}
                    onChange={(e) => setColor(s.key, e.target.value)}
                    disabled={!setConfig}
                    title={`${s.label} colour`}
                    className="ml-auto h-4 w-5 cursor-pointer rounded-[2px] border border-[#555] bg-transparent p-0"
                  />
                  <button
                    type="button"
                    onClick={() => toggleMuted(s.key)}
                    title={off ? "Reconnect to output" : "Mute link"}
                    className="shrink-0 text-[#8f8f8f] hover:text-white"
                  >
                    {off ? <EyeOff size={11} /> : <Eye size={11} />}
                  </button>
                </div>
                {/* output socket */}
                <span
                  className="absolute -right-1.5 top-1/2 h-3 w-3 -translate-y-1/2 rounded-full border border-black/60"
                  style={{ backgroundColor: off ? "#4a4a4a" : config.theme[s.key] }}
                />
              </div>
            );
          })}

          {/* Game output node */}
          <div
            onPointerDown={onNodePointerDown("output")}
            onPointerMove={onNodePointerMove}
            onPointerUp={endDrag}
            className="absolute cursor-grab rounded-[5px] border border-[#4a4a4a] bg-[#333333] shadow-md active:cursor-grabbing"
            style={{ left: outPos.x, top: outPos.y, width: OUT_W, height: OUT_H }}
            title="Drag to move"
          >
            <div className="flex h-[26px] items-center gap-1.5 rounded-t-[4px] border-b border-[#4a4a4a] bg-[#3d3d3d] px-2 font-heading text-[10px] uppercase tracking-wide text-[#c8c8c8]">
              <Workflow size={11} /> Game Output
            </div>
            {/* input socket */}
            <span className="absolute -left-1.5 top-[13px] h-3 w-3 -translate-y-1/2 rounded-full border border-black/60 bg-[#7bd88f]" />
            <div className="space-y-1 p-2">
              <div
                className="mb-1 h-5 rounded-[3px] border border-black/40"
                style={{ background: config.theme.bg }}
                title="Background"
              />
              <div className="flex gap-1">
                {(["player", "good", "bad", "accent"] as ThemeKey[]).map((k) => (
                  <span
                    key={k}
                    className="h-4 flex-1 rounded-[2px] border border-black/40"
                    style={{ backgroundColor: config.theme[k] }}
                    title={k}
                  />
                ))}
              </div>
              <div
                className="h-4 rounded-[2px] border border-black/40"
                style={{ backgroundColor: config.theme.text }}
                title="Text"
              />
              <div>
                <p className="truncate pt-1 font-heading text-[10px] text-[#e6e6e6]" title={config.title}>
                  {config.title || "Untitled"}
                </p>
                <p className="text-[9px] text-[#8a8a8a]">
                  {config.mode} · {config.dimension.toUpperCase()} · {config.difficulty}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
