# Mascot asset notice

- `fox.glb` — supplied by the studio owner as the source mascot model.
  The file contains one static mesh, three material primitives, no skeleton,
  no animation clips and no embedded textures. It is recoloured at runtime to
  the GRIMS palette. **Licence and attribution are not recorded in this
  repository; the owner should confirm both before public distribution.**
- `fox-poster.webp` / `fox-poster.png` — still renders produced from the same
  model in this repository. They are the reduced-motion, no-WebGL and
  pre-hydration fallback.

Because the GLB has no rig or clips, the mascot's loading, intro, idle,
attention, react and transition behaviour is procedural (whole-body transform
and scale), not skeletal animation. No claim of rigged animation is made in the
interface or documentation.
