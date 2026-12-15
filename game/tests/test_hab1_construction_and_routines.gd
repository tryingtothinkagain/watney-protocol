extends SceneTree
## Verifies Stage 3 Rough:
##  1. Block 2 (H4-H6) Wave 2 Construction Site geometry, 18.80 m North Street clearance,
##     untouched MarsTrailheadSignpost, relocated SEV-1/Utility Cart, and pure O(1)
##     deterministic progression across Phases 0 -> 1 -> 2 -> 3 -> 4 (Sols 1, 80, 200, 500, 680).
##  2. Hab 1 floating T-pose crew (Nadya, Cal, Mateo, Dr. Samira) seeded-random daily schedules
##     with wake jitter, STRICT >= 2 player Cards social rule across 50 sols, gym max-2 cap,
##     and constant ~1.25 m/real-second walking speed even when MarsClock runs at 60x Sky Watch!

const Wave2Ctrl := preload("res://scripts/site/wave2_construction_controller.gd")
const CrewRoutines := preload("res://scripts/site/hab1_crew_routines.gd")

var _failures: int = 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	print("=== TEST: Hab 1 Crew Routines & Wave 2 (H4-H6) Construction ===")

	var main_scene: PackedScene = load("res://scenes/main.tscn")
	_assert(main_scene != null, "Loaded res://scenes/main.tscn")
	var main_inst: Node = main_scene.instantiate()
	root.add_child(main_inst)
	await process_frame
	await process_frame

	var infra_root: Node3D = main_inst.find_child("MarsSurfaceInfrastructure", true, false) as Node3D
	_assert(infra_root != null, "Found MarsSurfaceInfrastructure root")
	var wave2: Wave2Ctrl = infra_root.find_child("Wave2ConstructionSite", true, false) as Wave2Ctrl
	_assert(wave2 != null, "Found Wave2ConstructionSite controller")
	var crew: CrewRoutines = infra_root.find_child("Hab1CrewRoutines", true, false) as CrewRoutines
	_assert(crew != null, "Found Hab1CrewRoutines controller")
	var mars_clock: Node = main_inst.find_child("MarsClock", true, false)
	_assert(mars_clock != null, "Found MarsClock node")

	if wave2 == null or crew == null or mars_clock == null:
		quit(1)
		return

	# ------------------------------------------------------------------
	# 1. GEOMETRY, CLEARANCES & UNTOUCHED SIGNPOST
	# ------------------------------------------------------------------
	print("\n[1/5] Checking Block 2 geometry, North Street clearance, signpost & vehicle parking...")
	var h4_node: Node3D = wave2.get_node_or_null("Wave2_H4") as Node3D
	var h5_node: Node3D = wave2.get_node_or_null("Wave2_H5") as Node3D
	var h6_node: Node3D = wave2.get_node_or_null("Wave2_H6") as Node3D
	_assert(h4_node != null and h5_node != null and h6_node != null, "H4, H5, H6 site roots present")
	_assert(absf(h4_node.position.x - (-30.0)) < 0.05 and absf(h4_node.position.z - 30.0) < 0.05, "H4 centered at (-30.0, +30.0)")
	_assert(absf(h5_node.position.x - 0.0) < 0.05 and absf(h5_node.position.z - 30.0) < 0.05, "H5 centered at (0.0, +30.0)")
	_assert(absf(h6_node.position.x - 30.0) < 0.05 and absf(h6_node.position.z - 30.0) < 0.05, "H6 centered at (+30.0, +30.0)")

	var street_clearance: float = (Wave2Ctrl.BLOCK2_CENTER_Z - Wave2Ctrl.BLOCK2_HALF_D) - Wave2Ctrl.BLOCK1_NORTH_WALL_Z
	_assert(absf(street_clearance - 18.80) < 0.01, "North Street wall-to-wall clearance = %.2f m (expected 18.80 m)" % street_clearance)

	var signpost: Node3D = infra_root.get_node_or_null("MarsTrailheadSignpost") as Node3D
	_assert(signpost != null, "MarsTrailheadSignpost present")
	if signpost != null:
		_assert(absf(signpost.global_position.x - 4.2) < 0.05 and absf(signpost.global_position.z - 15.2) < 0.05,
			"MarsTrailheadSignpost UNTOUCHED at (%.2f, %.2f)" % [signpost.global_position.x, signpost.global_position.z])

	var rover: Node3D = infra_root.get_node_or_null("Pressurized_Rover_SEV1") as Node3D
	var cart: Node3D = infra_root.get_node_or_null("Utility_Cart_Sample_Trailer") as Node3D
	var stowed_gantry: Node3D = infra_root.get_node_or_null("Stowed_Lavacrete_3D_Gantry") as Node3D
	_assert(rover != null and absf(rover.position.x - (-17.5)) < 0.05 and absf(rover.position.z - 16.0) < 0.05,
		"SEV-1 parked at (-17.5, +16.0)")
	_assert(rover != null and rover.get_node_or_null("MOB_SEV_01_Model") != null,
		"SEV-1 loaded Stage 3 GLB (MOB_SEV_01_Model)")
	_assert(cart != null and absf(cart.position.x - 15.5) < 0.05 and absf(cart.position.z - 16.0) < 0.05,
		"Utility Cart parked at (+15.5, +16.0)")
	_assert(cart != null and cart.get_node_or_null("MOB_CRT_01_Model") != null,
		"Utility Cart loaded Stage 3 GLB (MOB_CRT_01_Model)")
	_assert(stowed_gantry != null and stowed_gantry.get_node_or_null("CON_PRT_01_StowedModel") != null,
		"Stowed rail-less Crawler Gantry loaded Stage 3 GLB at (%.1f, %.1f)" % [
			stowed_gantry.position.x if stowed_gantry != null else 0.0,
			stowed_gantry.position.z if stowed_gantry != null else 0.0
		])

	# ------------------------------------------------------------------
	# 2. WAVE 2 CONSTRUCTION PHASES 0 -> 1 -> 2 -> 3 -> 4
	# ------------------------------------------------------------------
	print("\n[2/5] Verifying O(1) ConstructionSim Phases 0 -> 4 (Sols 1, 80, 200, 500, 680)...")
	# Attach temporary NOC + Countdown Label3Ds to verify live group telemetry push
	var mock_noc := Label3D.new()
	mock_noc.add_to_group("h1_noc_status_board")
	main_inst.add_child(mock_noc)
	var mock_cd := Label3D.new()
	mock_cd.add_to_group("h1_countdown_board")
	main_inst.add_child(mock_cd)

	# Sol 1 -> Phase 0
	wave2.set_sol_override(1.0)
	_assert(int(wave2.last_state["phase"]) == 0, "Sol 1 -> Phase 0 (%s)" % str(wave2.last_state["phase_name"]))
	_assert((h4_node.get_node("LavacreteWalls") as Node3D).visible == false, "Sol 1: H4 walls not yet started")
	_assert((wave2.get_node("CON_EXC_01_ActiveExcavator") as Node3D).visible == true, "Sol 1: Excavator active on site")

	# Sol 80 -> Phase 1 (Rail-less Crawler Gantry active w/ MicrowaveSinter_Head!)
	wave2.set_sol_override(80.0)
	_assert(int(wave2.last_state["phase"]) == 1, "Sol 80 -> Phase 1 (%s)" % str(wave2.last_state["phase_name"]))
	_assert((h4_node.get_node("SinteredSlab") as Node3D).visible == true, "Sol 80: H4 sintered foundation slab visible")
	_assert((wave2.get_node("CON_SINT_01_MicrowaveSinterer") as Node3D).visible == true, "Sol 80: Microwave sinterer active")
	var active_gantry: Node3D = wave2.get_node("CON_PRT_01_LavacreteGantry") as Node3D
	var p1_sinter_head: Node3D = active_gantry.find_child("MicrowaveSinter_Head", true, false) as Node3D
	var p1_print_head: Node3D = active_gantry.find_child("PrintNozzle_Head", true, false) as Node3D
	_assert(active_gantry.visible == true and p1_sinter_head != null and p1_sinter_head.visible == true and p1_print_head != null and p1_print_head.visible == false,
		"Sol 80: Rail-less Crawler Gantry active with MicrowaveSinter_Head ON & PrintNozzle_Head OFF")
	_assert(stowed_gantry == null or stowed_gantry.visible == false, "Sol 80: Stowed yard gantry hidden while deployed in Phase 1")

	# Sol 200 -> Phase 2 (H4 printing ~79% tall, embedded titanium airlock + bucks visible BEFORE full height)
	wave2.set_sol_override(200.0)
	_assert(int(wave2.last_state["phase"]) == 2, "Sol 200 -> Phase 2 (%s)" % str(wave2.last_state["phase_name"]))
	var h4_airlocks: Array = wave2.last_state["hab_airlock_placed"]
	var h4_walls_h: Array = wave2.last_state["hab_wall_heights"]
	_assert(bool(h4_airlocks[0]) == true, "Sol 200: H4 titanium airlock & door bucks embedded during Phase 2")
	_assert((h4_node.get_node("PrePlacedAirlockAndBucks") as Node3D).visible == true, "Sol 200: H4 embedded airlock visual visible")
	_assert(float(h4_walls_h[0]) > 2.0 and float(h4_walls_h[0]) < 3.40, "Sol 200: H4 wall height growing continuously (%.2f m)" % float(h4_walls_h[0]))
	_assert(active_gantry.visible == true and p1_print_head != null and p1_print_head.visible == true and p1_sinter_head != null and p1_sinter_head.visible == false,
		"Sol 200: Rail-less Crawler Gantry printing with PrintNozzle_Head ON & MicrowaveSinter_Head OFF")
	_assert(stowed_gantry == null or stowed_gantry.visible == false, "Sol 200: Stowed yard gantry hidden while deployed in Phase 2")
	_assert((wave2.get_node("CON_HAUL_01_RegolithHauler") as Node3D).visible == true, "Sol 200: Autonomous Regolith Hauler active")
	_assert(mock_noc.text.contains("PHASE 2") and mock_cd.text.contains("SHIP 5"), "Live NOC & Countdown telemetry boards updated")

	# Sol 500 -> Phase 3 (Roof panel hoisting via 0.38 g Truss Jib Crane)
	wave2.set_sol_override(500.0)
	_assert(int(wave2.last_state["phase"]) == 3, "Sol 500 -> Phase 3 (%s)" % str(wave2.last_state["phase_name"]))
	var rp500: Array = wave2.last_state["hab_roof_panels"]
	var installed500: int = int(rp500[0]) + int(rp500[1]) + int(rp500[2])
	_assert(int(rp500[0]) == 12 and installed500 > 12 and installed500 < 36,
		"Sol 500: Roof panels installing sequentially (H4=%d, H5=%d, H6=%d)" % [int(rp500[0]), int(rp500[1]), int(rp500[2])])
	_assert((wave2.get_node("CON_ROOF_01_TrussJibCrane") as Node3D).visible == true, "Sol 500: Truss Jib Crane hoisting roof panels")

	# Sol 680 -> Phase 4 (Completed & Pressurized Standby)
	wave2.set_sol_override(680.0)
	_assert(int(wave2.last_state["phase"]) == 4, "Sol 680 -> Phase 4 (%s)" % str(wave2.last_state["phase_name"]))
	var rp680: Array = wave2.last_state["hab_roof_panels"]
	_assert(int(rp680[0]) == 12 and int(rp680[1]) == 12 and int(rp680[2]) == 12, "Sol 680: All 36/36 vaulted roof panels installed")
	_assert((h6_node.get_node("StandbyGreenBeacon") as Node3D).visible == true, "Sol 680: Glowing green pressurized standby beacon ON")
	_assert((wave2.get_node("Phase4_HVDC_Glycol_Conduits") as Node3D).visible == true, "Sol 680: Phase 4 HVDC/glycol conduits connected")

	# Reset debug override back to live MarsClock
	wave2.set_sol_override(-1.0)
	mock_noc.queue_free()
	mock_cd.queue_free()

	# ------------------------------------------------------------------
	# 3. FLOATING T-POSE HAB 1 CREW SPAWN & WAKE JITTER
	# ------------------------------------------------------------------
	print("\n[3/5] Checking 4 floating T-pose Hab 1 crew & seeded-random wake jitter...")
	var expected_ids: Array[String] = ["nadya", "cal", "mateo", "samira"]
	for cid in expected_ids:
		var n: Node3D = crew.get_crew_node(cid)
		_assert(n != null, "Spawned T-pose placeholder for %s" % cid)
		if n != null:
			_assert(n.position.x > -42.0 and n.position.x < -18.0,
				"%s positioned inside Hab 1 (x=%.2f, y=%.2f, z=%.2f)" % [cid, n.position.x, n.position.y, n.position.z])
			var lbl: Label3D = n.get_node_or_null("StatusLabel") as Label3D
			_assert(lbl != null and not lbl.text.is_empty(), "%s has overhead billboard Label3D ('%s')" % [cid, lbl.text.replace("\n", " | ")])

	# Verify daily wake jitter varies across sols and stays within +/-18 min
	var nadya_wakes: Array[float] = []
	for s in range(1, 11):
		var sc: Dictionary = CrewRoutines.build_sol_schedule(s)
		var wm: Dictionary = sc["wake_mins"] as Dictionary
		var nw: float = float(wm["nadya"])
		nadya_wakes.append(nw)
		_assert(absf(nw - 325.0) <= 18.01, "Sol %d Nadya wake %.1f within +/-18 min of 05:25" % [s, nw])
	var min_w: float = nadya_wakes.min()
	var max_w: float = nadya_wakes.max()
	_assert((max_w - min_w) > 5.0, "Wake jitter varies across sols 1..10 (spread=%.1f min)" % (max_w - min_w))

	# ------------------------------------------------------------------
	# 4. STRICT >= 2 PLAYER CARDS RULE & GYM <= 2 CAP OVER 50 SOLS
	# ------------------------------------------------------------------
	print("\n[4/5] Simulating 50 sols to verify STRICT Cards != 1 social rule & Gym <= 2 cap...")
	var solo_cards_violations: int = 0
	var multi_cards_nights: int = 0
	var gym_cap_violations: int = 0
	var gym_active_nights: int = 0
	for s in range(1, 51):
		var rec: Dictionary = CrewRoutines.get_evening_rec_summary(s)
		var c_cnt: int = int(rec["cards_participants"])
		var g_cnt: int = int(rec["gym_participants"])
		if c_cnt == 1:
			solo_cards_violations += 1
		elif c_cnt >= 2:
			multi_cards_nights += 1
		if g_cnt > 2:
			gym_cap_violations += 1
		if g_cnt >= 1:
			gym_active_nights += 1

	_assert(solo_cards_violations == 0, "50-sol Cards invariant: 0 solo-cards violations (cards_participants != 1 ALWAYS)")
	_assert(multi_cards_nights >= 3, "50-sol Cards activity: %d multi-player (>=2) Cards nights occurred" % multi_cards_nights)
	_assert(gym_cap_violations == 0, "50-sol Gym invariant: 0 gym >2 capacity violations (%d active gym nights)" % gym_active_nights)

	# ------------------------------------------------------------------
	# 5. CONSTANT ~1.25 m/REAL-SECOND WALKING SPEED AT 60x SKY WATCH
	# ------------------------------------------------------------------
	print("\n[5/5] Verifying constant ~1.25 m/real-second traversal speed under 60x Sky Watch...")
	var orig_scale: float = float(mars_clock.get("time_scale_min_per_sec"))
	mars_clock.set("time_scale_min_per_sec", 3.3 * 60.0) # 60x Sky Watch (198.0 in-game min/real-sec!)
	mars_clock.call("set_time", 1, 540.0) # Sol 1 09:00 (Nadya scheduled at bsmt_noc_2!)
	crew._snap_all_to_current_time()

	# Place Nadya upstairs at her berth while her active Shift 1 target is downstairs at bsmt_noc_2 (~19 m path!)
	crew.force_crew_walk_test("nadya", "berth_nadya", "bsmt_noc_2")
	var nadya_node: Node3D = crew.get_crew_node("nadya")
	var total_dist_m: float = 0.0
	var steps: int = 30
	var dt_real: float = 1.0 / 30.0 # 1.0 total real second; at 60x -> 6.6 in-game min/step (< 45 min snap threshold)
	for _k in range(steps):
		var prev_p: Vector3 = nadya_node.position
		var cur_min: float = float(mars_clock.get("minutes_in_sol")) + float(mars_clock.get("time_scale_min_per_sec")) * dt_real
		mars_clock.call("set_time", 1, cur_min)
		crew.step_real(dt_real)
		total_dist_m += nadya_node.position.distance_to(prev_p)

	mars_clock.set("time_scale_min_per_sec", orig_scale)
	print("  Measured 60x traversal over 1.0 real-second: %.3f m (target 1.250 m/s)" % total_dist_m)
	_assert(total_dist_m >= 1.10 and total_dist_m <= 1.40,
		"Nadya speed at 60x Sky Watch = %.3f m/real-s (strictly constant ~1.25 m/s, NOT 60x!)" % total_dist_m)

	# Verify discrete bunk skip (+1 Sol) snaps cleanly directly to scheduled station
	mars_clock.call("set_time", 2, 120.0) # Sol 2 02:00 (everyone sleeping in berths!)
	crew.step_real(dt_real)
	var berth_pos: Vector3 = crew._waypoints["berth_nadya"] as Vector3
	_assert(nadya_node.position.distance_to(berth_pos) < 0.05,
		"Discrete +1 Sol time jump snapped Nadya cleanly to her berth (dist=%.3f m)" % nadya_node.position.distance_to(berth_pos))

	print("\n=== SUMMARY: %d failure(s) ===" % _failures)
	quit(0 if _failures == 0 else 1)
