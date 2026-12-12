class_name EarthTutorialController
extends CanvasLayer
## Orchestrates the 5-station hands-on TIST CEA Pre-Deployment Training Bay tutorial
## with Dr. Harlan Reeves, reusing 100% of live HydroSim, HydroLabManager, HydroHud,
## and WalkCamera, with strict sub-step gates, amber HUD button highlights, a live
## Part A->B mixing countdown timer, and a real-time 3D Mars Operating Cost Board above Station 5.

const EarthLabBuilderScript := preload("res://scripts/earth/earth_lab_builder.gd")
const SaveManagerScript := preload("res://scripts/core/save_manager.gd")

signal step_changed(new_step: int)
signal deploy_requested()

const MARS_MAIN_SCENE := "res://scenes/main.tscn"
const MARS_POWER_USD_PER_KWH := 145.46
const MARS_WATER_USD_PER_L := 212.11
const MARS_SOL_HOURS := 24.6229
const MIX_COUNTDOWN_SECONDS := 18.0

var current_step: int = 0 # 0=Welcome, 1=NFT+Autoclave, 2=Mixing+Gypsum+Timer, 3=Cal+Diagnostics, 4=SciMethod+Doser, 5=MarsCostBay+Briefing
var station_ids: Dictionary = {}

# Strict sub-step completion flags (ZERO premature completions!)
var step1a_harvested: bool = false
var step1b_autoclaved: bool = false

var step2a_filled_pump: bool = false
var step2b_precipitated: bool = false
var step2c_flushed_refilled: bool = false
var step2d_part_a_clean: bool = false
var step2e_part_b_done: bool = false
var mix_timer_active: bool = false
var mix_timer_ready: bool = false
var mix_timer_remaining_sec: float = 0.0
var step2_deferred_to_3: bool = false

var step3a_calibrated: bool = false
var step3b_logged_reading: bool = false
var step3c_ph_fixed: bool = false

var step4a_test_drained: bool = false
var step4b_doser_armed: bool = false

var step5_cost_tested: bool = false

# Scene references
var lab_builder: Node3D = null
var walk_player: CharacterBody3D = null
var hydro_mgr: Node3D = null
var sim: Object = null

# Baseline counters captured on init & sub-step transitions
var _initial_harvest_count: int = 0
var _initial_harvest_g: float = 0.0
var _initial_lifecycle_mature: int = 0
var _initial_calibrations: int = 0
var _initial_autoclave_cycles: int = 0
var _part_a_dosed_at_2c: float = 0.0
var _part_b_dosed_at_2c: float = 0.0
var _part_b_dosed_at_2d: float = 0.0
var _ec_at_2d: float = 0.0
var _readings_at_3a: int = 0
var _station5_baseline_sig: String = ""
var _last_highlight_sig: String = ""
var _last_cost_report: Dictionary = {}

var _initialized: bool = false
var _eval_accum: float = 0.0
var _vis_sync_accum: float = 0.0
var _toast_timer: float = 0.0

# UI state
var _active_modal: String = "" # "" | "welcome" | "harlan" | "briefing" | "pause"
var _objective_panel: PanelContainer = null
var _obj_step_badge: Label = null
var _obj_title_lbl: Label = null
var _obj_cue_lbl: Label = null
var _obj_checks_box: VBoxContainer = null
var _obj_timer_lbl: Label = null
var _obj_proceed_btn: Button = null
var _obj_action_btn: Button = null

var _corner_pill: PanelContainer = null
var _toast_panel: PanelContainer = null
var _toast_lbl: Label = null

var _modal_backdrop: ColorRect = null
var _modal_card: PanelContainer = null
var _modal_eyebrow: Label = null
var _modal_title: Label = null
var _modal_body: RichTextLabel = null
var _modal_btn_row: HBoxContainer = null


func _ready() -> void:
	name = "EarthTutorialController"
	layer = 20
	_build_ui()
	call_deferred("_initialize_earth_lab")


func _initialize_earth_lab() -> void:
	if _initialized:
		return
	var root := get_parent()
	if root == null:
		return

	lab_builder = root.get_node_or_null("EarthLabBuilder") as Node3D
	walk_player = root.get_node_or_null("WalkPlayer") as CharacterBody3D
	hydro_mgr = root.get_node_or_null("HydroLabManager") as Node3D

	if lab_builder != null:
		if lab_builder.has_signal("instructor_interacted") and not lab_builder.is_connected("instructor_interacted", _on_instructor_interacted):
			lab_builder.connect("instructor_interacted", _on_instructor_interacted)
		if lab_builder.has_signal("briefing_desk_interacted") and not lab_builder.is_connected("briefing_desk_interacted", _on_briefing_desk_interacted):
			lab_builder.connect("briefing_desk_interacted", _on_briefing_desk_interacted)

	if hydro_mgr != null:
		if "earth_tutorial_mode" in hydro_mgr:
			hydro_mgr.set("earth_tutorial_mode", true)
		sim = hydro_mgr.get("sim")
		_reposition_fixed_stations_for_earth()
		_seed_earth_stations()
		var hud_obj: Variant = hydro_mgr.get("hud")
		if hud_obj is Object and (hud_obj as Object).has_method("refresh_status"):
			(hud_obj as Object).call("refresh_status")

	_position_player_at_earth_spawn()
	_initialized = true
	refresh_mars_cost_board()
	_refresh_objective_card()
	_sync_hud_highlights()
	open_welcome_modal()


func _reposition_fixed_stations_for_earth() -> void:
	if hydro_mgr == null:
		return

	# Remove LabUtilitySink completely from the Earth training facility
	var sink := hydro_mgr.get_node_or_null("LabUtilitySink") as Node3D
	if sink != null:
		hydro_mgr.remove_child(sink)
		sink.queue_free()

	# Place Agronomist Prep & Calibration Desk right next to Station 3 (Back-Center)
	var bench := hydro_mgr.get_node_or_null("AgronomistPrepBench") as Node3D
	if bench != null:
		bench.position = EarthLabBuilderScript.PREP_BENCH_POS
		bench.rotation_degrees = Vector3.ZERO
		var ion_node := hydro_mgr.get_node_or_null("IonPhotometerStation") as Node3D
		if ion_node != null:
			ion_node.position = bench.transform * Vector3(-0.20, 0.898, 0.165)
			ion_node.rotation_degrees = Vector3.ZERO

	# Place Steam Autoclave right beside Station 1 (Front-Left)
	var autoclave := hydro_mgr.get_node_or_null("LabSteamAutoclave") as Node3D
	if autoclave != null:
		autoclave.position = EarthLabBuilderScript.AUTOCLAVE_POS
		autoclave.rotation_degrees = Vector3(0.0, 90.0, 0.0)


func _seed_earth_stations() -> void:
	if sim == null or hydro_mgr == null:
		return
	var positions := EarthLabBuilderScript.get_station_positions()
	if sim.has_method("seed_earth_tutorial_showcase"):
		var res: Variant = sim.call("seed_earth_tutorial_showcase", positions)
		if res is Dictionary:
			station_ids = (res as Dictionary).duplicate(true)

	# Ensure Station 4 (Control vs. Test Potato DWCs + Unarmed 4-Head Doser Rack) and
	# Station 5 (2 NFT Racks + 4 DWC Tanks: 2 Tomato + 2 Potato) are always present even
	# before parallel hydro_sim.gd updates land.
	_ensure_station4_and_station5_hardware(positions)

	if hydro_mgr.has_method("rebuild_all_hardware_visuals"):
		hydro_mgr.call("rebuild_all_hardware_visuals")
	if hydro_mgr.has_method("_sync_all_visuals"):
		hydro_mgr.call("_sync_all_visuals", 0.0)
	if hydro_mgr.has_method("_sync_pc_screen"):
		hydro_mgr.call("_sync_pc_screen", true)

	_capture_initial_baselines()


