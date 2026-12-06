class_name HydroSim
extends RefCounted
## Authoritative granular hydroponics & plant physiology simulation.
## Physical units: L, kg, mol, mmol, mL, W, kWh, umol/m2/s (PPFD), dS/m (EC), pH, mg/L (DO), C, g.
## Reference chemistry: NASA BPC modified 1/2-strength Hoagland/Arnon (Wheeler 2020) via 3-jug stocks.

const ELEMENTS: Array[String] = ["N", "P", "K", "Ca", "Mg", "S", "Fe"]

# 100x stock concentrations (mol of element per L of concentrate; divide by 1000 for mol/mL)
# 10 mL/L Part A + 10 mL/L Part B => 7.5 mM N, 0.5 mM P, 3.0 mM K, 2.5 mM Ca, 1.0 mM Mg, 1.0 mM S, 60 uM Fe.
const STOCK_PART_A := {
	"N": 0.500,   # Ca(NO3)2 -> 2 NO3- per Ca2+
	"Ca": 0.250,
	"Fe": 0.006,  # Fe-EDDHA chelate -> 60 uM at 10 mL/L
}
const STOCK_PART_B := {
	"N": 0.250,   # KNO3
	"P": 0.050,   # KH2PO4
	"K": 0.300,   # KNO3 + KH2PO4
	"Mg": 0.100,  # MgSO4
	"S": 0.100,   # MgSO4
}
# 0.4 M HNO3 nitric acid (Wheeler 2020 BPC pH-down): 1 mol H+ and 1 mol NO3- per mol HNO3
const STOCK_PH_DOWN_MOLAR := 0.400

# Limiting molar ionic conductivities at 23 C -> dS/m per mM (with Debye-Huckel activity ~0.90)
const ION_CONDUCTIVITY_DS_PER_MM := {
	"N": 0.0714,   # NO3-
	"P": 0.0360,   # H2PO4-
	"K": 0.0735,   # K+
	"Ca": 0.1190,  # Ca2+
	"Mg": 0.1060,  # Mg2+
	"S": 0.1600,   # SO4 2-
	"Fe": 0.0500,  # minor chelate contribution
}
const EC_ACTIVITY_FACTOR := 0.90

# Lettuce ('Waldmann's Green' butterhead) physiological constants (Wheeler 2020 / NASA BPC)
const SITE_FOOTPRINT_M2 := 0.05338     # Hexagonal packing cell: d_y=0.215m * s=0.2483m (~18.7 plants/m2)
const SLA_M2_PER_KG_LEAF := 48.0       # Specific leaf area
const BEER_K := 0.65                   # Canopy light extinction coefficient
const BASE_RUE_KG_PER_MOL_PAR := 0.00064 # Dry structural biomass per mol intercepted PAR
const TURGOR_WATER_PER_DRY := 18.5     # ~94.9% fresh moisture for crisp butterhead lettuce

# Optimal 2D hexagonal (triangular) circle packing for 3 parallel NFT channels per rack shelf:
# Adjacent channels spaced by d_y = 0.215 m across shelf depth; along-channel hole pitch s = (2 / sqrt(3)) * d_y
# with the center channel staggered by s / 2 so every plant has equal 6-neighbor distance (~0.2483 m).
const HEX_CHANNELS_PER_TIER := 3
const HEX_LANE_SPACING_M := 0.215
const HEX_SITE_PITCH_M := 0.24826061575 # 2.0 / sqrt(3.0) * 0.215
const HEX_LANE_NAMES: Array[String] = ["Rear", "Center", "Front"]
const LINEAR_LED_SAMPLES := 13
const LINEAR_LED_BEAM_M := 1.6          # Horticultural downward Lambertian + linear reflector lobe exponent
const TARGET_TISSUE_MOL_PER_KG_DRY := {
	"N": 3.10,    # ~4.3% dry mass N
	"P": 0.22,    # ~0.68% P
	"K": 1.45,    # ~5.7% K
	"Ca": 0.38,   # ~1.5% Ca
	"Mg": 0.18,   # ~0.44% Mg
	"S": 0.12,    # ~0.38% S
	"Fe": 0.0045, # ~250 ppm Fe
}

# Clock & time control
var sim_hours: float = 0.0
var paused: bool = false
var time_scale: float = 1.0 # 1.0 = real-time, 60.0 = 1 min/s, 600.0 = 10 min/s, 3600.0 = 1 hr/s
var _accum_hours: float = 0.0

# Optional live link to Martian world clock (MarsClock: 24h 37m sol, 3.3 in-game min/s default = 66% speed)
var mars_clock_linked: bool = false
var world_sol: int = 1
var world_minutes_in_sol: float = 540.0
var world_sol_length_min: float = 1477.0
var world_time_scale_min_per_sec: float = 3.3

# Ambient cabin conditions (pressurized H2 Player Lab)
var cabin_temp_c: float = 23.0
var cabin_rh: float = 0.65
var cabin_co2_ppm: float = 1000.0

# Player manual water carrier (graduated 10 L carboy)
var carboy_capacity_l: float = 10.0
var carboy_water_l: float = 0.0

