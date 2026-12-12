extends SceneTree
## Headless verification for the Earth TIST CEA Pre-Deployment Tutorial (earth_tutorial.tscn):
## verifies greenhouse geometry & colliders, Dr. Harlan Reeves NPC, Arcadia Briefing Desk,
## all 5 live HydroSim showcase stations, early Step 0 skip option, and full Steps 1->5 advancement.

const EARTH_SCENE_PATH := "res://scenes/earth_tutorial.tscn"


func _initialize() -> void:
	call_deferred("_run_suite")


func _run_suite() -> void:
	var failures: Array[String] = []
	print("=== Earth TIST Pre-Deployment Tutorial Verification ===")

	var packed: PackedScene = load(EARTH_SCENE_PATH) as PackedScene
	_assert(packed != null, "Loaded res://scenes/earth_tutorial.tscn cleanly", failures)
	if packed == null:
		_finish(failures)
		return

	var scene_root: Node3D = packed.instantiate() as Node3D
	_assert(scene_root != null, "Instantiated EarthTutorialRoot", failures)
	root.add_child(scene_root)

	# Allow call_deferred initialization on WalkPlayer, HydroLabManager & EarthTutorialController to run
	await process_frame
	await process_frame

	var builder := scene_root.get_node_or_null("EarthLabBuilder") as Node3D
	var hydro_mgr := scene_root.get_node_or_null("HydroLabManager") as Node3D
	var player := scene_root.get_node_or_null("WalkPlayer") as CharacterBody3D
	var ctrl := scene_root.get_node_or_null("EarthTutorialController")

	_assert(builder != null, "EarthLabBuilder node present", failures)
	_assert(hydro_mgr != null, "HydroLabManager node present", failures)
	_assert(player != null, "WalkPlayer node present", failures)
	_assert(ctrl != null, "EarthTutorialController node present", failures)

	if builder == null or hydro_mgr == null or player == null or ctrl == null:
		_finish(failures)
		return

	# 1. Greenhouse architecture, Earth sky & Layer-1 colliders
	var we := builder.get_node_or_null("EarthEnvironment/WorldEnvironment") as WorldEnvironment
	var sun := builder.get_node_or_null("EarthEnvironment/TexasSun") as DirectionalLight3D
	_assert(we != null and we.environment != null and we.environment.sky != null, "Blue Earth ProceduralSky WorldEnvironment built", failures)
	_assert(sun != null and sun.shadow_enabled, "TexasSun DirectionalLight3D with crisp shadows built", failures)
	_assert(builder.get_node_or_null("ExteriorTexasVista/LiveOakCanopies") != null, "Batched Texas Live Oak grove built", failures)
	_assert(builder.get_node_or_null("OverheadFixtures/TistOverheadBanner") != null, "TIST overhead signage banner built", failures)

	var floor_col := builder.get_node_or_null("GreenhouseShell/FloorCollider") as StaticBody3D
	_assert(floor_col != null and floor_col.collision_layer == 1, "Concrete floor slab StaticBody3D on Layer 1", failures)
	for wall_name in ["NorthWallCollider", "SouthWallCollider", "WestWallCollider", "EastWallCollider"]:
		var wc := builder.get_node_or_null("GreenhouseShell/" + wall_name) as StaticBody3D
		_assert(wc != null and wc.collision_layer == 1, "%s solid Layer-1 perimeter wall present" % wall_name, failures)

	# 2. Dr. Harlan Reeves NPC & Arcadia Briefing Desk
	var harlan := builder.get_node_or_null("DrHarlanReeves") as Node3D
	var harlan_inter := builder.get_node_or_null("DrHarlanReeves/HarlanInteractable") as StaticBody3D
	_assert(harlan != null and harlan.position.distance_to(Vector3(-2.0, 0.0, 1.5)) < 0.05, "Dr. Harlan Reeves standing at (-2.0, 0.0, 1.5)", failures)
	_assert(harlan_inter != null and (harlan_inter.collision_layer & 2) != 0, "Dr. Harlan Reeves clickable on Layer 2/3", failures)
	_assert(harlan.find_child("PhBufferCard", true, false) != null, "Dr. Harlan Reeves has breast-pocket laminated pH-buffer card", failures)
	_assert(harlan.find_child("TistCoffeeMug", true, false) != null, "Dr. Harlan Reeves holds chipped ceramic TIST coffee mug", failures)
	if harlan_inter != null and harlan_inter.has_method("get_prompt"):
		var hp := String(harlan_inter.call("get_prompt"))
		_assert(hp.find("Harlan Reeves") >= 0, "Dr. Harlan Reeves hover prompt matches (%s)" % hp, failures)

	var desk := builder.get_node_or_null("ArcadiaBriefingDesk") as Node3D
	var desk_inter := builder.get_node_or_null("ArcadiaBriefingDesk/BriefingDeskInteractable") as StaticBody3D
	_assert(desk != null and desk_inter != null and (desk_inter.collision_layer & 2) != 0, "Station 5 Arcadia Briefing Desk present & clickable", failures)

	# 3. Player spawn & relocated Earth floor stations
	_assert(player.global_position.distance_to(Vector3(0.0, 0.12, 4.8)) < 0.08, "WalkPlayer spawned cleanly at Earth entrance (0.0, 0.12, 4.8), got %s" % str(player.global_position), failures)
	var sink := hydro_mgr.get_node_or_null("LabUtilitySink") as Node3D
	var bench := hydro_mgr.get_node_or_null("AgronomistPrepBench") as Node3D
	var auto_node := hydro_mgr.get_node_or_null("LabSteamAutoclave") as Node3D
	_assert(sink != null and absf(sink.position.y) < 0.02, "LabUtilitySink seated on Earth floor y=0.0", failures)
	_assert(bench != null and absf(bench.position.y) < 0.02, "AgronomistPrepBench seated on Earth floor y=0.0", failures)
	_assert(auto_node != null and absf(auto_node.position.y) < 0.02, "LabSteamAutoclave seated on Earth floor y=0.0", failures)

	# 4. Step 0 Welcome & immediate Skip to Mars availability
	_assert(int(ctrl.get("current_step")) == 0, "Starts on Step 0 (Welcome & Early Skip)", failures)
	_assert(String(ctrl.get("_active_modal")) == "welcome", "Welcome modal opens immediately on spawn", failures)
	var btn_row := ctrl.get("_modal_btn_row") as HBoxContainer
	var has_begin_btn := false
	var has_skip_btn := false
	if btn_row != null:
		for c in btn_row.get_children():
			if c is Button:
				var bt := (c as Button).text
				if bt.find("Begin Hands-On Training") >= 0:
					has_begin_btn = true
				if bt.find("Skip Tutorial") >= 0 and bt.find("Mars") >= 0:
					has_skip_btn = true
	_assert(has_begin_btn, "Step 0 Welcome offers 'Begin Hands-On Training'", failures)
	_assert(has_skip_btn, "Step 0 Welcome immediately offers 'Skip Tutorial -> Mars (Sol 1)'", failures)

	# 5. Live 5-Station Seeding & Step 1 -> Step 5 Advancement Triggers
	var sim: Object = hydro_mgr.get("sim")
	var sids: Dictionary = ctrl.get("station_ids")
	_assert(sim != null and not sids.is_empty(), "HydroSim seeded all Earth tutorial showcase stations", failures)

	var life_rack_id := String(sids.get("lifecycle_rack_id", ""))
	var mix_rack_id := String(sids.get("mix_rack_id", ""))
	var starter_tray_id := String(sids.get("starter_tray_id", ""))
	var diag_res_id := String(sids.get("diag_res_id", ""))
	var diag_pot_res_id := String(sids.get("diag_potato_res_id", ""))
	var tom_dwc_id := String(sids.get("tomato_dwc_id", ""))

	# Begin Hands-On Training: 0 -> 1
	ctrl.call("start_training")
	_assert(int(ctrl.get("current_step")) == 1, "start_training() advances to Step 1 (Lifecycle & Harvest)", failures)

	# Step 1 trigger: Harvest mature Day-28 lettuce from Station 1 Lifecycle Rack
	var h1: Dictionary = sim.call("harvest_rack_mature", life_rack_id)
	_assert(bool(h1.get("ok", false)) and int(h1.get("harvested_count", 0)) >= 14, "Station 1 harvests 14 ripe Day-28 butterhead heads (got %d)" % int(h1.get("harvested_count", 0)), failures)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step1_done")) and int(ctrl.get("current_step")) == 2, "Harvesting Station 1 completes Step 1 and advances to Step 2", failures)

	# Step 2 trigger: Transplant ready seedlings from Starter Tray into Station 2 Mixing Rack
	var tr2: Dictionary = sim.call("transplant_rack_from_bath", mix_rack_id, starter_tray_id)
	_assert(bool(tr2.get("ok", false)) and int(tr2.get("transplanted", 0)) > 0, "Station 2 transplants rooted seedlings from Starter Tray (%d moved)" % int(tr2.get("transplanted", 0)), failures)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step2_transplant_done")) and int(ctrl.get("current_step")) == 3, "Transplanting Station 2 completes Step 2 and advances to Step 3", failures)

	# Step 3 trigger: Scientific Method — verify sabotage & fix Potato DWC + Calibrated pH Rack
	var res_dict: Dictionary = sim.get("reservoirs")
	var probe_dict: Dictionary = sim.get("handheld_probe")
	_assert(float(probe_dict.get("ph_drift", 0.0)) < -0.5, "Station 3 handheld probe starts meaningfully drifted (%.2f)" % float(probe_dict.get("ph_drift", 0.0)), failures)
	_assert(float(res_dict[diag_res_id]["ph"]) > 7.0, "Station 3 sick lettuce true pH > 7.0 (%.2f)" % float(res_dict[diag_res_id]["ph"]), failures)
	_assert(float(res_dict[diag_pot_res_id]["water_l"]) > 17.0, "Station 3 potato DWC starts overfilled above 14 L rim (%.1f L)" % float(res_dict[diag_pot_res_id]["water_l"]), failures)

	sim.call("drain_reservoir_water", diag_pot_res_id, 5.0)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step3_potato_fixed")) and int(ctrl.get("current_step")) == 4, "Draining potato DWC below 14 L completes Step 3 and advances to Step 4", failures)

	# Bonus verification: calibrating probe + lowering diag_rack pH < 6.5 unlocks dual diagnostic bonus
	sim.call("calibrate_handheld_probe")
	var guard := 0
	while float(res_dict[diag_res_id]["ph"]) >= 6.4 and guard < 40:
		sim.call("dose_reservoir_from_jug", diag_res_id, "ph_down", 2.0)
		guard += 1
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step3_rack_fixed")), "Calibrating probe & fixing sick lettuce pH < 6.5 triggers Step 3 dual-fix bonus", failures)

	# Step 4 trigger: Pick Flush 1 of Red Robin Dwarf Tomato (bush stays alive for Flush 2!)
	var h4: Dictionary = sim.call("harvest_dwc_unit", tom_dwc_id)
	_assert(bool(h4.get("ok", false)) and float(h4.get("total_fresh_g", 0.0)) > 50.0, "Station 4 picks ripe Flush 1 Red Robin cherry tomatoes (%.1f g)" % float(h4.get("total_fresh_g", 0.0)), failures)
	ctrl.call("evaluate_progress")
	_assert(bool(ctrl.get("step4_tomato_picked")) and int(ctrl.get("current_step")) == 5, "Picking Flush 1 Tomato completes Step 4 and advances to Step 5 (Arcadia Briefing)", failures)

	# Step 5 trigger: Click Briefing Desk -> opens Arcadia Mission Briefing with Board Ship 4 CTA
	desk_inter.call("interact")
	_assert(String(ctrl.get("_active_modal")) == "briefing", "Clicking Station 5 Briefing Desk opens Arcadia Planitia Briefing modal", failures)
	var has_board_btn := false
	if btn_row != null:
		for c in btn_row.get_children():
			if c is Button and (c as Button).text.find("Board Ship 4") >= 0:
				has_board_btn = true
	_assert(has_board_btn, "Arcadia Briefing modal exposes 'Board Ship 4 -> Deploy to Mars (Sol 1)' button", failures)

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
		print("PASS: all Earth TIST Pre-Deployment Tutorial verification checks succeeded.")
		quit(0)
	else:
		for f in failures:
			push_error("FAIL: " + f)
		quit(1)