func _ensure_station4_and_station5_hardware(positions: Dictionary) -> void:
	if sim == null:
		return
	var res_dict: Dictionary = sim.get("reservoirs")
	var dwc_dict: Dictionary = sim.get("dwc_units")
	var ch_dict: Dictionary = sim.get("channels")
	var plt_dict: Dictionary = sim.get("plants")
	var led_dict: Dictionary = sim.get("lights")

	# --- Station 4: Controlled Experiment (Control 12.0L vs Test 17.8L) + Unarmed 4-Head Doser Rack ---
	if String(station_ids.get("sci_test_dwc_id", "")) == "":
		var legacy_pot := String(station_ids.get("diag_potato_dwc_id", ""))
		var legacy_pot_res := String(station_ids.get("diag_potato_res_id", ""))
		if legacy_pot != "" and dwc_dict.has(legacy_pot):
			station_ids["sci_test_dwc_id"] = legacy_pot
			station_ids["sci_test_res_id"] = legacy_pot_res
		else:
			var p_test: Dictionary = positions["sci_test_dwc"]
			var tid := String(sim.call("add_dwc_bucket", "dwc_20l", p_test["pos"], float(p_test["yaw"])))
			var tres := String(dwc_dict[tid]["reservoir_id"])
			var tch := String(dwc_dict[tid]["channel_id"])
			_prime_clean_reservoir(tres, 17.8, 240.0, 5.75)
			ch_dict[tch]["root_wetness"] = 1.0
			var ppid := String(sim.call("seed_site", tch, 0, "potato"))
			if ppid != "" and plt_dict.has(ppid):
				plt_dict[ppid]["dry_kg"] = 0.042
				plt_dict[ppid]["age_h"] = 960.0
				plt_dict[ppid]["stage"] = "bulking"
				plt_dict[ppid]["tuber_dry_kg"] = 0.036
				plt_dict[ppid]["tuber_fresh_g"] = 0.036 * 4.8 * 1000.0
				plt_dict[ppid]["tuber_submersion"] = 0.80
				plt_dict[ppid]["tuber_rot"] = 0.22
			station_ids["sci_test_dwc_id"] = tid
			station_ids["sci_test_res_id"] = tres

	if String(station_ids.get("sci_control_dwc_id", "")) == "":
		var p_ctrl: Dictionary = positions["sci_control_dwc"]
		var cid := String(sim.call("add_dwc_bucket", "dwc_20l", p_ctrl["pos"], float(p_ctrl["yaw"])))
		var cres := String(dwc_dict[cid]["reservoir_id"])
		var cch := String(dwc_dict[cid]["channel_id"])
		_prime_clean_reservoir(cres, 12.0, 165.0, 5.75)
		ch_dict[cch]["root_wetness"] = 1.0
		var cpid := String(sim.call("seed_site", cch, 0, "potato"))
		if cpid != "" and plt_dict.has(cpid):
			plt_dict[cpid]["dry_kg"] = 0.044
			plt_dict[cpid]["age_h"] = 960.0
			plt_dict[cpid]["stage"] = "bulking"
			plt_dict[cpid]["tuber_dry_kg"] = 0.042
			plt_dict[cpid]["tuber_fresh_g"] = 0.042 * 4.8 * 1000.0
			plt_dict[cpid]["tuber_submersion"] = 0.0
			plt_dict[cpid]["tuber_rot"] = 0.0
		station_ids["sci_control_dwc_id"] = cid
		station_ids["sci_control_res_id"] = cres

	if String(station_ids.get("sci_doser_rack_id", "")) == "":
		var p_doser: Dictionary = positions["sci_doser_rack"]
		var drk := String(sim.call("add_rack", "rack_1tier", p_doser["pos"], float(p_doser["yaw"])))
		var dres := String(sim.call("add_reservoir", "sump_30l", drk, Vector3.ZERO, 0.0))
		_prime_clean_reservoir(dres, 22.0, 220.0, 5.90)
		sim.call("install_peristaltic", dres, true)
		sim.call("set_peristaltic_enabled", dres, false)
		res_dict[dres]["inline_ph_drift"] = -0.35
		var dchs: Array = sim.call("add_tier_channels", drk, 0, dres)
		sim.call("add_light", drk, 0, 220.0, 2)
		for dch_id in dchs:
			var ch_d: Dictionary = ch_dict[dch_id]
			ch_d["root_wetness"] = 1.0
			ch_d["flow_lpm"] = 0.65
			for si in range(int(ch_d["site_count"])):
				var pid := String(sim.call("seed_site", dch_id, si, "lettuce", 1))
				if pid != "" and plt_dict.has(pid):
					plt_dict[pid]["dry_kg"] = 0.0022
					plt_dict[pid]["age_h"] = 360.0
					plt_dict[pid]["stage"] = "rosette"
		station_ids["sci_doser_rack_id"] = drk
		station_ids["sci_doser_res_id"] = dres

	# --- Station 5: Real-Time Mars Cost Showcase Bay (2 NFT Racks + 4 DWC Tanks: 2 Tomato + 2 Potato) ---
	var econ_racks: Array = station_ids.get("econ_rack_ids", [])
	var econ_dwcs: Array = station_ids.get("econ_dwc_ids", [])
	var econ_res: Array = station_ids.get("econ_res_ids", [])
	var econ_lights: Array = station_ids.get("econ_light_ids", [])

	if econ_racks.size() < 2 or econ_dwcs.size() < 4:
		econ_racks = []
		econ_dwcs = []
		econ_res = []
		econ_lights = []

		for rk_key in ["econ_rack_1", "econ_rack_2"]:
			var rp: Dictionary = positions[rk_key]
			var rk_id := String(sim.call("add_rack", "rack_2tier", rp["pos"], float(rp["yaw"])))
			var r_id := String(sim.call("add_reservoir", "sump_30l", rk_id, Vector3.ZERO, 0.0))
			_prime_clean_reservoir(r_id, 26.0, 260.0, 5.90)
			sim.call("install_peristaltic", r_id, true)
			sim.call("set_peristaltic_enabled", r_id, true)
			for ti in range(2):
				var chs_t: Array = sim.call("add_tier_channels", rk_id, ti, r_id)
				var lid := String(sim.call("add_light", rk_id, ti, 220.0, 2))
				econ_lights.append(lid)
				for cid_t in chs_t:
					var ch_t: Dictionary = ch_dict[cid_t]
					ch_t["root_wetness"] = 1.0
					ch_t["flow_lpm"] = 0.60
					for si in range(int(ch_t["site_count"])):
						var pid := String(sim.call("seed_site", cid_t, si, "lettuce", 1))
						if pid != "" and plt_dict.has(pid):
							plt_dict[pid]["dry_kg"] = 0.0046 if ti == 0 else 0.0068
							plt_dict[pid]["age_h"] = 480.0 if ti == 0 else 600.0
							plt_dict[pid]["stage"] = "heading"
			econ_racks.append(rk_id)
			econ_res.append(r_id)

		# Reuse legacy tomato_dwc as econ_tomato_1 if present so we don't duplicate
		var legacy_tom := String(station_ids.get("tomato_dwc_id", ""))
		var dwc_specs: Array[Dictionary] = [
			{"key": "econ_tomato_1", "crop": "tomato", "reuse": legacy_tom},
			{"key": "econ_tomato_2", "crop": "tomato", "reuse": ""},
			{"key": "econ_potato_1", "crop": "potato", "reuse": ""},
			{"key": "econ_potato_2", "crop": "potato", "reuse": ""},
		]
		for ds: Dictionary in dwc_specs:
			var reuse_id := String(ds["reuse"])
			var did := ""
			if reuse_id != "" and dwc_dict.has(reuse_id):
				did = reuse_id
				var dp: Dictionary = positions[String(ds["key"])]
				dwc_dict[did]["pos"] = dp["pos"]
				dwc_dict[did]["yaw"] = float(dp["yaw"])
				var r_ex := String(dwc_dict[did]["reservoir_id"])
				if res_dict.has(r_ex):
					res_dict[r_ex]["pos"] = dp["pos"]
					res_dict[r_ex]["yaw"] = float(dp["yaw"])
					sim.call("install_peristaltic", r_ex, true)
					sim.call("set_peristaltic_enabled", r_ex, true)
			else:
				var dp: Dictionary = positions[String(ds["key"])]
				did = String(sim.call("add_dwc_bucket", "dwc_20l", dp["pos"], float(dp["yaw"])))
				var dres_i := String(dwc_dict[did]["reservoir_id"])
				var dch_i := String(dwc_dict[did]["channel_id"])
				var crop_k := String(ds["crop"])
				_prime_clean_reservoir(dres_i, 14.0 if crop_k == "tomato" else 12.0, 210.0, 5.90 if crop_k == "tomato" else 5.75)
				sim.call("install_peristaltic", dres_i, true)
				sim.call("set_peristaltic_enabled", dres_i, true)
				ch_dict[dch_i]["root_wetness"] = 1.0
				var pid_i := String(sim.call("seed_site", dch_i, 0, crop_k))
				if pid_i != "" and plt_dict.has(pid_i):
					if crop_k == "tomato":
						plt_dict[pid_i]["dry_kg"] = 0.036
						plt_dict[pid_i]["age_h"] = 1248.0
						plt_dict[pid_i]["stage"] = "harvestable"
						plt_dict[pid_i]["fruit_dry_kg"] = 0.0125
						plt_dict[pid_i]["fruit_fresh_g"] = 0.0125 * 14.3 * 1000.0
					else:
						plt_dict[pid_i]["dry_kg"] = 0.044
						plt_dict[pid_i]["age_h"] = 1080.0
						plt_dict[pid_i]["stage"] = "bulking"
						plt_dict[pid_i]["tuber_dry_kg"] = 0.045
						plt_dict[pid_i]["tuber_fresh_g"] = 0.045 * 4.8 * 1000.0
			econ_dwcs.append(did)
			econ_res.append(String(dwc_dict[did]["reservoir_id"]))
			var dled := String(dwc_dict[did]["light_id"])
			if led_dict.has(dled):
				econ_lights.append(dled)

		station_ids["econ_rack_ids"] = econ_racks
		station_ids["econ_dwc_ids"] = econ_dwcs
		station_ids["econ_res_ids"] = econ_res
		station_ids["econ_light_ids"] = econ_lights

		# Reset training consumables cleanly after fallback setup
		var jugs_d: Variant = sim.get("jugs")
		if jugs_d is Dictionary:
			for jk in (jugs_d as Dictionary):
				(jugs_d as Dictionary)[jk]["remaining_ml"] = float((jugs_d as Dictionary)[jk]["capacity_ml"])
				(jugs_d as Dictionary)[jk]["dosed_ml"] = 0.0
		if sim.has_method("invalidate_ppfd_cache"):
			sim.call("invalidate_ppfd_cache")
		if sim.has_method("_recompute_instant_power"):
			sim.call("_recompute_instant_power")


