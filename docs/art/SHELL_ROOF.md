# Hab shell / roof — Mars Dune Alpha reference

Reference: ICON + BIG **Mars Dune Alpha** (NASA CHAPEA), JSC Building 220.

## How it was actually built

1. **Walls** — Vulcan gantry printed Lavacrete **in place**, layer-by-layer (coiled beads). Exterior walls fold in the print path and **align with roof panel widths**.
2. **Roof** — First ICON 3D-printed roof. **Not** printed onto the walls as one vault.
   - Panels printed **separately** outside, grouted/cured, then **crane-lifted** onto the shell.
   - Typical panel width ≈ **3 ft** along the long axis; center panels vary ≈ 1–4 ft.
   - Each panel **spans the short axis** (N–S on MDA).
   - Form described as rising to meet in the middle **“like two waves meeting in the ocean”** (code-driven change from the original tilted-semicircle concept).
   - Panel orientation / rise differentiates program zones (dynamic ceiling heights).

Sources: ASCE Civil Engineering (Sep 2023, Yashar et al.); WIRED (May 2023); ICON/BIG project notes; IAC-22 paper on CHAPEA construction.

## Blockout translation (H2)

- Long axis = X, short = Z.
- Discrete roof panels ~0.9 m wide along X, arching across Z to a center ridge.
- Visible panel seams; print-bead cues on walls and panels.
- Wall top folds/piers at panel bays.
- Roof meshes are visual-only (`collide: false`) so walk review never snags.