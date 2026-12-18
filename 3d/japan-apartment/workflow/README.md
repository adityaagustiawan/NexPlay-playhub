# 3D workflow: Blender → ThreeRT

ThreeRT is not a Blender addon. It is a native three.js 3D runtime/engine
(Rust + wgpu, hardware path tracer) installed at `~/ThreeRT`.
Blender is where you make content; ThreeRT is where you run and render it.

## Export from Blender

The addon `threert_export.py` is installed and enabled in Blender 5.3:

- `File > Export > ThreeRT (.glb)` exports the scene (or the selection with
  "Selected only") as a GLB into `~/threert-assets/models/`.
- Modifiers are applied, materials are exported (PBR), and glTF Y-up is used,
  which is what ThreeRT expects.

## Turn a GLB into a runnable ThreeRT scene

    ~/3d-workflow/threert-model.sh ~/threert-assets/models/helmet.glb

This copies the GLB into the asset store, writes `~/ThreeRT/scenes/helmet.ts`
(a sky-lit pedestal-free viewer with a checker floor and camera), bundles the
scenes, and prints the run command:

    ~/ThreeRT/renderer/target/release/threert-render play ~/ThreeRT/out/bundles/helmet.js

Render a still instead of opening a window:

    ~/ThreeRT/renderer/target/release/threert-render render ~/ThreeRT/out/bundles/helmet.js -o ~/helmet.png --spp 32

## Notes

- Asset root: `~/ThreeRT/assets` is a symlink to the shared store
  `~/threert-assets`, so scene code refers to `assets/models/<name>.glb`.
- Scale: Blender and ThreeRT both use metres; keep objects at a real-world
  scale in Blender and the GLB comes in at the right size.
- The engine build lives in `~/ThreeRT/renderer/target/release/threert-render`.