func _prime_clean_reservoir(res_id: String, liters: float, ab_ml: float, target_ph: float) -> void:
	var res_dict: Dictionary = sim.get("reservoirs")
	sim.call("fill_reservoir_utility", res_id, liters)
	sim.call("set_pump_on", res_id, true)
	sim.call("dose_reservoir_from_jug", res_id, "part_a", ab_ml, false, false)
	res_dict[res_id]["unmixed_a_ml"] = 0.0
	sim.call("dose_reservoir_from_jug", res_id, "part_b", ab_ml, false, false)
	res_dict[res_id]["unmixed_b_ml"] = 0.0
	if sim.has_method("_titrate_to_target_ph"):
		sim.call("_titrate_to_target_ph", res_id, target_ph)


func _capture_initial_baselines() -> void:
	if sim == null:
		return
	_initial_harvest_count = int(sim.get("total_harvest_count"))
	_initial_harvest_g = float(sim.get("total_harvest_fresh_g"))
	_initial_calibrations = int(sim.get("handheld_calibrations_done"))
	var ac: Variant = sim.get("autoclave")
	_initial_autoclave_cycles = int((ac as Dictionary).get("cycles_completed", 0)) if ac is Dictionary else 0
	_initial_lifecycle_mature = _count_mature_on_rack(String(station_ids.get("lifecycle_rack_id", "")))
	_station5_baseline_sig = _compute_station5_state_signature()


func _position_player_at_earth_spawn() -> void:
	if walk_player == null:
		return
	walk_player.global_position = EarthLabBuilderScript.PLAYER_SPAWN_POS
	walk_player.velocity = Vector3.ZERO
	walk_player.set("_yaw", 0.0)
	walk_player.set("_pitch", -0.04)
	walk_player.set("_cached_gravity", 9.81)
	if "jump_velocity" in walk_player:
		walk_player.set("jump_velocity", 4.4)
	var pivot := walk_player.get_node_or_null("Pivot") as Node3D
	if pivot != null:
		pivot.rotation = Vector3(-0.04, 0.0, 0.0)
		pivot.reset_physics_interpolation()
	walk_player.reset_physics_interpolation()


# ==============================================================================
# RUNTIME LOOP, LIVE MIXING COUNTDOWN, MARS COST METER & STRICT EVALUATION
# ==============================================================================

func _process(delta: float) -> void:
	if _toast_timer > 0.0 and _toast_panel != null:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_panel.visible = false
		elif _toast_timer < 0.6:
			_toast_panel.modulate.a = clampf(_toast_timer / 0.6, 0.0, 1.0)

	if not _initialized:
		return

	if mix_timer_active and not mix_timer_ready:
		tick_mix_timer(delta)

	_eval_accum += delta
	if _eval_accum >= 0.25:
		_eval_accum = 0.0
		evaluate_progress()
		refresh_mars_cost_board()

	if hydro_mgr != null and not _is_hydro_earth_mode():
		_vis_sync_accum += delta
		if _vis_sync_accum >= 0.16:
			var dt := _vis_sync_accum
			_vis_sync_accum = 0.0
			if hydro_mgr.has_method("_sync_all_visuals"):
				hydro_mgr.call("_sync_all_visuals", dt)


func tick_mix_timer(delta: float) -> void:
	## Smoothly ticks the Station 2 Part A dilution countdown (also callable directly by headless tests).
	if not mix_timer_active or mix_timer_ready:
		return
	var mix_res_id := String(station_ids.get("mix_res_id", ""))
	var sim_ready := false
	if sim != null and mix_res_id != "" and sim.has_method("get_mix_wait_remaining_min"):
		var rem_min := float(sim.call("get_mix_wait_remaining_min", mix_res_id))
		if rem_min <= 0.01:
			sim_ready = true

	mix_timer_remaining_sec = maxf(0.0, mix_timer_remaining_sec - maxf(delta, 0.0))
	if mix_timer_remaining_sec <= 0.0 or sim_ready:
		mix_timer_remaining_sec = 0.0
		mix_timer_active = false
		mix_timer_ready = true
		# Clear unmixed_a_ml in sim once real countdown finishes so Part B mixes crystal clear!
		if sim != null and mix_res_id != "":
			var rd: Variant = sim.get("reservoirs")
			if rd is Dictionary and (rd as Dictionary).has(mix_res_id):
				(rd as Dictionary)[mix_res_id]["unmixed_a_ml"] = 0.0
		if lab_builder != null and lab_builder.has_method("update_mix_timer_sign"):
			lab_builder.call("update_mix_timer_sign", "00:00 — SAFE TO ADD PART B!", false, true)
		show_toast("Station 2 Mixing Complete (00:00) — Safe to add Part B (+50 mL) with zero gypsum!")
		_refresh_objective_card()
		_sync_hud_highlights()
	else:
		var secs_i := ceili(mix_timer_remaining_sec)
		var txt := "MIXING PART A: 00:%02d — WAIT FOR PART B" % secs_i
		if lab_builder != null and lab_builder.has_method("update_mix_timer_sign"):
			lab_builder.call("update_mix_timer_sign", txt, true, false)
		if _obj_timer_lbl != null and _obj_timer_lbl.visible:
			_obj_timer_lbl.text = "⏱ Station 2 Mixing Countdown: 00:%02d remaining" % secs_i


func proceed_to_station3_during_mix() -> void:
	## Lets the player walk over to Station 3 while Station 2's Part A countdown runs in the background.
	if current_step == 2 and step2d_part_a_clean and not step2e_part_b_done:
		step2_deferred_to_3 = true
		_advance_to_step(3, "Heading to Station 3 while Station 2 mixes — we'll alert you at 00:00 to add Part B!")


func refresh_mars_cost_board() -> Dictionary:
	## Query live Mars operating costs for Station 5 (2 NFT Racks + 4 DWC Tanks) at $145.46/kWh & $212.11/L.
	if sim == null:
		return {}
	var econ_res_ids: Array = station_ids.get("econ_res_ids", [])
	var econ_light_ids: Array = station_ids.get("econ_light_ids", [])
	var report: Dictionary = {}
	if sim.has_method("compute_stations_mars_operating_cost"):
		var raw: Variant = sim.call("compute_stations_mars_operating_cost", econ_res_ids, econ_light_ids)
		if raw is Dictionary:
			report = (raw as Dictionary).duplicate(true)
	if report.is_empty():
		report = _compute_local_mars_operating_cost(econ_res_ids, econ_light_ids)

	_last_cost_report = report
	if lab_builder != null and lab_builder.has_method("update_mars_cost_board"):
		lab_builder.call("update_mars_cost_board", report)
	return report


func get_last_mars_cost_report() -> Dictionary:
	return _last_cost_report


func _compute_local_mars_operating_cost(res_ids: Array, light_ids: Array) -> Dictionary:
	var led_w := 0.0
	var led_kwh_sol := 0.0
	var lights_d: Variant = sim.get("lights")
	if lights_d is Dictionary:
		var ld := lights_d as Dictionary
		for lid_v in light_ids:
			var lid := String(lid_v)
			if not ld.has(lid):
				continue
			var l: Dictionary = ld[lid]
			if not bool(l.get("enabled", true)):
				continue
			var dim := clampf(float(l.get("dimmer_pct", 0.0)) / 100.0, 0.0, 1.0)
			var w := float(l.get("rated_watts", 0.0)) * dim
			var photo_h := clampf(float(l.get("photoperiod_h", 16.0)), 0.0, MARS_SOL_HOURS)
			led_w += w
			led_kwh_sol += (w * photo_h) / 1000.0

	var pump_w := 0.0
	var doser_w := 0.0
	var fill_water_l := 0.0
	var water_l_sol := 0.0
	var res_d: Variant = sim.get("reservoirs")
	if res_d is Dictionary:
		var rd := res_d as Dictionary
		for rid_v in res_ids:
			var rid := String(rid_v)
			if not rd.has(rid):
				continue
			var r: Dictionary = rd[rid]
			var wl := maxf(0.0, float(r.get("water_l", 0.0)))
			fill_water_l += wl
			if bool(r.get("pump_on", false)) and not bool(r.get("pump_fault", false)):
				var pw := float(r.get("pump_watts", 14.0 if bool(r.get("is_dwc", false)) else 18.0))
				pump_w += pw
			if bool(r.get("peristaltic_installed", false)) and bool(r.get("peristaltic_enabled", false)):
				doser_w += 8.0
			# Baseline daily evaporative + canopy transpiration demand scaled by live water presence
			if wl > 0.5:
				water_l_sol += 1.4 if not bool(r.get("is_dwc", false)) else 0.75

	var pump_kwh_sol := (pump_w * MARS_SOL_HOURS) / 1000.0
	var doser_kwh_sol := (doser_w * MARS_SOL_HOURS) / 1000.0
	var led_cost_sol := led_kwh_sol * MARS_POWER_USD_PER_KWH
	var pump_cost_sol := pump_kwh_sol * MARS_POWER_USD_PER_KWH
	var doser_cost_sol := doser_kwh_sol * MARS_POWER_USD_PER_KWH
	var water_cost_sol := water_l_sol * MARS_WATER_USD_PER_L
	var fill_water_usd := fill_water_l * MARS_WATER_USD_PER_L
	var total_sol := led_cost_sol + pump_cost_sol + doser_cost_sol + water_cost_sol
	var power_sol := led_cost_sol + pump_cost_sol + doser_cost_sol

	return {
		"led_w": led_w,
		"pump_w": pump_w,
		"doser_w": doser_w,
		"total_w": led_w + pump_w + doser_w,
		"kwh_per_sol": led_kwh_sol + pump_kwh_sol + doser_kwh_sol,
		"power_usd_per_sol": power_sol,
		"water_l_per_sol": water_l_sol,
		"water_usd_per_sol": water_cost_sol,
		"water_fill_l": fill_water_l,
		"water_fill_usd": fill_water_usd,
		"total_usd_per_sol": total_sol,
		"total_usd_per_month": total_sol * 30.0,
	}


