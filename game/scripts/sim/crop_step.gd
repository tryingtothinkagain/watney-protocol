class_name CropStep
extends RefCounted
## Hourly lettuce crop kernel (B5). Params from E1 cultivar JSON.
## Intercepted-PAR RUE with Beer-Lambert cover — does not retune RUE.

const STAGE_GERMINATING := "germinating"
const STAGE_VEGETATIVE := "vegetative"
const STAGE_HARVESTABLE := "harvestable"
const STAGE_SENESCENT := "senescent"


static func make_plant(plant_id: String, system_id: String, crop_id: String, cultivar: Cultivar) -> Dictionary:
	var structural := cultivar.get_f("initial_structural_kg", 1.0e-6)
	var leaf_f := cultivar.get_f("initial_leaf_fraction", 0.90)
	var root_f := cultivar.get_f("initial_root_fraction", 0.07)
	var stem_f := cultivar.get_f("initial_stem_fraction", 0.03)
	var turgor := cultivar.get_f("turgor_water_kg_per_structural_kg", 25.0)
	var plant := {
		"plant_id": plant_id,
		"system_id": system_id,
		"crop_id": crop_id,
		"alive": true,
		"stage": STAGE_GERMINATING,
		"structural_kg": structural,
		"tissue_water_kg": structural * turgor,
		"thermal_deg_h": 0.0,
		"stress_hours": 0.0,
		"permanent_leaf_damage_fraction": 0.0,
		"leaf_fraction": leaf_f,
		"root_fraction": root_f,
		"stem_fraction": stem_f,
		# Trait CVs unused in v0 (deterministic). E1 placeholders remain for later.
		"trait_rue": 1.0,
		"trait_sla": 1.0,
		"trait_transpiration": 1.0,
	}
	# Seed reserves at tissue targets so the first productive hours are not
	# falsely nutrient-starved by zero moles over initial structural mass.
	for e in WatneyUnits.ELEMENTS:
		var target := cultivar.get_f("target_%s_mol_per_kg" % e, 0.0)
		plant["%s_mol" % e] = structural * target
	return plant


static func temperature_multiplier(temp_C: float, cultivar: Cultivar) -> float:
	var t_base := cultivar.get_f("t_base_C")
	var t_lo := cultivar.get_f("t_opt_low_C")
	var t_hi := cultivar.get_f("t_opt_high_C")
	var t_max := cultivar.get_f("t_max_C")
	if temp_C <= t_base or temp_C >= t_max:
		return 0.0
	if temp_C < t_lo:
		return (temp_C - t_base) / maxf(t_lo - t_base, 1e-6)
	if temp_C <= t_hi:
		return 1.0
	return (t_max - temp_C) / maxf(t_max - t_hi, 1e-6)


static func co2_multiplier(co2_ppm: float, cultivar: Cultivar) -> float:
	var km := cultivar.get_f("co2_km_ppm", 400.0)
	var ref := cultivar.get_f("co2_ref_ppm", 1100.0)
	var cap := cultivar.get_f("co2_mult_cap", 1.3)
	var at := co2_ppm / (co2_ppm + km)
	var at_ref := ref / (ref + km)
	if at_ref <= 0.0:
		return 1.0
	return clampf(at / at_ref, 0.0, cap)


static func nutrient_multiplier(plant: Dictionary, cultivar: Cultivar) -> float:
	var structural: float = float(plant["structural_kg"])
	if structural <= 0.0:
		return 1.0
	var critical := cultivar.get_f("critical_tissue_ratio", 0.7)
	var worst := 1.0
	for e in ["N", "P", "K"]:
		var target := cultivar.get_f("target_%s_mol_per_kg" % e, 0.0)
		if target <= 0.0:
			continue
		var have: float = float(plant["%s_mol" % e])
		var ratio := (have / structural) / target
		worst = minf(worst, clampf(ratio / critical, 0.0, 1.0))
	return worst


static func water_fraction(plant: Dictionary, cultivar: Cultivar) -> float:
	var structural: float = float(plant["structural_kg"])
	var target := structural * cultivar.get_f("turgor_water_kg_per_structural_kg", 25.0)
	if target <= 0.0:
		return 1.0
	return clampf(float(plant["tissue_water_kg"]) / target, 0.0, 1.0)


static func update_stage(plant: Dictionary, cultivar: Cultivar) -> void:
	var th: float = float(plant["thermal_deg_h"])
	if th >= cultivar.get_f("senescent_deg_h"):
		plant["stage"] = STAGE_SENESCENT
	elif th >= cultivar.get_f("harvestable_deg_h"):
		plant["stage"] = STAGE_HARVESTABLE
	elif th >= cultivar.get_f("germination_deg_h"):
		plant["stage"] = STAGE_VEGETATIVE
	else:
		plant["stage"] = STAGE_GERMINATING


