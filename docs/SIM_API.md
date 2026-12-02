# Sim API (normative)

**Ticket:** A2 · **Status:** active for Alpha (M0–M3)  
**Owner surface:** `game/scripts/sim/` (authoritative). Presentation meshes never store sim truth.

This document is the contract for commands, observations, ledger accounts, and units. Crop physiology numbers live in science tickets (`E1`, `B5`). Save blob schema is **A4**. Headless harness is **A3**.

---

## 1. Invariants

1. **Sim owns truth.** Plant biomass, solution chemistry, atmosphere pools, inventories, and clocks live in Sim. Scene nodes may *mirror* presentation state; they must not be the source of conserved quantities.
2. **Named accounts only.** Every conserved quantity sits on a named ledger account. Transfers are explicit. No silent mass/mole deletion, creation, or float “cleanup” that drops residue without an account.
3. **Observations are gated.** Player-facing reads go through `get_observation(path)` and require an instrument, panel, or explicit debug grant. Omniscient HUD of kernel state is forbidden in normal play.
4. **Commands are the only mutations** from gameplay/UI (plus `advance_time`). Direct field writes from presentation code are out of contract.
5. **Failures are structured.** Commands return a result envelope; they do not throw across the presentation boundary for expected rejects (dry tank, dead plant, gated path).

---

## 2. Units (canonical)

Internal ledger and command args use these units unless a field name encodes a display unit.

| Quantity | Unit | Notes |
|----------|------|--------|
| Mass (water, structural biomass, tissue water) | `kg` | |
| Amount of substance (elements, CO₂, O₂) | `mol` | Element pools are elemental moles, not salt formula moles |
| Volume (display / fill UX only) | `L` | Convert with `density_kg_per_L` (Alpha default **1.0** for dilute NFT solution — tag as assumed) |
| Time | `h` (float hours) | Habitat clock; not sols |
| Temperature | `°C` | |
| Pressure | `Pa` | |
| Length / area / volume (geometry) | `m`, `m²`, `m³` | |
| Photosynthetic photon flux (when modeled) | `mol·m⁻²·s⁻¹` PAR | Kernel / science; not a default player field |
| Electrical conductivity | — | **Unavailable in Alpha** until a sourced ion formula exists; do not invent an EC observation |
| pH | dimensionless | Labeled drift OK; must not silently gate uptake unless a later science ticket says so |

**Display helpers** (observation layer may expose these; ledger stays SI):

- `water_L = water_kg / density_kg_per_L`
- `fresh_g = (structural_kg + tissue_water_kg) * 1000` — model fresh grams, **not** oven-dry or market head mass
- `co2_ppm` from ideal-gas conversion of `atm.co2_mol` + cabin `P`, `V`, `T` (formula owned by sim units helper when implemented)

**Do not label** structural CH₂O-equivalent mass as oven-dry yield, dietary protein, fertilizer salt mass, or cabin O₂ “for N crew.”

---

## 3. Clock

| Field | Type | Meaning |
|-------|------|---------|
| `time_h` | float | Hours since scenario epoch (arrival). Monotonic under `advance_time`. |
| `paused` | bool | When true, presentation may call `advance_time` only for explicit skips (tests/tools); walk-scale clock does not tick. |
| `time_scale` | float | Presentation hint for continuous play (`1.0` = real-time lab feel). Sim still advances by explicit `hours` arguments. |

Bunk skip is a **command** that requests a large `advance_time` with interrupt policy (ticket **D6** / **B1**). The API does not invent secondary downtime metaphors.

---

## 4. Ledger accounts

Account ids are dotted strings. Balances are non-negative unless noted. Unknown accounts are illegal.

### 4.1 Global / cabin