# Physical 4 L nutrient jugs on prep bench (remaining mL)
var jugs: Dictionary = {
	"part_a": {"name": "Part A (Ca/NO3/Fe)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	"part_b": {"name": "Part B (P/K/Mg/S)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	"ph_down": {"name": "pH Down (0.4M HNO3)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
}

# Ledgers (mass, water, power, harvest)
var total_water_drawn_l: float = 0.0
var total_water_dumped_l: float = 0.0
var total_transpired_l: float = 0.0
var total_energy_kwh: float = 0.0
var current_power_w: float = 0.0
var total_harvest_fresh_g: float = 0.0
var total_harvest_dry_g: float = 0.0
var total_harvest_count: int = 0
var manual_readings_taken: int = 0
var manual_ph_doses: int = 0

# Hardware graph
var racks: Dictionary = {}       # rack_id -> dict
var reservoirs: Dictionary = {}  # res_id -> dict
var channels: Dictionary = {}    # ch_id -> dict
var lights: Dictionary = {}      # light_id -> dict
var plants: Dictionary = {}      # plant_id -> dict
var germination_bath: Dictionary = {} # Prep-bench 15-site mini-DWC propagation bath

var _next_id: int = 1
var alerts: Array[Dictionary] = []
var active_alert: Dictionary = {}

# University Sponsor Protocol tracker
var protocols: Array[Dictionary] = []


func _init() -> void:
	_init_germination_bath()
	_init_protocols()


func _init_germination_bath() -> void:
	var slots: Array[Dictionary] = []
	for i in range(15):
		slots.append({
			"idx": i,
			"state": "empty", # empty | dormant | sprouting | rooted
			"cultivar": "Waldmann's Green Lettuce",
			"age_h": 0.0,
			"progress_h": 0.0,
			"sown_clock": "",
		})
	germination_bath = {
		"capacity_l": 4.0,
		"water_l": 2.6,
		"temp_c": cabin_temp_c,
		"ec_ds_m": 0.35, # mild starter-bath mineral conductivity
		"ph": 5.90,
		"aerator_on": false,
		"aerator_watts": 2.5,
		"light_on": false,
		"light_watts": 12.0,
		"slot_count": 15,
		"slots": slots,
		# Frozen manual handheld probe snapshot (no magic live numbers)
		"has_manual_reading": false,
		"last_measured_ec": -1.0,
		"last_measured_ph": -1.0,
		"last_measured_temp": -1.0,
		"last_measured_clock": "",
	}


func _gen_id(prefix: String) -> String:
	var id := "%s_%d" % [prefix, _next_id]
	_next_id += 1
	return id


# ==============================================================================
# HARDWARE CREATION / MODULAR ASSEMBLY
# ==============================================================================

func add_rack(rack_type: String, pos: Vector3, yaw: float) -> String:
	var id := _gen_id("rack")
	var tiers := 2 if rack_type == "rack_2tier" else 1
	var width_m := 1.50 if rack_type == "rack_2tier" else 1.30
	var depth_m := 0.76 # Fits 3 parallel NFT channels (d_y=0.215m) + rear plumbing corridor
	var height_m := 2.08 if rack_type == "rack_2tier" else 1.56
	var tier_heights: Array[float] = []
	if tiers == 2:
		tier_heights = [0.76, 1.44]
	else:
		tier_heights = [0.84]
	racks[id] = {
		"id": id,
		"type": rack_type,
		"label": ("2-Tier NFT Rack" if tiers == 2 else "1-Tier Trial Bench") + " #" + str(racks.size() + 1),
		"pos": pos,
		"yaw": yaw,
		"tiers": tiers,
		"width_m": width_m,
		"depth_m": depth_m,
		"height_m": height_m,
		"tier_heights": tier_heights,
	}
	return id


func add_reservoir(size_type: String, rack_id: String, pos: Vector3, yaw: float = 0.0) -> String:
	var id := _gen_id("res")
	var cap_l := 30.0 if size_type == "sump_30l" else 10.0
	var pump_w := 14.0 if size_type == "sump_30l" else 9.0
	var flow_lpm := 2.4 if size_type == "sump_30l" else 1.4
	var ions := {}
	for e in ELEMENTS:
		ions[e] = 0.0
	reservoirs[id] = {
		"id": id,
		"type": size_type,
		"label": ("30L Bench Sump" if cap_l >= 25.0 else "10L Trial Carboy") + " #" + str(reservoirs.size() + 1),
		"rack_id": rack_id,
		"pos": pos,
		"yaw": yaw,
		"capacity_l": cap_l,
		"water_l": 0.0,
		"temp_c": cabin_temp_c,
		"ions_mol": ions,
		"alkalinity_meq": 0.0,    # net base meq above pH 5.8 reference
		"ph": 6.8,
		"ec_ds_m": 0.0,
		"do_mg_l": 8.0,
		"pump_on": false,
		"pump_watts": pump_w,
		"pump_flow_lpm": flow_lpm,
		"pump_wear_h": 0.0,
		"pump_dry_h": 0.0,
		"pump_fault": false,
		"peristaltic_installed": false,
		"peristaltic_enabled": false,
		"peristaltic_target_ec": 1.20,
		"peristaltic_target_ph": 5.80,
		"peristaltic_tube_wear": 0.0, # 0..100 %
		"peristaltic_active_w": 0.0,
		"peristaltic_dosed_a_ml": 0.0,
		"peristaltic_dosed_b_ml": 0.0,
		"peristaltic_dosed_ph_ml": 0.0,
		"peristaltic_head_active": [false, false, false], # [Part A, Part B, pH Down] pumped on latest step
		"peristaltic_ec_ramping": false,
		"last_ph_before_dose": 6.8,
		"ph_drift_observed": false,
		# Point-in-time manual handheld probe snapshot (stays frozen until player hand-measures again)
		"has_manual_reading": false,
		"last_measured_ec": -1.0,
		"last_measured_ph": -1.0,
		"last_measured_temp": -1.0,
		"last_measured_do": -1.0,
		"last_measured_ions_mm": {},
		"last_measured_clock": "",
		"last_measured_sim_h": -1.0,
	}
	_recompute_solution_state(reservoirs[id])
	return id


func get_lane_z_offset(lane_idx: int) -> float:
	var clamped := clampi(lane_idx, 0, HEX_CHANNELS_PER_TIER - 1)
	return (float(clamped) - 1.0) * HEX_LANE_SPACING_M


func compute_hex_site_offsets(len_x: float, lane_idx: int, forced_count: int = -1) -> Array[float]:
	var offsets: Array[float] = []
	var usable_half := maxf(0.18, len_x * 0.5 - 0.095)
	var is_center := (lane_idx % 2) == 1
	var pitch := HEX_SITE_PITCH_M
	if forced_count > 0:
		if forced_count == 1:
			offsets.append(0.0)
			return offsets
		var fit_pitch := minf(pitch, (usable_half * 2.0) / float(forced_count - 1))
		var half_span := float(forced_count - 1) * 0.5 * fit_pitch
		for i in range(forced_count):
			offsets.append(-half_span + float(i) * fit_pitch)
		return offsets
	if is_center:
		# Staggered by exact s/2 relative to outer lanes -> +/-0.5s, +/-1.5s, ...
		var k := 0
		while (float(k) + 0.5) * pitch <= usable_half + 0.002:
			k += 1
		var pairs := maxi(1, k)
		for i in range(pairs * 2):
			var pos_x := (float(i) - (float(pairs) - 0.5)) * pitch
			offsets.append(pos_x)
	else:
		# Outer lanes (Rear & Front) -> 0, +/-s, +/-2s, ...
		var k := 0
		while float(k + 1) * pitch <= usable_half + 0.002:
			k += 1
		var half_n := maxi(1, k)
		for i in range(-half_n, half_n + 1):
			offsets.append(float(i) * pitch)
	return offsets


func _find_next_free_lane(rack_id: String, tier_idx: int) -> int:
	for li in range(HEX_CHANNELS_PER_TIER):
		var used := false
		for cid: String in channels:
			var ch: Dictionary = channels[cid]
			if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == tier_idx and int(ch.get("lane_idx", 0)) == li:
				used = true
				break
		if not used:
			return li
	return 1


func add_channel(rack_id: String, tier_idx: int, reservoir_id: String, site_count: int = -1, lane_idx: int = -1) -> String:
	var id := _gen_id("ch")
	var chosen_lane := lane_idx if lane_idx >= 0 else _find_next_free_lane(rack_id, tier_idx)
	chosen_lane = clampi(chosen_lane, 0, HEX_CHANNELS_PER_TIER - 1)
	var rack_w := float(racks[rack_id]["width_m"]) if racks.has(rack_id) else 1.50
	var len_x := rack_w - 0.14
	var x_offsets := compute_hex_site_offsets(len_x, chosen_lane, site_count)
	var final_count := x_offsets.size()
	var site_plant_ids: Array[String] = []
	for _i in range(final_count):
		site_plant_ids.append("")
	var lane_name := HEX_LANE_NAMES[chosen_lane]
	channels[id] = {
		"id": id,
		"label": "NFT T%d %s #%d" % [tier_idx + 1, lane_name, channels.size() + 1],
		"rack_id": rack_id,
		"tier_idx": tier_idx,
		"lane_idx": chosen_lane,
		"lane_name": lane_name,
		"lane_z_m": get_lane_z_offset(chosen_lane),
		"site_pitch_m": HEX_SITE_PITCH_M,
		"site_x_offsets": x_offsets,
		"reservoir_id": reservoir_id,
		"site_count": final_count,
		"site_plants": site_plant_ids,
		"root_wetness": 0.0, # 0..1 (recirculating thin film)
		"holdup_l": 0.65,
	}
	return id


func add_tier_channels(rack_id: String, tier_idx: int, reservoir_id: String) -> Array[String]:
	var ids: Array[String] = []
	for li in range(HEX_CHANNELS_PER_TIER):
		var exists := false
		for cid: String in channels:
			var ch: Dictionary = channels[cid]
			if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == tier_idx and int(ch.get("lane_idx", 0)) == li:
				exists = true
				break
		if not exists:
			ids.append(add_channel(rack_id, tier_idx, reservoir_id, -1, li))
	return ids


func add_light(rack_id: String, tier_idx: int, rated_watts: float = 220.0, bar_count: int = 2) -> String:
	var id := _gen_id("led")
	var rack_w := float(racks[rack_id]["width_m"]) if racks.has(rack_id) else 1.50
	var bar_len := maxf(0.60, rack_w - 0.16)
	var bc := clampi(bar_count, 1, 2)
	var bar_zs: Array[float] = []
	if bc == 2:
		bar_zs = [-0.165, 0.165]
	else:
		bar_zs = [0.0]
	lights[id] = {
		"id": id,
		"label": "Linear LED Rig T%d #%d" % [tier_idx + 1, lights.size() + 1],
		"rack_id": rack_id,
		"tier_idx": tier_idx,
		"rated_watts": rated_watts,
		"bar_count": bc,
		"bar_length_m": bar_len,
		"bar_z_offsets": bar_zs,
		"efficacy_umol_per_j": 2.65, # Samsung LM301H-class horticultural linear LEDs
		"dimmer_pct": 70.0,          # ~154 W on 220 W twin-bar rig -> ~310 umol/m2/s across all 3 hex lanes
		"height_above_tray_m": 0.34, # 0.18 .. 0.65 m
		"photoperiod_h": 16.0,       # 16h on / 8h off
		"phase_offset_h": 0.0,
		"enabled": true,
		"operating_h": 0.0,
	}
	return id


func remove_rack(rack_id: String) -> void:
	if not racks.has(rack_id):
		return
	var ch_del: Array[String] = []
	for ch_id: String in channels:
		if channels[ch_id]["rack_id"] == rack_id:
			ch_del.append(ch_id)
	for ch_id in ch_del:
		remove_channel(ch_id)
	var led_del: Array[String] = []
	for led_id: String in lights:
		if lights[led_id]["rack_id"] == rack_id:
			led_del.append(led_id)
	for led_id in led_del:
		lights.erase(led_id)
	var res_del: Array[String] = []
	for res_id: String in reservoirs:
		if reservoirs[res_id]["rack_id"] == rack_id:
			res_del.append(res_id)
	for res_id in res_del:
		remove_reservoir(res_id)
	racks.erase(rack_id)
	_recompute_instant_power()


func remove_reservoir(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	total_water_dumped_l += float(r["water_l"])
	for ch_id: String in channels:
		if channels[ch_id]["reservoir_id"] == res_id:
			channels[ch_id]["reservoir_id"] = ""
	reservoirs.erase(res_id)
	_recompute_instant_power()


func remove_channel(ch_id: String) -> void:
	if not channels.has(ch_id):
		return
	var ch: Dictionary = channels[ch_id]
	for pid: String in ch["site_plants"]:
		if pid != "" and plants.has(pid):
			plants.erase(pid)
	channels.erase(ch_id)


func remove_light(led_id: String) -> void:
	lights.erase(led_id)
	_recompute_instant_power()


func assign_channel_reservoir(ch_id: String, res_id: String) -> bool:
	if not channels.has(ch_id):
		return false
	if res_id != "" and not reservoirs.has(res_id):
		return false
	channels[ch_id]["reservoir_id"] = res_id
	return true


# ==============================================================================
# PLAYER ACTIONS (WATER, JUGS, PUMP, PERISTALTIC, PLANTS, LIGHTS)
# ==============================================================================

func draw_utility_water(liters: float) -> float:
	var room := maxf(0.0, carboy_capacity_l - carboy_water_l)
	var drawn := clampf(liters, 0.0, room)
	carboy_water_l += drawn
	total_water_drawn_l += drawn
	return drawn


func empty_carboy() -> void:
	total_water_dumped_l += carboy_water_l
	carboy_water_l = 0.0


func pour_carboy_into_reservoir(res_id: String, liters: float) -> float:
	if not reservoirs.has(res_id):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	var room := maxf(0.0, float(r["capacity_l"]) - float(r["water_l"]))
	var amount := minf(minf(maxf(liters, 0.0), carboy_water_l), room)
	if amount <= 1e-6:
		return 0.0
	carboy_water_l -= amount
	r["water_l"] = float(r["water_l"]) + amount
	# Habitat reclaimed utility water carries slight carbonate alkalinity (~0.55 meq/L -> pH ~6.8)
	r["alkalinity_meq"] = float(r["alkalinity_meq"]) + amount * 0.55
	_recompute_solution_state(r)
	_evaluate_protocols()
	return amount


func dump_reservoir(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	total_water_dumped_l += float(r["water_l"])
	r["water_l"] = 0.0
	r["alkalinity_meq"] = 0.0
	for e in ELEMENTS:
		r["ions_mol"][e] = 0.0
	_recompute_solution_state(r)


func dose_reservoir_from_jug(res_id: String, jug_key: String, ml: float, is_manual: bool = true) -> float:
	if not reservoirs.has(res_id) or not jugs.has(jug_key):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	if float(r["water_l"]) <= 0.05:
		return 0.0
	var jug: Dictionary = jugs[jug_key]
	var actual_ml := minf(maxf(ml, 0.0), float(jug["remaining_ml"]))
	if actual_ml <= 1e-6:
		return 0.0
	jug["remaining_ml"] = float(jug["remaining_ml"]) - actual_ml
	jug["dosed_ml"] = float(jug["dosed_ml"]) + actual_ml
	var vol_l := actual_ml * 0.001

	if jug_key == "part_a":
		for e in STOCK_PART_A:
			r["ions_mol"][e] = float(r["ions_mol"][e]) + float(STOCK_PART_A[e]) * vol_l
		# Slight acidic salt hydrolysis
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - actual_ml * 0.015
	elif jug_key == "part_b":
		for e in STOCK_PART_B:
			r["ions_mol"][e] = float(r["ions_mol"][e]) + float(STOCK_PART_B[e]) * vol_l
		# KH2PO4 mildly acidifies toward pH ~6.1
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - actual_ml * 0.030
	elif jug_key == "ph_down":
		var mol_hno3 := STOCK_PH_DOWN_MOLAR * vol_l
		# Real stoichiometry: 1 mol HNO3 = 1 mol H+ (1000 meq) + 1 mol NO3-
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - mol_hno3 * 1000.0
		r["ions_mol"]["N"] = float(r["ions_mol"]["N"]) + mol_hno3
		if is_manual:
			manual_ph_doses += 1

	_recompute_solution_state(r)
	_evaluate_protocols()
	return actual_ml


func set_pump_on(res_id: String, on: bool) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	if on and bool(r["pump_fault"]):
		return
	r["pump_on"] = on
	_recompute_instant_power()
	_evaluate_protocols()


func repair_pump(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["pump_fault"] = false
	r["pump_dry_h"] = 0.0
	r["pump_wear_h"] = 0.0


func trigger_pump_fault(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["pump_fault"] = true
	r["pump_on"] = false
	_recompute_instant_power()


func install_peristaltic(res_id: String, installed: bool) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["peristaltic_installed"] = installed
	if not installed:
		r["peristaltic_enabled"] = false
		r["peristaltic_active_w"] = 0.0
	_recompute_instant_power()


func configure_peristaltic(res_id: String, enabled: bool, target_ec: float, target_ph: float) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	if not bool(r["peristaltic_installed"]):
		return
	r["peristaltic_enabled"] = enabled
	r["peristaltic_target_ec"] = clampf(target_ec, 0.4, 2.4)
	r["peristaltic_target_ph"] = clampf(target_ph, 4.8, 7.0)
	_recompute_instant_power()


func replace_peristaltic_tubes(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	reservoirs[res_id]["peristaltic_tube_wear"] = 0.0


func refill_jug(jug_key: String) -> float:
	if not jugs.has(jug_key):
		return 0.0
	var j: Dictionary = jugs[jug_key]
	var cap := float(j["capacity_ml"])
	var added := maxf(0.0, cap - float(j["remaining_ml"]))
	j["remaining_ml"] = cap
	return added


func refill_all_jugs() -> void:
	for jk: String in jugs:
		refill_jug(jk)


func set_light_params(led_id: String, enabled: bool, height_m: float, dimmer_pct: float, photoperiod_h: float) -> void:
	if not lights.has(led_id):
		return
	var l: Dictionary = lights[led_id]
	l["enabled"] = enabled
	l["height_above_tray_m"] = clampf(height_m, 0.18, 0.65)
	l["dimmer_pct"] = clampf(dimmer_pct, 0.0, 100.0)
	l["photoperiod_h"] = clampf(photoperiod_h, 0.0, 24.0)
	_recompute_instant_power()
	_evaluate_protocols()


func seed_site(ch_id: String, site_idx: int) -> String:
	if not channels.has(ch_id):
		return ""
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return ""
	if String(ch["site_plants"][site_idx]) != "":
		return ""
	var pid := _gen_id("plt")
	var init_dry_kg := 0.000048 # 48 mg sprouted rockwool plug (7-day nursery transplant)
	var res_mol := {}
	for e in ELEMENTS:
		res_mol[e] = init_dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e])
	plants[pid] = {
		"id": pid,
		"channel_id": ch_id,
		"site_idx": site_idx,
		"cultivar": "Waldmann's Green Lettuce",
		"alive": true,
		"age_h": 0.0,
		"stage": "germinating",
		"dry_kg": init_dry_kg,
		"leaf_frac": 0.86,
		"root_frac": 0.10,
		"stem_frac": 0.04,
		"tissue_water_kg": init_dry_kg * TURGOR_WATER_PER_DRY,
		"nutrients_mol": res_mol,
		"chlorosis": 0.0,   # 0..1 (N or Fe deficiency)
		"tipburn": 0.0,     # 0..1 (Ca shortage / excessive PPFD / EC burn)
		"wilt": 0.0,        # 0..1 (dry root film / hypoxia)
		"damage": 0.0,      # 0..1 permanent necrosis
		"last_ppfd": 0.0,
		"limiting_factor": "germinating",
		"planted_clock": format_clock(),
	}
	ch["site_plants"][site_idx] = pid
	_evaluate_protocols()
	return pid


func seed_all_empty(ch_id: String) -> int:
	if not channels.has(ch_id):
		return 0
	var ch: Dictionary = channels[ch_id]
	var count := 0
	for i in range(int(ch["site_count"])):
		if String(ch["site_plants"][i]) == "":
			if seed_site(ch_id, i) != "":
				count += 1
	return count


func harvest_site(ch_id: String, site_idx: int) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false}
	var pid := String(ch["site_plants"][site_idx])
	if pid == "" or not plants.has(pid):
		return {"ok": false}
	var p: Dictionary = plants[pid]
	var dry_g := float(p["dry_kg"]) * 1000.0
	var fresh_g := (float(p["dry_kg"]) + float(p["tissue_water_kg"])) * 1000.0
	var alive := bool(p["alive"])
	var edible_fresh_g := fresh_g * (1.0 - float(p["damage"]) * 0.7) if alive else 0.0
	if alive and edible_fresh_g >= 5.0:
		total_harvest_fresh_g += edible_fresh_g
		total_harvest_dry_g += dry_g
		total_harvest_count += 1
	ch["site_plants"][site_idx] = ""
	plants.erase(pid)
	_evaluate_protocols()
	return {"ok": true, "fresh_g": edible_fresh_g, "dry_g": dry_g, "alive": alive}


# ==============================================================================
# MINI-DWC GERMINATION & PROPAGATION BATH (PREP BENCH -> NFT TRANSPLANT)
# ==============================================================================

func sow_bath_slot(slot_idx: int) -> bool:
	var slots: Array = germination_bath.get("slots", [])
	if slot_idx < 0 or slot_idx >= slots.size():
		return false
	var s: Dictionary = slots[slot_idx]
	if String(s["state"]) != "empty":
		return false
	s["state"] = "dormant"
	s["cultivar"] = "Waldmann's Green Lettuce"
	s["age_h"] = 0.0
	s["progress_h"] = 0.0
	s["sown_clock"] = format_clock()
	return true


func sow_all_empty_bath_slots() -> int:
	var count := 0
	var slots: Array = germination_bath.get("slots", [])
	for i in range(slots.size()):
		if sow_bath_slot(i):
			count += 1
	return count


func clear_bath_slot(slot_idx: int) -> void:
	var slots: Array = germination_bath.get("slots", [])
	if slot_idx < 0 or slot_idx >= slots.size():
		return
	var s: Dictionary = slots[slot_idx]
	s["state"] = "empty"
	s["age_h"] = 0.0
	s["progress_h"] = 0.0
	s["sown_clock"] = ""


func pour_carboy_into_bath(liters: float) -> float:
	var cap := float(germination_bath["capacity_l"])
	var cur := float(germination_bath["water_l"])
	var room := maxf(0.0, cap - cur)
	var amount := minf(minf(maxf(liters, 0.0), carboy_water_l), room)
	if amount <= 1e-6:
		return 0.0
	carboy_water_l -= amount
	germination_bath["water_l"] = cur + amount
	return amount


func set_bath_aerator(on: bool) -> void:
	germination_bath["aerator_on"] = on
	_recompute_instant_power()


func set_bath_light(on: bool) -> void:
	germination_bath["light_on"] = on
	_recompute_instant_power()


func record_bath_handheld_reading() -> Dictionary:
	manual_readings_taken += 1
	var ts_clock := format_clock()
	germination_bath["has_manual_reading"] = true
	germination_bath["last_measured_ec"] = float(germination_bath["ec_ds_m"])
	germination_bath["last_measured_ph"] = float(germination_bath["ph"])
	germination_bath["last_measured_temp"] = float(germination_bath["temp_c"])
	germination_bath["last_measured_clock"] = ts_clock
	_evaluate_protocols()
	return {
		"ec_ds_m": float(germination_bath["last_measured_ec"]),
		"ph": float(germination_bath["last_measured_ph"]),
		"temp_c": float(germination_bath["last_measured_temp"]),
		"clock": ts_clock,
	}


func count_bath_stages() -> Dictionary:
	var counts := {"empty": 0, "dormant": 0, "sprouting": 0, "rooted": 0}
	for s: Dictionary in germination_bath.get("slots", []):
		var st := String(s.get("state", "empty"))
		counts[st] = int(counts.get(st, 0)) + 1
	return counts


func count_rooted_bath_plugs() -> int:
	var n := 0
	for s: Dictionary in germination_bath.get("slots", []):
		if String(s.get("state", "empty")) == "rooted":
			n += 1
	return n


func take_rooted_plug_from_bath() -> Dictionary:
	var slots: Array = germination_bath.get("slots", [])
	for i in range(slots.size()):
		var s: Dictionary = slots[i]
		if String(s.get("state", "empty")) == "rooted":
			var cult := String(s.get("cultivar", "Waldmann's Green Lettuce"))
			clear_bath_slot(i)
			return {"ok": true, "slot_idx": i, "cultivar": cult}
	return {"ok": false}


func transplant_from_bath(ch_id: String, site_idx: int) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false, "reason": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false, "reason": "Invalid site index."}
	if String(ch["site_plants"][site_idx]) != "":
		return {"ok": false, "reason": "Site is already occupied."}
	var plug := take_rooted_plug_from_bath()
	if not bool(plug.get("ok", false)):
		return {
			"ok": false,
			"reason": "No rooted plugs ready in the Prep Bench Mini-DWC Germination Bath. NFT's thin water film needs started roots first — sow seeds in the bath and wait until white root tips emerge.",
		}
	var pid := seed_site(ch_id, site_idx)
	return {"ok": pid != "", "plant_id": pid, "bath_slot_idx": int(plug["slot_idx"])}


func transplant_all_from_bath(ch_id: String) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false, "transplanted": 0, "reason": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	var empty_sites := 0
	var moved := 0
	for i in range(int(ch["site_count"])):
		if String(ch["site_plants"][i]) == "":
			empty_sites += 1
			var res := transplant_from_bath(ch_id, i)
			if bool(res.get("ok", false)):
				moved += 1
			else:
				break
	if moved == 0 and empty_sites > 0:
		return {
			"ok": false,
			"transplanted": 0,
			"reason": "No rooted plugs ready in the Prep Bench Mini-DWC Germination Bath. Start seeds in the bath until white root tips emerge before loading NFT channels.",
		}
	return {"ok": moved > 0, "transplanted": moved, "reason": ""}


func describe_bath_water_visual() -> String:
	var wl := float(germination_bath.get("water_l", 0.0))
	var cap := maxf(float(germination_bath.get("capacity_l", 4.0)), 1.0)
	var frac := clampf(wl / cap, 0.0, 1.0)
	if wl <= 0.15:
		return "Dry tub (plugs dry)"
	if wl < 0.80:
		return "Low (below plug bases — refill)"
	if frac < 0.72:
		return "Good contact level"
	return "Full (plug bases submerged)"


func describe_bath_slot_visual(s: Dictionary) -> String:
	match String(s.get("state", "empty")):
		"empty":
			return "Empty tray cell"
		"dormant":
			return "Dormant seed in moist rockwool plug"
		"sprouting":
			return "Sprouting (green cotyledons emerging)"
		"rooted":
			return "Rooted (white root tips below plug — ready for NFT)"
	return "Empty"


func describe_bath_slot_short(s: Dictionary) -> String:
	match String(s.get("state", "empty")):
		"dormant":
			return "Dormant"
		"sprouting":
			return "Sprout"
		"rooted":
			return "Rooted"
	return "Empty"


func _step_germination_bath(dt_h: float) -> float:
	var w := 0.0
	var air_on := bool(germination_bath.get("aerator_on", false))
	var light_on := bool(germination_bath.get("light_on", false))
	if air_on:
		w += float(germination_bath.get("aerator_watts", 2.5))
	if light_on:
		w += float(germination_bath.get("light_watts", 12.0))

	var wl := float(germination_bath.get("water_l", 0.0))
	# Gentle open-tub evaporation (~0.012 L/h when wet & lit, ~0.006 L/h unlit)
	if wl > 0.0:
		var evap := (0.012 if light_on else 0.006) * dt_h
		wl = maxf(0.0, wl - evap)
		germination_bath["water_l"] = wl

	# Slight natural pH/temp stabilization in shallow bath
	var target_t := cabin_temp_c + (0.4 if light_on else 0.0)
	germination_bath["temp_c"] = lerpf(float(germination_bath.get("temp_c", cabin_temp_c)), target_t, clampf(dt_h * 0.25, 0.0, 1.0))

	# Progress rate depends on physical bath conditions:
	# - Moist contact (water_l >= 0.60 L) required for imbibition & rooting
	# - Micro aerator supplies dissolved O2 (1.0x rate on vs 0.35x stagnant)
	# - Propagation bar aids cotyledon & root vigor (1.0x on vs 0.55x dim ambient)
	var has_contact := wl >= 0.60
	var rate := 0.0
	if has_contact:
		rate = (1.0 if air_on else 0.35) * (1.0 if light_on else 0.55)

	for s: Dictionary in germination_bath.get("slots", []):
		var st := String(s.get("state", "empty"))
		if st == "empty":
			continue
		s["age_h"] = float(s.get("age_h", 0.0)) + dt_h
		if rate > 0.0:
			var prog := float(s.get("progress_h", 0.0)) + dt_h * rate
			s["progress_h"] = prog
			# 0..24h Dormant -> 24..72h Sprouting (Cotyledons) -> >=72h Rooted (Ready for NFT)
			if prog >= 72.0:
				s["state"] = "rooted"
			elif prog >= 24.0:
				s["state"] = "sprouting"
			else:
				s["state"] = "dormant"
	return w


func record_handheld_reading(res_id: String) -> Dictionary:
	if not reservoirs.has(res_id):
		return {}
	manual_readings_taken += 1
	var r: Dictionary = reservoirs[res_id]
	var ion_mm := {}
	var vol := maxf(float(r["water_l"]), 1e-6)
	for e in ELEMENTS:
		ion_mm[e] = (float(r["ions_mol"][e]) / vol) * 1000.0 if float(r["water_l"]) > 0.01 else 0.0
	var ts_clock := format_clock()
	r["has_manual_reading"] = true
	r["last_measured_ec"] = float(r["ec_ds_m"])
	r["last_measured_ph"] = float(r["ph"])
	r["last_measured_temp"] = float(r["temp_c"])
	r["last_measured_do"] = float(r["do_mg_l"])
	r["last_measured_ions_mm"] = ion_mm.duplicate()
	r["last_measured_clock"] = ts_clock
	r["last_measured_sim_h"] = sim_hours
	_evaluate_protocols()
	return {
		"water_l": float(r["water_l"]),
		"capacity_l": float(r["capacity_l"]),
		"ec_ds_m": float(r["last_measured_ec"]),
		"ph": float(r["last_measured_ph"]),
		"temp_c": float(r["last_measured_temp"]),
		"do_mg_l": float(r["last_measured_do"]),
		"ions_mm": ion_mm,
		"clock": ts_clock,
		"sim_h": sim_hours,
	}


func describe_water_level_visual(r: Dictionary) -> String:
	var cap := maxf(float(r.get("capacity_l", 10.0)), 1.0)
	var frac := clampf(float(r.get("water_l", 0.0)) / cap, 0.0, 1.0)
	if frac <= 0.015:
		return "Empty"
	if frac < 0.18:
		return "Very low (<1/4)"
	if frac < 0.38:
		return "~1/4 full"
	if frac < 0.62:
		return "~1/2 full"
	if frac < 0.85:
		return "~3/4 full"
	if frac < 0.96:
		return "Nearly full"
	return "Full"


func describe_root_film_visual(ch: Dictionary) -> String:
	var wet := float(ch.get("root_wetness", 0.0))
	if wet >= 0.60:
		return "Active flowing film"
	if wet >= 0.20:
		return "Damp / draining"
	return "Dry gully (no flow)"


func describe_plant_stage_visual(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Dead / desiccated"
	match String(p.get("stage", "germinating")):
		"germinating":
			return "Sprouted seedling plug"
		"rosette":
			return "Young leaf rosette"
		"heading":
			return "Expanding butterhead"
		"harvestable":
			return "Full harvestable head"
		"bolting":
			return "Bolting / overgrown"
	return "Growing"


func describe_plant_foliage_visual(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Brown, brittle, collapsed foliage"
	var cues: PackedStringArray = []
	var wilt := float(p.get("wilt", 0.0))
	var chlor := float(p.get("chlorosis", 0.0))
	var tipburn := float(p.get("tipburn", 0.0))
	var damage := float(p.get("damage", 0.0))
	if wilt >= 0.45:
		cues.append("heavily wilted / drooping")
	elif wilt >= 0.16:
		cues.append("slightly wilted / soft turgor")
	if chlor >= 0.45:
		cues.append("pronounced yellowing (pale leaves)")
	elif chlor >= 0.18:
		cues.append("slightly pale green")
	if tipburn >= 0.30:
		cues.append("brown necrotic leaf tips")
	elif tipburn >= 0.12:
		cues.append("faint tip browning")
	if damage >= 0.30:
		cues.append("visible necrotic patches")
	if cues.is_empty():
		return "Crisp, upright emerald-green leaves"
	return ", ".join(cues).capitalize()


func describe_plant_short(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Dead"
	if float(p.get("wilt", 0.0)) >= 0.35:
		return "Wilted"
	match String(p.get("stage", "germinating")):
		"germinating":
			return "Plug"
		"rosette":
			return "Rosette"
		"heading":
			return "Heading"
		"harvestable":
			return "Mature"
		"bolting":
			return "Bolting"
	return "Plant"


# ==============================================================================
# PHYSICS / OPTICS / CHEMISTRY HELPERS
# ==============================================================================

func is_light_on_now(led: Dictionary) -> bool:
	if not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return false
	var photo := float(led["photoperiod_h"])
	if photo <= 0.01:
		return false
	if photo >= 23.99:
		return true
	if mars_clock_linked:
		var sol_hours := maxf(1.0, world_sol_length_min / 60.0)
		# Align default 16h photoperiod to Martian daytime (06:00 -> 22:00 sol time)
		var hour_of_sol := fposmod((world_minutes_in_sol / 60.0) - 6.0 + float(led["phase_offset_h"]), sol_hours)
		return hour_of_sol < photo
	var hour_of_day := fposmod(sim_hours + float(led["phase_offset_h"]), 24.0)
	return hour_of_day < photo


func get_light_power_w(led: Dictionary) -> float:
	if not is_light_on_now(led):
		return 0.0
	return float(led["rated_watts"]) * (float(led["dimmer_pct"]) / 100.0)


func get_light_for_channel(ch: Dictionary) -> Dictionary:
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		if l["rack_id"] == ch["rack_id"] and int(l["tier_idx"]) == int(ch["tier_idx"]):
			return l
	return {}


func compute_point_ppfd(led: Dictionary, local_x: float, local_z: float, ignore_photoperiod: bool = true) -> float:
	## True 3D line-segment linear LED source physics:
	## Integrates downward Lambertian/reflector irradiance over N evenly spaced sub-emitters
	## along every physical bar segment A -> B, normalized to the fixture's real PPF (umol/s).
	if led.is_empty():
		return 18.0
	if not ignore_photoperiod and not is_light_on_now(led):
		return 0.0
	if not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return 18.0 if ignore_photoperiod else 0.0

	var watts := float(led["rated_watts"]) * (float(led["dimmer_pct"]) / 100.0)
	if watts <= 0.01:
		return 0.0
	var total_ppf := watts * float(led["efficacy_umol_per_j"]) # real total fixture umol/s
	var h := clampf(float(led["height_above_tray_m"]), 0.18, 0.65)
	var bar_len := float(led.get("bar_length_m", 1.34))
	var bar_zs: Array = led.get("bar_z_offsets", [0.0])
	if bar_zs.is_empty():
		bar_zs = [0.0]

	var n_sub := LINEAR_LED_SAMPLES
	var phi_elem := total_ppf / float(bar_zs.size() * n_sub)
	var m := LINEAR_LED_BEAM_M
	# Exact normalized angular intensity constant for downward lobe I(theta) = ((m + 1) / (2 * PI)) * cos^m(theta)
	var lobe_norm := (m + 1.0) / TAU
	var exp_r := m + 3.0
	var h_pow := pow(h, m + 1.0)
	var x_a := -bar_len * 0.5
	var x_b := bar_len * 0.5

	var ppfd_sum := 0.0
	for bz_v in bar_zs:
		var bz := float(bz_v)
		var dz := local_z - bz
		var dz2_h2 := dz * dz + h * h
		for k in range(n_sub):
			var t := (float(k) + 0.5) / float(n_sub)
			var ex := lerpf(x_a, x_b, t)
			var dx := local_x - ex
			var r := sqrt(dx * dx + dz2_h2)
			ppfd_sum += phi_elem * lobe_norm * h_pow / pow(r, exp_r)
	return maxf(0.0, ppfd_sum)


func compute_site_ppfd(ch: Dictionary, site_idx: int, ignore_photoperiod: bool = false) -> float:
	var led := get_light_for_channel(ch)
	if led.is_empty():
		return 18.0 # ambient basement ceiling work light (~18 umol/m2/s, insufficient for lettuce)
	if not ignore_photoperiod and not is_light_on_now(led):
		return 0.0
	if not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return 18.0

	var x_offsets: Array = ch.get("site_x_offsets", [])
	var sx := 0.0
	if not x_offsets.is_empty():
		sx = float(x_offsets[clampi(site_idx, 0, x_offsets.size() - 1)])
	else:
		var n := maxi(int(ch["site_count"]), 1)
		var span := 1.14
		var frac := 0.5 if n <= 1 else float(site_idx) / float(n - 1)
		sx = lerpf(-span * 0.5, span * 0.5, frac)
	var sz := float(ch.get("lane_z_m", 0.0))
	return compute_point_ppfd(led, sx, sz, true)


func compute_channel_center_ppfd(led: Dictionary) -> float:
	if led.is_empty() or not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return 0.0
	return compute_point_ppfd(led, 0.0, 0.0, true)


func _recompute_solution_state(r: Dictionary) -> void:
	var vol := float(r["water_l"])
	if vol <= 0.01:
		r["ec_ds_m"] = 0.0
		r["ph"] = 7.0
		return

	# Exact ionic EC from molar concentrations
	var ec_raw := 0.0
	for e in ELEMENTS:
		var c_mm := (float(r["ions_mol"][e]) / vol) * 1000.0
		ec_raw += c_mm * float(ION_CONDUCTIVITY_DS_PER_MM[e])
	# Tiny baseline tap mineral conductivity (~0.06 dS/m)
	r["ec_ds_m"] = ec_raw * EC_ACTIVITY_FACTOR + 0.06

	# Buffered pH around reference 5.8 using phosphate + dissolved carbonate capacity
	var alk_meq_l := float(r["alkalinity_meq"]) / vol
	var p_mm := (float(r["ions_mol"]["P"]) / vol) * 1000.0
	var buffer_capacity := 0.55 + p_mm * 0.45 # meq/L per pH unit near pH 5.8..6.8
	# Smooth saturating Henderson-Hasselbalch-like curve so pH stays physically bounded
	var raw_delta := alk_meq_l / maxf(buffer_capacity, 0.35)
	var ph_val := 5.8 + 2.4 * tanh(raw_delta / 2.4)
	r["ph"] = clampf(ph_val, 3.6, 8.6)


func _recompute_instant_power() -> void:
	var w := 0.0
	for led_id: String in lights:
		w += get_light_power_w(lights[led_id])
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		if bool(r["pump_on"]) and not bool(r["pump_fault"]):
			w += float(r["pump_watts"])
		if bool(r["peristaltic_installed"]):
			w += 3.5 + float(r["peristaltic_active_w"])
	if bool(germination_bath.get("aerator_on", false)):
		w += float(germination_bath.get("aerator_watts", 2.5))
	if bool(germination_bath.get("light_on", false)):
		w += float(germination_bath.get("light_watts", 12.0))
	current_power_w = w


# ==============================================================================
# SIMULATION STEPPING & BUNK SKIP WITH ALERT INTERRUPTS
# ==============================================================================

func sync_mars_clock(sol: int, minutes_in_sol: float, sol_length_min: float, rate_min_per_sec: float, is_paused: bool) -> void:
	mars_clock_linked = true
	world_sol = maxi(1, sol)
	world_sol_length_min = maxf(60.0, sol_length_min)
	world_minutes_in_sol = fposmod(minutes_in_sol, world_sol_length_min)
	world_time_scale_min_per_sec = maxf(0.0, rate_min_per_sec)
	paused = is_paused
	time_scale = world_time_scale_min_per_sec * 60.0
	_recompute_instant_power()


func advance_world_hours(delta_h: float) -> void:
	if delta_h <= 0.0:
		_recompute_instant_power()
		return
	_accum_hours += delta_h
	while _accum_hours >= 1.0:
		_accum_hours -= 1.0
		step_hour(1.0)
	# Step continuously in ~1-minute slices (~0.015h = ~0.18s real time at 5 min/s) for smooth live progression
	if _accum_hours >= 0.015:
		var step := _accum_hours
		_accum_hours = 0.0
		step_hour(step)
	else:
		_recompute_instant_power()


func tick_realtime(delta_s: float) -> void:
	if paused or time_scale <= 0.0:
		_recompute_instant_power()
		return
	var dh := (delta_s * time_scale) / 3600.0
	_accum_hours += dh
	# Step in crisp hourly increments for deterministic chemistry/growth; advance partial clock smoothly
	while _accum_hours >= 1.0:
		_accum_hours -= 1.0
		step_hour(1.0)
	if _accum_hours >= 0.05 and time_scale >= 60.0:
		var step := _accum_hours
		_accum_hours = 0.0
		step_hour(step)
	else:
		_recompute_instant_power()


func bunk_skip(hours: float) -> Dictionary:
	var target_h := maxf(hours, 0.0)
	var elapsed := 0.0
	var interrupted := false
	var interrupt_reason := ""
	var initial_alerts := alerts.size()

	while elapsed < target_h:
		var dt := minf(1.0, target_h - elapsed)
		step_hour(dt)
		elapsed += dt
		if alerts.size() > initial_alerts:
			var latest: Dictionary = alerts[alerts.size() - 1]
			if bool(latest.get("interrupt", false)):
				interrupted = true
				interrupt_reason = String(latest.get("message", "Lab alert"))
				active_alert = latest
				break

	return {
		"requested_h": target_h,
		"elapsed_h": elapsed,
		"interrupted": interrupted,
		"reason": interrupt_reason,
	}


func step_hour(dt_h: float) -> void:
	if dt_h <= 0.0:
		return
	sim_hours += dt_h
	if mars_clock_linked:
		world_minutes_in_sol += dt_h * 60.0
		while world_minutes_in_sol >= world_sol_length_min:
			world_minutes_in_sol -= world_sol_length_min
			world_sol += 1

	# 1. Accumulate power for lights, mini-DWC propagation bath, pumps, and peristaltic controllers
	var step_w := 0.0
	step_w += _step_germination_bath(dt_h)
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		var lw := get_light_power_w(l)
		step_w += lw
		if lw > 0.0:
			l["operating_h"] = float(l["operating_h"]) + dt_h

	# 2. Update reservoirs, circulation pumps, DO, temperature, and peristaltic auto-dosers
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		r["peristaltic_active_w"] = 0.0
		r["peristaltic_head_active"] = [false, false, false]
		var has_water := float(r["water_l"]) > 0.15
		var pump_running := bool(r["pump_on"]) and not bool(r["pump_fault"])

		if pump_running:
			step_w += float(r["pump_watts"])
			r["pump_wear_h"] = float(r["pump_wear_h"]) + dt_h
			if not has_water:
				r["pump_dry_h"] = float(r["pump_dry_h"]) + dt_h
				if float(r["pump_dry_h"]) >= 2.0:
					r["pump_fault"] = true
					r["pump_on"] = false
					_push_alert("pump_dry_fault", "%s pump seized from running dry!" % r["label"], true, res_id)
			else:
				r["pump_dry_h"] = maxf(0.0, float(r["pump_dry_h"]) - dt_h * 0.5)

		# Solution temperature: cabin ambient + gentle pump waste heat when recirculating
		var target_t := cabin_temp_c + (0.6 if (pump_running and has_water) else 0.0)
		r["temp_c"] = lerpf(float(r["temp_c"]), target_t, clampf(dt_h * 0.25, 0.0, 1.0))

		# Dissolved oxygen: air saturation ~8.3 mg/L at 23 C when circulating; drops when stagnant
		var sat_do := maxf(5.5, 11.0 - 0.12 * float(r["temp_c"]))
		var target_do := sat_do * (0.98 if (pump_running and has_water) else 0.35)
		var rate_do := 0.55 if (pump_running and has_water) else 0.12
		r["do_mg_l"] = lerpf(float(r["do_mg_l"]), target_do, clampf(dt_h * rate_do, 0.0, 1.0))

		# Peristaltic 3-head auto-doser (Part A / Part B / pH Down)
		if bool(r["peristaltic_installed"]):
			step_w += 3.5 # controller standby
			if bool(r["peristaltic_enabled"]) and has_water and float(r["peristaltic_tube_wear"]) < 100.0:
				var dosed_any := _run_peristaltic_step(r, dt_h)
				if dosed_any:
					r["peristaltic_active_w"] = 14.0
					step_w += 14.0

	# 3. Update NFT channel film wetness & step every living plant
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var res_id := String(ch["reservoir_id"])
		var has_flow := false
		var r: Dictionary = {}
		if res_id != "" and reservoirs.has(res_id):
			r = reservoirs[res_id]
			has_flow = bool(r["pump_on"]) and not bool(r["pump_fault"]) and float(r["water_l"]) > 0.15

		var prev_wet := float(ch["root_wetness"])
		if has_flow:
			ch["root_wetness"] = minf(1.0, prev_wet + dt_h * 1.5)
		else:
			# NFT thin film has almost zero root buffer — drains & dries within ~3.5 hours!
			ch["root_wetness"] = maxf(0.0, prev_wet - dt_h * 0.28)
			if prev_wet >= 0.45 and float(ch["root_wetness"]) < 0.45 and _channel_has_living_plants(ch):
				_push_alert("nft_dry_roots", "%s has no NFT flow — roots are drying rapidly!" % ch["label"], true, ch_id)

		for site_idx in range(int(ch["site_count"])):
			var pid := String(ch["site_plants"][site_idx])
			if pid != "" and plants.has(pid):
				_step_plant(plants[pid], ch, r, dt_h)

	# 4. Recompute reservoir chemistry & check critical alerts
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		var old_ph := float(r["ph"])
		_recompute_solution_state(r)
		if float(r["water_l"]) > 0.15 and float(r["ph"]) > old_ph + 0.002:
			if float(r["ph"]) >= 6.25 and _reservoir_has_living_plants(res_id):
				r["ph_drift_observed"] = true
		if _reservoir_has_living_plants(res_id):
			if float(r["water_l"]) <= 0.35:
				_push_alert("dry_tank", "%s is nearly dry (%.2f L left)!" % [r["label"], float(r["water_l"])], true, res_id)
			elif float(r["ph"]) >= 6.85 or float(r["ph"]) <= 4.75:
				_push_alert("ph_critical", "%s pH drifted out of safe band (pH %.2f)!" % [r["label"], float(r["ph"])], true, res_id)

	current_power_w = step_w
	total_energy_kwh += (step_w * dt_h) / 1000.0
	_evaluate_protocols()


func _run_peristaltic_step(r: Dictionary, dt_h: float) -> bool:
	var dosed := false
	var head_active: Array[bool] = [false, false, false]
	r["peristaltic_head_active"] = head_active
	var vol := float(r["water_l"])
	if vol <= 0.15 or dt_h <= 0.0:
		r["peristaltic_ec_ramping"] = false
		return false
	var target_ec := float(r["peristaltic_target_ec"])
	var target_ph := float(r["peristaltic_target_ph"])
	var max_ml := maxf(0.0, 35.0 * dt_h)
	if max_ml <= 1e-6:
		return false

	# Balanced Part A (Ca) and Part B (K/P/Mg/S) stock equivalents for target_ec.
	# 1 mL/L Part A + 1 mL/L Part B adds ~0.1207 dS/m above the 0.06 dS/m tap baseline.
	var target_stock_ml_per_l := maxf(0.0, (target_ec - 0.06) / 0.1207)
	var target_each_ml := target_stock_ml_per_l * vol
	var cur_a_ml := float(r["ions_mol"]["Ca"]) / (float(STOCK_PART_A["Ca"]) * 0.001)
	var cur_b_ml := float(r["ions_mol"]["K"]) / (float(STOCK_PART_B["K"]) * 0.001)

	var ec_now := float(r["ec_ds_m"])
	# Hysteresis latch: start EC ramp below target_ec - 0.05 and finish cleanly up to target_ec - 0.01
	var ramping := bool(r.get("peristaltic_ec_ramping", false))
	if ec_now < target_ec - 0.05:
		ramping = true
	elif ec_now >= target_ec - 0.01:
		ramping = false
	r["peristaltic_ec_ramping"] = ramping

	var ec_headroom := ec_now < target_ec + 0.18
	var a_lagging := cur_a_ml < target_each_ml * 0.85
	var b_lagging := cur_b_ml < target_each_ml * 0.85

	var need_a_ml := 0.0
	var need_b_ml := 0.0
	if ramping or (ec_headroom and (a_lagging or b_lagging)):
		need_a_ml = maxf(0.0, target_each_ml - cur_a_ml)
		need_b_ml = maxf(0.0, target_each_ml - cur_b_ml)
		if ramping and need_a_ml < 0.02 and need_b_ml < 0.02:
			var trim := maxf(0.0, (target_ec - ec_now) * 7.8 * vol)
			need_a_ml = trim
			need_b_ml = trim
		need_a_ml = clampf(need_a_ml, 0.0, max_ml)
		need_b_ml = clampf(need_b_ml, 0.0, max_ml)

	# Empty-jug safety interlock: never silently pump Part A alone when Part B jug is empty
	# (or Part B alone when Part A jug is empty) during paired A+B dosing!
	var avail_a := float(jugs["part_a"]["remaining_ml"])
	var avail_b := float(jugs["part_b"]["remaining_ml"])
	if need_a_ml >= 0.005 and need_b_ml >= 0.005:
		if avail_a <= 0.05 or avail_b <= 0.05:
			need_a_ml = 0.0
			need_b_ml = 0.0
		else:
			var paired_cap := minf(avail_a, avail_b)
			if need_a_ml > paired_cap or need_b_ml > paired_cap:
				var scale := paired_cap / maxf(need_a_ml, need_b_ml)
				need_a_ml *= scale
				need_b_ml *= scale

	if need_a_ml >= 0.005:
		var a := dose_reservoir_from_jug(r["id"], "part_a", need_a_ml, false)
		if a > 0.0:
			dosed = true
			head_active[0] = true
			r["peristaltic_dosed_a_ml"] = float(r.get("peristaltic_dosed_a_ml", 0.0)) + a
			r["peristaltic_tube_wear"] = minf(100.0, float(r["peristaltic_tube_wear"]) + a * 0.004)
	if need_b_ml >= 0.005:
		var b := dose_reservoir_from_jug(r["id"], "part_b", need_b_ml, false)
		if b > 0.0:
			dosed = true
			head_active[1] = true
			r["peristaltic_dosed_b_ml"] = float(r.get("peristaltic_dosed_b_ml", 0.0)) + b
			r["peristaltic_tube_wear"] = minf(100.0, float(r["peristaltic_tube_wear"]) + b * 0.004)

	# pH-Down dosing (0.4 M HNO3):
	# Gate acid dosing until Part A/B have buffered the tank (>= 85% of target EC) so fresh
	# unbuffered tap water is never acid-overshot before nutrients arrive, and strictly clamp
	# to [0.0, max_ml * 0.5] so short live dt_h slices never invert min > max.
	var nutrients_buffered := float(r["ec_ds_m"]) >= maxf(0.35, target_ec * 0.85)
	if nutrients_buffered and float(r["ph"]) > target_ph + 0.10:
		var ph_err := float(r["ph"]) - target_ph
		var acid_ml := clampf(ph_err * vol * 0.45, 0.0, max_ml * 0.5)
		if acid_ml >= 0.005:
			var c := dose_reservoir_from_jug(r["id"], "ph_down", acid_ml, false)
			if c > 0.0:
				dosed = true
				head_active[2] = true
				r["peristaltic_dosed_ph_ml"] = float(r.get("peristaltic_dosed_ph_ml", 0.0)) + c
				r["peristaltic_tube_wear"] = minf(100.0, float(r["peristaltic_tube_wear"]) + c * 0.006)

	r["peristaltic_head_active"] = head_active
	return dosed


func _step_plant(p: Dictionary, ch: Dictionary, r: Dictionary, dt_h: float) -> void:
	if not bool(p["alive"]):
		return

	p["age_h"] = float(p["age_h"]) + dt_h
	var age_days := float(p["age_h"]) / 24.0
	var ppfd := compute_site_ppfd(ch, int(p["site_idx"]), false)
	p["last_ppfd"] = ppfd

	var wet := float(ch["root_wetness"])
	var has_solution := (not r.is_empty()) and float(r["water_l"]) > 0.15 and wet > 0.15
	var ph := float(r.get("ph", 7.0)) if has_solution else 7.0
	var ec := float(r.get("ec_ds_m", 0.0)) if has_solution else 0.0
	var do_mg := float(r.get("do_mg_l", 0.0)) if has_solution else 0.0

	# 1. Acute NFT root-dryness & hypoxia stress
	var water_stress := 0.0
	if wet < 0.55:
		water_stress = clampf((0.55 - wet) / 0.55, 0.0, 1.0)
	if has_solution and do_mg < 3.5:
		water_stress = maxf(water_stress, clampf((3.5 - do_mg) / 3.5, 0.0, 1.0))

	if water_stress > 0.05:
		p["wilt"] = minf(1.0, float(p["wilt"]) + dt_h * (0.18 + water_stress * 0.32))
		if float(p["wilt"]) > 0.55:
			p["damage"] = minf(1.0, float(p["damage"]) + dt_h * 0.08 * water_stress)
	else:
		p["wilt"] = maxf(0.0, float(p["wilt"]) - dt_h * 0.35)

	if float(p["damage"]) >= 0.95:
		p["alive"] = false
		p["stage"] = "dead"
		p["limiting_factor"] = "desiccation / root failure"
		return

	# 2. Leaf area & Beer-Lambert PAR interception
	var dry_kg := float(p["dry_kg"])
	var leaf_dry_kg := dry_kg * float(p["leaf_frac"]) * (1.0 - float(p["damage"]) * 0.65)
	var leaf_area_m2 := maxf(leaf_dry_kg * SLA_M2_PER_KG_LEAF, 0.00025)
	var lai := leaf_area_m2 / SITE_FOOTPRINT_M2
	var f_int := 1.0 - exp(-BEER_K * lai)
	var par_mol_m2 := ppfd * 1.0e-6 * 3600.0 * dt_h
	var intercepted_mol := par_mol_m2 * SITE_FOOTPRINT_M2 * f_int

	# 3. Environmental & physiological modifiers
	# Light saturation / photoinhibition
	var f_light := 1.0
	if ppfd > 380.0:
		f_light = maxf(0.65, 1.0 - (ppfd - 380.0) / 700.0)

	# Temperature (optimal 22..24 C for butterhead lettuce)
	var f_temp := clampf(1.0 - pow((cabin_temp_c - 22.5) / 14.0, 2.0), 0.15, 1.0)

	# EC osmotic modifier (optimal 0.8..1.65 dS/m)
	var f_ec := 1.0
	if ec > 1.85:
		f_ec = clampf(1.0 - (ec - 1.85) * 0.45, 0.20, 1.0)
	elif ec < 0.40:
		f_ec = clampf(0.35 + ec / 0.40 * 0.65, 0.35, 1.0)

	# pH availability curves per element (Fe & P lock out at high pH; Ca & Mg lock out at low pH)
	var ph_avail := {}
	for e in ELEMENTS:
		var avail := 1.0
		if e == "Fe":
			if ph > 6.3:
				avail = clampf(1.0 - (ph - 6.3) * 0.72, 0.08, 1.0)
			elif ph < 4.5:
				avail = 0.7
		elif e == "P":
			if ph > 6.6:
				avail = clampf(1.0 - (ph - 6.6) * 0.55, 0.20, 1.0)
			elif ph < 5.0:
				avail = clampf(1.0 - (5.0 - ph) * 0.45, 0.25, 1.0)
		elif e == "Ca" or e == "Mg":
			if ph < 5.4:
				avail = clampf(1.0 - (5.4 - ph) * 0.55, 0.18, 1.0)
			elif ph > 7.4:
				avail = 0.65
		else:
			if ph < 4.8 or ph > 7.4:
				avail = 0.55
		ph_avail[e] = avail

	# 4. Active root nutrient uptake from reservoir (Michaelis-Menten, strictly conserved!)
	var vol_l := float(r.get("water_l", 0.0)) if has_solution else 0.0
	var uptake_n_mol := 0.0
	if has_solution and vol_l > 0.15 and float(p["wilt"]) < 0.75:
		var root_scale := maxf(dry_kg, 0.00015) * (1.0 - float(p["wilt"]) * 0.6)
		for e in ELEMENTS:
			var target_mol := dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e])
			var cur_mol := float(p["nutrients_mol"][e])
			var max_store := target_mol * 1.25 # modest luxury uptake buffer
			if cur_mol < max_store:
				var conc_mm := (float(r["ions_mol"][e]) / vol_l) * 1000.0
				var km_mm := 0.015 if e == "Fe" else (0.12 if e == "P" else 0.60)
				var mm_frac := conc_mm / (conc_mm + km_mm)
				var demand := (max_store - cur_mol) * 0.22 * dt_h
				var cap := root_scale * float(TARGET_TISSUE_MOL_PER_KG_DRY[e]) * 0.35 * dt_h
				var wanted := minf(demand, cap) * mm_frac * float(ph_avail[e])
				var taken := minf(wanted, float(r["ions_mol"][e]))
				if taken > 0.0:
					r["ions_mol"][e] = float(r["ions_mol"][e]) - taken
					p["nutrients_mol"][e] = cur_mol + taken
					if e == "N":
						uptake_n_mol = taken
		# Nitrate-driven alkalinization (Wheeler 2020 / Trelease): roots extrude OH-/HCO3- when absorbing NO3-
		if uptake_n_mol > 0.0:
			r["alkalinity_meq"] = float(r["alkalinity_meq"]) + uptake_n_mol * 1000.0 * 0.42

	# 5. Nutrient sufficiency (Liebig minimum of internal tissue reserves)
	var min_nut := 1.0
	var lim_elem := "light"
	for e in ELEMENTS:
		var target := maxf(dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e]), 1e-12)
		var ratio := clampf(float(p["nutrients_mol"][e]) / target, 0.0, 1.0)
		var f_e := clampf((ratio - 0.25) / 0.65, 0.08, 1.0)
		if f_e < min_nut:
			min_nut = f_e
			lim_elem = e

	# Visual stress phenotypes: N/Fe chlorosis and Ca/high-PPFD/EC tipburn
	var n_ratio := clampf(float(p["nutrients_mol"]["N"]) / maxf(dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY["N"]), 1e-12), 0.0, 1.0)
	var fe_ratio := clampf(float(p["nutrients_mol"]["Fe"]) / maxf(dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY["Fe"]), 1e-12), 0.0, 1.0)
	var ca_ratio := clampf(float(p["nutrients_mol"]["Ca"]) / maxf(dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY["Ca"]), 1e-12), 0.0, 1.0)

	var chlor_target := clampf(1.0 - minf(n_ratio, fe_ratio) / 0.72, 0.0, 1.0)
	p["chlorosis"] = lerpf(float(p["chlorosis"]), chlor_target, clampf(dt_h * 0.06, 0.0, 1.0))

	var tipburn_pressure := 0.0
	if ca_ratio < 0.68:
		tipburn_pressure += (0.68 - ca_ratio) * 0.8
	if ppfd > 430.0:
		tipburn_pressure += (ppfd - 430.0) / 350.0
	if ec > 2.0:
		tipburn_pressure += (ec - 2.0) * 0.45
	if tipburn_pressure > 0.05:
		p["tipburn"] = minf(1.0, float(p["tipburn"]) + dt_h * 0.015 * tipburn_pressure)
	else:
		p["tipburn"] = maxf(0.0, float(p["tipburn"]) - dt_h * 0.005)

	# 6. Net dry biomass growth (photosynthesis - modest dark respiration)
	var f_wilt := clampf(1.0 - float(p["wilt"]) * 0.9, 0.0, 1.0)
	var growth_kg := intercepted_mol * BASE_RUE_KG_PER_MOL_PAR * f_light * f_temp * f_ec * min_nut * f_wilt
	# Early cotyledon establishment boost from seed endosperm during first 3 days
	if age_days < 3.5 and wet > 0.5:
		growth_kg += 0.000008 * dt_h * f_temp
	var resp_kg := dry_kg * 0.0006 * dt_h
	var net_dry := maxf(-dry_kg * 0.02, growth_kg - resp_kg)
	p["dry_kg"] = maxf(0.000010, dry_kg + net_dry)

	# 7. Transpiration (pulls pure water from reservoir -> concentrates remaining salts!)
	if has_solution and vol_l > 0.15:
		# Wheeler 2020 lettuce: ~2.0 L/m2/day at ~300 umol/m2/s canopy cover
		var transp_rate_l_per_m2_h := (0.012 + 0.095 * (ppfd / 300.0)) * f_wilt * f_ec
		var transp_l := transp_rate_l_per_m2_h * SITE_FOOTPRINT_M2 * f_int * dt_h
		var actual_transp := minf(transp_l, maxf(0.0, float(r["water_l"]) - 0.05))
		r["water_l"] = float(r["water_l"]) - actual_transp
		total_transpired_l += actual_transp

		# Tissue water matches structural growth (pulled from reservoir)
		var target_tw := float(p["dry_kg"]) * TURGOR_WATER_PER_DRY * (1.0 - float(p["wilt"]) * 0.35)
		var tw_delta := target_tw - float(p["tissue_water_kg"])
		if tw_delta > 0.0:
			var pulled := minf(tw_delta, maxf(0.0, float(r["water_l"]) - 0.05))
			r["water_l"] = float(r["water_l"]) - pulled
			p["tissue_water_kg"] = float(p["tissue_water_kg"]) + pulled
		else:
			p["tissue_water_kg"] = maxf(0.0, target_tw)
	else:
		p["tissue_water_kg"] = maxf(0.0, float(p["tissue_water_kg"]) * (1.0 - 0.06 * dt_h))

	# 8. Diagnose primary limiting factor for player inspection
	if float(p["wilt"]) > 0.20:
		p["limiting_factor"] = "dry roots / pump off"
	elif not has_solution:
		p["limiting_factor"] = "no water in loop"
	elif ppfd < 35.0 and is_light_on_now(get_light_for_channel(ch)):
		p["limiting_factor"] = "no grow light"
	elif min_nut < 0.78:
		if lim_elem == "Fe" and ph > 6.4:
			p["limiting_factor"] = "Fe lockout (high pH %.2f)" % ph
		elif lim_elem == "P" and ph > 6.6:
			p["limiting_factor"] = "P lockout (high pH %.2f)" % ph
		elif (lim_elem == "Ca" or lim_elem == "Mg") and ph < 5.3:
			p["limiting_factor"] = "%s lockout (low pH %.2f)" % [lim_elem, ph]
		else:
			p["limiting_factor"] = "%s deficiency" % lim_elem
	elif ec > 1.95:
		p["limiting_factor"] = "high EC osmotic stress"
	elif ppfd > 450.0:
		p["limiting_factor"] = "excess PPFD (raise LED)"
	else:
		p["limiting_factor"] = "nominal growth"

	# 9. Stage progression
	var prev_stage := String(p["stage"])
	var fresh_g := (float(p["dry_kg"]) + float(p["tissue_water_kg"])) * 1000.0
	if age_days >= 36.0:
		p["stage"] = "bolting"
	elif fresh_g >= 85.0 or age_days >= 25.0:
		p["stage"] = "harvestable"
	elif fresh_g >= 25.0 or age_days >= 14.0:
		p["stage"] = "heading"
	elif fresh_g >= 2.0 or age_days >= 4.0:
		p["stage"] = "rosette"
	else:
		p["stage"] = "germinating"

	if prev_stage != "harvestable" and String(p["stage"]) == "harvestable":
		_push_alert("harvest_ready", "%s lettuce reached harvestable maturity (%.0f g)!" % [ch["label"], fresh_g], true, ch["id"])


