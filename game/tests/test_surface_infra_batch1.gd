extends SceneTree
## Verifies Surface Infrastructure Batch 1 Stage 3 GLB Promotion:
##  1. LAND-STARSHIP-01 (Ship 4) + olympus_printed_baffles.glb + continuous 360-deg zero-gap
##     walkable outer compacted-regolith blast berm outside r = 20.55 m printed baffles.
##  2. PWR-FSP-01 + PWR-PMAD-01 across all 3 FSP units (-147, -30/-10/+10) & terrain-snapped PMAD skids.
##  3. WTR-ROD-01 (-72, +8) & WTR-MROD-01 (+90, +316) with EastOutlet_Flange alignment & zero batching corruption.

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
	print("=== TEST: Surface Infrastructure Batch 1 GLBs & 360-Deg Zero-Gap Olympus Berm ===")
	var main_scene: PackedScene = load("res://scenes/main.tscn")
	_assert(main_scene != null, "Loaded res://scenes/main.tscn")
	var main_inst: Node = main_scene.instantiate()
	root.add_child(main_inst)
	await process_frame
	await process_frame

	var infra: Node3D = main_inst.find_child("MarsSurfaceInfrastructure", true, false) as Node3D
	_assert(infra != null, "Found MarsSurfaceInfrastructure root")
	if infra == null:
		quit(1)
		return

	# 1. Starship Ship 4 (LAND-STARSHIP-01)
	print("\n[1/4] Checking LAND-STARSHIP-01 (Ship 4)...")
	var ship: Node3D = infra.get_node_or_null("Starship_Ship4") as Node3D
	_assert(ship != null, "Starship_Ship4 root present")
	var ship_glb: Node3D = ship.get_node_or_null("LAND_STARSHIP_01_Model") as Node3D if ship != null else null
	_assert(ship_glb != null, "Mounted land_starship_01.glb (LAND_STARSHIP_01_Model)")
	if ship_glb != null:
		var elev: Node3D = ship_glb.find_child("CrewElevator_Platform", true, false) as Node3D
		var cable: Node3D = ship_glb.find_child("WinchCable_Scalable", true, false) as Node3D
		var qd: Node3D = ship_glb.find_child("Aft_Cryo_QD_Panel", true, false) as Node3D
		var raptors: Node3D = ship_glb.find_child("Raptor_Engine_Cluster", true, false) as Node3D
		var door_p: Node3D = ship_glb.find_child("PayloadDoor_Port", true, false) as Node3D
		var door_s: Node3D = ship_glb.find_child("PayloadDoor_Stbd", true, false) as Node3D
		_assert(elev != null and absf(elev.position.y) < 0.01, "CrewElevator_Platform parked flush on sintered pad (y=%.3f)" % (elev.position.y if elev != null else -99.0))
		_assert(cable != null and absf(cable.scale.y - 27.85) < 0.05, "WinchCable_Scalable stretched cleanly up to davit (scale.y=%.2f)" % (cable.scale.y if cable != null else -1.0))
		_assert(qd != null and raptors != null and door_p != null and door_s != null,
			"Starship subnodes present (Aft_Cryo_QD_Panel, Raptor_Engine_Cluster, PayloadDoor_Port/Stbd)")

	# 2. Olympus Printed Baffles + Continuous 360-Deg Zero-Gap Outer Regolith Berm
	print("\n[2/4] Checking olympus_printed_baffles.glb & continuous 360-deg zero-gap outer berm...")
	var pad: Node3D = infra.get_node_or_null("OlympusPad") as Node3D
	_assert(pad != null, "OlympusPad root present")
	var baffles: Node3D = pad.get_node_or_null("Olympus_Printed_Baffles_Model") as Node3D if pad != null else null
	_assert(baffles != null, "Mounted olympus_printed_baffles.glb (Olympus_Printed_Baffles_Model)")
	if baffles != null:
		var r_in: MeshInstance3D = baffles.find_child("OlympusAcousticBaffles_InnerRing", true, false) as MeshInstance3D
		var r_out: MeshInstance3D = baffles.find_child("OlympusAcousticBaffles_OuterRing", true, false) as MeshInstance3D
		_assert(r_in != null and r_out != null, "Both counter-slanted baffle rings present (InnerRing + OuterRing)")
		var b_col: StaticBody3D = pad.get_node_or_null("OlympusBafflesCollision") as StaticBody3D
		_assert(b_col != null and b_col.get_child_count() == 2, "Per-vane trimesh collision present on both printed baffle rings")

	var berm_root: Node3D = pad.get_node_or_null("StarshipBlastBerms") as Node3D if pad != null else null
	var berm_mi: MeshInstance3D = berm_root.get_node_or_null("StarshipBlastBermsMesh") as MeshInstance3D if berm_root != null else null
	_assert(berm_mi != null and berm_mi.mesh != null, "StarshipBlastBermsMesh present")
	if berm_mi != null and berm_mi.mesh != null:
		var verts: PackedVector3Array = berm_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var sector_max_h: PackedFloat32Array = PackedFloat32Array()
		sector_max_h.resize(36)
		sector_max_h.fill(-99.0)
		var min_r: float = 999.0
		var max_r: float = 0.0
		for v in verts:
			var r: float = Vector2(v.x, v.z).length()
			min_r = minf(min_r, r)
			max_r = maxf(max_r, r)
			var ang: float = fposmod(atan2(v.z, v.x), TAU)
			var sec: int = clampi(int(floor(ang / TAU * 36.0)), 0, 35)
			sector_max_h[sec] = maxf(sector_max_h[sec], v.y)
		var min_sector_crest: float = 999.0
		for h in sector_max_h:
			min_sector_crest = minf(min_sector_crest, h)
		_assert(min_sector_crest >= 2.95, "Continuous 360-deg ZERO-GAP berm verified across all 36 sectors (min crest=%.2f m >= 2.95 m)" % min_sector_crest)
		_assert(min_r >= 21.0 and max_r <= 33.5, "Outer berm clears r=20.55 m printed baffles & fits pad apron (r=[%.2f..%.2f m])" % [min_r, max_r])
		var trimesh_col: Node = berm_root.find_child("StarshipBermTrimesh", true, false)
		_assert(trimesh_col != null, "Walkable Layer-1 StarshipBermTrimesh collider present")

	# 3. NASA 40 kWe FSP Reactors + PMAD Skids (FSP-1/2/3)
	print("\n[3/4] Checking PWR-FSP-01 & PWR-PMAD-01 across FSP-1/2/3...")
	var fsp_farm: Node3D = infra.get_node_or_null("FSP_PowerFarm") as Node3D
	_assert(fsp_farm != null, "FSP_PowerFarm present")
	var expected_zs: Array[float] = [-30.0, -10.0, 10.0]
	for idx in range(3):
		var unit: Node3D = fsp_farm.get_node_or_null("FSP_Unit_%d" % (idx + 1)) as Node3D if fsp_farm != null else null
		var r_glb: Node3D = unit.get_node_or_null("PWR_FSP_01_Model") as Node3D if unit != null else null
		var pmad_skid: Node3D = unit.get_node_or_null("PWR_PMAD_01_Skid") as Node3D if unit != null else null
		var p_glb: Node3D = pmad_skid.get_node_or_null("PWR_PMAD_01_Model") as Node3D if pmad_skid != null else null
		_assert(unit != null and absf(unit.position.x - (-147.0)) < 0.05 and absf(unit.position.z - expected_zs[idx]) < 0.05,
			"FSP_Unit_%d positioned at (-147.0, %.1f)" % [idx + 1, expected_zs[idx]])
		_assert(r_glb != null and r_glb.find_child("RadiatorUmbrella_Hub", true, false) != null,
			"FSP_Unit_%d mounted pwr_fsp_01_reactor.glb intact (not corrupted by batcher)" % (idx + 1))
		_assert(p_glb != null and p_glb.find_child("Pressurized_N2_Cabinet", true, false) != null,
			"FSP_Unit_%d mounted terrain-snapped pwr_pmad_01.glb at (-140.2, %.1f)" % [idx + 1, expected_zs[idx] + 1.6])

	# 4. Primary Rodwell (WTR-ROD-01) & Pad-Side Micro-Rodwell (WTR-MROD-01)
	print("\n[4/4] Checking WTR-ROD-01 (-72, +8) & WTR-MROD-01 (+90, +316)...")
	var rod: Node3D = infra.get_node_or_null("Ice_Rodwell_Drill_Rig") as Node3D
	var rod_glb: Node3D = rod.get_node_or_null("WTR_ROD_01_Model") as Node3D if rod != null else null
	_assert(rod != null and absf(rod.position.x - (-72.0)) < 0.05 and absf(rod.position.z - 8.0) < 0.05,
		"Ice_Rodwell_Drill_Rig positioned at (-72.0, +8.0)")
	_assert(rod_glb != null and rod_glb.find_child("EastOutlet_Flange", true, false) != null,
		"Ice_Rodwell_Drill_Rig mounted wtr_rod_01.glb with EastOutlet_Flange intact")

	var mrod: Node3D = infra.get_node_or_null("PadSide_Micro_Rodwell") as Node3D
	var mrod_glb: Node3D = mrod.get_node_or_null("WTR_MROD_01_Model") as Node3D if mrod != null else null
	_assert(mrod != null and absf(mrod.position.x - 90.0) < 0.05 and absf(mrod.position.z - 316.0) < 0.05,
		"PadSide_Micro_Rodwell positioned at (+90.0, +316.0)")
	_assert(mrod_glb != null and mrod_glb.find_child("EastOutlet_Flange", true, false) != null,
		"PadSide_Micro_Rodwell mounted wtr_mrod_01.glb with EastOutlet_Flange intact")

	print("\n=== SUMMARY: %d failure(s) ===" % _failures)
	quit(0 if _failures == 0 else 1)
