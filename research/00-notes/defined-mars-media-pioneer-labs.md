# Pioneer Labs Defined Mars Media (DMM)

**Was missing from the first haul. Now on disk.**

- Preprint: Greene, Nattermann, et al. (10 June 2026). *bioRxiv* 10.64898/2026.04.24.719001 v2.  
  `research/04-mars-regolith-simulants-chemistry/Greene_Nattermann_2026_bioRxiv_Defined_Mars_Media_DMM.pdf`
- Poster: Nattermann 2026 MEPAG (same folder)
- Applied in: Martin et al. 2026 bioplastic preprint (same folder)

Grade: **preprint**. Coauthors include Samuel Kounaves (Phoenix WCL). Michael Hecht is listed as reviewer on the MEPAG poster. Not a journal article yet.

---

## What it is

A **chemically defined aqueous analog** of mixing Martian regolith with water and keeping the soluble ions. Pioneer’s critique of MGS-1 / JSC Mars-1 / MMS: those are built for mineralogy, bulk chemistry, and rover tires. As biology media they are batch-variable, often missing perchlorate and soluble phosphate, and they force every lab to leach dirt.

**1× DMM = 40 g regolith / 1 L water**, the Phoenix Wet Chemistry Lab extraction ratio. Validated from 1× to 20× (40–800 g/L).

It is **not** a physical simulant. No particle size, no dust, no clays holding water, no plant-root mechanics. Carbon is **not** in the dirt recipe; they add acetate as a stand-in for electrochemical CO₂ → acetate from Mars air.

---

## Recipe (Box 1 / methods)

Three macronutrient stocks, then a 1000× trace mix.

**Stock 1 — 500× bulk salts** (2 mL → 1 L of 1× DMM):

| Salt | g/L in 500× stock |
| --- | --- |
| NaCl | 23.08 |
| KNO₃ | 25.28 |
| NaNO₃ | 21.25 |
| Na₂SO₄ · 10H₂O | 164.48 |
| MgSO₄ · 7H₂O | 367.13 |

**Stock 2 — 1000× perchlorate** (1 mL → 1 L of 1×):

| Salt | g/L in 1000× stock |
| --- | --- |
| Mg(ClO₄)₂ · 6H₂O | 91.11 |
| Ca(ClO₄)₂ · 4H₂O | 362.92 |

**Stock 3 — 1000× phosphate** (methods): Na₂HPO₄ · 7H₂O and NaH₂PO₄ · H₂O. Add Stock 2 and 3 slowly to limit CaSO₄ / Mg-phosphate precipitation. At ≥20×, precipitation may be unavoidable.

Trace mix (1000×): Fe, Al, Sr, Zn, B, Li, Ba, Mo, Cr, Cu, Ni, V, Mn, Se, W, Co, Zr, Ag, with EDTA, pH ~6. See Box 1 table in the PDF for millimolar values.

Typical working example: 1× or 10× DMM + 1% potassium acetate + 50 mM TES pH 8. TES is a lab buffer, not a Mars ion.

Commercial 20× concentrate listed with Space Resource Technologies (MEPAG poster).

---

## Biology results (paper’s own claims)

Eight heterotrophs screened with DMM as N/P/S/metal source and acetate as C:

*Cupriavidus necator* H16, *Pseudomonas putida* KT2440, *Halomonas elongata*, *Acinetobacter baylyi*, *P. stutzeri*, *Azospira oryzae*, *E. coli* MG1655, *B. subtilis* PY79.

Growth is strain-dependent. Nitrate (not ammonium) is the N source, matching Phoenix soluble N. Phosphate at 1× can be limiting relative to rich M9. Perchlorate and salinity are on. Sensitivity tests: many trace metals can move an order of magnitude without killing *P. putida* / *C. necator*; some (*E. coli* literature) look potentially growth-limiting at 1× (Cu, Zn, Ni, Mn, Mo).

Martin et al. then evolve *C. necator* in this media to raise PHA titer (sPL.001). That is bio-ISRU plastic, not food.

---

## How this should sit in Watney-Protocol

- **Physical dirt** (MGS-1): greenhouse substrate, dust, thermal, ISRU mining, later “grow in pots” experiments.
- **DMM / regolith tea:** what you get if you wash dirt and feed the leachate to microbes or, later, as a messy fertilizer supplement. Includes perchlorate and nitrate that MGS-1 does not.
- **Hydroponics ½ Hoagland (Wheeler):** the controlled, imported-salt loop. Different ion recipe, no perchlorate, pH 5.8.

Do not collapse these three into one “Mars soil” parameter. DMM is the right source for a **soluble-ion vector** and for a microbial bioreactor branch. It is weak evidence for vascular plants until someone grows lettuce in it (this paper does not).

Earlier Pioneer blog (Dec 2024) called a related recipe **sMRM-Phx**. DMM is the 2026 archival version with macros + micros.

Caveats to keep in the sim: preprint; Phoenix is one high-latitude site; 1× ratio is a lab convention; acetate and TES are human additions; insoluble P (apatite) may not fully dissolve the way the phosphate stock assumes.