func _channel_has_living_plants(ch: Dictionary) -> bool:
	for pid: String in ch["site_plants"]:
		if pid != "" and plants.has(pid) and bool(plants[pid]["alive"]):
			return true
	return false


func _reservoir_has_living_plants(res_id: String) -> bool:
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if ch["reservoir_id"] == res_id and _channel_has_living_plants(ch):
			return true
	return false


func _push_alert(code: String, message: String, interrupt: bool, source_id: String) -> void:
	# Deduplicate identical alerts within 4 sim hours
	for i in range(alerts.size() - 1, maxi(-1, alerts.size() - 8), -1):
		var a: Dictionary = alerts[i]
		if a["code"] == code and a["source_id"] == source_id and (sim_hours - float(a["time_h"])) < 4.0:
			return
	var entry := {
		"code": code,
		"message": message,
		"interrupt": interrupt,
		"source_id": source_id,
		"time_h": sim_hours,
	}
	alerts.append(entry)
	active_alert = entry


func dismiss_alert() -> void:
	active_alert = {}


# ==============================================================================
# UNIVERSITY SPONSOR PROTOCOLS (PSEUDO-TUTORIAL)
# ==============================================================================

func _init_protocols() -> void:
	protocols = [
		{
			"id": "U-101",
			"title": "U-101 · Baseline ½-Hoagland NFT Commissioning",
			"sponsor": "Earth Agronomy Consortium",
			"steps": [
				{"id": "draw_water", "text": "Draw water from the Lab Utility Sink (>= 10 L)", "done": false},
				{"id": "fill_sump", "text": "Place a rack, fill its reservoir (>= 10 L) and mix Part A + B", "done": false},
				{"id": "set_ph", "text": "Titrate solution pH into 5.5–6.1 band and start circulation pump", "done": false},
				{"id": "seed_channel", "text": "Root plugs in Prep Bench Mini-DWC Bath & transplant >= 3 into lit NFT", "done": false},
				{"id": "harvest_baseline", "text": "Grow & harvest baseline lettuce head (>= 80 g total fresh yield)", "done": false},
			],
			"complete": false,
		},
		{
			"id": "U-102",
			"title": "U-102 · Nitrate Alkalinization & Titration Log",
			"sponsor": "Earth Agronomy Consortium",
			"steps": [
				{"id": "take_readings", "text": "Log >= 3 handheld pH/EC meter samples across a run", "done": false},
				{"id": "counter_drift", "text": "Dose 0.4M HNO3 pH-Down manually to counter nitrate pH rise", "done": false},
				{"id": "test_peristaltic", "text": "Mount & enable a 3-head Peristaltic Auto-Doser on any reservoir", "done": false},
			],
			"complete": false,
		},
		{
			"id": "U-103",
			"title": "U-103 · Parallel Split-Loop Experiment",
			"sponsor": "Mars Food Systems Grant",
			"steps": [
				{"id": "two_loops", "text": "Operate >= 2 independent active reservoirs with living crops", "done": false},
				{"id": "harvest_200g", "text": "Deliver >= 250 g cumulative fresh lettuce biomass", "done": false},
			],
			"complete": false,
		},
	]


