# Provenance legend

Tag every science coefficient in `docs/science/` and `game/data` with exactly one of these four labels. Honest labels beat invented precision.

| Tag | Meaning |
| --- | --- |
| `measured` | Published experimental or chamber operating value used as stated (no conversion that changes meaning). |
| `fitted` | Derived by arithmetic or unit conversion from measured/published numbers for this model’s units. |
| `assumed` | Extension practice or general crop-physiology coefficient applied without a species-specific measurement in `research/`. |
| `placeholder` | Honest gap: no usable number in `research/`; labeled stand-in (prefer a sensitivity band in the science note). |

## Process

1. Prefer numbers from `research/` over inventing coefficients.
2. Put the tag next to the number (tables, JSON `provenance` fields, or inline).
3. Cite a source short enough to find again (PDF + page, or working extract path).
4. Finer research classes (`NASA-design-value`, `peer-reviewed`, `extension-practice`, `approximation`, `gap`) collapse into this legend: as-stated NASA/peer → `measured`; conversions → `fitted`; extension/approximation → `assumed`; gaps → `placeholder`.
5. Game-direction and process locks go in [`DECISIONS.md`](DECISIONS.md), not here. This file is only for number honesty.

## Machine copy

Cultivar / param JSON may embed a short `provenance_legend` object for offline readers. If that object disagrees with this doc, **this doc wins**.