func _compute_station5_state_signature() -> String:
	if sim == null:
		return ""
	var parts: Array[String] = []
	var lights_d: Variant = sim.get("lights")
	if lights_d is Dictionary:
		for lid_v in station_ids.get("econ_light_ids", []):
			var lid := String(lid_v)
			if (lights_d as Dictionary).has(lid):
				var l: Dictionary = (lights_d as Dictionary)[lid]
				parts.append("%s:%d:%.1f" % [lid, 1 if bool(l.get("enabled", false)) else 0, float(l.get("dimmer_pct", 0.0))])
	var res_d: Variant = sim.get("reservoirs")
	if res_d is Dictionary:
		for rid_v in station_ids.get("econ_res_ids", []):
			var rid := String(rid_v)
			if (res_d as Dictionary).has(rid):
				var r: Dictionary = (res_d as Dictionary)[rid]
				parts.append("%s:%d:%d:%.1f" % [
					rid,
					1 if bool(r.get("pump_on", false)) else 0,
					1 if bool(r.get("peristaltic_enabled", false)) else 0,
					float(r.get("water_l", 0.0)),
				])
	return "|".join(parts)


func evaluate_progress() -> void:
	## Strict progression checks across all 5 stations & sub-steps (ZERO premature completions!).
	if sim == null:
		return
	var changed := false
	var res_d: Variant = sim.get("reservoirs")
	var jugs_d: Variant = sim.get("jugs")

	# --- STEP 1: Station 1 — NFT Harvest (1A) + Steam Autoclave Cycle (1B) ---
	var life_rack_id := String(station_ids.get("lifecycle_rack_id", ""))
	if not step1a_harvested:
		var harvested_now := int(sim.get("total_harvest_count")) > _initial_harvest_count
		var mature_dropped := _count_mature_on_rack(life_rack_id) < _initial_lifecycle_mature and float(sim.get("total_harvest_fresh_g")) > _initial_harvest_g + 0.1
		if harvested_now or mature_dropped:
			step1a_harvested = true
			changed = true
			if current_step == 1 and not step1b_autoclaved:
				show_toast("1A Complete! Now click the Steam Autoclave right beside Station 1 to sterilize used plugs.")

	var ac_v: Variant = sim.get("autoclave")
	if not step1b_autoclaved and ac_v is Dictionary:
		var ac := ac_v as Dictionary
		if String(ac.get("state", "idle")) != "idle" or int(ac.get("cycles_completed", 0)) > _initial_autoclave_cycles:
			step1b_autoclaved = true
			changed = true

	if step1a_harvested and step1b_autoclaved and current_step == 1:
		_advance_to_step(2, "Step 1 Complete! Harvested NFT lettuce & started Steam Autoclave — move to Station 2 (Back-Left).")

	# --- STEP 2: Station 2 — Fill+Pump (2A) -> Gypsum Fallout (2B) -> Flush+Refill (2C) -> Part A + Timer (2D) -> Part B (2E) ---
	var mix_res_id := String(station_ids.get("mix_res_id", ""))
	if res_d is Dictionary and (res_d as Dictionary).has(mix_res_id):
		var mr: Dictionary = (res_d as Dictionary)[mix_res_id]
		var wl := float(mr.get("water_l", 0.0))
		var pump_on := bool(mr.get("pump_on", false))
		var ppt := float(mr.get("precipitate_g", 0.0))
		var ec := float(mr.get("ec_ds_m", 0.0))
		var unmixed_a := float(mr.get("unmixed_a_ml", 0.0))
		var cur_a_dosed := float(((jugs_d as Dictionary).get("part_a", {}) as Dictionary).get("dosed_ml", 0.0)) if jugs_d is Dictionary else 0.0
		var cur_b_dosed := float(((jugs_d as Dictionary).get("part_b", {}) as Dictionary).get("dosed_ml", 0.0)) if jugs_d is Dictionary else 0.0

		if not step2a_filled_pump:
			if wl >= 14.5 and pump_on:
				step2a_filled_pump = true
				changed = true
				if current_step == 2:
					show_toast("2A Complete! Now dose Part A (+50 mL) AND immediately Part B (+50 mL) to observe gypsum precipitation.")
		elif not step2b_precipitated:
			if ppt > 0.05:
				step2b_precipitated = true
				changed = true
				if current_step == 2:
					show_toast("2B Complete — Milky gypsum (CaSO4) precipitated! Now Dump/Flush, refill ≥15 L, and turn Pump ON.")
		elif not step2c_flushed_refilled:
			if ppt < 0.01 and wl >= 14.5 and pump_on:
				step2c_flushed_refilled = true
				_part_a_dosed_at_2c = cur_a_dosed
				_part_b_dosed_at_2c = cur_b_dosed
				changed = true
				if current_step == 2:
					show_toast("2C Complete! Now dose ONLY Part A (+50 mL) to start the dilution countdown timer.")
		elif not step2d_part_a_clean:
			var a_added := (cur_a_dosed >= _part_a_dosed_at_2c + 10.0) or unmixed_a > 5.0
			var b_added_early := (cur_b_dosed >= _part_b_dosed_at_2c + 5.0)
			if ppt > 0.05:
				# Added B prematurely again — send back to 2C flush!
				step2c_flushed_refilled = false
				changed = true
				show_toast("Gypsum precipitated again! Flush, refill clean water, and add ONLY Part A first.")
			elif a_added and not b_added_early and ppt < 0.01:
				step2d_part_a_clean = true
				_part_b_dosed_at_2d = cur_b_dosed
				_ec_at_2d = ec
				mix_timer_active = true
				mix_timer_ready = false
				mix_timer_remaining_sec = MIX_COUNTDOWN_SECONDS
				changed = true
				if lab_builder != null and lab_builder.has_method("update_mix_timer_sign"):
					lab_builder.call("update_mix_timer_sign", "MIXING PART A: 00:%02d — WAIT FOR PART B" % int(MIX_COUNTDOWN_SECONDS), true, false)
				show_toast("2D Complete! Mixing countdown started (~18 s) — wait here OR proceed to Station 3 and come back for Part B.")
		elif not step2e_part_b_done:
			if ppt > 0.05:
				# Dosed Part B before timer finished!
				step2c_flushed_refilled = false
				step2d_part_a_clean = false
				mix_timer_active = false
				mix_timer_ready = false
				mix_timer_remaining_sec = 0.0
				changed = true
				if lab_builder != null and lab_builder.has_method("update_mix_timer_sign"):
					lab_builder.call("update_mix_timer_sign", "GYPSUM FALLOUT — FLUSH & RETRY!", false, false)
				show_toast("Too early — gypsum precipitated! Flush, refill, add Part A, and wait until 00:00!")
			elif mix_timer_ready:
				var b_added_clean := (cur_b_dosed >= _part_b_dosed_at_2d + 10.0) or (ec >= _ec_at_2d + 0.10)
				if b_added_clean and ppt < 0.01:
					step2e_part_b_done = true
					changed = true
					if lab_builder != null and lab_builder.has_method("update_mix_timer_sign"):
						lab_builder.call("update_mix_timer_sign", "CLEAN A+B MIX COMPLETE!", false, true)
					if current_step == 2:
						_advance_to_step(3, "Step 2 Complete! Crystal-clear A→wait→B mix achieved — head to Station 3 (Back-Center).")
					else:
						show_toast("Station 2 Part B added cleanly with zero gypsum! Nice work.")

	# --- STEP 3: Station 3 — Calibrate Probe (3A) -> Log Reading (3B) -> Titrate pH-Down to 5.8-6.2 (3C) ---
	var diag_res_id := String(station_ids.get("diag_res_id", ""))
	if not step3a_calibrated:
		if int(sim.get("handheld_calibrations_done")) > _initial_calibrations:
			step3a_calibrated = true
			_readings_at_3a = int(sim.get("manual_readings_taken"))
			changed = true
			if current_step == 3:
				show_toast("3A Complete! Now click Station 3's sick lettuce sump and click 'Log Handheld Reading'.")

	if step3a_calibrated and not step3b_logged_reading:
		if int(sim.get("manual_readings_taken")) > _readings_at_3a:
			step3b_logged_reading = true
			changed = true
			if current_step == 3:
				show_toast("3B Complete — True pH is ~7.25 (Fe-EDTA lockout)! Now dose pH-Down into 5.8–6.2.")

	if step3a_calibrated and not step3c_ph_fixed and res_d is Dictionary and (res_d as Dictionary).has(diag_res_id):
		var dph := float((res_d as Dictionary)[diag_res_id].get("ph", 7.5))
		if dph <= 6.25:
			step3c_ph_fixed = true
			changed = true

	if step3a_calibrated and step3b_logged_reading and step3c_ph_fixed and current_step == 3:
		_advance_to_step(4, "Step 3 Complete! Probe calibrated & Fe-EDTA lockout fixed — head to Station 4 (Back-Right).")

	# --- STEP 4: Station 4 — Drain Test Potato < 14.0 L (4A) AND Arm 4-Head Peristaltic Doser (4B) ---
	var test_res_id := String(station_ids.get("sci_test_res_id", ""))
	var doser_res_id := String(station_ids.get("sci_doser_res_id", ""))
	if res_d is Dictionary:
		var rd := res_d as Dictionary
		if not step4a_test_drained and rd.has(test_res_id):
			if float(rd[test_res_id].get("water_l", 18.0)) < 14.0:
				step4a_test_drained = true
				changed = true
				if current_step == 4 and not step4b_doser_armed:
					show_toast("4A Complete! Now click Station 4's 4-Head Peristaltic Doser, calibrate inline probes & Arm Auto-Doser.")
		if not step4b_doser_armed and rd.has(doser_res_id):
			if bool(rd[doser_res_id].get("peristaltic_enabled", false)):
				step4b_doser_armed = true
				changed = true

	if step4a_test_drained and step4b_doser_armed and current_step == 4:
		_advance_to_step(5, "Step 4 Complete! Head to Station 5 (Front-Right) to experiment with the live Mars Operating Cost Board.")

	# --- STEP 5: Station 5 — Interact with Live Mars Cost Bay (LED / Pump / Water / Doser diff) ---
	if current_step >= 5 and not step5_cost_tested:
		var cur_sig := _compute_station5_state_signature()
		if _station5_baseline_sig != "" and cur_sig != _station5_baseline_sig:
			step5_cost_tested = true
			changed = true
			if lab_builder != null and lab_builder.has_method("harlan_nod_approve"):
				lab_builder.call("harlan_nod_approve")
			show_toast("Live Mars Cost Board responded! Visit the Ship 4 Briefing Desk whenever you're ready to deploy.")

	if changed:
		_refresh_objective_card()
		_sync_hud_highlights()