| Account | Unit | Conserved? | Meaning |
|---------|------|------------|---------|
| `atm.co2_mol` | mol | yes | Well-mixed cabin CO₂ |
| `atm.o2_mol` | mol | yes | Well-mixed cabin O₂ |
| `atm.condensate_kg` | kg | yes (H₂O) | Recovered transpired water; **not** auto-returned to tanks |
| `inv.water_kg` | kg | yes (H₂O) | Bulk potable / process water inventory (drums, not in a named system) |
| `inv.nutrient_N_mol` … `inv.nutrient_Fe_mol` | mol | yes | Dry / stock nutrient inventory before dosing into a system |
| `inv.biomass_structural_kg` | kg | yes | Harvested structural mass in inventory |
| `inv.biomass_water_kg` | kg | yes | Harvested tissue water in inventory |
| `inv.biomass.{E}_mol` | mol | yes | Harvested elemental moles (`E` ∈ element set) |
| `sink.waste_structural_kg` | kg | terminal | Discarded / composted structure (explicit sink) |
| `sink.waste_water_kg` | kg | terminal | Dumped water |
| `sink.waste.{E}_mol` | mol | terminal | Discarded nutrients |

### 4.2 Hydroponic system (`sys.{system_id}.*`)

Alpha vertical slice assumes at least one NFT-style system id (e.g. `sys.lab_nft_a`).

| Account | Unit | Meaning |
|---------|------|---------|
| `sys.{id}.water_kg` | kg | Solution water |
| `sys.{id}.{E}_mol` | mol | Dissolved elemental nutrient `E` |
| `sys.{id}.ph` | — | Solution pH (state; not a mass account) |
| `sys.{id}.pump_on` | bool | Circulation flag (state) |
| `sys.{id}.light_on` | bool | Canopy light flag (state) |
| `sys.{id}.air_volume_m3` | m³ | Cabin volume slice used for ppm (config/state) |
| `sys.{id}.pressure_Pa` | Pa | |
| `sys.{id}.temp_C` | °C | |

### 4.3 Plants (`plant.{plant_id}.*`)

| Account / field | Unit | Meaning |
|-----------------|------|---------|
| `plant.{id}.structural_kg` | kg | CH₂O-equivalent structural biomass (leaf+root+stem summed for Alpha v0) |
| `plant.{id}.tissue_water_kg` | kg | Modeled turgor / tissue water |
| `plant.{id}.{E}_mol` | mol | Elemental content in tissue |
| `plant.{id}.alive` | bool | |
| `plant.{id}.stage` | enum | Kernel: `germinating` \| `vegetative` \| `harvestable` \| `senescent` |
| `plant.{id}.system_id` | string | Host hydroponic system |
| `plant.{id}.crop_id` | string | Alpha teaching crop: `lettuce` (**D-010**) |
| `plant.{id}.stress_hours` | h | Cumulative stress; non-decreasing |

Organ-split masses may be added later without renaming the summed structural account.

### 4.4 Alpha element set

Tracked elements `E`:

`N`, `P`, `K`, `Ca`, `Mg`, `S`, `Fe`

Ticket **B2** lands conservation tests for water + **N/P/K** first; Ca/Mg/S/Fe remain named accounts so dosing and harvest stay conservation-legal. Micronutrients beyond Fe are not Alpha state.

### 4.5 Growth identity (bookkeeping rule)

Alpha growth posts use a carbohydrate identity for carbon closure (science params from **E1** / **B5**):

```text
CO2 + H2O -> CH2O + O2
```

- Structural gain is CH₂O-equivalent kg paired with `atm.co2_mol` draw (or reverse under maintenance respiration).
- Stoichiometric water fixed into structure leaves the H₂O pools as an explicit transfer into structure (not silent loss).
- Transpiration moves `sys.*.water_kg` → `atm.condensate_kg` (same H₂O conservation class).
- Nutrient uptake moves `sys.*.{E}_mol` → `plant.*.{E}_mol`.
- Minerals sit **beside** structural mass (elemental moles), not folded into CH₂O kg.

Provisional coefficients must carry provenance tags when **A5** lands (`measured` / `fitted` / `assumed` / `placeholder`).

---

## 5. Conservation checks (normative intent)

Implementations (**B2**+) must be able to assert, over any legal command or hour step:

