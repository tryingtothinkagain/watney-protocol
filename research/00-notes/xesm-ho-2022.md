# Ho et al. 2022 — extended ESM (xESM)

**File:** `02-life-support-esm-reliability/Ho_2022_npjMicrogravity_Extension_of_ESM_Mars.pdf`  
**Citation:** Ho, D., Makrygiorgos, G., Hill, A., & Berliner, A. J. (2022). Towards an extension of equivalent system mass for human exploration missions on Mars. *npj Microgravity* 8:30.  
**Grade:** peer-reviewed (CUBES / UC Berkeley). Open access.

This is the published xESM paper. It was missing from the first haul.

## What xESM adds to Levri ESM

Levri/BVAD ESM (eq. 1) is for **one location**:  
`M = L_eq · Σ [M·M_eq + V·V_eq + P·P_eq + C·C_eq + T·D·T_eq]`.

xESM (eq. 2–3) indexes that sum by **mission segment** *k*:

`M₀ = Σ_k M₀,k = M₀,pd + M₀,sf + M₀,tr1 + M₀,tr2 + M₀,tr3`

Each segment has its own location factor and equivalency factors. Inventory can ride different vehicles (predeploy cargo vs crew transit). Equivalency factors are **coupled** to other segments’ inventories (e.g. `V_eq` of a crewed transit depends on that vehicle’s pressurized volume).

Authors do **not** claim a finished metric. They claim progress on (1) multi-stage segments, (2) reliability, (3) feeding an optimizer.

## Crop / food example (Fig. 4)

Assumptions taken from BVAD / ALSSAT:

- 0.617 kg dry food / CM-d (six crew).
- Transit food is packaged.
- Surface Cases: 500 d stored food (**2s**, “bring everything”) vs 70 d stored + grow the rest (**2b** / **3b**).
- First crop needs ~**70 days** of predeployed packaged food before harvest (lettuce/wheat cited as bounding crops).
- Surface farm hardware: hydroponic chambers, water filtration, refrigeration, pumps, filters.
- Predeploying that hardware (Case 3b) is the architecture that makes agriculture look better under xESM than under single-location ESM.

They are **not** ranking lettuce vs wheat. The point is: ESM summed per segment independently can mis-cost a farm that is shipped on one leg and used on another.

## Reliability (eq. 4)

Objective for a segment:

`f(u) = E[M₀] + w_v Var(M₀) + w_p s(u)`

`s(u)` penalizes early mission failure (redo cost), not Pr(LOC). Uncertainty is aleatory vs epistemic; crop systems are called out as poorly flight-tested.

## Use in Watney

- Keep **Levri + BVAD** as the default per-facility imported-mass tables.
- Use **xESM** when the player chooses *when* mass flies (predeploy vs with crew vs later resupply) and when a less-reliable bioregenerative loop is compared with packaged food.
- Game brief §6.3 already flags xESM-style economics as exploratory. This paper is the published formulation of that idea; it is **not** empirically validated as a complete mission cost.
- Do not replace Jones 2019 flight-MTBF evidence with this paper’s reliability *proposal*. They are complementary: Jones is ISS data; Ho is a cost-function sketch.

## Gaps

- Supplementary inventory tables (SI) 403’d; figure percentages (~35% xESM drop with predeploy, ~1.1% ESM drop) need SI before they become constants.
- No cultivar physiology; food rate is BVAD dry mass.
- Optimization section is discussion, not a solver.
