// ImageEditor.tsx — a UV / Image editor for the Rendering workspace.
//
// It draws a planar UV unwrap of the selected mesh on a checkerboard (the
// classic "no texture" backdrop), plus a swatch of the game's theme palette so
// you can see the material colours the game will actually render with. It is a
// read-only viewer over the real scene data.
import { useMemo, useState } from "react";
import { Image as ImageIcon } from "lucide-react";
import type { Scene } from "@/lib/scene3d";
import { projectUV } from "@/lib/uv";
import type { StudioConfig } from "@/lib/studioConfig";

interface Props {
  scene: Scene;
  selectedObjectId?: string | null;
  theme?: StudioConfig["theme"];
}

const UV = 300; // square canvas size in user units

const PALETTE_LABELS: { key: keyof StudioConfig["theme"]; label: string }[] = [
  { key: "bg", label: "Background" },
  { key: "player", label: "Player" },
  { key: "good", label: "Collectible" },
  { key: "bad", label: "Hazard" },
  { key: "accent", label: "Accent" },
  { key: "text", label: "Text" },
];

export function ImageEditor({ scene, selectedObjectId, theme }: Props) {
  const [bg, setBg] = useState<"checker" | "theme">("checker");

  const obj = useMemo(
    () => scene.objects.find((o) => o.id === selectedObjectId) ?? null,
    [scene, selectedObjectId],
  );
  const uv = useMemo(() => (obj ? projectUV(obj) : null), [obj]);

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-[#282828] text-[11px] text-[#d0d0d0] select-none">
      <div className="flex h-7 shrink-0 items-center gap-2 border-b border-[#1d1d1d] bg-[#303030] px-3 font-heading uppercase tracking-wide text-[#b8b8b8]">
        <ImageIcon size={12} className="text-[#c98ad6]" />
        Image / UV Editor
        <span className="normal-case tracking-normal text-[10px] text-[#6f6f6f]">
          {obj ? obj.name : "no object selected"}
        </span>
        <div className="ml-auto flex items-center gap-1 normal-case tracking-normal">
          {(["checker", "theme"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setBg(m)}
              className={`h-5 rounded-[3px] px-2 text-[10px] ${
                bg === m ? "bg-[#4772b3] text-white" : "text-[#a8a8a8] hover:bg-[#3a3a3a]"
              }`}
              title={m === "checker" ? "Checkerboard background" : "Theme background"}
            >
              {m === "checker" ? "Checker" : "Theme"}
            </button>
          ))}
        </div>
      </div>

      <div className="flex min-h-0 flex-1">
        {/* UV canvas */}
        <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden bg-[#202020] p-2">
          {!uv ? (
            <p className="max-w-xs px-4 text-center text-[#8a8a8a]">
              {obj && obj.kind !== "mesh"
                ? `“${obj.name}” is a ${obj.kind} — select a mesh to see its UVs.`
                : "Select a mesh object to unwrap its UVs."}
            </p>
          ) : (
            <svg viewBox={`-8 -8 ${UV + 16} ${UV + 16}`} className="h-full max-h-full w-auto">
              <defs>
                <pattern id="uv-checker" width="20" height="20" patternUnits="userSpaceOnUse">
                  <rect width="20" height="20" fill="#3a3a3a" />
                  <rect width="10" height="10" fill="#2e2e2e" />
                  <rect x="10" y="10" width="10" height="10" fill="#2e2e2e" />
                </pattern>
              </defs>
              <rect
                x={0}
                y={0}
                width={UV}
                height={UV}
                fill={bg === "theme" && theme ? theme.bg : "url(#uv-checker)"}
                stroke="#555"
                strokeWidth={1}
              />
              {uv.faces.map((face, i) => {
                const pts = face
                  .map((vi) => {
                    const p = uv.points[vi];
                    return p ? `${(p[0] * UV).toFixed(1)},${(p[1] * UV).toFixed(1)}` : null;
                  })
                  .filter(Boolean)
                  .join(" ");
                if (!pts) return null;
                return (
                  <polygon
                    key={i}
                    points={pts}
                    fill={obj?.color ? `${obj.color}22` : "#ffffff11"}
                    stroke="#9ad0ff"
                    strokeWidth={1}
                    vectorEffect="non-scaling-stroke"
                  />
                );
              })}
            </svg>
          )}
        </div>

        {/* Palette / image list */}
        {theme && (
          <div className="w-40 shrink-0 overflow-y-auto border-l border-[#1d1d1d] bg-[#2b2b2b] p-2">
            <p className="mb-1.5 px-1 font-heading text-[10px] uppercase tracking-wide text-[#8f8f8f]">
              Palette
            </p>
            {PALETTE_LABELS.map(({ key, label }) => (
              <div key={key} className="mb-1 flex items-center gap-2 px-1">
                <span
                  className="h-4 w-4 shrink-0 rounded-[2px] border border-black/50"
                  style={{ backgroundColor: theme[key] }}
                />
                <span className="truncate text-[10px] text-[#c0c0c0]">{label}</span>
                <span className="ml-auto font-mono text-[9px] uppercase text-[#7a7a7a]">
                  {theme[key]}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