1. **Water:** Δ(`sys.*.water_kg` + `plant.*.tissue_water_kg` + `atm.condensate_kg` + `inv.water_kg` + `inv.biomass_water_kg` + `sink.waste_water_kg`) + water_fixed_into_structure_kg == 0 within tolerance.
2. **Each element E:** Δ(all `*.{E}_mol` including inv, plant, sys, harvest inv, sinks) == 0.
3. **Carbon / O₂ pairing:** structural Δkg matches CO₂ mole Δ via the CH₂O molar mass used by the units helper; O₂ moles move opposite CO₂ for photosynthetic quotient 1.0 unless a later science ticket revises it.

Tolerance: use a documented absolute epsilon suitable for hour steps (order `1e-9` kg / mol is acceptable for Alpha); do not “fix” drift by deleting residue.

---

## 6. API surface

Godot stub: `game/scripts/sim/sim.gd`. Signatures below are normative; GDScript may use `Dictionary` args.

### 6.1 `advance_time(hours: float) -> Dictionary`

Advances habitat clock by `hours` (`hours >= 0`). Runs scheduled sim steps (crop, solution, alerts).  

Result:

```text
{ "ok": bool, "time_h": float, "steps": int, "interrupts": [Interrupt, ...] }
```

`Interrupt` at minimum: `{ "id": String, "at_h": float, "kind": String, "payload": Dictionary }`.  
Empty `interrupts` when none fire. Bunk-skip policy may truncate the requested advance when an interrupt fires (**D6**).

### 6.2 `apply_command(name: String, args: Dictionary = {}) -> Dictionary`

Result envelope:

```text
{ "ok": bool, "command": String, "error": String|null, "data": Dictionary }
```

`error` codes (stable strings): `not_implemented`, `unknown_command`, `invalid_args`, `not_found`, `illegal_state`, `insufficient`, `gated`.

#### Alpha command set

| name | args | Effect |
|------|------|--------|
| `pause_set` | `{ "paused": bool }` | Sets clock paused flag |
| `time_scale_set` | `{ "scale": float }` | `scale > 0`; presentation hint |
| `bunk_skip` | `{ "hours": float }` | Requests skip; equivalent to guarded `advance_time` with interrupt truncation |
| `system_create` | `{ "system_id", "kind": "nft", ...config }` | Registers a hydroponic system + zeroed accounts |
| `system_set_pump` | `{ "system_id", "on": bool }` | |
| `system_set_light` | `{ "system_id", "on": bool }` | |
| `inventory_add_water` | `{ "kg": float }` | Debug/tutorial stock; credits `inv.water_kg` from scenario source account `source.tutorial_kg` (explicit) |
| `inventory_add_nutrient` | `{ "E": String, "mol": float }` | Credits `inv.nutrient_{E}_mol` from `source.tutorial_mol` |
| `fill_system_water` | `{ "system_id", "kg": float }` | `inv.water_kg` → `sys.{id}.water_kg` |
| `dose_system` | `{ "system_id", "E": String, "mol": float }` | `inv.nutrient_{E}_mol` → `sys.{id}.{E}_mol` |
| `return_condensate` | `{ "kg": float }` | `atm.condensate_kg` → `inv.water_kg` (player/process action; never automatic in Alpha) |
| `dump_system` | `{ "system_id" }` | Moves remaining water + moles to `sink.waste_*` |
| `plant_sow` | `{ "plant_id", "system_id", "crop_id": "lettuce" }` | Creates plant accounts; fails if id exists |
| `plant_harvest` | `{ "plant_id" }` | Moves structure, tissue water, elements to `inv.biomass_*`; removes or marks plant harvested |
| `plant_discard` | `{ "plant_id" }` | Same pools → `sink.waste_*` |
| `observe_grant` | `{ "path": String, "instrument_id": String }` | Presentation/instruments register that a path is readable (**C5** / **B8**) |

Scenario bootstrap may credit `source.tutorial_*` once at new-game init (generous stocks — **D-012**). That source is an explicit non-play account, not silent creation mid-run.

### 6.3 `get_observation(path: String) -> Variant`

Returns observation payload or `null` if missing/gated.

**Path grammar** (slash-separated):

