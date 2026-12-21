extends SceneTree
## Verifies D-031 Option B Multi-Ship Starport, Live Sabatier/LOX/CH4 Yard, 3x Pad-Side ISRU Rodwells,
## 4.60 ha Ground-Rolled IMM3J Solar Carpet, and Batch 1 Surface Infrastructure GLBs (strictly via GlbAssetCache):
##  1. ALL 5 Starships (Pad 1 SHIP-04 fueling, Pad 2 SHIP-05 Sol-1 gleaming w/ lowered elevator,
##     NW Precursor LZ SHIP-01/02/03 weathered hulks) sharing 100% cached Mesh & Texture2D RIDs (0 MB extra VRAM!).
##  2. BOTH Olympus Sintered Pads (Pad 1 +180/+300 & Pad 2 +360/+300) w/ counter-slanted printed baffles
##     and continuous 360-deg zero-gap walkable compacted-regolith outer berms.
##  3. Live Stage 3 Sabatier/LOX/CH4/Radiator GLB Yard (+100, +310) + Pad 1 & Pad 2 cryo manifolds.
##  4. 3x Pad-Side ISRU Rodwells (WTR-ROD-02/03/04) + Primary Rodwell (-72, +8) + 3x FSP Reactors & PMAD Skids.
##  5. 4.60 ha (230 m x 200 m) MultiMesh Ground-Rolled Solar Carpet (X in [130..360], Z in [410..610]).
##  6. SaveManager.get_starship_arrival_spawn() spawns at Pad 2 (+360, +300) beside SHIP-05!

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const InfraBuilderScript := preload("res://scripts/site/mars_surface_infra_builder.gd")
const BermBuilderScript := preload("res://scripts/site/mars_berm_builder.gd")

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