func _advance_to_step(next_step: int, toast_msg: String) -> void:
	if next_step == current_step:
		return
	current_step = next_step
	if current_step == 5:
		_station5_baseline_sig = _compute_station5_state_signature()
		refresh_mars_cost_board()
	if lab_builder != null and lab_builder.has_method("harlan_nod_approve"):
		lab_builder.call("harlan_nod_approve")
	_refresh_objective_card()
	_sync_hud_highlights()
	if toast_msg != "":
		show_toast(toast_msg)
	step_changed.emit(current_step)


func _compute_active_highlight_actions() -> Array[String]:
	match current_step:
		1:
			if not step1a_harvested:
				return ["harvest_rack_mature"]
			if not step1b_autoclaved:
				return ["autoclave_load", "autoclave_start"]
		2:
			if not step2a_filled_pump:
				return ["res_fill", "res_pump_toggle"]
			if not step2b_precipitated:
				return ["res_dose_a", "res_dose_b"]
			if not step2c_flushed_refilled:
				return ["res_flush", "res_fill", "res_pump_toggle"]
			if not step2d_part_a_clean:
				return ["res_dose_a"]
			if not step2e_part_b_done and mix_timer_ready:
				return ["res_dose_b"]
		3:
			if not step3a_calibrated:
				return ["cal_handheld"]
			if not step3b_logged_reading:
				return ["res_manual_read"]
			if not step3c_ph_fixed:
				return ["res_dose_ph_down"]
		4:
			if not step4a_test_drained:
				return ["dwc_drain"]
			if not step4b_doser_armed:
				return ["peristaltic_cal", "peristaltic_arm"]
		5:
			if step2d_part_a_clean and mix_timer_ready and not step2e_part_b_done:
				return ["res_dose_b"]
	return []


func _sync_hud_highlights() -> void:
	if hydro_mgr == null:
		return
	var hud_v: Variant = hydro_mgr.get("hud")
	if not (hud_v is Object):
		return
	var hud_o := hud_v as Object
	if not hud_o.has_method("set_tutorial_highlight_actions"):
		return
	var keys := _compute_active_highlight_actions()
	var sig := ",".join(keys)
	if sig == _last_highlight_sig:
		return
	_last_highlight_sig = sig
	hud_o.call("set_tutorial_highlight_actions", keys)


func _input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var kev := event as InputEventKey
	if not kev.pressed or kev.echo:
		return

	if kev.keycode == KEY_F8:
		deploy_to_mars(false)
		get_viewport().set_input_as_handled()
		return

	if kev.keycode == KEY_ESCAPE:
		if _active_modal == "pause":
			close_modal()
			get_viewport().set_input_as_handled()
			return
		if _active_modal == "welcome":
			start_training()
			get_viewport().set_input_as_handled()
			return
		if _active_modal != "":
			close_modal()
			get_viewport().set_input_as_handled()
			return
		if _is_external_ui_open():
			return
		open_pause_menu()
		get_viewport().set_input_as_handled()


func _is_hydro_earth_mode() -> bool:
	if hydro_mgr == null or not ("earth_tutorial_mode" in hydro_mgr):
		return false
	var v: Variant = hydro_mgr.get("earth_tutorial_mode")
	return v is bool and (v as bool)


func _is_external_ui_open() -> bool:
	if hydro_mgr != null:
		if hydro_mgr.has_method("is_modal_open") and bool(hydro_mgr.call("is_modal_open")):
			return true
		if "build_mode" in hydro_mgr:
			var bm: Variant = hydro_mgr.get("build_mode")
			if bm is bool and (bm as bool):
				return true
	if walk_player != null and "_settings_open" in walk_player:
		var so: Variant = walk_player.get("_settings_open")
		if so is bool and (so as bool):
			return true
	return false


func _on_instructor_interacted() -> void:
	if current_step == 0:
		open_welcome_modal()
	elif current_step >= 5:
		open_briefing_modal()
	else:
		open_harlan_dialogue_modal()


func _on_briefing_desk_interacted() -> void:
	open_briefing_modal()


# ==============================================================================
# PUBLIC ACTIONS & SCENE TRANSITIONS
# ==============================================================================

func start_training() -> void:
	if current_step == 0:
		current_step = 1
		step_changed.emit(current_step)
	close_modal()
	_refresh_objective_card()
	_sync_hud_highlights()
	show_toast("Turn left to Station 1 — click the 2-Tier NFT Rack, then 'Harvest All Mature'!")


func deploy_to_mars(show_arrival_card: bool = false) -> void:
	SaveManagerScript.request_mars_arrival(show_arrival_card, true)
	if hydro_mgr != null:
		var hud_v: Variant = hydro_mgr.get("hud")
		if hud_v is Object and (hud_v as Object).has_method("set_tutorial_highlight_actions"):
			(hud_v as Object).call("set_tutorial_highlight_actions", [])
	close_modal()
	deploy_requested.emit()
	if is_inside_tree():
		var tree := get_tree()
		if tree != null:
			tree.change_scene_to_file(MARS_MAIN_SCENE)


func return_to_main_menu() -> void:
	SaveManagerScript.request_main_menu_boot()
	if hydro_mgr != null:
		var hud_v: Variant = hydro_mgr.get("hud")
		if hud_v is Object and (hud_v as Object).has_method("set_tutorial_highlight_actions"):
			(hud_v as Object).call("set_tutorial_highlight_actions", [])
	close_modal()
	if is_inside_tree():
		var tree := get_tree()
		if tree != null:
			tree.change_scene_to_file(MARS_MAIN_SCENE)


func show_toast(msg: String) -> void:
	if _toast_panel == null or _toast_lbl == null:
		return
	_toast_lbl.text = msg
	_toast_panel.visible = true
	_toast_panel.modulate.a = 1.0
	_toast_timer = 4.8


func _count_mature_on_rack(rack_id: String) -> int:
	if sim == null or rack_id == "":
		return 0
	var chs: Variant = sim.get("channels")
	var plts: Variant = sim.get("plants")
	if not (chs is Dictionary and plts is Dictionary):
		return 0
	var count := 0
	for cid: String in (chs as Dictionary):
		var ch: Dictionary = (chs as Dictionary)[cid]
		if String(ch.get("rack_id", "")) != rack_id:
			continue
		for pid_v in ch.get("site_plants", []):
			var pid := String(pid_v)
			if pid != "" and (plts as Dictionary).has(pid):
				var p: Dictionary = (plts as Dictionary)[pid]
				if bool(p.get("alive", false)) and String(p.get("stage", "")) == "harvestable":
					count += 1
	return count


# ==============================================================================
# MODALS (WELCOME, HARLAN DIALOGUE, ARCADIA BRIEFING, PAUSE)
# ==============================================================================

func _set_modal_lock(locked: bool) -> void:
	if _modal_backdrop != null:
		_modal_backdrop.visible = locked
	if walk_player != null and is_instance_valid(walk_player):
		if locked:
			walk_player.set("_captured", false)
			walk_player.set_physics_process(false)
			if DisplayServer.get_name() != "headless":
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		else:
			walk_player.set_physics_process(true)
			if not _is_external_ui_open():
				walk_player.set("_captured", true)
				if DisplayServer.get_name() != "headless":
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func close_modal() -> void:
	_active_modal = ""
	if lab_builder != null and lab_builder.has_method("harlan_set_speaking"):
		lab_builder.call("harlan_set_speaking", false)
	_set_modal_lock(false)


func _clear_modal_buttons() -> void:
	if _modal_btn_row == null:
		return
	for c in _modal_btn_row.get_children():
		c.queue_free()