## One hour (or fractional) plant step. Mutates `plant` and returns ledger deltas.
## `env` keys: par_mol_m2_s, temp_C, relative_humidity, co2_ppm, do_mg_L,
##   light_on, pump_on, sys_water_kg, sys_nutrients (Dictionary element→mol).
static func step(plant: Dictionary, cultivar: Cultivar, env: Dictionary, dt_h: float) -> Dictionary:
	var deltas := {
		"sys_water_kg": 0.0,
		"tissue_water_kg": 0.0,
		"condensate_kg": 0.0,
		"structural_kg": 0.0,
		"co2_mol": 0.0,
		"o2_mol": 0.0,
		"nutrients": {},
		"stressed": false,
	}
	for e in WatneyUnits.ELEMENTS:
		deltas["nutrients"][e] = 0.0

	if not bool(plant["alive"]) or dt_h <= 0.0:
		return deltas

	var temp_C := float(env.get("temp_C", 23.0))
	plant["thermal_deg_h"] = float(plant["thermal_deg_h"]) + maxf(0.0, temp_C - cultivar.get_f("t_base_C")) * dt_h
	update_stage(plant, cultivar)

	var stage: String = str(plant["stage"])
	var photosynthesize := stage == STAGE_VEGETATIVE or stage == STAGE_HARVESTABLE
	# Senescent: maintenance only; germinating: thermal only until emergence.

	var structural: float = float(plant["structural_kg"])
	var leaf_kg := structural * float(plant["leaf_fraction"])
	var damage: float = float(plant["permanent_leaf_damage_fraction"])
	var alive_leaf := leaf_kg * (1.0 - damage)
	var sla := cultivar.get_f("sla_m2_per_kg_leaf") * float(plant["trait_sla"])
	var leaf_area := sla * alive_leaf
	var footprint := cultivar.get_f("footprint_m2")
	var lai := leaf_area / maxf(footprint, 1e-12)
	var intercepted := 1.0 - exp(-cultivar.get_f("extinction_k") * lai)

	var light_on := bool(env.get("light_on", true))
	var pump_on := bool(env.get("pump_on", true))
	var par := float(env.get("par_mol_m2_s", 0.0))
	if not light_on:
		par = 0.0

	var dt_s := dt_h * 3600.0
	var par_mol := par * footprint * dt_s * intercepted

	var temp_m := temperature_multiplier(temp_C, cultivar)
	var co2_m := co2_multiplier(float(env.get("co2_ppm", 1100.0)), cultivar)
	var water_f := water_fraction(plant, cultivar)
	var nut_m := nutrient_multiplier(plant, cultivar)
	var water_stress_below := cultivar.get_f("water_stress_below_fraction", 0.5)
	var water_m := 1.0 if water_f >= water_stress_below else clampf(water_f / water_stress_below, 0.0, 1.0)

	var do_mg_L := float(env.get("do_mg_L", 8.0))
	var do_m := 1.0
	if do_mg_L < cultivar.get_f("do_min_mg_L", 4.0):
		do_m = cultivar.get_f("do_stress_uptake_factor", 0.4)

	var growth_mult := temp_m * co2_m * water_m * nut_m * do_m
	if not pump_on:
		growth_mult = 0.0

	var rue := cultivar.get_f("rue_kg_structural_per_mol_par") * float(plant["trait_rue"])
	var gross := 0.0
	if photosynthesize:
		gross = rue * par_mol * growth_mult
	var growth_resp := cultivar.get_f("growth_resp_fraction", 0.25)
	var maintenance := cultivar.get_f("maintenance_kg_per_kg_per_hour", 0.001) * structural * dt_h
	var net_assim := gross * (1.0 - growth_resp) - maintenance
	# Do not let maintenance kill the seed before emergence.
	if stage == STAGE_GERMINATING:
		net_assim = maxf(net_assim, 0.0)

	# Transpiration demand (leaf area × VPD).
	var vpd := WatneyUnits.vpd_kPa(temp_C, float(env.get("relative_humidity", 0.70)))
	var transp_coeff := cultivar.get_f("transpiration_kg_per_m2_per_hour_per_kPa") * float(plant["trait_transpiration"])
	var transp_demand := leaf_area * transp_coeff * vpd * dt_h
	if not pump_on or stage == STAGE_GERMINATING:
		transp_demand = 0.0

	var sys_water := float(env.get("sys_water_kg", 0.0))
	var transp_taken := minf(transp_demand, maxf(sys_water, 0.0))
	sys_water -= transp_taken
	deltas["sys_water_kg"] -= transp_taken
	deltas["condensate_kg"] += transp_taken

	# Tissue water tracks structural target; draw from system when short.
	var turgor_ratio := cultivar.get_f("turgor_water_kg_per_structural_kg", 25.0)
	# Apply structural change after nutrient/water caps.
	var sys_nuts: Dictionary = env.get("sys_nutrients", {})
	if typeof(sys_nuts) != TYPE_DICTIONARY:
		sys_nuts = {}

	# Cap structural gain by limiting nutrient (N/P/K) availability vs demand.
	if net_assim > 0.0:
		var gain_cap := net_assim
		for e in ["N", "P", "K"]:
			var target := cultivar.get_f("target_%s_mol_per_kg" % e, 0.0)
			if target <= 0.0:
				continue
			var need := gain_cap * target
			var have := float(sys_nuts.get(e, 0.0))
			if need > 0.0 and have < need:
				gain_cap = have / target
		net_assim = gain_cap
	elif net_assim < 0.0:
		# Respiration loss cannot drive structural below a tiny floor.
		net_assim = maxf(net_assim, 1e-9 - structural)

	# Stoichiometric water fixed into CH2O (1 mol H2O per mol CH2O).
	var water_fixed := 0.0
	if net_assim > 0.0:
		water_fixed = (net_assim / WatneyUnits.CH2O_KG_PER_MOL) * 0.018015
		water_fixed = minf(water_fixed, maxf(sys_water, 0.0))
		# If water cannot cover stoichiometry, shrink gain.
		var max_from_water := (sys_water / 0.018015) * WatneyUnits.CH2O_KG_PER_MOL
		if water_fixed < (net_assim / WatneyUnits.CH2O_KG_PER_MOL) * 0.018015:
			net_assim = max_from_water
			water_fixed = (net_assim / WatneyUnits.CH2O_KG_PER_MOL) * 0.018015

	structural += net_assim
	plant["structural_kg"] = maxf(structural, 0.0)
	deltas["structural_kg"] = net_assim

	var co2_delta := -net_assim / WatneyUnits.CH2O_KG_PER_MOL
	deltas["co2_mol"] = co2_delta
	deltas["o2_mol"] = -co2_delta

	if water_fixed > 0.0:
		deltas["sys_water_kg"] -= water_fixed
		sys_water -= water_fixed
		# Water fixed into structure leaves the free H2O pool (A2 identity).

	# Nutrient uptake for growth (and top-up toward target on positive gain).
	if net_assim > 0.0:
		for e in WatneyUnits.ELEMENTS:
			var target := cultivar.get_f("target_%s_mol_per_kg" % e, 0.0)
			var need := net_assim * target
			var have := float(sys_nuts.get(e, 0.0))
			var take := minf(need, maxf(have, 0.0))
			plant["%s_mol" % e] = float(plant["%s_mol" % e]) + take
			deltas["nutrients"][e] = -take
			sys_nuts[e] = have - take

	# Restore tissue water toward turgor target from system.
	var tissue_target := float(plant["structural_kg"]) * turgor_ratio
	var tissue_now: float = float(plant["tissue_water_kg"])
	var tissue_need := tissue_target - tissue_now
	if tissue_need > 0.0:
		var take_w := minf(tissue_need, maxf(sys_water, 0.0))
		plant["tissue_water_kg"] = tissue_now + take_w
		deltas["sys_water_kg"] -= take_w
		deltas["tissue_water_kg"] += take_w
		sys_water -= take_w
	elif tissue_need < 0.0:
		# Shed excess tissue water to condensate (no silent deletion).
		var shed := -tissue_need
		plant["tissue_water_kg"] = tissue_target
		deltas["tissue_water_kg"] -= shed
		deltas["condensate_kg"] += shed

	# Stress / damage when dry, dark-pump-off with open canopy demand, or wilted.
	var stressed := false
	if not pump_on or sys_water <= 0.0 and transp_demand > 0.0:
		stressed = true
	if water_f < water_stress_below and photosynthesize:
		stressed = true
	if nut_m < 1.0 and photosynthesize and float(plant["structural_kg"]) > cultivar.get_f("initial_structural_kg") * 5.0:
		stressed = true

	if stressed:
		plant["stress_hours"] = float(plant["stress_hours"]) + dt_h
		deltas["stressed"] = true
		var thresh := cultivar.get_f("stress_hours_for_permanent_damage", 8.0)
		if float(plant["stress_hours"]) >= thresh:
			var dmg := cultivar.get_f("damage_fraction_per_stress_hour", 0.06) * dt_h
			plant["permanent_leaf_damage_fraction"] = clampf(
				float(plant["permanent_leaf_damage_fraction"]) + dmg, 0.0, 1.0
			)
		if float(plant["permanent_leaf_damage_fraction"]) >= 1.0:
			plant["alive"] = false

	# Record interception diagnostics for tests (non-ledger).
	plant["_diag_lai"] = lai
	plant["_diag_intercepted"] = intercepted
	plant["_diag_gross"] = gross
	plant["_diag_net"] = net_assim
	plant["_diag_water_m"] = water_m
	plant["_diag_nut_m"] = nut_m
	plant["_diag_temp_m"] = temp_m
	plant["_diag_co2_m"] = co2_m
	plant["_diag_growth_mult"] = growth_mult
	plant["_diag_par_mol"] = par_mol
	plant["_diag_par"] = par

	return deltas