func _evaluate_protocols() -> void:
	var has_mixed := false
	var has_ph_pump := false
	var has_seeded_lit := false
	var has_peristaltic := false
	var active_crop_loops := 0

	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		var wl := float(r["water_l"])
		var ec := float(r["ec_ds_m"])
		var ph := float(r["ph"])
		if wl >= 9.5 and ec >= 0.95 and ec <= 1.45 and float(r["ions_mol"]["Ca"]) > 0.001 and float(r["ions_mol"]["K"]) > 0.001:
			has_mixed = true
		if wl >= 9.5 and ph >= 5.5 and ph <= 6.15 and bool(r["pump_on"]):
			has_ph_pump = true
		if bool(r["peristaltic_installed"]) and bool(r["peristaltic_enabled"]):
			has_peristaltic = true
		if wl >= 1.0 and bool(r["pump_on"]) and _reservoir_has_living_plants(res_id):
			active_crop_loops += 1

	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var alive_n := 0
		for pid: String in ch["site_plants"]:
			if pid != "" and plants.has(pid) and bool(plants[pid]["alive"]):
				alive_n += 1
		if alive_n >= 3:
			var ppfd := compute_site_ppfd(ch, 2, true)
			if ppfd >= 200.0 and ppfd <= 400.0:
				has_seeded_lit = true

	# Update U-101
	var p1: Dictionary = protocols[0]
	for st: Dictionary in p1["steps"]:
		match st["id"]:
			"draw_water":
				if total_water_drawn_l >= 9.5:
					st["done"] = true
			"fill_sump":
				if has_mixed:
					st["done"] = true
			"set_ph":
				if has_ph_pump:
					st["done"] = true
			"seed_channel":
				if has_seeded_lit:
					st["done"] = true
			"harvest_baseline":
				if total_harvest_fresh_g >= 80.0:
					st["done"] = true
	p1["complete"] = _all_steps_done(p1["steps"])

	# Update U-102
	var p2: Dictionary = protocols[1]
	for st: Dictionary in p2["steps"]:
		match st["id"]:
			"take_readings":
				if manual_readings_taken >= 3:
					st["done"] = true
			"counter_drift":
				if manual_ph_doses >= 1:
					st["done"] = true
			"test_peristaltic":
				if has_peristaltic:
					st["done"] = true
	p2["complete"] = _all_steps_done(p2["steps"])

	# Update U-103
	var p3: Dictionary = protocols[2]
	for st: Dictionary in p3["steps"]:
		match st["id"]:
			"two_loops":
				if active_crop_loops >= 2:
					st["done"] = true
			"harvest_200g":
				if total_harvest_fresh_g >= 250.0:
					st["done"] = true
	p3["complete"] = _all_steps_done(p3["steps"])


func _all_steps_done(steps: Array) -> bool:
	for st: Dictionary in steps:
		if not bool(st["done"]):
			return false
	return true


func format_clock() -> String:
	if mars_clock_linked:
		var whole_min := int(floor(world_minutes_in_sol)) % int(maxf(1.0, world_sol_length_min))
		var hour := whole_min / 60
		var minute := whole_min % 60
		return "Sol %d · %02d:%02d" % [world_sol, hour, minute]
	var day := int(floor(sim_hours / 24.0)) + 1
	var hour := int(floor(fposmod(sim_hours, 24.0)))
	var minute := int(floor(fposmod(sim_hours * 60.0, 60.0)))
	return "Day %d · %02d:%02d" % [day, hour, minute]