func _add_modal_button(text: String, cb: Callable, primary: bool = false, accent_amber: bool = false) -> Button:
	var b := Button.new()
	b.text = text
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.custom_minimum_size = Vector2(0, 42)
	b.add_theme_font_size_override("font_size", 15)
	var sb := StyleBoxFlat.new()
	sb.set_corner_radius_all(7)
	sb.set_border_width_all(1)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	if accent_amber:
		sb.bg_color = Color(0.58, 0.28, 0.12, 0.96)
		sb.border_color = Color(0.96, 0.68, 0.36, 0.98)
		b.add_theme_color_override("font_color", Color(1.0, 0.97, 0.92))
	elif primary:
		sb.bg_color = Color(0.12, 0.44, 0.38, 0.96)
		sb.border_color = Color(0.40, 0.88, 0.76, 0.95)
		b.add_theme_color_override("font_color", Color(0.96, 1.0, 0.98))
	else:
		sb.bg_color = Color(0.16, 0.20, 0.26, 0.94)
		sb.border_color = Color(0.38, 0.45, 0.54, 0.80)
		b.add_theme_color_override("font_color", Color(0.90, 0.93, 0.97))
	b.add_theme_stylebox_override("normal", sb)
	var hsb := sb.duplicate() as StyleBoxFlat
	hsb.bg_color = sb.bg_color.lightened(0.14)
	b.add_theme_stylebox_override("hover", hsb)
	b.pressed.connect(cb)
	_modal_btn_row.add_child(b)
	return b


func open_welcome_modal() -> void:
	_active_modal = "welcome"
	_modal_eyebrow.text = "TIST · CONTROLLED-ENVIRONMENT AGRICULTURE TRAINING BAY · SPRING 2037"
	_modal_title.text = "Dr. Harlan Reeves — Pre-Deployment Certification"
	_modal_body.text = (
		"\"Morning! Welcome to the [b]TIST Controlled-Environment Agriculture Training Bay[/b]. "
		+ "In a few weeks [b]Ship 4[/b] puts you down at [b]Arcadia Planitia[/b], where every kilowatt-hour and every liter of melted glacial ice has a real price tag.\"\n\n"
		+ "\"We'll walk clockwise around five live bays starting right on your [b]left at Station 1[/b]: "
		+ "NFT harvesting & steam autoclaving, Part A/B gypsum chemistry, probe calibration & Fe-EDTA diagnostics, "
		+ "controlled experiments + 4-head automation, and a live Mars operating-cost bay.\"\n\n"
		+ "[color=#9ec4d8]Already know the lab or playtesting? You can skip straight to Mars Arrival (Sol 1) right now or anytime via [b]F8[/b] / [b]Esc[/b].[/color]"
	)
	_clear_modal_buttons()
	_add_modal_button("Begin Training", start_training, true, false)
	_add_modal_button("Skip Tutorial → Deploy to Mars (Sol 1)", deploy_to_mars, false, true)
	if lab_builder != null and lab_builder.has_method("harlan_set_speaking"):
		lab_builder.call("harlan_set_speaking", true)
	_set_modal_lock(true)


func open_harlan_dialogue_modal() -> void:
	_active_modal = "harlan"
	_modal_eyebrow.text = "DR. HARLAN REEVES · TIST SENIOR CEA INSTRUCTOR"
	match current_step:
		1:
			_modal_title.text = "Step 1 · What is NFT? + Harvest & Autoclave (Front-Left)"
			_modal_body.text = (
				"\"[b]NFT[/b] stands for [b]Nutrient Film Technique[/b]: a thin, continuously recirculating film of oxygenated nutrient solution "
				+ "flows down sloped channels past bare roots so plants get water, minerals, and oxygen simultaneously.\"\n\n"
				+ "[b]1A:[/b] Walk left to Station 1, click the [b]2-Tier NFT Rack[/b], and click [b]'Harvest All Mature'[/b] to harvest all 14 ripe lettuce heads.\n"
				+ "[b]1B:[/b] Click the [b]Steam Autoclave[/b] right beside Station 1, click [b]'Load Used Plugs'[/b], and click [b]'Start 121 °C Sterilization Cycle'[/b]."
			)
		2:
			_modal_title.text = "Step 2 · Part A + B Gypsum Precipitation & Mixing Timer (Back-Left)"
			_modal_body.text = (
				"\"Concentrated Calcium ([b]Part A[/b]) and Sulfate/Phosphate ([b]Part B[/b]) react instantaneously into chalky white [b]gypsum (CaSO₄)[/b] if poured together before diluting.\"\n\n"
				+ "[b]2A:[/b] Fill Station 2's 30L sump to ≥ 15 L and turn the Circulation Pump ON.\n"
				+ "[b]2B:[/b] Intentionally dose [b]Part A (+50 mL)[/b] AND immediately [b]Part B (+50 mL)[/b] to see gypsum precipitate.\n"
				+ "[b]2C:[/b] Click [b]'Dump / Flush Reservoir'[/b], refill ≥ 15 L, and turn Pump ON.\n"
				+ "[b]2D–2E:[/b] Add [b]ONLY Part A (+50 mL)[/b], let the mixing countdown reach [b]00:00[/b], then cleanly dose [b]Part B (+50 mL)[/b]!"
			)
		3:
			_modal_title.text = "Step 3 · Sensor Calibration & Fe-EDTA Diagnostics (Back-Center)"
			_modal_body.text = (
				"\"Never trust an uncalibrated probe. Look closely at Station 3's lettuce: the [b]youngest inner leaves are yellowing between veins[/b] "
				+ "while older outer leaves remain green — classic [b]immobile Iron (Fe-EDTA) lockout[/b] above pH 6.8.\"\n\n"
				+ "[b]3A:[/b] Click the [b]Prep & Calibration Desk[/b] right beside Station 3 and run [b]2-Point Calibrate Handheld Probe[/b].\n"
				+ "[b]3B:[/b] Click Station 3's sump and click [b]'Log Handheld Reading'[/b] to uncover true pH (~7.25).\n"
				+ "[b]3C:[/b] Click [b]'Dose pH-Down (0.4M HNO₃)'[/b] until pH drops into [b]5.8–6.2[/b]."
			)
		4:
			_modal_title.text = "Step 4 · The Scientific Method & 4-Head Auto-Doser (Back-Right)"
			_modal_body.text = (
				"\"Real science changes [b]ONLY ONE variable[/b] against an identical Control so you know with certainty what caused the symptom.\"\n\n"
				+ "[b]4A:[/b] Compare the [b]CONTROL[/b] potato bucket (12.0 L air-gap → healthy rose-red tubers) to the [b]TEST[/b] bucket "
				+ "(17.8 L — identical light, EC, and pH, ONLY water depth changed → submerged tuber rot). Click the TEST bucket and click [b]'Drain Water'[/b] below 14.0 L.\n"
				+ "[b]4B:[/b] Click the [b]4-Head Peristaltic Doser[/b] on Station 4's NFT sump, click [b]'Calibrate Inline Probes'[/b], and [b]Enable / Arm Auto-Doser[/b]!"
			)
		_:
			open_briefing_modal()
			return

	_clear_modal_buttons()
	_add_modal_button("Back to Training", close_modal, true, false)
	_add_modal_button("Open Ship 4 Briefing", open_briefing_modal, false, false)
	_add_modal_button("Skip → Deploy to Mars (Sol 1)", deploy_to_mars, false, true)
	if lab_builder != null and lab_builder.has_method("harlan_set_speaking"):
		lab_builder.call("harlan_set_speaking", true)
	_set_modal_lock(true)


func open_briefing_modal() -> void:
	_active_modal = "briefing"
	_modal_eyebrow.text = "SHIP 4 DEPLOYMENT BRIEFING · ARCADIA PLANITIA (39.8° N, 202.1° E)"
	_modal_title.text = "Ready to Board Ship 4 — Stepping Onto Mars (Sol 1)"
	var cost_note := ""
	if not _last_cost_report.is_empty():
		var tot_sol := float(_last_cost_report.get("total_usd_per_sol", _last_cost_report.get("total_cost_sol", 0.0)))
		cost_note = "\n\n[color=#ffcf86][b]Station 5 Live Reference:[/b] Running 2 NFT racks + 4 DWC tanks burns roughly [b]$%.0f / sol[/b] on Mars.[/color]" % tot_sol
	var part_b_note := ""
	if step2d_part_a_clean and not step2e_part_b_done:
		part_b_note = "\n[color=#7be3b0]Note: Your Station 2 Part B mix is still waiting if you want to finish it before launch — or board Ship 4 now.[/color]"

	_modal_body.text = (
		"[b]1. SITE — ARCADIA PLANITIA (-4.0 km MOLA · LATE NORTHERN WINTER)[/b]\n"
		+ "Average exterior temperature is [b]-60 °C[/b] over buried glacial ice sheets. "
		+ "Ship 4 launches [b]2037-06-25[/b] and lands on the sintered-regolith pad on [b]2037-12-17 (Sol 1)[/b], where you step off Starship's elevator onto the Martian surface.\n\n"
		+ "[b]2. THE OUTPOST & CREW (12 PEOPLE ACROSS H1 / H2 / H3)[/b]\n"
		+ "Wave 1's four builders (Nadya, Cal, Mateo, Dr. Samira in H1) built H1–H3, bermed three 40 kWe fission reactors, and drilled the glacial ice rodwell. "
		+ "You arrive with Wave 2 into Hab 2's subterranean basement lab with a 2-year TIST feasibility mandate before Ship 5 (2039).\n\n"
		+ "[b]3. MERIDIAN SITE SERVICES · OPEN-BOOK MARS UTILITY RATES[/b]\n"
		+ "  • Electricity:  Earth [color=#7be3b0]$0.10 / kWh[/color]  →  Mars [color=#ffab6b][b]$145.46 / kWh[/b][/color]\n"
		+ "  • DI Water:     Earth [color=#7be3b0]$0.002 / L[/color]   →  Mars [color=#ffab6b][b]$212.11 / L[/b][/color]"
		+ cost_note
		+ part_b_note
		+ "\n\n[i]\"Keep your probes calibrated, don't waste a watt or a drop, and make Mars pencil out.\" — Dr. Harlan Reeves[/i]"
	)
	_clear_modal_buttons()
	_add_modal_button("Board Ship 4 → Land at Starship on Mars (Sol 1)", func() -> void: deploy_to_mars(true), false, true)
	_add_modal_button("Stay in Training Bay", close_modal, false, false)
	if lab_builder != null and lab_builder.has_method("harlan_set_speaking"):
		lab_builder.call("harlan_set_speaking", true)
	_set_modal_lock(true)