| path | Gating | Payload (informative) |
|------|--------|------------------------|
| `clock` | always | `{ time_h, paused, time_scale }` |
| `limits` | always | `{ "limitations": String }` — player-facing science honesty sentence (owned by science tickets; sim stores the string) |
| `sys/{system_id}/tank` | instrument or panel | `{ water_L, ph, pump_on, light_on }` — no raw mole dump |
| `sys/{system_id}/atmosphere` | instrument | `{ co2_ppm }` — not raw `co2_mol` |
| `sys/{system_id}/condensate` | panel/instrument | `{ condensate_L }` |
| `plant/{plant_id}` | line-of-sight / inspector | `{ plant_id, crop_id, alive, stage_display, fresh_g, stress_hours }` |
| `inv/summary` | inventory UI | Aggregates for water kg and nutrient moles the player is allowed to see |
| `debug/ledger` | **tests / debug build only** | Full account map from `export_ledger()` |
| `debug/plant/{plant_id}` | debug only | Kernel plant fields including element moles |

`stage_display` map (player vocabulary):

| kernel `stage` | `stage_display` |
|----------------|-----------------|
| `germinating` | `Sprouting` |
| `vegetative` | `Growing` |
| `harvestable` | `Ready to cut` |
| `senescent` | `Aging` |
| any + `alive=false` | `Dead` |

Until instruments exist (**C5**), headless tests may grant paths via `observe_grant` or read `debug/*`. Ship builds must not expose `debug/*` to normal play.

### 6.4 `export_ledger() -> Dictionary`

Returns a pure snapshot:

```text
{
  "schema": "watney.ledger.v0",
  "time_h": float,
  "accounts": { "account.id": number|bool|string, ... },
  "meta": { "crop_ids": [...], "system_ids": [...], "plant_ids": [...] }
}
```

No mesh refs, no presentation nodes. Used by conservation tests and as the sim half of saves.

### 6.5 `import_save(blob: Dictionary) -> Dictionary`

**Owned by A4.** Until A4 lands: return `{ "ok": false, "error": "not_implemented" }`.  
When implemented, must restore ledger + clock such that `export_ledger()` round-trips for conserved accounts.

---

## 7. Presentation boundary

| Layer | May do | Must not do |
|-------|--------|-------------|
| Sim | Advance time, mutate accounts, evaluate growth | Read mesh transforms as truth |
| Instruments / UI | `apply_command`, `get_observation` | Bypass gating for play mode |
| Plant visuals | Drive shaders/meshes from observation or a derived phenotype view | Store kg/mol on nodes |
| Saves (**A4**) | Persist ledger snapshot + presentation extras | Persist sim-only truth only on meshes |

---

## 8. Out of scope (explicit)

| Topic | Where it lives |
|-------|----------------|
| Save UX / slot metaphors | Director + **A4** |
| Exact bunk-skip feel / alert copy | Director + **B1** / **D6** |
| Lettuce RUE and cultivar JSON | **E1** / **B5** |
| Reservoir topology UX | **B3** / **C4** |
| Power allocation model | **B4** (optional stub account later; not required to call A2 done) |
| EC as gameplay meter | Deferred until science sources a formula |
| Tomato / second crop | **B6** + director |
| Politics, genetics, multi-colony | Post-Alpha (`DEFERRED` / F-tickets) |

---

## 9. Stub mapping

Current `game/scripts/sim/sim.gd` placeholders remain valid entry points:

- `advance_time(hours)`
- `get_observation(path)`
- `apply_command(command, args)`
- `export_ledger()` / `import_save(blob)` — add beside the stub as tickets proceed; `import_save` stays A4

Implementers expand behavior behind these names without inventing a parallel API.

---

## 10. Handoff notes

- **No director metaphor fork required** for this contract: bunk skip is already directed; lettuce is locked; observations stay instrument-gated; ledgers are engineering.
- Next consumers: **A4** (save schema over `export_ledger`), **B2** (water + N/P/K conservation tests), **B5** (crop step posting to these accounts), **C5** (grants + tank/atmosphere paths).
