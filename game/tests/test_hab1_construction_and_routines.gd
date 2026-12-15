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

	# Sol 680 -> Phase 4 (Completed & Pressurized Standby + Finish Grading)
	wave2.set_sol_override(680.0)
	_assert(int(wave2.last_state["phase"]) == 4, "Sol 680 -> Phase 4 (%s)" % str(wave2.last_state["phase_name"]))
	var rp680: Array = wave2.last_state["hab_roof_panels"]
	_assert(int(rp680[0]) == 12 and int(rp680[1]) == 12 and int(rp680[2]) == 12, "Sol 680: All 36/36 vaulted roof panels installed")
	_assert((h6_node.get_node("StandbyGreenBeacon") as Node3D).visible == true, "Sol 680: Glowing green pressurized standby beacon ON")
	_assert((wave2.get_node("Phase4_HVDC_Glycol_Conduits") as Node3D).visible == true, "Sol 680: Phase 4 HVDC/glycol conduits connected")

	# ------------------------------------------------------------------
	# 2B. CHOREOGRAPHED MULTI-VEHICLE ROUTINES (ITEM 5 VERIFICATION)
	# ------------------------------------------------------------------
	print("\n[2B/5] Verifying choreographed multi-vehicle routines (IPEx pair, Hauler, Gantry, LSMS Crane)...")
	var static_exc: Node3D = infra_root.get_node_or_null("Autonomous_Regolith_Excavator") as Node3D
	var exc_a_node: Node3D = wave2.get_node_or_null("CON_EXC_01A_GradingExcavator") as Node3D
	var exc_b_node: Node3D = wave2.get_node_or_null("CON_EXC_01_ActiveExcavator") as Node3D
	var sinter_glow: Node3D = wave2.get_node_or_null("MicrowaveSinterGlowPatch") as Node3D
	var hop_wheel: Node3D = active_gantry.find_child("Hopper_SupportWheel_Roll", true, false) as Node3D
	_assert(exc_a_node != null and exc_b_node != null, "Redundant IPEx excavator pair (CON-EXC-01A & CON-EXC-01B) present")

	# Phase 1: Unit A LANCE grading ON + Unit B rotary dig + Gantry boustrophedon sintering w/ glow & rolling wheel
	wave2.set_sol_override(80.0)
	var ms80: Dictionary = wave2.last_machinery_state
	_assert(bool((ms80["exc_a"] as Dictionary)["visible"]) and bool((ms80["exc_b"] as Dictionary)["visible"]) and (static_exc == null or not static_exc.visible),
		"Phase 1: Strictly 2 IPEx excavators visible on Mars (dynamic Unit A + Unit B active, static H1 unit hidden)")
	_assert(bool((ms80["exc_a"] as Dictionary)["lance_visible"]) == true, "Phase 1: Unit A equips LANCE leveling blade for perimeter spoil grading")
	_assert(sinter_glow != null and sinter_glow.visible == true, "Phase 1: MicrowaveSinterGlowPatch active beneath waveguide horn")
	var hop_rot_1: float = hop_wheel.rotation.z if hop_wheel != null else 0.0
	wave2.set_sol_override(80.0 + 0.002)
	var hop_rot_2: float = hop_wheel.rotation.z if hop_wheel != null else 0.0
	_assert(absf(hop_rot_2 - hop_rot_1) > 0.1, "Phase 1: Hopper_SupportWheel_Roll rotates smoothly with GantryBridge_X (delta=%.2f rad)" % absf(hop_rot_2 - hop_rot_1))

	# Phase 2: Synchronized alternating tandem loading + high-pour (-68 deg) + skip fill rise + curved yaw + 52 deg dump!
	# HAUL_CYCLE_FREQ = 240.0 -> cycle_idx = floor(sol * 240). Even cycle = 200.0 (idx 48000), Odd cycle = 200.0 + 1/240 (idx 48001)!
	var cyc_len_sol: float = 1.0 / Wave2Ctrl.HAUL_CYCLE_FREQ
	var even_base_sol: float = 200.0 # floor(200 * 240) = 48000 (even -> Unit A loads!)
	var odd_base_sol: float = 200.0 + cyc_len_sol # 48001 (odd -> Unit B loads!)

	# Check WAIT_LOAD / HIGH_POUR on even cycle (Unit A high-pours at -68 deg while Hauler skip fills 0 -> 1)
	wave2.set_sol_override(even_base_sol + 0.06 * cyc_len_sol)
	var fill_start: float = float((wave2.last_machinery_state["hauler"] as Dictionary)["fill_frac"])
	wave2.set_sol_override(even_base_sol + 0.14 * cyc_len_sol)
	var ms_pour_even: Dictionary = wave2.last_machinery_state
	var fill_mid: float = float((ms_pour_even["hauler"] as Dictionary)["fill_frac"])
	var exc_a_arm_even: float = float((ms_pour_even["exc_a"] as Dictionary)["front_arm_deg"])
	var sep_even: float = ((ms_pour_even["exc_a"] as Dictionary)["pos"] as Vector3).distance_to((ms_pour_even["exc_b"] as Dictionary)["pos"] as Vector3)
	_assert(str((ms_pour_even["hauler"] as Dictionary)["state"]) == "WAIT_LOAD" and fill_mid > fill_start + 0.35,
		"Phase 2 (even cycle): Hauler WAIT_LOAD fills smoothly during high-pour (%.2f -> %.2f)" % [fill_start, fill_mid])
	_assert(absf(exc_a_arm_even - (-68.0)) < 0.5 and bool((ms_pour_even["exc_a"] as Dictionary)["pouring"]),
		"Phase 2 (even cycle): Unit A reaches exact -68.0 deg high-pour & pours into skip (arm=%.1f deg)" % exc_a_arm_even)
	_assert(sep_even > 4.0, "Phase 2: Unit A & Unit B stay cleanly separated (dist=%.2f m)" % sep_even)

	# Check odd cycle alternates cleanly to Unit B high-pour!
	wave2.set_sol_override(odd_base_sol + 0.14 * cyc_len_sol)
	var ms_pour_odd: Dictionary = wave2.last_machinery_state
	var exc_b_arm_odd: float = float((ms_pour_odd["exc_b"] as Dictionary)["front_arm_deg"])
	_assert(absf(exc_b_arm_odd - (-68.0)) < 0.5 and bool((ms_pour_odd["exc_b"] as Dictionary)["pouring"]),
		"Phase 2 (odd cycle): Alternating tandem loader swaps cleanly to Unit B high-pour (arm=%.1f deg)" % exc_b_arm_odd)

	# Check Hauler HAUL_LOADED curved yaw + DUMP_52DEG
	var haul_yaws: Array[float] = []
	for k in range(5):
		wave2.set_sol_override(even_base_sol + (0.28 + float(k) * 0.06) * cyc_len_sol)
		haul_yaws.append(float((wave2.last_machinery_state["hauler"] as Dictionary)["yaw"]))
	var max_yaw_jump: float = 0.0
	for k in range(1, haul_yaws.size()):
		max_yaw_jump = maxf(max_yaw_jump, absf(fposmod(haul_yaws[k] - haul_yaws[k - 1] + PI, TAU) - PI))
	_assert(max_yaw_jump < 1.2, "Phase 2: Hauler HAUL_LOADED uses smooth curved steering (max step=%.2f rad)" % max_yaw_jump)

	wave2.set_sol_override(even_base_sol + 0.665 * cyc_len_sol)
	var ms_dump: Dictionary = wave2.last_machinery_state
	var dump_deg_p2: float = float((ms_dump["hauler"] as Dictionary)["dump_deg"])
	_assert(str((ms_dump["hauler"] as Dictionary)["state"]) == "DUMP_52DEG" and dump_deg_p2 > 45.0,
		"Phase 2: Hauler executes 52 deg skip dump at cantilevered gantry silo (%.1f deg)" % dump_deg_p2)

	# Check Gantry smooth inter-hab crawl repositioning between H4 (-30) -> H5 (0) at Sol 221.0
	wave2.set_sol_override(221.0)
	var ms_repo: Dictionary = wave2.last_machinery_state["gantry"] as Dictionary
	var gx_mid: float = float(ms_repo["bridge_x"])
	_assert(bool(ms_repo["repositioning"]) and gx_mid > -22.0 and gx_mid < -8.0,
		"Phase 2: Rail-less Crawler Gantry smoothly crawls H4 -> H5 mid-span (world X=%.2f m)" % gx_mid)

	# Phase 3: LSMS Crane Mode A stowed transit (Sol 469.75) vs Mode B deployed pick/slew/seat (Sol 500) + Hauler Casting Apron dump!
	wave2.set_sol_override(469.75)
	var ms_crane_tr: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	_assert(not bool(ms_crane_tr["deployed"]) and str(ms_crane_tr["state"]) == "TRANSIT_RELOCATE" and float(ms_crane_tr["wheel_rot"]) > 1.0,
		"Phase 3 (Sol 469.75): LSMS Crane folds to Mode A Stowed Transit driving H4 -> H5 (wheel_rot=%.1f rad)" % float(ms_crane_tr["wheel_rot"]))

	var crane_cyc_sol: float = 1.0 / Wave2Ctrl.CRANE_HOIST_FREQ
	var c_base: float = floor(500.0 * Wave2Ctrl.CRANE_HOIST_FREQ) / Wave2Ctrl.CRANE_HOIST_FREQ
	wave2.set_sol_override(c_base + 0.08 * crane_cyc_sol)
	var ms_c_pick: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	wave2.set_sol_override(c_base + 0.42 * crane_cyc_sol)
	var ms_c_slew: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	wave2.set_sol_override(c_base + 0.64 * crane_cyc_sol)
	var ms_c_seat: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	_assert(bool(ms_c_pick["deployed"]) and not bool(ms_c_pick["payload_visible"]) and float(ms_c_pick["slewing_yaw"]) < -1.2,
		"Phase 3 (Sol 500): LSMS Crane deployed Mode B lowers empty hook over West staging panel (yaw=%.2f rad)" % float(ms_c_pick["slewing_yaw"]))
	_assert(bool(ms_c_slew["payload_visible"]) and float(ms_c_slew["slewing_yaw"]) > -1.3 and float(ms_c_slew["slewing_yaw"]) < -0.1,
		"Phase 3 (Sol 500): LSMS Crane slews suspended vaulted roof panel smoothly toward hab bay (yaw=%.2f rad)" % float(ms_c_slew["slewing_yaw"]))
	_assert(bool(ms_c_seat["payload_visible"]) and absf(float(ms_c_seat["slewing_yaw"])) < 0.05,
		"Phase 3 (Sol 500): LSMS Crane seats roof panel squarely over active hab bay (yaw=%.2f rad)" % float(ms_c_seat["slewing_yaw"]))

	# Check Phase 3 Hauler dumps aggregate at West Roof Casting Apron
	var p3_base: float = floor(500.0 * Wave2Ctrl.HAUL_CYCLE_FREQ) / Wave2Ctrl.HAUL_CYCLE_FREQ
	wave2.set_sol_override(p3_base + 0.665 * cyc_len_sol)
	var ms_p3_haul: Dictionary = wave2.last_machinery_state["hauler"] as Dictionary
	_assert(str(ms_p3_haul["state"]) == "DUMP_52DEG" and float(ms_p3_haul["dump_deg"]) > 45.0,
		"Phase 3: Hauler delivers & dumps aggregate (%.1f deg) at West Roof Casting Apron" % float(ms_p3_haul["dump_deg"]))

	# Phase 4 Standby (Sol 750): Strictly 2 excavators parked neatly (Unit A back at H1 West Yard, Unit B at NW Yard), Crane stowed!
	wave2.set_sol_override(750.0)
	var ms750: Dictionary = wave2.last_machinery_state
	_assert(not bool((ms750["exc_a"] as Dictionary)["visible"]) and (static_exc == null or static_exc.visible) and bool((ms750["exc_b"] as Dictionary)["visible"]),
		"Phase 4 Standby (Sol 750): Strictly 2 excavators parked neatly (Unit A returned to H1 West Yard, Unit B parked NW Yard)")
	_assert(not bool((ms750["crane"] as Dictionary)["deployed"]) and str((ms750["hauler"] as Dictionary)["state"]) == "STANDBY_PARKED",
		"Phase 4 Standby (Sol 750): LSMS Crane stowed Mode A & Hauler parked in NW Yard standby")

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