func open_pause_menu() -> void:
	_active_modal = "pause"
	_modal_eyebrow.text = "TIST CEA TRAINING BAY · PAUSED"
	_modal_title.text = "Pre-Deployment Training Menu"
	_modal_body.text = (
		"You are in the [b]TIST Controlled-Environment Agriculture Training Bay (Spring 2037)[/b].\n\n"
		+ "Walk with [b]WASD[/b], interact with [b]Click / F[/b], adjust controls with [b]O[/b], "
		+ "or skip straight to Mars Arrival (Sol 1) anytime."
	)
	_clear_modal_buttons()
	_add_modal_button("Resume Training", close_modal, true, false)
	_add_modal_button("Options", func() -> void:
		close_modal()
		if walk_player != null and walk_player.has_method("set_settings_open"):
			walk_player.call("set_settings_open", true)
	, false, false)
	_add_modal_button("Skip Tutorial → Deploy to Mars (Sol 1)", deploy_to_mars, false, true)
	_add_modal_button("Return to Main Menu", return_to_main_menu, false, false)
	_set_modal_lock(true)


# ==============================================================================
# UI CONSTRUCTION & LIVE OBJECTIVE CARD
# ==============================================================================

func _build_ui() -> void:
	_objective_panel = PanelContainer.new()
	_objective_panel.name = "InstructorObjectiveCard"
	_objective_panel.anchor_left = 0.0
	_objective_panel.anchor_top = 0.0
	_objective_panel.anchor_right = 0.0
	_objective_panel.anchor_bottom = 0.0
	_objective_panel.offset_left = 18
	_objective_panel.offset_top = 18
	_objective_panel.offset_right = 436
	_objective_panel.offset_bottom = 290
	var card_sb := StyleBoxFlat.new()
	card_sb.bg_color = Color(0.06, 0.09, 0.13, 0.90)
	card_sb.border_color = Color(0.28, 0.76, 0.68, 0.80)
	card_sb.set_border_width_all(1)
	card_sb.border_width_left = 4
	card_sb.set_corner_radius_all(8)
	card_sb.content_margin_left = 14
	card_sb.content_margin_right = 14
	card_sb.content_margin_top = 10
	card_sb.content_margin_bottom = 10
	_objective_panel.add_theme_stylebox_override("panel", card_sb)
	add_child(_objective_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	_objective_panel.add_child(vbox)

	_obj_step_badge = Label.new()
	_obj_step_badge.add_theme_font_size_override("font_size", 11)
	_obj_step_badge.add_theme_color_override("font_color", Color(0.48, 0.88, 0.78))
	vbox.add_child(_obj_step_badge)

	_obj_title_lbl = Label.new()
	_obj_title_lbl.add_theme_font_size_override("font_size", 15)
	_obj_title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	_obj_title_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_obj_title_lbl)

	_obj_cue_lbl = Label.new()
	_obj_cue_lbl.add_theme_font_size_override("font_size", 12)
	_obj_cue_lbl.add_theme_color_override("font_color", Color(0.80, 0.87, 0.93))
	_obj_cue_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_obj_cue_lbl)

	_obj_checks_box = VBoxContainer.new()
	_obj_checks_box.add_theme_constant_override("separation", 3)
	vbox.add_child(_obj_checks_box)

	_obj_timer_lbl = Label.new()
	_obj_timer_lbl.visible = false
	_obj_timer_lbl.add_theme_font_size_override("font_size", 12)
	_obj_timer_lbl.add_theme_color_override("font_color", Color(1.0, 0.80, 0.36))
	_obj_timer_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_obj_timer_lbl)

	_obj_proceed_btn = Button.new()
	_obj_proceed_btn.text = "Proceed to Station 3 while timer runs →"
	_obj_proceed_btn.visible = false
	_obj_proceed_btn.add_theme_font_size_override("font_size", 12)
	_obj_proceed_btn.pressed.connect(proceed_to_station3_during_mix)
	vbox.add_child(_obj_proceed_btn)

	var quick_row := HBoxContainer.new()
	quick_row.add_theme_constant_override("separation", 8)
	vbox.add_child(quick_row)

	_obj_action_btn = Button.new()
	_obj_action_btn.text = "Talk to Harlan"
	_obj_action_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_obj_action_btn.add_theme_font_size_override("font_size", 12)
	_obj_action_btn.pressed.connect(func() -> void:
		if current_step >= 5:
			open_briefing_modal()
		else:
			open_harlan_dialogue_modal()
	)
	quick_row.add_child(_obj_action_btn)

	var skip_small := Button.new()
	skip_small.text = "Skip → Mars (Sol 1)"
	skip_small.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	skip_small.add_theme_font_size_override("font_size", 12)
	skip_small.pressed.connect(deploy_to_mars)
	quick_row.add_child(skip_small)

	# Persistent Top-Right Skip/Menu Pill (clickable buttons + F8 / Esc hotkeys)
	_corner_pill = PanelContainer.new()
	_corner_pill.name = "SkipHintPill"
	_corner_pill.anchor_left = 1.0
	_corner_pill.anchor_top = 0.0
	_corner_pill.anchor_right = 1.0
	_corner_pill.anchor_bottom = 0.0
	_corner_pill.offset_left = -330
	_corner_pill.offset_top = 18
	_corner_pill.offset_right = -18
	_corner_pill.offset_bottom = 54
	var pill_sb := StyleBoxFlat.new()
	pill_sb.bg_color = Color(0.06, 0.09, 0.13, 0.86)
	pill_sb.border_color = Color(0.90, 0.60, 0.30, 0.65)
	pill_sb.set_border_width_all(1)
	pill_sb.set_corner_radius_all(8)
	pill_sb.content_margin_left = 8
	pill_sb.content_margin_right = 8
	pill_sb.content_margin_top = 4
	pill_sb.content_margin_bottom = 4
	_corner_pill.add_theme_stylebox_override("panel", pill_sb)
	add_child(_corner_pill)

	var pill_row := HBoxContainer.new()
	pill_row.add_theme_constant_override("separation", 6)
	_corner_pill.add_child(pill_row)

	var pill_skip_btn := Button.new()
	pill_skip_btn.name = "SkipToMarsHudButton"
	pill_skip_btn.text = "[F8] Skip to Mars (Sol 1)"
	pill_skip_btn.flat = true
	pill_skip_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pill_skip_btn.add_theme_font_size_override("font_size", 12)
	pill_skip_btn.add_theme_color_override("font_color", Color(0.98, 0.82, 0.56))
	pill_skip_btn.add_theme_color_override("font_hover_color", Color(1.0, 0.94, 0.80))
	pill_skip_btn.pressed.connect(func() -> void: deploy_to_mars(false))
	pill_row.add_child(pill_skip_btn)

	var pill_sep := Label.new()
	pill_sep.text = "·"
	pill_sep.add_theme_font_size_override("font_size", 12)
	pill_sep.add_theme_color_override("font_color", Color(0.60, 0.66, 0.74))
	pill_sep.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pill_row.add_child(pill_sep)

	var pill_menu_btn := Button.new()
	pill_menu_btn.name = "TutorialMenuHudButton"
	pill_menu_btn.text = "[Esc] Menu"
	pill_menu_btn.flat = true
	pill_menu_btn.add_theme_font_size_override("font_size", 12)
	pill_menu_btn.add_theme_color_override("font_color", Color(0.84, 0.90, 0.96))
	pill_menu_btn.add_theme_color_override("font_hover_color", Color(1.0, 1.0, 1.0))
	pill_menu_btn.pressed.connect(open_pause_menu)
	pill_row.add_child(pill_menu_btn)

	# Non-Blocking Top-Center Progress Toast
	_toast_panel = PanelContainer.new()
	_toast_panel.name = "EarthTutorialToast"
	_toast_panel.anchor_left = 0.5
	_toast_panel.anchor_top = 0.0
	_toast_panel.anchor_right = 0.5
	_toast_panel.anchor_bottom = 0.0
	_toast_panel.offset_left = -340
	_toast_panel.offset_top = 18
	_toast_panel.offset_right = 340
	_toast_panel.offset_bottom = 60
	_toast_panel.visible = false
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tsb := StyleBoxFlat.new()
	tsb.bg_color = Color(0.08, 0.24, 0.20, 0.94)
	tsb.border_color = Color(0.42, 0.92, 0.74, 0.88)
	tsb.set_border_width_all(1)
	tsb.set_corner_radius_all(8)
	tsb.content_margin_left = 16
	tsb.content_margin_right = 16
	tsb.content_margin_top = 8
	tsb.content_margin_bottom = 8
	_toast_panel.add_theme_stylebox_override("panel", tsb)
	add_child(_toast_panel)

	_toast_lbl = Label.new()
	_toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_lbl.add_theme_font_size_override("font_size", 13)
	_toast_lbl.add_theme_color_override("font_color", Color(0.95, 1.0, 0.97))
	_toast_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.add_child(_toast_lbl)

	# Centered Modal Card
	_modal_backdrop = ColorRect.new()
	_modal_backdrop.name = "EarthModalBackdrop"
	_modal_backdrop.anchor_left = 0.0
	_modal_backdrop.anchor_top = 0.0
	_modal_backdrop.anchor_right = 1.0
	_modal_backdrop.anchor_bottom = 1.0
	_modal_backdrop.color = Color(0.02, 0.04, 0.07, 0.56)
	_modal_backdrop.visible = false
	_modal_backdrop.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_modal_backdrop)

	var center := CenterContainer.new()
	center.anchor_left = 0.0
	center.anchor_top = 0.0
	center.anchor_right = 1.0
	center.anchor_bottom = 1.0
	_modal_backdrop.add_child(center)

	_modal_card = PanelContainer.new()
	_modal_card.custom_minimum_size = Vector2(740, 320)
	var msb := StyleBoxFlat.new()
	msb.bg_color = Color(0.07, 0.10, 0.14, 0.96)
	msb.border_color = Color(0.36, 0.80, 0.72, 0.86)
	msb.set_border_width_all(2)
	msb.set_corner_radius_all(12)
	msb.content_margin_left = 26
	msb.content_margin_right = 26
	msb.content_margin_top = 22
	msb.content_margin_bottom = 22
	_modal_card.add_theme_stylebox_override("panel", msb)
	center.add_child(_modal_card)

	var mvbox := VBoxContainer.new()
	mvbox.add_theme_constant_override("separation", 12)
	_modal_card.add_child(mvbox)

	_modal_eyebrow = Label.new()
	_modal_eyebrow.add_theme_font_size_override("font_size", 12)
	_modal_eyebrow.add_theme_color_override("font_color", Color(0.92, 0.68, 0.36))
	mvbox.add_child(_modal_eyebrow)

	_modal_title = Label.new()
	_modal_title.add_theme_font_size_override("font_size", 22)
	_modal_title.add_theme_color_override("font_color", Color(0.97, 0.99, 1.0))
	_modal_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mvbox.add_child(_modal_title)

	mvbox.add_child(HSeparator.new())

	_modal_body = RichTextLabel.new()
	_modal_body.bbcode_enabled = true
	_modal_body.fit_content = true
	_modal_body.scroll_active = false
	_modal_body.custom_minimum_size = Vector2(680, 140)
	_modal_body.add_theme_font_size_override("normal_font_size", 15)
	_modal_body.add_theme_font_size_override("bold_font_size", 15)
	_modal_body.add_theme_font_size_override("italics_font_size", 14)
	_modal_body.add_theme_color_override("default_color", Color(0.88, 0.92, 0.96))
	mvbox.add_child(_modal_body)

	_modal_btn_row = HBoxContainer.new()
	_modal_btn_row.add_theme_constant_override("separation", 12)
	mvbox.add_child(_modal_btn_row)


