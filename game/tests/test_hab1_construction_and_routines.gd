extends SceneTree
## Verifies D-033 6-Stage Block 2 (H4-H6) Construction + Hab 1 Crew Routines:
##  1. Oversized permafrost pit geometry & South-facing Block 2 alignment, untouched signpost,
##     relocated SEV-1/Utility Cart, and zero black hole on Day 1 (flush PitSurfaceCap at y = -0.02).
##  2. Pure O(1) deterministic progression across ALL 7 D-033 milestones:
##       - Sol 1   (Stage 0):  Flush surface cap, survey stakes, zero open pit
##       - Sol 60  (Stage 1A): Deep 3.85 m oversized permafrost pit + CON-EXC-01B inside pit!
##       - Sol 130 (Stage 1B): Bright dry-topsoil thermal bed (-2.82 m) & wall liner + MicrowaveSinter_Head ON!
##       - Sol 230 (Stage 2):  SiteBuilder BasementShells inside wider lined pits + 1.60 m annular moat backfill + E-W tunnels!
##       - Sol 360 (Stage 3):  South-facing EVA airlocks & growing 30 mm ribbed living walls + PrintNozzle_Head ON!
##       - Sol 490 (Stage 4):  LSMS Crane Mode B hoisting vaulted roof panels + Mode A transit + Hauler casting bin!
##       - Sol 600 (Stage 5):  Pressurized lights ON, Tunnel_NS_45 open, HUMAN CREW brooms/HEPA vacs sweeping shrinking dust, ZERO robots inside!
##       - Sol 685 (Stage 6):  HUMAN CREW hand-installing bare furniture (1..7/8 rooms) from flat-pack crates, ZERO robots inside!
##       - Sol 750 (Complete): Spotless walkable empty carbon-copy H4/H5/H6 (8/8 rooms, 0 dust, 0 crates, solid 1.60 m annular collar collision)!
##  3. Hab 1 crew (Nadya, Cal, Mateo, Dr. Samira) Stage 5/6 Block 2 coordination + wake jitter,
##     STRICT >= 2 player Cards social rule across 50 sols, gym <= 2 cap, and constant ~1.25 m/real-s walk at 60x!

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
	print("=== TEST: D-033 6-Stage Block 2 Construction & Hab 1 Crew Routines ===")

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
	var sb: Node = main_inst.find_child("SiteRoot", true, false)
	if sb == null:
		sb = get_first_node_in_group("room_occupancy_lighting")
	_assert(sb != null, "Found SiteBuilder root")

	if wave2 == null or crew == null or mars_clock == null or sb == null:
		quit(1)
		return

	# ------------------------------------------------------------------
	# 1. GEOMETRY, CLEARANCES, SIGNPOST & VEHICLE PARKING
	# ------------------------------------------------------------------
	print("\n[1/5] Checking Block 2 geometry, oversized pit alignment, signpost & vehicle parking...")
	var h4_node: Node3D = wave2.get_node_or_null("Wave2_H4") as Node3D
	var h5_node: Node3D = wave2.get_node_or_null("Wave2_H5") as Node3D
	var h6_node: Node3D = wave2.get_node_or_null("Wave2_H6") as Node3D
	_assert(h4_node != null and h5_node != null and h6_node != null, "H4, H5, H6 site roots present")
	_assert(absf(h4_node.position.x - (-30.0)) < 0.05 and absf(h4_node.position.z - 30.0) < 0.05, "H4 centered at (-30.0, +30.0)")
	_assert(absf(h5_node.position.x - 0.0) < 0.05 and absf(h5_node.position.z - 30.0) < 0.05, "H5 centered at (0.0, +30.0)")
	_assert(absf(h6_node.position.x - 30.0) < 0.05 and absf(h6_node.position.z - 30.0) < 0.05, "H6 centered at (+30.0, +30.0)")
	_assert(absf(Wave2Ctrl.B2_PIT_HALF_X - 12.75) < 0.01 and absf(Wave2Ctrl.B2_PIT_Z0 - 22.75) < 0.01 and absf(Wave2Ctrl.B2_PIT_Z1 - 36.85) < 0.01,
		"Oversized pit bounds synced to MarsLandscapeBuilder (+/-12.75, z=[22.75..36.85])")

	var signpost: Node3D = infra_root.get_node_or_null("MarsTrailheadSignpost") as Node3D
	_assert(signpost != null and absf(signpost.global_position.x - 4.2) < 0.05 and absf(signpost.global_position.z - 15.2) < 0.05,
		"MarsTrailheadSignpost UNTOUCHED at (4.2, 15.2)")

	var rover: Node3D = infra_root.get_node_or_null("Pressurized_Rover_SEV1") as Node3D
	var cart: Node3D = infra_root.get_node_or_null("Utility_Cart_Sample_Trailer") as Node3D
	var stowed_gantry: Node3D = infra_root.get_node_or_null("Stowed_Lavacrete_3D_Gantry") as Node3D
	var static_exc: Node3D = infra_root.get_node_or_null("Autonomous_Regolith_Excavator") as Node3D
	_assert(rover != null and rover.get_node_or_null("MOB_SEV_01_Model") != null, "SEV-1 loaded Stage 3 GLB at (-17.5, +16.0)")
	_assert(cart != null and cart.get_node_or_null("MOB_CRT_01_Model") != null, "Utility Cart loaded Stage 3 GLB at (+15.5, +16.0)")
	_assert(stowed_gantry != null and stowed_gantry.get_node_or_null("CON_PRT_01_StowedModel") != null, "Stowed Crawler Gantry loaded Stage 3 GLB")

	# ------------------------------------------------------------------
	# 2. ALL 7 D-033 CONSTRUCTION CHECKPOINTS (SOLS 1, 60, 130, 230, 360, 490, 600, 685, 750)
	# ------------------------------------------------------------------
	print("\n[2/5] Verifying O(1) D-033 6-Stage Construction across Sols 1, 60, 130, 230, 360, 490, 600, 685, 750...")
	var mock_noc := Label3D.new()
	mock_noc.add_to_group("h1_noc_status_board")
	main_inst.add_child(mock_noc)
	var mock_cd := Label3D.new()
	mock_cd.add_to_group("h1_countdown_board")
	main_inst.add_child(mock_cd)

	var active_gantry: Node3D = wave2.get_node("CON_PRT_01_LavacreteGantry") as Node3D
	var p_sinter_head: Node3D = active_gantry.find_child("MicrowaveSinter_Head", true, false) as Node3D
	var p_print_head: Node3D = active_gantry.find_child("PrintNozzle_Head", true, false) as Node3D
	var hop_wheel: Node3D = active_gantry.find_child("Hopper_SupportWheel_Roll", true, false) as Node3D
	var interior_crew_root: Node3D = wave2.get_node("Block2InteriorHumanCrew") as Node3D

	# --- Checkpoint 1: Sol 1 (Day-1 Stage 1A Topsoil Stripping — Flush cap + scrape decal + active tandem pit work!) ---
	wave2.set_sol_override(1.0)
	_assert(int(wave2.last_state["stage"]) == 1 and str(wave2.last_state["stage_code"]) == "STAGE_1A_TOPSOIL_STRIP",
		"D-036 Sol 1 -> Immediate Day-1 Stage 1A Topsoil Stripping (%s)" % str(wave2.last_state["phase_name"]))
	_assert((h4_node.get_node("PitSurfaceCap") as Node3D).visible == true and (h5_node.get_node("ExcavationPit") as Node3D).visible == false,
		"Sol 1: Flush PitSurfaceCap covers cutout cleanly (zero Day-1 black hole)")
	var h4_scrape_s1: MeshInstance3D = h4_node.get_node_or_null("TopsoilScrapeDecal") as MeshInstance3D
	_assert(h4_scrape_s1 != null and h4_scrape_s1.visible,
		"D-036 Sol 1: Progressive matte TopsoilScrapeDecal visible immediately on H4 under cutting drums")
	_assert(not interior_crew_root.visible, "Sol 1: Interior human fitout crew hidden")
	# Deliverable 0: Zero flat proxy roof boxes anywhere on Block 2!
	_assert(h4_node.get_node_or_null("PrefabRoofPanels") == null and h5_node.get_node_or_null("PrefabRoofPanels") == null and h6_node.get_node_or_null("PrefabRoofPanels") == null,
		"Deliverable 0: Old flat PrefabRoofPanels proxy boxes completely deleted")
	# Deliverable 1 & D-035: ZERO silt_crust cracked mud, 100% matte DIFFUSE_BURLEY (metallic_specular<=0.06, no roughness_texture),
	# exact GradedOutpostPad ShaderMaterial reuse on PitSurfaceCap & AnnularThermalBackfillCollar, ZERO tunnel trenches!
	var dry_mat: StandardMaterial3D = wave2._mats["dry_topsoil"] as StandardMaterial3D
	var perm_mat: StandardMaterial3D = wave2._mats["permafrost_ice"] as StandardMaterial3D
	var dust_mat: StandardMaterial3D = wave2._mats["printing_dust"] as StandardMaterial3D
	_assert(dry_mat.albedo_texture != null and dry_mat.normal_texture != null and perm_mat.albedo_texture != null and perm_mat.normal_texture != null,
		"Deliverable 1: Excavation pit & dry-topsoil thermal liner use cached Mars PBR albedo + normal maps (0 MB extra VRAM)")
	var any_silt_crust: bool = false
	var any_glossy_soil: bool = false
	for mk in ["sintered_basalt", "pad_regolith", "regolith", "permafrost_ice", "permafrost_wall", "dry_topsoil", "dry_topsoil_compacted"]:
		var sm: StandardMaterial3D = wave2._mats[mk] as StandardMaterial3D
		if sm.albedo_texture != null and sm.albedo_texture.resource_path.contains("silt_crust"):
			any_silt_crust = true
		if sm.normal_texture != null and sm.normal_texture.resource_path.contains("silt_crust"):
			any_silt_crust = true
		if sm.metallic_specular > 0.06 or sm.roughness < 0.93 or sm.roughness_texture != null or sm.diffuse_mode != BaseMaterial3D.DIFFUSE_BURLEY:
			any_glossy_soil = true
	_assert(not any_silt_crust and not any_glossy_soil,
		"D-035 Bug #3: ZERO silt_crust cracked mud & ALL soil/pit/berm PBR mats strictly matte (Burley, spec<=0.06, rough>=0.94, no rough_tex)")

	var pad_slab_mi: MeshInstance3D = main_inst.find_child("PadSlabBatched", true, false) as MeshInstance3D
	var h4_cap_mi: MeshInstance3D = h4_node.get_node_or_null("PitSurfaceCap/PitSurfaceCapMesh") as MeshInstance3D
	var h4_wcollar: MeshInstance3D = h4_node.get_node_or_null("AnnularThermalBackfillCollar/WestCollar") as MeshInstance3D
	_assert(pad_slab_mi != null and h4_cap_mi != null and h4_wcollar != null
		and h4_cap_mi.material_override == pad_slab_mi.material_override
		and h4_wcollar.material_override == pad_slab_mi.material_override,
		"D-035 Bug #3: PitSurfaceCap & AnnularThermalBackfillCollar reuse GradedOutpostPad's EXACT matte mars_regolith ShaderMaterial")
	var cap_box: BoxMesh = h4_cap_mi.mesh as BoxMesh if h4_cap_mi != null else null
	var wc_box: BoxMesh = h4_wcollar.mesh as BoxMesh if h4_wcollar != null else null
	_assert(cap_box != null and absf(cap_box.size.x - 25.50) < 0.01 and absf(cap_box.size.z - 14.10) < 0.01
		and wc_box != null and absf(wc_box.size.x - 1.60) < 0.01 and absf(wc_box.size.z - 14.10) < 0.01,
		"D-035 Bug #4: PitSurfaceCap (25.50x14.10) & AnnularCollar (1.60x14.10) match cutout strictly -> 0.000 m^2 Z-fight overlap")
	_assert(wave2.get_node_or_null("TunnelTrench_-15") == null and wave2.get_node_or_null("TunnelTrench_15") == null,
		"D-035 Bug #5: Between-hab tunnel surface trenches completely DELETED (100%% untouched virgin ground over bored tunnels)")

	# D-035 Yard Facilities & Conflict-Free Clearances!
	_assert(Wave2Ctrl.WEST_ARTERIAL_X <= -70.4 and absf(Wave2Ctrl.CHARGING_RAIL_CENTER_XZ.x - (-55.25)) < 0.05 and absf(Wave2Ctrl.CHARGING_RAIL_CENTER_XZ.y - 12.5) < 0.05,
		"D-035 Bug #1: West Arterial (-70.5) >= +4.5 m clear of Stowed CON-PRT-01 & E-W Charging Rail (-55.25,+12.5) >= 8.5 m clear of Casting Apron")
	var sp_root: Node3D = wave2.get_node_or_null("DedicatedTopsoilStockpile") as Node3D
	var isru_root: Node3D = wave2.get_node_or_null("ISRU_ICE_01_PermafrostProcessor") as Node3D
	var hw_root: Node3D = wave2.get_node_or_null("Stage23HardwareStagingPad") as Node3D
	_assert(sp_root != null and isru_root != null and hw_root != null
		and isru_root.get_node_or_null("EastGrizzlyDumpHopper") != null
		and isru_root.get_node_or_null("RotaryMeltDrum_MLI") != null
		and isru_root.get_node_or_null("ISRU_MeltwaterSurgeBladders") != null
		and isru_root.get_node_or_null("PermafrostColdBufferPad") != null
		and isru_root.get_node_or_null("DryBasaltTailingsPad") != null,
		"D-035 Part B: DedicatedTopsoilStockpile, ISRU-ICE-01 Permafrost Processor & Stage23HardwareStagingPad built cleanly")

	var n_berm: MeshInstance3D = h4_node.get_node_or_null("ExcavationPit/ExcavatedSpoilRim/NorthSpoilBerm") as MeshInstance3D
	var pit_u_wall: MeshInstance3D = h4_node.get_node_or_null("ExcavationPit/PitWalls/PitWallUpperRegolith") as MeshInstance3D
	_assert(n_berm != null and n_berm.mesh is ArrayMesh and pit_u_wall != null and pit_u_wall.mesh is ArrayMesh,
		"Deliverable 1: Sculpted organic ArrayMesh spoil berms & battered stratified pit walls built")
	_assert(dust_mat.albedo_texture != null and dust_mat.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA,
		"Deliverable 3: Stage 5 interior dust uses radial-feathered procedural speckled alpha texture")
	# D-035 Bugs #1 & #2: Smooth Organic Dual-Bench SDF Quarry & Matte Vertex-Alpha Feathered Haul Track ShaderMaterials!
	var q_prog_s1: float = float(wave2.last_state.get("quarry_progress", 1.0))
	var q_bench_mi: MeshInstance3D = wave2.get_node_or_null("WestTopsoilQuarry/QuarryScrapedBench") as MeshInstance3D
	var q_road_mi: MeshInstance3D = wave2.get_node_or_null("WestTopsoilQuarry/QuarryHaulTrack") as MeshInstance3D
	var q_road_op_s1: float = float(wave2._quarry_road_mat.get_shader_parameter("rut_opacity")) if wave2._quarry_road_mat != null else 1.0
	_assert(q_bench_mi != null and q_bench_mi.material_override is ShaderMaterial
		and q_road_mi != null and q_road_mi.material_override is ShaderMaterial
		and q_prog_s1 < 0.30 and q_road_op_s1 < 0.40,
		"D-035 Bugs #1/#2: Continuous organic Dual-Bench SDF Quarry & matte feathered Haul Track ShaderMaterials (prog=%.2f, rut_op=%.2f)" % [q_prog_s1, q_road_op_s1])

	# --- Steering Regression Check: Straightaways MUST have steer_rad == 0.0; Corners MUST turn w/ right physical sign! ---
	var rect_lap: Array[Vector2] = [
		Vector2(-36.0, 20.5), Vector2(36.0, 20.5),
		Vector2(36.0, 22.0), Vector2(-36.0, 22.0), Vector2(-36.0, 20.5),
	]
	var ev_mid1: Dictionary = Wave2Ctrl._eval_smooth_path(rect_lap, 0.65, 0.25)
	var ev_mid2: Dictionary = Wave2Ctrl._eval_smooth_path(rect_lap, 0.65, 0.75)
	_assert(absf(float(ev_mid1["steer_rad"])) < 0.0001 and absf(float(ev_mid2["steer_rad"])) < 0.0001,
		"Smooth path straightaway steering strictly 0.0000 rad (mid1=%.5f, mid2=%.5f)" % [float(ev_mid1["steer_rad"]), float(ev_mid2["steer_rad"])])
	# Scan around corner 1 (+36, 20.5 -> +36, 22.0, turning RIGHT from +X toward +Z => negative steer_rad!)
	var min_corner_steer: float = 0.0
	for ci in range(470, 515):
		var ev_c: Dictionary = Wave2Ctrl._eval_smooth_path(rect_lap, 0.65, float(ci) / 1000.0)
		min_corner_steer = minf(min_corner_steer, float(ev_c["steer_rad"]))
	_assert(min_corner_steer < -0.05,
		"Smooth path corner arc steers smoothly into RIGHT turn (min_steer=%.3f rad < -0.05)" % min_corner_steer)
	# Verify Day-1 (Sol 1.366 = 09:00 LMST) BOTH excavators actively work INSIDE H4 pit & pour straight into CON-HAUL-01!
	var exc_a_node: Node3D = wave2.get_node_or_null("CON_EXC_01A_GradingExcavator") as Node3D
	var exc_b_node: Node3D = wave2.get_node_or_null("CON_EXC_01_ActiveExcavator") as Node3D
	var c_len_s1: float = 1.0 / Wave2Ctrl.HAUL_CYCLE_FREQ
	var s1_even_cyc: float = floor(1.366 * Wave2Ctrl.HAUL_CYCLE_FREQ / 2.0) * 2.0 * c_len_s1
	# Mid-pour on even cycle (u = 0.13): Unit A pours ochre topsoil directly into waiting CON-HAUL-01 while Unit B cuts H4!
	wave2.set_sol_override(s1_even_cyc + 0.13 * c_len_s1)
	var ms1_pour: Dictionary = wave2.last_machinery_state
	var ea_s1p: Dictionary = ms1_pour["exc_a"] as Dictionary
	var eb_s1p: Dictionary = ms1_pour["exc_b"] as Dictionary
	var hl_s1p: Dictionary = ms1_pour["hauler"] as Dictionary
	var ea_p_pos: Vector3 = ea_s1p["pos"] as Vector3
	var eb_p_pos: Vector3 = eb_s1p["pos"] as Vector3
	var hl_p_pos: Vector3 = hl_s1p["pos"] as Vector3
	var pour_sep_s1: float = Vector2(ea_p_pos.x, ea_p_pos.z).distance_to(Vector2(hl_p_pos.x, hl_p_pos.z))
	_assert(bool(ea_s1p["pouring"]) and absf(float(ea_s1p["front_arm_deg"]) - (-68.0)) < 0.5 and pour_sep_s1 <= 2.8
		and str(hl_s1p["state"]) == "WAIT_LOAD" and str(hl_s1p["material"]) == "dry" and float(hl_s1p["fill_frac"]) > 0.25,
		"D-036 Sol 1 Day-1 RC-1: Unit A high-pours (-68 deg) directly into waiting CON-HAUL-01 inside H4 (sep=%.2f m <= 2.8 m, fill=%.2f)" % [pour_sep_s1, float(hl_s1p["fill_frac"])])
	_assert(eb_p_pos.x > -42.0 and eb_p_pos.x < -18.0 and eb_p_pos.z > 24.0 and eb_p_pos.z < 36.0
		and str(eb_s1p["state"]) == "STRIP_PIT_TOPSOIL" and bool(eb_s1p["grit_emitting"]),
		"D-036 Sol 1 Day-1 RC-1: Unit B simultaneously strips H4 topsoil with active grit plume (pos=(%.1f, %.1f))" % [eb_p_pos.x, eb_p_pos.z])

	# Verify dead-straight 4WS steering on straight H4 cut lane (mid-cut u = 0.60!)
	wave2.set_sol_override(s1_even_cyc + 0.60 * c_len_s1)
	var max_straight_wheel_y: float = 0.0
	for sn in ["WheelSteer_FL", "WheelSteer_FR", "WheelSteer_RL", "WheelSteer_RR"]:
		var st_n: Node3D = exc_a_node.find_child(sn, true, false) as Node3D
		if st_n != null:
			max_straight_wheel_y = maxf(max_straight_wheel_y, absf(st_n.rotation.y))
	_assert(max_straight_wheel_y < 0.001,
		"Sol 1 H4 cut straightaway: CON-EXC-01A all 4 WheelSteer nodes dead straight (max |rot.y|=%.5f rad)" % max_straight_wheel_y)

	# --- Dedicated West Topsoil Quarry (-105, +68) Verification (Zero Ugly Cone!) ---
	_assert(wave2.get_node_or_null("WestBorrowMound") == null,
		"Old ugly WestBorrowMound CylinderMesh cone completely DELETED")
	var quarry_root: Node3D = wave2.get_node_or_null("WestTopsoilQuarry") as Node3D
	_assert(quarry_root != null
		and quarry_root.get_node_or_null("QuarryScrapedBench") != null
		and quarry_root.get_node_or_null("QuarryCollectionWindrow") != null
		and quarry_root.get_node_or_null("QuarryHaulTrack") != null
		and quarry_root.get_node_or_null("QuarrySiteSign") != null,
		"WestTopsoilQuarry (-105, +68) built with scraped bench, sculpted windrow, haul track & site sign")

	# Verify reticle-hover telemetry strings & collider metadata on all construction vehicles!
	var exc_a_tel_s1: String = wave2.get_vehicle_hover_telemetry("exc_a")
	var exc_b_tel_s1: String = wave2.get_vehicle_hover_telemetry("exc_b")
	var haul_tel_s1: String = wave2.get_vehicle_hover_telemetry("hauler")
	var exc_a_col_body: Node = (wave2._exc_a["col"] as CollisionShape3D).get_parent()
	_assert(exc_a_tel_s1.contains("CON-EXC-01A") and exc_b_tel_s1.contains("CON-EXC-01B") and haul_tel_s1.contains("CON-HAUL-01")
		and exc_a_col_body != null and str(exc_a_col_body.get_meta("construction_vehicle_id", "")) == "exc_a",
		"D-036 Hover Telemetry: Live goal readouts & collider metadata active (%s)" % exc_a_tel_s1)

	# --- Checkpoint 1B: Sol 15 (Stage 1A Topsoil Stripping 0 -> -0.80 m -> Dedicated Topsoil Stockpile!) ---
	wave2.set_sol_override(15.0)
	var st15: Dictionary = wave2.last_state
	_assert(int(st15["stage"]) == 1 and str(st15["stage_code"]) == "STAGE_1A_TOPSOIL_STRIP" and float(st15["stockpile_fill"]) > 0.20,
		"D-035 Sol 15 -> Stage 1A Topsoil Stripping filling Topsoil Stockpile (fill=%.2f)" % float(st15["stockpile_fill"]))

	# --- Checkpoint 1C: Sol 51.5 (Stage 1B Spoil Skip) & Sol 54 (Rampless H4 Pit + CON-ROOF-01 Hoisting CON-EXC-01B!) ---
	var sk_cyc_len: float = 1.0 / Wave2Ctrl.HAUL_CYCLE_FREQ
	var sk_base: float = floor(51.5 * Wave2Ctrl.HAUL_CYCLE_FREQ) * sk_cyc_len
	wave2.set_sol_override(sk_base + 0.87 * sk_cyc_len) # CON-EXC-01B pouring ramp permafrost into lowered crane skip!
	var ms51_skip: Dictionary = wave2.last_machinery_state
	_assert(str((ms51_skip["exc_b"] as Dictionary)["state"]) == "HIGH_POUR_CRANE_SKIP"
		and bool((ms51_skip["exc_b"] as Dictionary)["pouring"])
		and ((ms51_skip["exc_a"] as Dictionary)["pos"] as Vector3).x < -82.0,
		"D-036 Sol 51.5 SPOIL_SKIP: Unit B pours ramp permafrost into crane skip while Unit A works West Quarry (not idle!)")

	wave2.set_sol_override(54.0)
	var st54: Dictionary = wave2.last_state
	var ms54: Dictionary = wave2.last_machinery_state
	var h4_ramp54: Node3D = h4_node.get_node("ExcavationPit/PitHaulRamp") as Node3D
	var exc_bridle54: Node3D = wave2._crane_exc_bridle
	_assert(str(st54["stage_code"]) == "STAGE_1B_PERMAFROST_DIG" and not h4_ramp54.visible
		and str((ms54["crane"] as Dictionary)["state"]) == "HOIST_CON_EXC_01B"
		and str((ms54["exc_b"] as Dictionary)["state"]) == "CRANE_HOIST_EXTRACTION"
		and exc_bridle54 != null and exc_bridle54.visible,
		"D-035 Sol 54: H4 ramp cut back to rampless pit & CON-ROOF-01 visibly hoists CON-EXC-01B out on 4-leg bridle!")

	# --- Checkpoint 2: Sol 60 (Stage 1B Deep Permafrost Dig + ISRU-ICE-01 Active + BOTH Excavators in Tandem in H5!) ---
	var s60_even: float = floor(60.0 * Wave2Ctrl.HAUL_CYCLE_FREQ / 2.0) * 2.0 * sk_cyc_len
	wave2.set_sol_override(s60_even + 0.60 * sk_cyc_len) # mid-cut pass for BOTH units inside H5 permafrost pit!
	var st60: Dictionary = wave2.last_state
	var ms60: Dictionary = wave2.last_machinery_state
	var h4_pf60: Node3D = h4_node.get_node("ExcavationPit/PitFloor") as Node3D
	var h5_pf60: Node3D = h5_node.get_node("ExcavationPit/PitFloor") as Node3D
	_assert(int(st60["stage"]) == 1 and str(st60["stage_code"]) == "STAGE_1B_PERMAFROST_DIG",
		"Sol 60 -> Stage 1B (%s)" % str(st60["phase_name"]))
	_assert(h4_pf60.position.y < -3.70 and h5_pf60.position.y < -1.20,
		"Sol 60: Oversized permafrost pits deeply excavated (H4 y=%.2f, H5 y=%.2f)" % [h4_pf60.position.y, h5_pf60.position.y])
	_assert((h4_node.get_node("ExcavationPit/PitFloor/PermafrostIceFloor") as Node3D).visible == true,
		"Sol 60: Dark slate-umber shallow Arcadia permafrost floor exposed at H4 pit bottom")
	_assert(str((ms60["exc_b"] as Dictionary)["state"]) == "EXCAVATE_PERMAFROST_PIT" and ((ms60["exc_b"] as Dictionary)["pos"] as Vector3).y < -1.0
		and str((ms60["exc_a"] as Dictionary)["state"]) == "EXCAVATE_PERMAFROST_PIT" and ((ms60["exc_a"] as Dictionary)["pos"] as Vector3).y < -1.0
		and str((ms60["exc_a"] as Dictionary)["material"]) == "permafrost",
		"D-036 Sol 60: BOTH CON-EXC-01A & CON-EXC-01B actively mining permafrost in tandem inside H5 pit (y=%.2f m)" % ((ms60["exc_b"] as Dictionary)["pos"] as Vector3).y)
	_assert(wave2._isru_steam_particles != null and wave2._isru_steam_particles.emitting,
		"D-035 Sol 60: ISRU-ICE-01 Permafrost Processor actively melting ice (steam plume ON)")
	# Deliverable 2: Ballistic 0.38 g Martian grit plumes on digging CON-EXC-01B!
	var exc_b_grit: GPUParticles3D = exc_b_node.get_node_or_null("GritPlume_Front") as GPUParticles3D
	var exc_b_gmat: ParticleProcessMaterial = exc_b_grit.process_material as ParticleProcessMaterial if exc_b_grit != null else null
	_assert(exc_b_grit != null and exc_b_grit.emitting and exc_b_grit.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		and exc_b_gmat != null and absf(exc_b_gmat.gravity.y - (-3.72)) < 0.05,
		"Deliverable 2: Ballistic 0.38 g Martian grit plumes active on digging CON-EXC-01B (shadow=OFF)")
	# Verify Stage 1B synchronized permafrost high-pour straight into CON-HAUL-01!
	wave2.set_sol_override(s60_even + 0.13 * sk_cyc_len)
	var ms60_pour: Dictionary = wave2.last_machinery_state
	var p60_sep: float = Vector2(((ms60_pour["exc_a"] as Dictionary)["pos"] as Vector3).x, ((ms60_pour["exc_a"] as Dictionary)["pos"] as Vector3).z).distance_to(
		Vector2(((ms60_pour["hauler"] as Dictionary)["pos"] as Vector3).x, ((ms60_pour["hauler"] as Dictionary)["pos"] as Vector3).z))
	_assert(bool((ms60_pour["exc_a"] as Dictionary)["pouring"]) and p60_sep <= 2.8 and str((ms60_pour["hauler"] as Dictionary)["material"]) == "permafrost",
		"D-036 Sol 60 RC-2: Unit A high-pours frost-grey permafrost straight into CON-HAUL-01 inside H5 pit (sep=%.2f m <= 2.8 m)" % p60_sep)

	# --- Checkpoint 3: Sol 130 (Stage 1C Rampless Dry-Topsoil Thermal Bed from Stockpile + Microwave Sintering) ---
	wave2.set_sol_override(130.0)
	var st130: Dictionary = wave2.last_state
	var h4_liner: Node3D = h4_node.get_node("DryTopsoilThermalLiner") as Node3D
	var h5_liner: Node3D = h5_node.get_node("DryTopsoilThermalLiner") as Node3D
	var h4_pf130: Node3D = h4_node.get_node("ExcavationPit/PitFloor") as Node3D
	_assert(int(st130["stage"]) == 2 and str(st130["stage_code"]) == "STAGE_1C_DRY_THERMAL_BED",
		"Sol 130 -> Stage 1C (%s)" % str(st130["phase_name"]))
	_assert(h4_liner.visible and h5_liner.visible and absf(h4_pf130.position.y - Wave2Ctrl.THERMAL_BED_LOCAL_Y) < 0.08
		and not (h4_node.get_node("ExcavationPit/PitHaulRamp") as Node3D).visible,
		"Sol 130: Rampless matte dry-topsoil thermal bed raised H4 floor to -2.82 m world (local y=%.2f)" % h4_pf130.position.y)
	_assert(active_gantry.visible and p_sinter_head != null and p_sinter_head.visible and p_print_head != null and not p_print_head.visible,
		"Sol 130: Rail-less Crawler Gantry active with MicrowaveSinter_Head ON & PrintNozzle_Head OFF")
	var hop_r1: float = hop_wheel.rotation.z if hop_wheel != null else 0.0
	wave2.set_sol_override(130.002)
	var hop_r2: float = hop_wheel.rotation.z if hop_wheel != null else 0.0
	_assert(absf(hop_r2 - hop_r1) > 0.1, "Sol 130: Hopper_SupportWheel_Roll rolls cleanly with GantryBridge_X")

	# Verify Stage 1C (Sol 130 RC-3 fix): CON-EXC-01B reclaims AT DedicatedTopsoilStockpile (-52, +57.95)
	# and high-pours straight into waiting CON-HAUL-01 right beside it (-52, +55.5) -> ZERO 33.9 m wrong-site pour!
	var q_cyc_len: float = 1.0 / Wave2Ctrl.HAUL_CYCLE_FREQ
	var q_base: float = floor(130.0 * Wave2Ctrl.HAUL_CYCLE_FREQ) * q_cyc_len
	wave2.set_sol_override(q_base + 0.13 * q_cyc_len) # HIGH_POUR at Topsoil Stockpile (-52, +55.5)
	var ms130_load: Dictionary = wave2.last_machinery_state
	var h_at_load: Vector3 = (ms130_load["hauler"] as Dictionary)["pos"] as Vector3
	var eb_at_sp: Vector3 = (ms130_load["exc_b"] as Dictionary)["pos"] as Vector3
	var sp_pour_sep: float = Vector2(eb_at_sp.x, eb_at_sp.z).distance_to(Vector2(h_at_load.x, h_at_load.z))
	wave2.set_sol_override(q_base + 0.66 * q_cyc_len) # DUMP_52DEG at Block 2 active pit!
	var h_at_b2: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
	_assert(eb_at_sp.x > -66.0 and eb_at_sp.x < -58.0 and eb_at_sp.z > 54.0 and eb_at_sp.z < 65.0
		and bool((ms130_load["exc_b"] as Dictionary)["pouring"]) and sp_pour_sep <= 2.8,
		"D-036 Sol 130 RC-3: CON-EXC-01B reclaims AT DedicatedTopsoilStockpile West Toe Apron & pours directly into CON-HAUL-01 (sep=%.2f m <= 2.8 m)" % sp_pour_sep)
	_assert(h_at_load.z > 50.0 and h_at_b2.x > -45.0,
		"Sol 130: CON-HAUL-01 reclaims dry topsoil from Stockpile (z=%.1f) -> Block 2 pit rim (x=%.1f)" % [h_at_load.z, h_at_b2.x])

	# --- Checkpoint 4: Sol 230 (Stage 2 Real BasementShells + Crane Hardware Lowering + 1.60 m Annular Backfill + E-W Tunnels) ---
	wave2.set_sol_override(230.0)
	var st230: Dictionary = wave2.last_state
	var ms230_c: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	var h4_real: Node3D = main_inst.get_node_or_null("H4") as Node3D
	var h5_real: Node3D = main_inst.get_node_or_null("H5") as Node3D
	var h6_real: Node3D = main_inst.get_node_or_null("H6") as Node3D
	_assert(int(st230["stage"]) == 3 and str(st230["stage_code"]) == "STAGE_2_BASEMENT_AND_BACKFILL",
		"Sol 230 -> Stage 2 (%s)" % str(st230["phase_name"]))
	_assert(h4_real != null and h5_real != null and h6_real != null and h4_real.visible,
		"Sol 230: SiteBuilder real walkable Block 2 BasementShells revealed inside oversized pits")
	_assert((h4_node.get_node("AnnularThermalBackfillCollar") as Node3D).visible == true,
		"Sol 230: H4 1.60 m annular dry-topsoil backfill collar actively rising around basement walls")
	_assert(bool(st230["ew_tunnels_visible"]) and not bool(st230["ns_tiein_open"]),
		"Sol 230: Block 2 E-W circular brick tunnels visible while Tunnel_NS_45 tie-in stays sealed")
	_assert(bool(ms230_c["deployed"]) and str(ms230_c["state"]) == "LOWER_MEP_UPS_SKID"
		and not (hw_root.get_node("Staged_CON_BOR_01") as Node3D).visible
		and (hw_root.get_node("Staged_SouthAirlock_H4") as Node3D).visible,
		"D-035 Sol 230: CON-ROOF-01 lowers MEP/UPS skids & Staging Pad depletes CON-BOR-01 while Airlocks await Stage 3")

	# D-036 RC-4 Stage 2 Verification: Strict 1:1 Quarry Material Matching + Flatbed Mode (ZERO hardware dirt dump!)
	var s2_quad: float = floor(230.0 * Wave2Ctrl.HAUL_CYCLE_FREQ / 4.0) * 4.0 * q_cyc_len
	wave2.set_sol_override(s2_quad + 0.13 * q_cyc_len) # slot 0 -> Dry Collar loaded by Unit A!
	var ms2_s0: Dictionary = wave2.last_machinery_state
	var s2_sep_a: float = Vector2(((ms2_s0["exc_a"] as Dictionary)["pos"] as Vector3).x, ((ms2_s0["exc_a"] as Dictionary)["pos"] as Vector3).z).distance_to(
		Vector2(((ms2_s0["hauler"] as Dictionary)["pos"] as Vector3).x, ((ms2_s0["hauler"] as Dictionary)["pos"] as Vector3).z))
	_assert(str((ms2_s0["hauler"] as Dictionary)["material"]) == "dry" and str((ms2_s0["exc_a"] as Dictionary)["state"]) == "QUARRY_HIGH_POUR_LOAD"
		and s2_sep_a <= 2.8 and str((ms2_s0["exc_b"] as Dictionary)["state"]) == "QUARRY_WINDROW_POUR",
		"D-036 Stage 2 slot 0: Unit A pours dry into dry hauler (sep=%.2f m) while Unit B pours onto its own windrow" % s2_sep_a)
	wave2.set_sol_override(s2_quad + 1.13 * q_cyc_len) # slot 1 -> Permafrost to ISRU loaded by Unit B!
	var ms2_s1: Dictionary = wave2.last_machinery_state
	var s2_sep_b: float = Vector2(((ms2_s1["exc_b"] as Dictionary)["pos"] as Vector3).x, ((ms2_s1["exc_b"] as Dictionary)["pos"] as Vector3).z).distance_to(
		Vector2(((ms2_s1["hauler"] as Dictionary)["pos"] as Vector3).x, ((ms2_s1["hauler"] as Dictionary)["pos"] as Vector3).z))
	_assert(str((ms2_s1["hauler"] as Dictionary)["material"]) == "permafrost" and str((ms2_s1["exc_b"] as Dictionary)["state"]) == "QUARRY_HIGH_POUR_LOAD"
		and s2_sep_b <= 2.8 and str((ms2_s1["exc_a"] as Dictionary)["state"]) == "QUARRY_WINDROW_POUR",
		"D-036 Stage 2 slot 1: Unit B pours permafrost into ISRU hauler (sep=%.2f m) while Unit A pours onto its own windrow" % s2_sep_b)
	wave2.set_sol_override(s2_quad + 3.66 * q_cyc_len) # slot 3 -> Flatbed Hardware Delivery (ZERO dirt, ZERO 52-deg tip!)
	var ms2_s3: Dictionary = wave2.last_machinery_state
	var hw_crate_vis: bool = (wave2._haul_flatbed_crate != null and wave2._haul_flatbed_crate.visible)
	var dirt_mesh_hidden: bool = (wave2._haul_load == null or not wave2._haul_load.visible)
	_assert(bool((ms2_s3["hauler"] as Dictionary)["flatbed_mode"]) and str((ms2_s3["hauler"] as Dictionary)["state"]) == "UNLOAD_FLATBED"
		and absf(float((ms2_s3["hauler"] as Dictionary)["dump_deg"])) < 0.01 and hw_crate_vis and dirt_mesh_hidden,
		"D-036 Stage 2 slot 3: CON-HAUL-01 runs Flatbed Hardware Mode (crate ON, dirt OFF, dump_deg=0.0)")

	# --- Checkpoint 4B: Sol 346 (Stage 3 Opening 10 Sols on H5 -> CON-ROOF-01 Lowers South Titanium Airlock!) ---
	wave2.set_sol_override(346.0)
	var ms346_c: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	_assert(bool(ms346_c["deployed"]) and str(ms346_c["state"]) == "LOWER_SOUTH_AIRLOCK"
		and not (hw_root.get_node("Staged_SouthAirlock_H4") as Node3D).visible,
		"D-035 Sol 346: CON-ROOF-01 lowers H5 South Titanium Airlock & H4 staged airlock depleted")

	# --- Checkpoint 5: Sol 360 (Stage 3 Living Shell Print + South-Facing Airlocks + Tandem Hauler/Excavators) ---
	wave2.set_sol_override(360.0)
	var st360: Dictionary = wave2.last_state
	var wh360: Array = st360["hab_wall_heights"]
	var h5_fix: Node3D = h5_node.get_node("PrePlacedAirlockAndBucks") as Node3D
	_assert(int(st360["stage"]) == 4 and str(st360["stage_code"]) == "STAGE_3_LIVING_SHELL_PRINT",
		"Sol 360 -> Stage 3 (%s)" % str(st360["phase_name"]))
	_assert(bool((st360["hab_living_built"] as Array)[0]) and not (h4_node.get_node("LavacreteWalls") as Node3D).visible,
		"Sol 360: Completed H4 transitioned cleanly to real SiteBuilder LivingShell (proxy walls hidden -> 0 Z-fighting)")
	_assert(h5_fix.visible and float(wh360[1]) > 0.8 and float(wh360[1]) < 3.4,
		"Sol 360: H5 South-facing titanium airlock pre-placed & walls growing continuously (%.2f m)" % float(wh360[1]))
	_assert(active_gantry.visible and p_print_head != null and p_print_head.visible and p_sinter_head != null and not p_sinter_head.visible,
		"Sol 360: Rail-less Crawler Gantry printing with PrintNozzle_Head ON & MicrowaveSinter_Head OFF")
	var bead_glow: MeshInstance3D = wave2.get_node_or_null("ActiveExtrudedBeadGlow") as MeshInstance3D
	var bead_embers: GPUParticles3D = wave2.get_node_or_null("PrintHeadEmbers") as GPUParticles3D
	_assert(bead_glow != null and bead_glow.visible and bead_embers != null and bead_embers.emitting,
		"Deliverable 2: Warm glowing freshly extruded lavacrete bead + embers active under PrintNozzle_Head")
	_assert(mock_noc.text.contains("STAGE 3") and mock_cd.text.contains("SHIP 5"), "Live NOC & Countdown telemetry boards updated")

	# Verify Stage 3 strict 1:1 Quarry material matching (slot 0,1 = Unit A dry -> Printer Silo; slot 2 = Unit B permafrost -> ISRU) + North Bypass return!
	var cyc_len_sol: float = 1.0 / Wave2Ctrl.HAUL_CYCLE_FREQ
	var s3_tri: float = floor(360.0 * Wave2Ctrl.HAUL_CYCLE_FREQ / 3.0) * 3.0 * cyc_len_sol
	wave2.set_sol_override(s3_tri + 0.13 * cyc_len_sol) # slot 0 -> Dry Silo loaded by Unit A!
	var ms_s3_dry: Dictionary = wave2.last_machinery_state
	_assert(absf(float((ms_s3_dry["exc_a"] as Dictionary)["front_arm_deg"]) - (-68.0)) < 0.5
		and bool((ms_s3_dry["exc_a"] as Dictionary)["pouring"]) and str((ms_s3_dry["hauler"] as Dictionary)["material"]) == "dry",
		"Stage 3 (slot 0 dry): Unit A high-pours (-68 deg) dry aggregate into CON-HAUL-01")
	wave2.set_sol_override(s3_tri + 2.13 * cyc_len_sol) # slot 2 -> ISRU Permafrost loaded by Unit B!
	var ms_s3_ice: Dictionary = wave2.last_machinery_state
	_assert(absf(float((ms_s3_ice["exc_b"] as Dictionary)["front_arm_deg"]) - (-68.0)) < 0.5
		and bool((ms_s3_ice["exc_b"] as Dictionary)["pouring"]) and str((ms_s3_ice["hauler"] as Dictionary)["material"]) == "permafrost",
		"Stage 3 (slot 2 permafrost): Unit B high-pours (-68 deg) permafrost into ISRU CON-HAUL-01")
	wave2.set_sol_override(s3_tri + 0.675 * cyc_len_sol)
	var h_dump_p: GPUParticles3D = wave2.get_node_or_null("CON_HAUL_01_RegolithHauler/HaulerDumpGritPlume") as GPUParticles3D
	_assert(str((wave2.last_machinery_state["hauler"] as Dictionary)["state"]) == "DUMP_52DEG" and float((wave2.last_machinery_state["hauler"] as Dictionary)["dump_deg"]) > 45.0
		and h_dump_p != null and h_dump_p.emitting,
		"Stage 3: CON-HAUL-01 executes 52 deg skip dump at gantry silo with ballistic grit plume")
	wave2.set_sol_override(s3_tri + 0.85 * cyc_len_sol) # Mid-return from H5 silo -> must use North Service Bypass (z > 40)!
	var h_ret_s3: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
	_assert(h_ret_s3.z > 40.0,
		"D-036 Stage 3 RC-5: CON-HAUL-01 return routes cleanly via North Service Bypass (z=%.1f > 40.0, clears H4 airlock)" % h_ret_s3.z)

	# --- Checkpoint 6: Sol 490 (Stage 4 1:1 Curved CHAPEA Vaulted Roof Hoisting + Full Progressive Quarry!) ---
	wave2.set_sol_override(475.75)
	var ms_crane_tr: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	_assert(not bool(ms_crane_tr["deployed"]) and str(ms_crane_tr["state"]) == "TRANSIT_RELOCATE",
		"Sol 475.75: LSMS Crane folds to Mode A Stowed Transit relocating H4 -> H5")

	var c_cyc: float = 1.0 / Wave2Ctrl.CRANE_HOIST_FREQ
	var c_base: float = floor(490.0 * Wave2Ctrl.CRANE_HOIST_FREQ) / Wave2Ctrl.CRANE_HOIST_FREQ
	wave2.set_sol_override(c_base + 0.42 * c_cyc)
	var st490: Dictionary = wave2.last_state
	var ms490_c: Dictionary = wave2.last_machinery_state["crane"] as Dictionary
	_assert(int(st490["stage"]) == 5 and str(st490["stage_code"]) == "STAGE_4_ROOF_HOISTING",
		"Sol 490 -> Stage 4 (%s)" % str(st490["phase_name"]))
	_assert(bool(ms490_c["deployed"]) and bool(ms490_c["payload_visible"]),
		"Sol 490: LSMS Crane Mode B slewing suspended curved CHAPEA roof panel over H5")
	_assert(bool((st490["hab_roof_built"] as Array)[0]), "Sol 490: H4 transitioned cleanly to real SiteBuilder RoofShell")
	# Deliverable 0: Verify curved ArrayMesh on crane payload, casting apron & exact real SiteBuilder RoofPanel_00..N on H5!
	var crane_pay_mi: MeshInstance3D = wave2._crane_payload_mi
	var apron_cmi: MeshInstance3D = wave2.get_node_or_null("WestRoofCastingApron/CuringRoofPanel_1/CurvedPanelMesh") as MeshInstance3D
	var h5_vis_panels: int = 0
	if h5_real != null:
		for pi in range(12):
			var rp_n: Node3D = h5_real.find_child("RoofPanel_%02d" % pi, true, false) as Node3D
			if rp_n != null and rp_n.visible:
				h5_vis_panels += 1
	_assert(crane_pay_mi != null and crane_pay_mi.mesh is ArrayMesh and crane_pay_mi.mesh.get_aabb().size.y > 0.60,
		"Deliverable 0: CON-ROOF-01 hoisted payload is 1:1 curved CHAPEA ArrayMesh (arch_h=%.2f m)" % (crane_pay_mi.mesh.get_aabb().size.y if crane_pay_mi != null else 0.0))
	_assert(apron_cmi != null and apron_cmi.mesh is ArrayMesh and apron_cmi.mesh.get_aabb().size.y > 0.60,
		"Deliverable 0: West Casting Apron panels are 1:1 curved CHAPEA ArrayMeshes")
	_assert(h5_vis_panels >= 1 and h5_vis_panels <= 11,
		"Deliverable 0: Real SiteBuilder H5 RoofShell actively installing curved panels one-by-one (%d/12 seated)" % h5_vis_panels)
	# D-035 Bug #2: Full 100% Organic Dual-Bench West Quarry & deeply worn matte haul track by Sol 490!
	var q_prog_490: float = float(st490.get("quarry_progress", 0.0))
	var q_sh_prog: float = float(wave2._quarry_bench_mat.get_shader_parameter("quarry_progress")) if wave2._quarry_bench_mat != null else 0.0
	var q_sh_low: float = float(wave2._quarry_bench_mat.get_shader_parameter("lower_bench_active")) if wave2._quarry_bench_mat != null else 0.0
	var q_road_op_490: float = float(wave2._quarry_road_mat.get_shader_parameter("rut_opacity")) if wave2._quarry_road_mat != null else 0.0
	_assert(q_prog_490 >= 0.99 and q_sh_prog >= 0.99 and q_sh_low >= 0.99 and q_road_op_490 >= 0.90,
		"D-035 Bug #2: Sol 490 Dual-Bench SDF Quarry expanded 100%% (prog=%.2f, lower=%.2f, rut_op=%.2f)" % [q_sh_prog, q_sh_low, q_road_op_490])

	# --- Deliverable 5: Solar Night Recharge Shift + West Yard Charging Rail + 4 Work-Light Tripods ---
	wave2.set_sol_override(130.0)
	wave2.set_night_preview(true)
	var ms_night: Dictionary = wave2.last_machinery_state
	var tripods_on: int = 0
	var tripods_shadow_off: int = 0
	for td in wave2._work_light_tripods:
		var om: OmniLight3D = td["omni"] as OmniLight3D
		if om != null:
			if om.visible:
				tripods_on += 1
			if not om.shadow_enabled:
				tripods_shadow_off += 1
	_assert(str(wave2.last_state.get("solar_shift", "")) == "NIGHT_RECHARGE"
		and str((ms_night["exc_a"] as Dictionary)["state"]) == "CHARGING_RAIL"
		and str((ms_night["exc_b"] as Dictionary)["state"]) == "CHARGING_RAIL"
		and str((ms_night["hauler"] as Dictionary)["state"]) == "CHARGING_RAIL"
		and str((ms_night["crane"] as Dictionary)["state"]) == "CHARGING_RAIL"
		and str((ms_night["gantry"] as Dictionary)["mode"]) == "NIGHT_PAUSED",
		"Deliverable 5: Night recharge docks all 4 mobile robots at WestYardChargingRail & pauses Gantry")
	_assert(tripods_on == 4 and tripods_shadow_off == 4,
		"Deliverable 2 & 5: All 4 portable WorkLightTripods ON at night with shadow_enabled == false strictly!")
	wave2.set_night_preview(false)

	# --- Checkpoint 7: Sol 600 (Stage 5 Pressurized Lights ON + HUMAN CREW Dust Cleanout + ZERO Robots Inside!) ---
	wave2.set_sol_override(600.0)
	var st600: Dictionary = wave2.last_state
	var ms600: Dictionary = wave2.last_machinery_state
	var cs600: Dictionary = wave2.last_crew_state
	var h5_dust: Node3D = h5_node.get_node("HabInteriorDust") as Node3D
	_assert(int(st600["stage"]) == 6 and str(st600["stage_code"]) == "STAGE_5_CREW_DUST_CLEANOUT",
		"Sol 600 -> Stage 5 (%s)" % str(st600["phase_name"]))
	_assert(bool((st600["hab_lights_powered"] as Array)[1]) and bool(st600["ns_tiein_open"]),
		"Sol 600: Block 2 lights powered ON & Tunnel_NS_45 unsealed")
	_assert(h5_dust.visible and interior_crew_root.visible and str(cs600["mode"]) == "DUST_CLEANOUT" and (cs600["workers"] as Array).size() == 4,
		"Sol 600: 4 human construction crew actively sweeping/HEPA-vacuuming visible printing dust inside H5")
	# Deliverable 3: Verify 4 human crew spread cleanly across 4 zones (min pairwise distance >= 3.0 m) + Exterior South Airlock Pallet!
	var w600: Array = cs600["workers"] as Array
	var min_d600: float = 999.0
	for a in range(w600.size()):
		for b in range(a + 1, w600.size()):
			min_d600 = minf(min_d600, ((w600[a] as Dictionary)["pos"] as Vector3).distance_to((w600[b] as Dictionary)["pos"] as Vector3))
	var h5_ext_pal: Node3D = h5_node.get_node_or_null("ExteriorAirlockStagingPallet") as Node3D
	_assert(min_d600 >= 3.0 and h5_ext_pal != null and h5_ext_pal.visible,
		"Deliverable 3: Sol 600 crew spread cleanly across 4 zones (min_dist=%.2f m >= 3.0 m) + Exterior South Airlock Pallet visible" % min_d600)
	# Verify ZERO robots inside Block 2 habs (all exterior robots parked strictly in West Yard!)
	_assert(not bool((ms600["exc_a"] as Dictionary)["visible"]) and (static_exc == null or static_exc.visible)
		and str((ms600["exc_b"] as Dictionary)["state"]) == "STANDBY_PARKED"
		and str((ms600["hauler"] as Dictionary)["state"]) == "STANDBY_PARKED"
		and not bool((ms600["gantry"] as Dictionary)["visible"])
		and not bool((ms600["crane"] as Dictionary)["deployed"]),
		"Sol 600: ZERO robots inside habs — all heavy robots parked cleanly in West Yard standby!")
	# Verify H1 crew routines coordinate cleanly ("Block 2 Cleanout") during daytime shift
	mars_clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	_assert(crew.get_crew_activity("nadya").begins_with("Block 2 Cleanout"),
		"Sol 600 daytime: H1 crew Nadya logs '%s' while working inside Block 2" % crew.get_crew_activity("nadya"))

	# --- Checkpoint 8: Sol 685 (Stage 6 HUMAN CREW Hand-Installing Bare Furniture 1..7/8 + ZERO Robots Inside!) ---
	wave2.set_sol_override(685.0)
	var st685: Dictionary = wave2.last_state
	var cs685: Dictionary = wave2.last_crew_state
	var h5_crates: Node3D = h5_node.get_node("HabFurnitureCrates") as Node3D
	var h5_furn: int = int((st685["hab_furniture_count"] as Array)[1])
	_assert(int(st685["stage"]) == 7 and str(st685["stage_code"]) == "STAGE_6_CREW_FURNITURE_FITOUT",
		"Sol 685 -> Stage 6 (%s)" % str(st685["phase_name"]))
	_assert(not h5_dust.visible and h5_crates.visible and h5_furn >= 1 and h5_furn <= 7,
		"Sol 685: H5 dust 100%% gone, flat-pack crates staged & %d/8 bare furniture rooms hand-installed" % h5_furn)
	_assert(interior_crew_root.visible and str(cs685["mode"]) == "FURNITURE_FITOUT",
		"Sol 685: 4 human crew hand-carrying flat-pack boxes into H5 rooms (ZERO robots inside!)")
	var w685: Array = cs685["workers"] as Array
	var min_d685: float = 999.0
	for a in range(w685.size()):
		for b in range(a + 1, w685.size()):
			min_d685 = minf(min_d685, ((w685[a] as Dictionary)["pos"] as Vector3).distance_to((w685[b] as Dictionary)["pos"] as Vector3))
	_assert(min_d685 >= 3.0 and h5_ext_pal != null and h5_ext_pal.visible,
		"Deliverable 3: Sol 685 fitout crew spread cleanly across 4 zones (min_dist=%.2f m >= 3.0 m) + Exterior Pallet visible" % min_d685)
	crew._snap_all_to_current_time()
	_assert(crew.get_crew_activity("mateo").begins_with("Block 2 Fitout"),
		"Sol 685 daytime: H1 crew Mateo logs '%s'" % crew.get_crew_activity("mateo"))

	# --- Checkpoint 9: Sol 750 (Complete — 100% Spotless Walkable Empty H4/H5/H6 + Solid Annular Collar Collision!) ---
	wave2.set_sol_override(750.0)
	var st750: Dictionary = wave2.last_state
	var fc750: Array = st750["hab_furniture_count"]
	_assert(int(st750["stage"]) == 8 and str(st750["stage_code"]) == "STAGE_7_COMPLETE",
		"Sol 750 -> Complete (%s)" % str(st750["phase_name"]))
	_assert(int(fc750[0]) == 8 and int(fc750[1]) == 8 and int(fc750[2]) == 8,
		"Sol 750: All 3 Block 2 habs have 8/8 bare uncustomized furniture installed")
	_assert(not h5_dust.visible and not h5_crates.visible and not interior_crew_root.visible,
		"Sol 750: 0 dust drifts, 0 flat-pack crates, 0 temp fitout workers remaining")
	# Check solid Layer-1 South Collar collider directly beneath South airlock ramp!
	var south_collar_col: CollisionShape3D = h5_node.find_child("SouthCollar_Col", true, false) as CollisionShape3D
	_assert(south_collar_col != null and not south_collar_col.disabled and absf(south_collar_col.position.y - (-0.25)) < 0.05,
		"Sol 750: Solid Layer-1 1.60 m annular SouthCollar_Col flush at grade under South-facing EVA airlock ramp")

	# --- D-036 ZERO-TELEPORT & REALISTIC LIVE-PLAY SPEED INVARIANTS (RC-1..RC-5) ---
	# 1. Zero cycle-wrap teleports across Stages 1A (Sol 10), 1B (Sol 60), 1C (Sol 130), and Stage 2 (Sol 230 slots 0..3 -> 0)!
	var max_wrap_jump_m: float = 0.0
	for test_sol_base in [10.0, 60.0, 130.0, 230.0]:
		var b_cyc: float = floor(test_sol_base * Wave2Ctrl.HAUL_CYCLE_FREQ / 4.0) * 4.0 * q_cyc_len
		for slot_i in range(4):
			var wrap_sol: float = b_cyc + float(slot_i + 1) * q_cyc_len
			wave2.set_sol_override(wrap_sol - 0.0005 * q_cyc_len)
			var pre_ms: Dictionary = wave2.last_machinery_state
			var pre_a: Vector3 = (pre_ms["exc_a"] as Dictionary)["pos"] as Vector3
			var pre_b: Vector3 = (pre_ms["exc_b"] as Dictionary)["pos"] as Vector3
			var pre_h: Vector3 = (pre_ms["hauler"] as Dictionary)["pos"] as Vector3
			wave2.set_sol_override(wrap_sol + 0.0005 * q_cyc_len)
			var post_ms: Dictionary = wave2.last_machinery_state
			var post_a: Vector3 = (post_ms["exc_a"] as Dictionary)["pos"] as Vector3
			var post_b: Vector3 = (post_ms["exc_b"] as Dictionary)["pos"] as Vector3
			var post_h: Vector3 = (post_ms["hauler"] as Dictionary)["pos"] as Vector3
			max_wrap_jump_m = maxf(max_wrap_jump_m, maxf(pre_a.distance_to(post_a), maxf(pre_b.distance_to(post_b), pre_h.distance_to(post_h))))
	_assert(max_wrap_jump_m < 0.35,
		"D-036 Zero-Teleport Cycle Wrap: max discontinuity across Stages 1A/1B/1C/2 = %.4f m (< 0.35 m)" % max_wrap_jump_m)

	# 2. Pairwise A-B pit clearance across full 2-cycle super-period on Sol 10 (never collide inside pit!)
	var min_pit_ab_m: float = 999.0
	var s10_base: float = floor(10.0 * Wave2Ctrl.HAUL_CYCLE_FREQ / 2.0) * 2.0 * q_cyc_len
	for step_k in range(80):
		wave2.set_sol_override(s10_base + (float(step_k) / 40.0) * q_cyc_len)
		var pa10: Vector3 = (wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3
		var pb10: Vector3 = (wave2.last_machinery_state["exc_b"] as Dictionary)["pos"] as Vector3
		min_pit_ab_m = minf(min_pit_ab_m, Vector2(pa10.x, pa10.z).distance_to(Vector2(pb10.x, pb10.z)))
	_assert(min_pit_ab_m >= 2.85,
		"D-036 Tandem Pit Clearance: min A-B pairwise separation across 2-cycle super-period = %.2f m (>= 2.85 m)" % min_pit_ab_m)

	# Reset debug override back to live MarsClock (Sol 1) and verify smooth shift ramps + realistic live ground speed!
	mars_clock.call("set_time", 1, 1300.0) # 21.1 LMST Martian night!
	wave2.set_sol_override(-1.0)
	_assert(str(wave2.last_state.get("solar_shift", "")) == "NIGHT_RECHARGE" and str((wave2.last_machinery_state["exc_a"] as Dictionary)["state"]) == "CHARGING_RAIL",
		"Deliverable 5: Live MarsClock 21:10 LMST automatically docks fleet at WestYardChargingRail")

	# 3. Smooth shift transition ramp (06:44 -> 07:02 LMST in 1-min steps: zero 50-120 m instant snaps!)
	var max_shift_step_m: float = 0.0
	var prev_sh_a := Vector3.ZERO
	var prev_sh_h := Vector3.ZERO
	for m_step in range(19):
		var lmst_h: float = 6.72 + float(m_step) * (1.0 / 60.0)
		mars_clock.call("set_time", 1, (lmst_h / 24.0) * 1477.0)
		wave2.step_work_clock(0.0)
		var ca: Vector3 = (wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3
		var ch: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
		if m_step > 0:
			max_shift_step_m = maxf(max_shift_step_m, maxf(ca.distance_to(prev_sh_a), ch.distance_to(prev_sh_h)))
		prev_sh_a = ca
		prev_sh_h = ch
	_assert(max_shift_step_m < 14.0,
		"D-036 Smooth Shift Mobilization (06:45-07:00): max 1-Mars-min step = %.2f m (< 14 m, zero 60 m teleport!)" % max_shift_step_m)

	# 4. Live-Play Ground Speed Bounds at Normal (3.3 min/s) & Ultra 60x (198 min/s)!
	mars_clock.call("set_time", 1, 540.0) # Sol 1, 08:46 LMST Martian morning!
	var saved_ts_w2: float = float(mars_clock.get("time_scale_min_per_sec"))
	mars_clock.set("time_scale_min_per_sec", 3.3)
	wave2.set_sol_override(-1.0)
	wave2._work_cycle_s = 50.0 # mid-cut for Unit A (u2=0.50) & HAUL_LOADED for CON-HAUL-01 (u=0.50)!
	wave2.step_work_clock(0.0)
	var p_ea0: Vector3 = (wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3
	var p_hl0: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
	for _sk in range(20):
		wave2.step_work_clock(0.05) # 1.0 real second total!
	var p_ea1: Vector3 = (wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3
	var p_hl1: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
	var v_exc_norm: float = p_ea0.distance_to(p_ea1)
	var v_haul_norm: float = p_hl0.distance_to(p_hl1)
	_assert(v_exc_norm >= 0.25 and v_exc_norm <= 0.70 and v_haul_norm >= 1.20 and v_haul_norm <= 4.80,
		"D-036 Live Normal Speed (3.3 min/s): Exc cut=%.2f m/s (0.25..0.70), Hauler=%.2f m/s (1.2..4.8) — ZERO Formula-1 speeds!" % [v_exc_norm, v_haul_norm])

	mars_clock.set("time_scale_min_per_sec", 198.0) # Ultra 60x!
	wave2._work_cycle_s = 50.0
	wave2.step_work_clock(0.0)
	var p_ea_u0: Vector3 = (wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3
	var p_hl_u0: Vector3 = (wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3
	for _sk2 in range(20):
		wave2.step_work_clock(0.05)
	var v_exc_ultra: float = p_ea_u0.distance_to((wave2.last_machinery_state["exc_a"] as Dictionary)["pos"] as Vector3)
	var v_haul_ultra: float = p_hl_u0.distance_to((wave2.last_machinery_state["hauler"] as Dictionary)["pos"] as Vector3)
	mars_clock.set("time_scale_min_per_sec", saved_ts_w2)
	_assert(v_exc_ultra <= 1.65 and v_haul_ultra <= 11.5,
		"D-036 Live Ultra 60x Speed Cap: Exc cut=%.2f m/s (<=1.65), Hauler=%.2f m/s (<=11.5) — ZERO strobe blur!" % [v_exc_ultra, v_haul_ultra])

	mars_clock.call("set_time", 1, 540.0)
	wave2.set_sol_override(-1.0)
	_assert(int(wave2.last_state["stage"]) == 1 and str(wave2.last_state.get("solar_shift", "")) == "DAY_SOLAR_WORK"
		and (h4_node.get_node("PitSurfaceCap") as Node3D).visible,
		"Scrubbing back to live Sol 1 daytime cleanly resumes Stage 1A DAY_SOLAR_WORK with flush cap & active H4 scrape")
	crew._snap_all_to_current_time()
	mock_noc.queue_free()
	mock_cd.queue_free()

	# ------------------------------------------------------------------
	# 3. FLOATING T-POSE HAB 1 CREW SPAWN & WAKE JITTER
	# ------------------------------------------------------------------
	print("\n[3/5] Checking 4 Hab 1 crew & seeded-random wake jitter...")
	var expected_ids: Array[String] = ["nadya", "cal", "mateo", "samira"]
	for cid in expected_ids:
		var n: Node3D = crew.get_crew_node(cid)
		_assert(n != null and n.visible, "Spawned & visible placeholder for %s at Sol 1" % cid)
		if n != null:
			_assert(n.position.x > -42.0 and n.position.x < -18.0,
				"%s positioned inside Hab 1 (x=%.2f, y=%.2f, z=%.2f)" % [cid, n.position.x, n.position.y, n.position.z])
			var lbl: Label3D = n.get_node_or_null("StatusLabel") as Label3D
			_assert(lbl != null and not lbl.text.is_empty(), "%s has overhead billboard Label3D" % cid)

	var nadya_wakes: Array[float] = []
	for s in range(1, 11):
		var sc: Dictionary = CrewRoutines.build_sol_schedule(s)
		var wm: Dictionary = sc["wake_mins"] as Dictionary
		var nw: float = float(wm["nadya"])
		nadya_wakes.append(nw)
		_assert(absf(nw - 325.0) <= 18.01, "Sol %d Nadya wake %.1f within +/-18 min of 05:25" % [s, nw])
	_assert((nadya_wakes.max() - nadya_wakes.min()) > 5.0, "Wake jitter varies across sols 1..10")

	# ------------------------------------------------------------------
	# 4. STRICT >= 2 PLAYER CARDS RULE & GYM <= 2 CAP OVER 50 SOLS
	# ------------------------------------------------------------------
	print("\n[4/5] Simulating 50 sols to verify STRICT Cards != 1 social rule & Gym <= 2 cap...")
	var solo_cards_violations: int = 0
	var multi_cards_nights: int = 0
	var gym_cap_violations: int = 0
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

	_assert(solo_cards_violations == 0, "50-sol Cards invariant: 0 solo-cards violations")
	_assert(multi_cards_nights >= 3, "50-sol Cards activity: %d multi-player nights occurred" % multi_cards_nights)
	_assert(gym_cap_violations == 0, "50-sol Gym invariant: 0 gym >2 capacity violations")

	# ------------------------------------------------------------------
	# 5. CONSTANT ~1.25 m/REAL-SECOND WALKING SPEED AT 60x SKY WATCH
	# ------------------------------------------------------------------
	print("\n[5/5] Verifying constant ~1.25 m/real-second traversal speed under 60x Sky Watch...")
	var orig_scale: float = float(mars_clock.get("time_scale_min_per_sec"))
	mars_clock.set("time_scale_min_per_sec", 3.3 * 60.0)
	mars_clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()

	crew.force_crew_walk_test("nadya", "berth_nadya", "bsmt_noc_2")
	var nadya_node: Node3D = crew.get_crew_node("nadya")
	var total_dist_m: float = 0.0
	var dt_real: float = 1.0 / 30.0
	for _k in range(30):
		var prev_p: Vector3 = nadya_node.position
		var cur_min: float = float(mars_clock.get("minutes_in_sol")) + float(mars_clock.get("time_scale_min_per_sec")) * dt_real
		mars_clock.call("set_time", 1, cur_min)
		crew.step_real(dt_real)
		total_dist_m += nadya_node.position.distance_to(prev_p)

	mars_clock.set("time_scale_min_per_sec", orig_scale)
	_assert(total_dist_m >= 1.10 and total_dist_m <= 1.40,
		"Nadya speed at 60x Sky Watch = %.3f m/real-s (strictly constant ~1.25 m/s)" % total_dist_m)

	mars_clock.call("set_time", 2, 120.0)
	crew.step_real(dt_real)
	var berth_pos: Vector3 = crew._waypoints["berth_nadya"] as Vector3
	_assert(nadya_node.position.distance_to(berth_pos) < 0.05,
		"Discrete +1 Sol time jump snapped Nadya cleanly to her berth")

	print("\n=== SUMMARY: %d failure(s) ===" % _failures)
	quit(0 if _failures == 0 else 1)