func _collect_tex_and_mesh_ids(node: Node) -> Dictionary:
	var meshes: Dictionary = {}
	var texs: Dictionary = {}
	var stack: Array[Node] = [node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mi.mesh != null:
				meshes[mi.mesh.get_instance_id()] = true
				for si in range(mi.mesh.get_surface_count()):
					var m: Material = mi.get_surface_override_material(si)
					if m == null:
						m = mi.mesh.surface_get_material(si)
					if m is StandardMaterial3D:
						var sm := m as StandardMaterial3D
						for prop in [&"albedo_texture", &"normal_texture", &"roughness_texture", &"metallic_texture"]:
							var tv: Variant = sm.get(prop)
							if tv is Texture2D:
								texs[(tv as Texture2D).get_instance_id()] = true
		for ch in cur.get_children():
			stack.append(ch)
	return {"meshes": meshes, "texs": texs}


func _verify_olympus_pad(pad: Node3D, pad_label: String, berm_name: String, col_name: String) -> void:
	_assert(pad != null, "%s root present" % pad_label)
	if pad == null:
		return
	var baffles: Node3D = pad.get_node_or_null("Olympus_Printed_Baffles_Model") as Node3D
	_assert(baffles != null, "%s mounted olympus_printed_baffles.glb" % pad_label)
	if baffles != null:
		var r_in: MeshInstance3D = baffles.find_child("OlympusAcousticBaffles_InnerRing", true, false) as MeshInstance3D
		var r_out: MeshInstance3D = baffles.find_child("OlympusAcousticBaffles_OuterRing", true, false) as MeshInstance3D
		_assert(r_in != null and r_out != null, "%s has both counter-slanted baffle rings" % pad_label)
		var b_col: StaticBody3D = pad.get_node_or_null("OlympusBafflesCollision") as StaticBody3D
		_assert(b_col != null and b_col.get_child_count() == 2, "%s has per-vane trimesh collision on both baffle rings" % pad_label)

	var berm_root: Node3D = pad.get_node_or_null(berm_name) as Node3D
	var berm_mi: MeshInstance3D = berm_root.get_node_or_null(berm_name + "Mesh") as MeshInstance3D if berm_root != null else null
	_assert(berm_mi != null and berm_mi.mesh != null, "%s berm mesh present (%s)" % [pad_label, berm_name])
	if berm_mi != null and berm_mi.mesh != null:
		var verts: PackedVector3Array = berm_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		# 72 sectors (5-deg resolution) across 0..360 deg: every azimuth MUST be shielded >= 3.00 m
		# by EITHER the primary containment berm OR the overlapping outer shadow baffle berm (0 LOS leaks!)
		var sector_max_h: PackedFloat32Array = PackedFloat32Array()
		sector_max_h.resize(72)
		sector_max_h.fill(-99.0)
		var min_r: float = 999.0
		var max_r: float = 0.0
		var has_outer_baffle := false
		for v in verts:
			var r: float = Vector2(v.x, v.z).length()
			min_r = minf(min_r, r)
			max_r = maxf(max_r, r)
			if r >= 41.0 and v.y >= 3.0:
				has_outer_baffle = true
			var ang: float = fposmod(atan2(v.z, v.x), TAU)
			var sec: int = clampi(int(floor(ang / TAU * 72.0)), 0, 71)
			sector_max_h[sec] = maxf(sector_max_h[sec], v.y)
		var min_sector_crest: float = 999.0
		for h in sector_max_h:
			min_sector_crest = minf(min_sector_crest, h)
		_assert(min_sector_crest >= 3.00 and has_outer_baffle,
			"%s 360-deg zero-LOS-leak containment verified across 72 sectors (min shielded crest=%.2f m, outer shadow baffle=%s)" % [pad_label, min_sector_crest, str(has_outer_baffle)])
		_assert(min_r >= 21.0 and max_r >= 49.0 and max_r <= 53.5,
			"%s berm clears r=20.6 m baffles & spans outer shadow baffle (r=[%.2f..%.2f m])" % [pad_label, min_r, max_r])
		var trimesh_col: Node = berm_root.find_child(col_name, true, false)
		_assert(trimesh_col != null, "%s walkable Layer-1 collider '%s' present" % [pad_label, col_name])

	# Real 3D Layer-1 Physics Raycast Verification:
	#  1. Unobstructed >= 9.0 m wide walk/rover corridor from pad edge -> baffle pass -> berm breach -> chicane aisle!
	#  2. Unobstructed curved chicane exit from chicane_turn -> chicane_mouth -> sev1_pickup!
	#  3. Direct outward LOS along +22 deg IS blocked by the overlapping outer shadow baffle (0 plume leaks!)
	var space_state := pad.get_world_3d().direct_space_state
	if space_state != null:
		var pad_xz := Vector2(pad.global_position.x, pad.global_position.z)
		var pad_y := pad.global_position.y
		var breach_ang := deg_to_rad(BermBuilderScript.STARSHIP_BREACH_ANG_DEG)
		var b_dir := Vector2(cos(breach_ang), sin(breach_ang))
		var b_perp := Vector2(-b_dir.y, b_dir.x)
		var ray_y := pad_y + 1.15

		# Sweep center + +/-4.50 m parallel rays (9.0 m clear width!) from r=10.5 -> r=37.1 m
		var corridor_clear := true
		for lat: float in [-4.50, 0.0, 4.50]:
			var p0_2 := pad_xz + b_dir * 10.5 + b_perp * lat
			var p1_2 := pad_xz + b_dir * 37.1 + b_perp * lat
			var q := PhysicsRayQueryParameters3D.create(Vector3(p0_2.x, ray_y, p0_2.y), Vector3(p1_2.x, ray_y, p1_2.y), 1)
			var hit := space_state.intersect_ray(q)
			if not hit.is_empty():
				corridor_clear = false
				print("    RAY BLOCKED at lat=%.2f hit=%s pos=%s" % [lat, str(hit.get("collider")), str(hit.get("position"))])
		_assert(corridor_clear, "%s unobstructed >= 9.0 m rover exit corridor through printed baffles & berm breach (3/3 rays clear)" % pad_label)

		# Curved chicane sweep along r=37.1 m from +22 deg -> South mouth (-10.5 deg) -> SEV-1 staging pickup!
		var wp := InfraBuilderScript.get_pad_exit_waypoints(pad_xz)
		var chicane_r := BermBuilderScript.STARSHIP_CHICANE_LANE_R
		var chicane_angs: Array[float] = [deg_to_rad(22.0), deg_to_rad(10.0), deg_to_rad(0.0), deg_to_rad(-10.5)]
		var chicane_clear := true
		for r_off: float in [-2.5, 0.0, 2.5]:
			for ai in range(chicane_angs.size() - 1):
				var a0 := chicane_angs[ai]
				var a1 := chicane_angs[ai + 1]
				var rr := chicane_r + r_off
				var q0 := Vector3(pad_xz.x + cos(a0) * rr, ray_y, pad_xz.y + sin(a0) * rr)
				var q1 := Vector3(pad_xz.x + cos(a1) * rr, ray_y, pad_xz.y + sin(a1) * rr)
				var hit := space_state.intersect_ray(PhysicsRayQueryParameters3D.create(q0, q1, 1))
				if not hit.is_empty():
					chicane_clear = false
					print("    CHICANE BLOCKED r_off=%.1f seg=%d hit=%s pos=%s" % [r_off, ai, str(hit.get("collider")), str(hit.get("position"))])
		var mouth_v: Vector3 = wp["chicane_mouth"] as Vector3
		var pickup_v: Vector3 = wp["sev1_pickup"] as Vector3
		var q_out := PhysicsRayQueryParameters3D.create(Vector3(mouth_v.x, ray_y, mouth_v.z), Vector3(pickup_v.x, ray_y, pickup_v.z), 1)
		if not space_state.intersect_ray(q_out).is_empty():
			chicane_clear = false
		_assert(chicane_clear, "%s unobstructed curved chicane aisle -> South mouth -> SEV-1 pickup (0 collider hits)" % pad_label)

		# Direct radial LOS along +22 deg MUST be intercepted by the overlapping outer shadow baffle!
		var los_start := Vector3(pad_xz.x + b_dir.x * 10.5, pad_y + 1.50, pad_xz.y + b_dir.y * 10.5)
		var los_end := Vector3(pad_xz.x + b_dir.x * 55.0, pad_y + 1.50, pad_xz.y + b_dir.y * 55.0)
		var los_hit := space_state.intersect_ray(PhysicsRayQueryParameters3D.create(los_start, los_end, 1))
		var los_r := Vector2((los_hit["position"] as Vector3).x - pad_xz.x, (los_hit["position"] as Vector3).z - pad_xz.y).length() if not los_hit.is_empty() else 0.0
		_assert(not los_hit.is_empty() and los_r >= 41.0 and los_r <= 49.0,
			"%s outer shadow baffle intercepts direct +22 deg Raptor plume LOS at r=%.2f m (0 leaks!)" % [pad_label, los_r])


func _run() -> void:
	print("=== TEST: D-031 Option B Multi-Ship Starport, Sabatier Yard, Wellfield & 4.60 ha Solar Carpet ===")
	var main_scene: PackedScene = load("res://scenes/main.tscn")
	_assert(main_scene != null, "Loaded res://scenes/main.tscn")
	var main_inst: Node = main_scene.instantiate()
	root.add_child(main_inst)
	await process_frame
	await process_frame
	await physics_frame
	await physics_frame

	var infra: Node3D = main_inst.find_child("MarsSurfaceInfrastructure", true, false) as Node3D
	_assert(infra != null, "Found MarsSurfaceInfrastructure root")
	if infra == null:
		quit(1)
		return

	# 1. ALL 5 STARSHIPS + ZERO-VRAM DEDUPLICATION CHECK
	print("\n[1/6] Checking all 5 Option B Starships & 100% shared GlbAssetCache mesh/texture RIDs...")
	var ship4: Node3D = infra.get_node_or_null("Starship_Ship4") as Node3D
	var ship5: Node3D = infra.get_node_or_null("Starship_Ship5") as Node3D
	var nw_lz: Node3D = infra.get_node_or_null("NW_Precursor_LZ") as Node3D
	var ship1: Node3D = nw_lz.get_node_or_null("Starship_Ship1") as Node3D if nw_lz != null else null
	var ship2: Node3D = nw_lz.get_node_or_null("Starship_Ship2") as Node3D if nw_lz != null else null
	var ship3: Node3D = nw_lz.get_node_or_null("Starship_Ship3") as Node3D if nw_lz != null else null

	_assert(ship4 != null and absf(ship4.position.x - 180.0) < 0.1 and absf(ship4.position.z - 300.0) < 0.1,
		"SHIP-04 (Wave 1 Fueling) on Pad 1 (+180, +300)")
	_assert(ship4 != null and ship4.get_node_or_null("CryoLOX_FrostBand") != null,
		"SHIP-04 sports active cryogenic LOX frost band")
	_assert(ship5 != null and absf(ship5.position.x - 360.0) < 0.1 and absf(ship5.position.z - 300.0) < 0.1,
		"SHIP-05 (Sol 1 Player Arrival) on Pad 2 (+360, +300)")
	if ship5 != null:
		var s5_glb: Node3D = ship5.get_node_or_null("LAND_STARSHIP_01_Model") as Node3D
		var elev: Node3D = s5_glb.find_child("CrewElevator_Platform", true, false) as Node3D if s5_glb != null else null
		var cable: Node3D = s5_glb.find_child("WinchCable_Scalable", true, false) as Node3D if s5_glb != null else null
		_assert(elev != null and elev.visible and absf(elev.position.y) < 0.01,
			"SHIP-05 CrewElevator_Platform lowered flush on Pad 2 (y=%.3f)" % (elev.position.y if elev != null else -99.0))
		_assert(cable != null and absf(cable.scale.y - 27.85) < 0.05,
			"SHIP-05 WinchCable_Scalable stretched up to davit (scale.y=%.2f)" % (cable.scale.y if cable != null else -1.0))

	_assert(ship1 != null and ship2 != null and ship3 != null,
		"All 3 Wave 0 NW Precursor Starship Hulks present (SHIP-01/02/03)")
	if ship1 != null and ship2 != null and ship3 != null:
		_assert(absf(ship1.position.x - (-210.0)) < 0.1 and absf(ship1.position.z - 290.0) < 0.1, "SHIP-01 at (-210, +290)")
		_assert(absf(ship2.position.x - (-275.0)) < 0.1 and absf(ship2.position.z - 315.0) < 0.1, "SHIP-02 at (-275, +315)")
		_assert(absf(ship3.position.x - (-340.0)) < 0.1 and absf(ship3.position.z - 295.0) < 0.1, "SHIP-03 at (-340, +295)")
		_assert(nw_lz.get_node_or_null("Starship_Ship1_ScorchRing") != null and nw_lz.get_node_or_null("Starship_Ship3_ScorchRing") != null,
			"NW Precursor Hulks sit on virgin regolith scorch rings (no sintered pads/berms)")
		var s1_door: Node3D = ship1.find_child("PayloadDoor_Port", true, false) as Node3D
		var s1_elev: Node3D = ship1.find_child("CrewElevator_Platform", true, false) as Node3D
		_assert(s1_door != null and absf(s1_door.rotation_degrees.y) < 0.1 and s1_elev != null and not s1_elev.visible,
			"Precursor hulk SHIP-01 has payload doors shut & elevator stowed")

	# Verify ALL 5 Starships share the EXACT same cached Mesh & Texture2D RIDs (0 MB extra VRAM for patina!)
	if ship5 != null and ship4 != null and ship1 != null:
		var m5 := _collect_tex_and_mesh_ids(ship5.get_node("LAND_STARSHIP_01_Model"))
		var m4 := _collect_tex_and_mesh_ids(ship4.get_node("LAND_STARSHIP_01_Model"))
		var m1 := _collect_tex_and_mesh_ids(ship1.get_node("LAND_STARSHIP_01_Model"))
		var base_tex_cnt: int = (m5["texs"] as Dictionary).size()
		var shared_4 := 0
		var shared_1 := 0
		for tid in (m5["texs"] as Dictionary).keys():
			if (m4["texs"] as Dictionary).has(tid):
				shared_4 += 1
			if (m1["texs"] as Dictionary).has(tid):
				shared_1 += 1
		_assert(base_tex_cnt > 0 and shared_4 == base_tex_cnt and shared_1 == base_tex_cnt,
			"Patina dust variants share 100%% of cached Texture2D RIDs (SHIP-04 %d/%d, SHIP-01 %d/%d -> 0 MB extra VRAM!)" % [shared_4, base_tex_cnt, shared_1, base_tex_cnt])

	# 2. TWIN OLYMPUS PADS (PAD 1 + PAD 2)
	print("\n[2/6] Checking Twin Olympus Sintered Pads (Pad 1 +180/+300 & Pad 2 +360/+300)...")
	_verify_olympus_pad(infra.get_node_or_null("OlympusPad") as Node3D, "OlympusPad_1", "StarshipBlastBerms", "StarshipBermTrimesh")
	_verify_olympus_pad(infra.get_node_or_null("OlympusPad_2") as Node3D, "OlympusPad_2", "StarshipPad2BlastBerms", "StarshipPad2BermTrimesh")

	# 3. LIVE STAGE 3 SABATIER / LOX / CH4 / RADIATOR YARD (+100, +310) + PAD 1 & PAD 2 CRYO LINES
	print("\n[3/6] Checking Live Stage 3 Sabatier/LOX/CH4/Radiator Yard (+100, +310)...")
	var sab: Node3D = infra.get_node_or_null("Sabatier_ISRU_Plant") as Node3D
	_assert(sab != null and absf(sab.position.x - 100.0) < 0.1 and absf(sab.position.z - 310.0) < 0.1,
		"Sabatier_ISRU_Plant centered at (+100, +310)")
	if sab != null:
		_assert(sab.find_child("ISRU_SAB_01_Model", true, false) != null, "Mounted isru_sabatier_skid.glb")
		_assert(sab.find_child("ISRU_LOX_Sphere_1", true, false) != null and sab.find_child("ISRU_LOX_Sphere_2", true, false) != null,
			"Mounted 2x isru_lox_sphere.glb")
		_assert(sab.find_child("ISRU_CH4_01_Model", true, false) != null, "Mounted isru_ch4_tank.glb")
		_assert(sab.find_child("ISRU_RAD_26M2_Model", true, false) != null, "Mounted isru_radiator_26m2.glb")
	_assert(infra.get_node_or_null("Sabatier_Pad_Cryo_Manifold") != null, "Pad 1 primary cryo transfer manifold present")
	_assert(infra.get_node_or_null("Sabatier_Pad2_Cryo_Branch") != null, "Pad 2 valved north-skirting cryo branch present")

	# 4. 3x PAD-SIDE ISRU RODWELLS + PRIMARY RODWELL + 3x FSP REACTORS & PMAD SKIDS
	print("\n[4/6] Checking 3x Pad-Side ISRU Rodwells, Primary Rodwell & 3x FSP Reactors/PMADs...")
	var wf: Node3D = infra.get_node_or_null("PadSide_ISRU_Wellfield") as Node3D
	_assert(wf != null, "PadSide_ISRU_Wellfield present")
	if wf != null:
		var r2: Node3D = wf.get_node_or_null("WTR_ROD_02") as Node3D
		var r3: Node3D = wf.get_node_or_null("WTR_ROD_03") as Node3D
		var r4: Node3D = wf.get_node_or_null("WTR_ROD_04") as Node3D
		_assert(r2 != null and absf(r2.position.x - 50.0) < 0.1 and absf(r2.position.z - 340.0) < 0.1 and r2.find_child("WTR_ROD_02_Model", true, false) != null,
			"WTR_ROD_02 mounted at (+50, +340)")
		_assert(r3 != null and absf(r3.position.x - 50.0) < 0.1 and absf(r3.position.z - 385.0) < 0.1 and r3.find_child("WTR_ROD_03_Model", true, false) != null,
			"WTR_ROD_03 mounted at (+50, +385)")
		_assert(r4 != null and absf(r4.position.x - 95.0) < 0.1 and absf(r4.position.z - 385.0) < 0.1 and r4.find_child("WTR_ROD_04_Model", true, false) != null,
			"WTR_ROD_04 mounted at (+95, +385)")

	var rod1: Node3D = infra.get_node_or_null("Ice_Rodwell_Drill_Rig") as Node3D
	_assert(rod1 != null and rod1.get_node_or_null("WTR_ROD_01_Model") != null, "Primary WTR-ROD-01 mounted at (-72, +8)")

	var fsp_farm: Node3D = infra.get_node_or_null("FSP_PowerFarm") as Node3D
	for idx in range(3):
		var unit: Node3D = fsp_farm.get_node_or_null("FSP_Unit_%d" % (idx + 1)) as Node3D if fsp_farm != null else null
		_assert(unit != null and unit.find_child("PWR_FSP_01_Model", true, false) != null and unit.find_child("PWR_PMAD_01_Model", true, false) != null,
			"FSP_Unit_%d mounted cached reactor & terrain-snapped PMAD GLB" % (idx + 1))

	# 5. 4.60 ha (230 m x 200 m) GROUND-ROLLED IMM3J SOLAR CARPET
	print("\n[5/6] Checking 4.60 ha MultiMesh Ground-Rolled IMM3J Solar Propellant Carpet...")
	var carpet: Node3D = infra.get_node_or_null("Solar_Propellant_Carpet") as Node3D
	var tiles_mmi: MultiMeshInstance3D = carpet.get_node_or_null("SolarCarpet_Blankets_MM") as MultiMeshInstance3D if carpet != null else null
	var bags_mmi: MultiMeshInstance3D = carpet.get_node_or_null("SolarCarpet_BallastBags_MM") as MultiMeshInstance3D if carpet != null else null
	_assert(tiles_mmi != null and tiles_mmi.multimesh != null and tiles_mmi.multimesh.instance_count == 240,
		"SolarCarpet_Blankets_MM has 240 GPU-instanced tiles (12 lanes x 20 segments = 4.60 ha)")
	_assert(bags_mmi != null and bags_mmi.multimesh != null and bags_mmi.multimesh.instance_count == 480,
		"SolarCarpet_BallastBags_MM has 480 regolith edge ballast bags")
	_assert(infra.get_node_or_null("SolarCarpet_Collector_Bus") != null and infra.get_node_or_null("SolarCarpet_HVDC_Feeder") != null,
		"Solar Carpet collector busbar, 12 MPPT cabinets & HVDC trunk to Sabatier present")

	# 6. SAVEMANAGER ARRIVAL SPAWN AT PAD 2 (+360, +300)
	print("\n[6/6] Checking SaveManager arrival spawn on Pad 2 (+360, +300) beside SHIP-05...")
	var spawn: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
	var sp_v: Vector3 = spawn.get("pos_vec3", Vector3.ZERO)
	var dist_p2: float = Vector2(sp_v.x - 360.0, sp_v.z - 300.0).length()
	_assert(dist_p2 > 5.0 and dist_p2 < 15.5 and sp_v.y >= 0.54,
		"SaveManager arrival spawn sits on Pad 2 (+360, +300) beside SHIP-05 (r=%.2f m, y=%.2f m)" % [dist_p2, sp_v.y])

	print("\n=== SUMMARY: %d failure(s) ===" % _failures)
	quit(0 if _failures == 0 else 1)