func _refresh_objective_card() -> void:
	if _obj_step_badge == null:
		return
	for c in _obj_checks_box.get_children():
		c.queue_free()

	_obj_proceed_btn.visible = false
	_obj_timer_lbl.visible = false

	match current_step:
		0:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · ORIENTATION"
			_obj_title_lbl.text = "Welcome to TIST Pre-Deployment Training"
			_obj_cue_lbl.text = "Dr. Harlan Reeves is waiting ahead-left. Start hands-on training or skip straight to Mars Sol 1."
			_add_check_line(false, "Choose Training or Skip to Mars (Sol 1)")
			_obj_action_btn.text = "Open Welcome"
		1:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · STEP 1 / 5 · FRONT-LEFT"
			_obj_title_lbl.text = "Station 1 · What is NFT? + Harvest & Autoclave"
			_obj_cue_lbl.text = "NFT (Nutrient Film Technique) flows a shallow oxygenated nutrient film past bare roots. Complete BOTH tasks:"
			_add_check_line(step1a_harvested, "1A: Click 2-Tier NFT Rack → click 'Harvest All Mature' (14 lettuce)")
			_add_check_line(step1b_autoclaved, "1B: Click Steam Autoclave beside it → Load Used Plugs → Start 121 °C Cycle")
			_obj_action_btn.text = "Harlan's Notes"
		2:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · STEP 2 / 5 · BACK-LEFT"
			_obj_title_lbl.text = "Station 2 · Part A + B Gypsum & Mixing Timer"
			_obj_cue_lbl.text = "Follow each chemistry step in order (look for the glowing amber menu buttons):"
			_add_check_line(step2a_filled_pump, "2A: Click 30L Bench Sump → Fill Water (≥15 L) & Pump ON")
			_add_check_line(step2b_precipitated, "2B: Dose Part A (+50 mL) AND immediately Part B (+50 mL) → watch gypsum fallout")
			_add_check_line(step2c_flushed_refilled, "2C: Click 'Dump / Flush Reservoir', refill ≥15 L & Pump ON")
			_add_check_line(step2d_part_a_clean, "2D: Add ONLY Part A (+50 mL) to start the dilution countdown")
			_add_check_line(step2e_part_b_done, "2E: Once timer hits 00:00, cleanly dose Part B (+50 mL)!")
			if step2d_part_a_clean and not step2e_part_b_done and not mix_timer_ready:
				_obj_proceed_btn.visible = true
			_obj_action_btn.text = "Harlan's Notes"
		3:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · STEP 3 / 5 · BACK-CENTER"
			_obj_title_lbl.text = "Station 3 · Calibration & Fe-EDTA Diagnostics"
			_obj_cue_lbl.text = "Yellow young inner leaves + green outer leaves = immobile Iron (Fe-EDTA) lockout at high pH!"
			_add_check_line(step3a_calibrated, "3A: Click Prep Desk beside Station 3 → '2-Point Calibrate Handheld Probe'")
			_add_check_line(step3b_logged_reading, "3B: Click Station 3 sump → 'Log Handheld Reading' (reveals true pH ~7.25)")
			_add_check_line(step3c_ph_fixed, "3C: Click 'Dose pH-Down (0.4M HNO₃)' until pH drops into 5.8–6.2")
			_obj_action_btn.text = "Harlan's Hint"
		4:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · STEP 4 / 5 · BACK-RIGHT"
			_obj_title_lbl.text = "Station 4 · Scientific Method & 4-Head Auto-Doser"
			_obj_cue_lbl.text = "Change ONLY ONE variable vs. an identical Control! Complete BOTH tasks:"
			_add_check_line(step4a_test_drained, "4A: Compare CONTROL (12L) vs TEST (17.8L) → click TEST bucket → 'Drain Water' < 14.0 L")
			_add_check_line(step4b_doser_armed, "4B: Click Station 4 NFT 4-Head Doser → 'Calibrate Inline Probes' & Arm Auto-Doser")
			_obj_action_btn.text = "Harlan's Notes"
		_:
			_obj_step_badge.text = "TIST CEA TRAINING BAY · STEP 5 / 5 · FRONT-RIGHT"
			_obj_title_lbl.text = "Station 5 · Live Mars Cost Bay & Ship 4 Launch"
			_obj_cue_lbl.text = "Watch the giant overhead Mars Operating Cost Board above 2 NFT Racks + 4 DWC Tanks ($145.46/kWh, $212.11/L)."
			_add_check_line(step5_cost_tested, "Dim an LED, toggle a pump/doser, or drain water to see $/sol shift live")
			_add_check_line(false, "Visit Ship 4 Departure Briefing Desk → Board Ship 4 (Mars Sol 1)")
			_obj_action_btn.text = "Open Ship 4 Briefing"

	# Show live Station 2 countdown badge across Steps 2..5 whenever Part A is mixing or Part B is pending!
	if step2d_part_a_clean and not step2e_part_b_done:
		_obj_timer_lbl.visible = true
		if mix_timer_ready:
			_obj_timer_lbl.text = "✅ Station 2 Part B Pending: 00:00 — SAFE TO RETURN & ADD PART B!"
			_obj_timer_lbl.add_theme_color_override("font_color", Color(0.46, 0.96, 0.68))
		else:
			_obj_timer_lbl.text = "⏱ Station 2 Mixing Countdown: 00:%02d remaining" % ceili(mix_timer_remaining_sec)
			_obj_timer_lbl.add_theme_color_override("font_color", Color(1.0, 0.80, 0.36))

	_objective_panel.reset_size()


func _add_check_line(done: bool, text: String) -> void:
	var lbl := Label.new()
	lbl.text = ("%s  %s" % ["☑" if done else "☐", text])
	lbl.add_theme_font_size_override("font_size", 12)
	lbl.add_theme_color_override("font_color", Color(0.46, 0.94, 0.68) if done else Color(0.92, 0.94, 0.97))
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_obj_checks_box.add_child(lbl)
