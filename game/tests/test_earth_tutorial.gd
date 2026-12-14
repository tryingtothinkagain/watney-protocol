extends SceneTree
## Headless verification for the polished TIST CEA Training Bay Pre-Deployment Tutorial:
## - Indoor 24x16x4.8 m facility with 4 North windows, solid roof, ZERO LabUtilitySink, ZERO "Big Damn Lab" text
## - Counter-clockwise rotated layout: Station 1 on player's left (+ Autoclave beside it), Prep Desk beside Station 3
## - Strict Step 1 (NFT Harvest + Autoclave), Step 2 (Gypsum -> Flush -> Part A + Timer -> Part B),
##   Step 3 (Calibrate -> Log Reading -> pH-Down), Step 4 (Drain Test Potato + Arm 4-Head Doser),
##   and Step 5 (2 NFT Racks + 4 DWC Tanks + Giant Live 3D Overhead Mars Cost Board dropping when LED dimmed).

const EARTH_SCENE_PATH := "res://scenes/earth_tutorial.tscn"


func _initialize() -> void:
	call_deferred("_run_suite")


func _run_suite() -> void:
	var failures: Array[String] = []
	print("=== TIST CEA Training Bay Tutorial Verification ===")

	var packed: PackedScene = load(EARTH_SCENE_PATH) as PackedScene
	_assert(packed != null, "Loaded res://scenes/earth_tutorial.tscn cleanly", failures)
	if packed == null:
		_finish(failures)
		return

	var scene_root: Node3D = packed.instantiate() as Node3D
	_assert(scene_root != null, "Instantiated EarthTutorialRoot", failures)
	root.add_child(scene_root)

	await process_frame
	await process_frame

	var builder := scene_root.get_node_or_null("EarthLabBuilder") as Node3D
	var hydro_mgr := scene_root.get_node_or_null("HydroLabManager") as Node3D
	var player := scene_root.get_node_or_null("WalkPlayer") as CharacterBody3D
	var ctrl := scene_root.get_node_or_null("EarthTutorialController")

	_assert(builder != null and hydro_mgr != null and player != null and ctrl != null, "All core Earth tutorial scene nodes present", failures)
	if builder == null or hydro_mgr == null or player == null or ctrl == null:
		_finish(failures)
		return

	# 1. Indoor Architecture, No Utility Sink & No "Big Damn Lab" Naming
	_assert(builder.get_node_or_null("FacilityShell/SolidAcousticRoofDeck") != null, "Solid acoustic roof deck present (indoor facility)", failures)
	_assert(builder.get_node_or_null("FacilityShell/ObsWindowGlass_0") != null and builder.get_node_or_null("FacilityShell/ObsWindowGlass_3") != null, "4 framed North observation windows present", failures)
	_assert(builder.get_node_or_null("FacilityShell/ObsWindowGlass_4") == null, "Strictly 4 observation windows (not glass walls)", failures)
	_assert(builder.get_node_or_null("OverheadFixtures/LinearLedDiffusers") != null, "Overhead industrial linear LED bay fixtures built", failures)
	_assert(hydro_mgr.get_node_or_null("LabUtilitySink") == null, "LabUtilitySink completely removed from Earth tutorial", failures)

	var banner_lbl := builder.get_node_or_null("OverheadFixtures/TistOverheadBanner/BannerTitle") as Label3D
	_assert(banner_lbl != null and banner_lbl.text.find("TIST · CONTROLLED-ENVIRONMENT AGRICULTURE TRAINING BAY · SPRING 2037") >= 0, "Banner uses official TIST CEA Training Bay Spring 2037 title", failures)
	var modal_title := ctrl.get("_modal_title") as Label
	var modal_body := ctrl.get("_modal_body") as RichTextLabel
	var welcome_text := (modal_title.text if modal_title != null else "") + " " + (modal_body.text if modal_body != null else "")
	_assert(welcome_text.to_lower().find("big damn") < 0, "Zero 'Big Damn Lab' text in welcome modal", failures)

	# 2. Rotated Counter-Clockwise Layout & Realistic Dr. Harlan Reeves Rig Verification
	_assert(player.global_position.distance_to(Vector3(0.0, 0.12, 6.2)) < 0.08, "WalkPlayer spawns at South entrance (0.0, 0.12, 6.2)", failures)
	var harlan := builder.get_node_or_null("DrHarlanReeves") as Node3D
	_assert(harlan != null and harlan.position.distance_to(Vector3(-1.8, 0.0, 3.6)) < 0.05, "Dr. Harlan Reeves standing ahead-left at (-1.8, 0.0, 3.6)", failures)

	var harlan_rig := harlan.get_node_or_null("HarlanReevesRig") as Node3D if harlan != null else null
	_assert(harlan_rig != null, "Dr. Harlan Reeves mounts realistic HarlanReevesRig scene", failures)
	if harlan_rig != null:
		var skel: Skeleton3D = harlan_rig.call("get_skeleton") as Skeleton3D
		var anim_p: AnimationPlayer = harlan_rig.call("get_animation_player") as AnimationPlayer
		var stats: Dictionary = harlan_rig.call("get_mesh_stats")
		var bone_cnt := int(stats.get("bone_count", 0))
		var active_tris := int(stats.get("active_tris", 0))
		var active_draws := int(stats.get("active_draw_calls", 0))
		_assert(skel != null and bone_cnt >= 50, "Harlan rig has real Skeleton3D (%d bones)" % bone_cnt, failures)
		_assert(active_tris >= 15000 and active_tris <= 60000, "Harlan active triangle count within 144 Hz budget (%d tris)" % active_tris, failures)
		_assert(active_draws >= 5 and active_draws <= 14, "Harlan draw calls lean (%d draws)" % active_draws, failures)
		_assert(anim_p != null, "Harlan rig has AnimationPlayer", failures)
		if anim_p != null:
			var anim_list: PackedStringArray = anim_p.get_animation_list()
			for req_anim in ["idle_standing", "explain_gesture", "nod_approve", "walk", "walk_start"]:
				var has_a := false
				for an in anim_list:
					if an == req_anim or an.ends_with("/" + req_anim):
						has_a = true
						break
				_assert(has_a, "Harlan rig has animation '%s'" % req_anim, failures)
		var body_mi := harlan_rig.find_child("Body", true, false) as MeshInstance3D
		_assert(body_mi != null and body_mi.find_blend_shape_by_name("eyes_closed") >= 0, "Harlan Body mesh has 'eyes_closed' blink blendshape", failures)
		_assert(body_mi != null and body_mi.find_blend_shape_by_name("smile_warm") >= 0, "Harlan Body mesh has 'smile_warm' expression blendshape", failures)
		_assert(harlan_rig.find_child("Beard", true, false) == null, "Harlan rig is strictly clean-shaven (zero Beard mesh)", failures)
		_assert(harlan_rig.find_child("Outfit_Vest", true, false) == null, "Harlan rig has no vest per Director polish pass", failures)
		var char_h := float(harlan_rig.call("get_character_height"))
		var eye_h := float(harlan_rig.call("get_eye_height"))
		_assert(char_h >= 1.78 and char_h <= 1.84 and eye_h >= 1.66 and eye_h <= 1.73, "Harlan grounded height=%.3fm, eye_h=%.3fm" % [char_h, eye_h], failures)
		# Verify front -Z faces toward WalkPlayer spawn
		var harlan_fwd := -harlan.global_transform.basis.z
		var to_player_xz := Vector3(player.global_position.x - harlan.global_position.x, 0.0, player.global_position.z - harlan.global_position.z).normalized()
		_assert(harlan_fwd.dot(to_player_xz) > 0.95, "Harlan front (-Z) faces WalkPlayer spawn (dot=%.3f)" % harlan_fwd.dot(to_player_xz), failures)
		# Verify speaking gesture & nod_approve hooks work cleanly
		harlan_rig.call("set_speaking", true)
		_assert(String(harlan_rig.call("get_current_state")) == "explain_gesture", "Harlan plays 'explain_gesture' when speaking", failures)
		harlan_rig.call("trigger_nod_approve")
		_assert(String(harlan_rig.call("get_current_state")) == "nod_approve", "Harlan plays 'nod_approve' on approval trigger", failures)
		harlan_rig.call("set_speaking", false)
		harlan_rig.call("play_state", "idle_standing", 0.0)
	_assert(harlan != null and harlan.get_node_or_null("HarlanInteractable") != null, "HarlanInteractable preserved for click/F dialogue", failures)

	var sim: Object = hydro_mgr.get("sim")
	var sids: Dictionary = ctrl.get("station_ids")
	var racks_d: Dictionary = sim.get("racks")
	var res_d: Dictionary = sim.get("reservoirs")
	var dwc_d: Dictionary = sim.get("dwc_units")
	var lights_d: Dictionary = sim.get("lights")

	var life_rack_id := String(sids.get("lifecycle_rack_id", ""))
	var mix_res_id := String(sids.get("mix_res_id", ""))
	var diag_rack_id := String(sids.get("diag_rack_id", ""))
	var diag_res_id := String(sids.get("diag_res_id", ""))
	var sci_ctrl_dwc_id := String(sids.get("sci_control_dwc_id", ""))
	var sci_ctrl_res_id := String(sids.get("sci_control_res_id", ""))
	var sci_test_dwc_id := String(sids.get("sci_test_dwc_id", ""))
	var sci_test_res_id := String(sids.get("sci_test_res_id", ""))
	var sci_doser_res_id := String(sids.get("sci_doser_res_id", ""))
	var econ_racks: Array = sids.get("econ_rack_ids", [])
	var econ_dwcs: Array = sids.get("econ_dwc_ids", [])
	var econ_lights: Array = sids.get("econ_light_ids", [])

	var life_pos: Vector3 = racks_d[life_rack_id]["pos"]
	_assert(life_pos.x < -6.0 and life_pos.z > 0.0, "Station 1 Lifecycle Rack placed Front-Left on player's immediate left (%s)" % str(life_pos), failures)

	var autoclave := hydro_mgr.get_node_or_null("LabSteamAutoclave") as Node3D
	_assert(autoclave != null and autoclave.position.distance_to(life_pos) < 3.0, "LabSteamAutoclave positioned right beside Station 1 (dist=%.2f m)" % (autoclave.position.distance_to(life_pos) if autoclave != null else 99.0), failures)

	var prep_bench := hydro_mgr.get_node_or_null("AgronomistPrepBench") as Node3D
	var diag_pos: Vector3 = racks_d[diag_rack_id]["pos"]
	_assert(prep_bench != null and prep_bench.position.distance_to(diag_pos) < 3.5, "AgronomistPrepBench positioned right beside Station 3 (dist=%.2f m)" % (prep_bench.position.distance_to(diag_pos) if prep_bench != null else 99.0), failures)

	_assert(dwc_d.has(sci_ctrl_dwc_id) and dwc_d.has(sci_test_dwc_id), "Station 4 has side-by-side Control & Test Norland Potato DWCs", failures)
	_assert(absf(float(res_d[sci_ctrl_res_id]["water_l"]) - 12.0) < 0.5, "Station 4 CONTROL potato DWC starts at 12.0 L air-gap (got %.1f L)" % float(res_d[sci_ctrl_res_id]["water_l"]), failures)
	_assert(float(res_d[sci_test_res_id]["water_l"]) > 17.0, "Station 4 TEST potato DWC starts submerged > 17.0 L (got %.1f L)" % float(res_d[sci_test_res_id]["water_l"]), failures)
	_assert(builder.get_node_or_null("StationMarkings/ControlPlacard") != null and builder.get_node_or_null("StationMarkings/TestPlacard") != null, "Station 4 CONTROL & TEST bold placards built", failures)
	_assert(bool(res_d[sci_doser_res_id]["peristaltic_installed"]) and not bool(res_d[sci_doser_res_id]["peristaltic_enabled"]), "Station 4 4-Head Peristaltic Doser starts installed & unarmed", failures)

	_assert(econ_racks.size() == 2 and econ_dwcs.size() == 4, "Station 5 has 2 NFT racks + 4 DWC tanks (got %d racks, %d DWCs)" % [econ_racks.size(), econ_dwcs.size()], failures)
	var tomato_cnt := 0
	var potato_cnt := 0
	var ch_d: Dictionary = sim.get("channels")
	var plt_d: Dictionary = sim.get("plants")
	for did_v in econ_dwcs:
		var ch_id := String(dwc_d[String(did_v)]["channel_id"])
		for pid_v in ch_d[ch_id]["site_plants"]:
			var pid := String(pid_v)
			if pid != "" and plt_d.has(pid):
				var ck := String(plt_d[pid]["crop_key"])
				if ck == "tomato":
					tomato_cnt += 1
				elif ck == "potato":
					potato_cnt += 1
	_assert(tomato_cnt == 2 and potato_cnt == 2, "Station 5 DWCs contain 2 Red Robin Tomato + 2 Norland Potato (got %d tomato, %d potato)" % [tomato_cnt, potato_cnt], failures)
	_assert(builder.get_node_or_null("Station5MarsCostBoard") != null, "Station 5 Giant Live 3D Overhead Mars Cost Board built", failures)

	# 3. Step 0 Welcome & Early Skip
	_assert(int(ctrl.get("current_step")) == 0 and String(ctrl.get("_active_modal")) == "welcome", "Starts on Step 0 Welcome modal", failures)
	ctrl.call("start_training")
	_assert(int(ctrl.get("current_step")) == 1, "start_training() advances to Step 1", failures)

	# 4. Strict Step 1: Must complete BOTH Harvest (1A) AND Steam Autoclave (1B)
	var h1: Dictionary = sim.call("harvest_rack_mature", life_rack_id)
	_assert(bool(h1.get("ok", false)) and int(h1.get("harvested_count", 0)) >= 14, "1A harvests 14 ripe lettuce heads", failures)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step1a_harvested")) and int(ctrl.get("current_step")) == 1, "Step 1 does NOT advance until Steam Autoclave (1B) is also started", failures)

	sim.call("load_autoclave_plugs", 14)
	var ac_res: Dictionary = sim.call("start_autoclave_cycle")
	_assert(bool(ac_res.get("ok", false)), "1B starts 121 C Steam Autoclave cycle", failures)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step1b_autoclaved")) and int(ctrl.get("current_step")) == 2, "Completing BOTH 1A + 1B advances cleanly to Step 2", failures)

	# 5. Strict Step 2: Fill+Pump (2A) -> Gypsum Fallout (2B) -> Flush+Refill (2C) -> Part A + Timer (2D) -> Part B (2E)
	sim.call("fill_reservoir_utility", mix_res_id, 18.0)
	sim.call("set_pump_on", mix_res_id, true)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step2a_filled_pump")) and int(ctrl.get("current_step")) == 2, "2A completes on >=15 L + Pump ON", failures)

	# Intentional precipitation (2B)
	sim.call("dose_reservoir_from_jug", mix_res_id, "part_a", 50.0)
	sim.call("dose_reservoir_from_jug", mix_res_id, "part_b", 50.0)
	ctrl.call("evaluate_progress")
	_assert(float(res_d[mix_res_id]["precipitate_g"]) > 0.05 and bool(ctrl.get("step2b_precipitated")) and int(ctrl.get("current_step")) == 2, "2B intentionally precipitates chalky gypsum (CaSO4)", failures)

	# Flush & refill (2C)
	sim.call("dump_reservoir", mix_res_id)
	sim.call("fill_reservoir_utility", mix_res_id, 18.0)
	sim.call("set_pump_on", mix_res_id, true)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step2c_flushed_refilled")) and int(ctrl.get("current_step")) == 2, "2C completes after flush + clean refill + pump ON", failures)

	# Clean Part A ONLY -> starts countdown timer, MUST NOT complete Step 2 on Part A alone!
	sim.call("dose_reservoir_from_jug", mix_res_id, "part_a", 50.0)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step2d_part_a_clean")) and bool(ctrl.get("mix_timer_active")), "2D completes on clean Part A and starts live mixing countdown", failures)
	_assert(not bool(ctrl.get("step2e_part_b_done")) and int(ctrl.get("current_step")) == 2, "Step 2 does NOT complete prematurely on Part A alone!", failures)

	# Finish mixing countdown -> add Part B cleanly with ZERO gypsum -> advances to Step 3!
	ctrl.call("tick_mix_timer", 20.0)
	_assert(bool(ctrl.get("mix_timer_ready")), "Mixing countdown reaches 00:00 and unlocks Part B", failures)
	sim.call("dose_reservoir_from_jug", mix_res_id, "part_b", 50.0)
	ctrl.call("evaluate_progress")
	_assert(float(res_d[mix_res_id]["precipitate_g"]) < 0.01 and bool(ctrl.get("step2e_part_b_done")) and int(ctrl.get("current_step")) == 3, "2E completes with zero gypsum after countdown & advances to Step 3", failures)

	# 6. Strict Step 3: Calibrate Probe (3A) -> Log Handheld Reading (3B) -> pH-Down to 5.8-6.2 (3C)
	sim.call("calibrate_handheld_probe")
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step3a_calibrated")) and int(ctrl.get("current_step")) == 3, "3A calibrates handheld probe (still Step 3)", failures)

	sim.call("record_handheld_reading", diag_res_id)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step3b_logged_reading")) and int(ctrl.get("current_step")) == 3, "3B logs calibrated handheld reading on Station 3 sump (still Step 3)", failures)

	var guard := 0
	while float(res_d[diag_res_id]["ph"]) > 6.10 and guard < 50:
		sim.call("dose_reservoir_from_jug", diag_res_id, "ph_down", 2.0)
		guard += 1
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step3c_ph_fixed")) and int(ctrl.get("current_step")) == 4, "3C fixes Fe-EDTA lockout pH <= 6.25 and advances to Step 4", failures)

	# 7. Strict Step 4: Must complete BOTH Drain Test Potato < 14 L (4A) AND Arm 4-Head Doser (4B)
	sim.call("drain_reservoir_water", sci_test_res_id, 5.5)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step4a_test_drained")) and int(ctrl.get("current_step")) == 4, "Step 4 does NOT complete prematurely on draining Test potato alone!", failures)

	sim.call("calibrate_inline_probes", sci_doser_res_id)
	sim.call("set_peristaltic_enabled", sci_doser_res_id, true)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step4b_doser_armed")) and int(ctrl.get("current_step")) == 5, "Arming Station 4 4-Head Peristaltic Doser completes Step 4 -> Step 5", failures)

	# 8. Station 5 Live 3D Overhead Mars Cost Board drops when an LED dimmer is lowered!
	var before_rep: Dictionary = ctrl.call("refresh_mars_cost_board")
	var cost_before := float(before_rep.get("total_usd_per_sol", before_rep.get("total_cost_sol", 0.0)))
	var board_before := float(builder.call("get_last_cost_board_total_sol"))
	_assert(cost_before > 500.0 and absf(cost_before - board_before) < 0.1, "Station 5 Overhead Mars Cost Board live burn = $%.0f/sol" % cost_before, failures)

	var first_led_id := String(econ_lights[0])
	lights_d[first_led_id]["dimmer_pct"] = 20.0
	var after_rep: Dictionary = ctrl.call("refresh_mars_cost_board")
	var cost_after := float(after_rep.get("total_usd_per_sol", after_rep.get("total_cost_sol", 0.0)))
	var board_after := float(builder.call("get_last_cost_board_total_sol"))
	_assert(cost_after < cost_before - 10.0 and absf(cost_after - board_after) < 0.1, "Dimming Station 5 LED visibly drops Mars Cost Board ($%.0f -> $%.0f/sol)" % [cost_before, cost_after], failures)

	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step5_cost_tested")), "Station 5 live cost-bay experiment automatically detected", failures)

	# Departure Briefing Desk opens Ship 4 Briefing with Board Ship 4 CTA
	var desk_inter := builder.get_node_or_null("ArcadiaBriefingDesk/BriefingDeskInteractable")
	_assert(desk_inter != null, "Departure Briefing Desk interactable present", failures)
	if desk_inter != null:
		desk_inter.call("interact")
	_assert(String(ctrl.get("_active_modal")) == "briefing", "Clicking Briefing Desk opens Ship 4 Deployment Briefing modal", failures)

	scene_root.queue_free()
	await process_frame
	_finish(failures)


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if cond:
		print("  OK: " + msg)
	else:
		failures.append(msg)


func _finish(failures: Array[String]) -> void:
	if failures.is_empty():
		print("PASS: all TIST CEA Training Bay tutorial verification checks succeeded.")
		quit(0)
	else:
		for f in failures:
			push_error("FAIL: " + f)
		quit(1)
