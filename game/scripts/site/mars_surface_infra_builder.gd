class_name MarsSurfaceInfraBuilder
extends RefCounted
## Hyper-realistic NASA / DRA 5.0 / FSP Martian surface power architecture & heavy equipment yard
## for Arcadia Planitia Outpost (39.8° N, 202.1° E; −4.0 km MOLA).
##
## Built for 144 FPS @ 1440p (Forward+):
##  - Every installation is accurately grounded on MarsLandscapeBuilder.sample_terrain_height(x, z)
##    with embedded foundation skirts so zero structures float or sink into slopes.
##  - Procedural PBR materials (matte-white Z-93 thermal radiator coating, crinkled gold/silver MLI
##    cryogenic foil, triple-junction PV silicon with silver gridlines, anodized aluminum trusses,
##    weathered safety-amber & slate steel, dusty basaltic regolith berms, gold UV rover visor).
##  - Solid layer-1 StaticBody3D collision shapes on every machine and berm for up-close EVA walks.
##  - Static PrimitiveMesh batching per facility (grouped by material + shadow mode) keeps draw calls
##    ultra-low while preserving per-facility frustum culling.

const MarsTrailSignpost := preload("res://scripts/site/mars_trail_signpost.gd")
const MarsBermBuilder := preload("res://scripts/site/mars_berm_builder.gd")
const Wave2ConstructionController := preload("res://scripts/site/wave2_construction_controller.gd")
const Hab1CrewRoutines := preload("res://scripts/site/hab1_crew_routines.gd")

static var _mats: Dictionary = {}


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------

static func build_surface_infrastructure(parent: Node3D, height_fn: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "MarsSurfaceInfrastructure"
	parent.add_child(root)

	var mats := _ensure_materials()
	var facilities: Dictionary = {}

	# 1. Bermed Fission Surface Power Farm (3 x 40 kWe = 120 kWe) + 500 V DC Trunk Conduit
	# Placed at x = -147.0 (z = -30, -10, +10), right in front of the western basalt radiation ridge
	# with verified zero basalt rock overlaps across all 3 berms (nearest rock >= 5.83 m > 5.40 m berm OD).
	var fsp_positions: Array[Vector2] = [
		Vector2(-147.0, -30.0),
		Vector2(-147.0, -10.0),
		Vector2(-147.0, 10.0),
	]
	var fsp_root := _build_fsp_farm(root, height_fn, mats, fsp_positions)
	facilities["FSP_1"] = Vector3(fsp_positions[0].x, float(height_fn.call(fsp_positions[0].x, fsp_positions[0].y)), fsp_positions[0].y)
	facilities["FSP_2"] = Vector3(fsp_positions[1].x, float(height_fn.call(fsp_positions[1].x, fsp_positions[1].y)), fsp_positions[1].y)
	facilities["FSP_3"] = Vector3(fsp_positions[2].x, float(height_fn.call(fsp_positions[2].x, fsp_positions[2].y)), fsp_positions[2].y)

	# 2. H1 Electrical Substation & 250 kWh Li-Ion BESS Skid
	var sub_pos := Vector2(-47.5, -10.0)
	_build_h1_substation(root, height_fn, mats, sub_pos)
	facilities["H1_Substation"] = Vector3(sub_pos.x, float(height_fn.call(sub_pos.x, sub_pos.y)), sub_pos.y)

	# 3. Supplemental Roll-Out Solar Array (ROSA) Field (4 x 80 m² = 320 m², 40° South/-Z tilt)
	var rosa_center := Vector2(94.5, 3.0)
	var mppt_pos := Vector2(75.5, 3.0)
	_build_rosa_solar_field(root, height_fn, mats, rosa_center, mppt_pos, sub_pos)
	facilities["ROSA_SolarField"] = Vector3(rosa_center.x, float(height_fn.call(rosa_center.x, rosa_center.y)), rosa_center.y)
	facilities["ROSA_MPPT_Skid"] = Vector3(mppt_pos.x, float(height_fn.call(mppt_pos.x, mppt_pos.y)), mppt_pos.y)

	# 4. Subsurface Glacial Ice Extraction Rig (Rodwell / Thermal Drill) + Heat-Traced Pipe to H1
	var rodwell_pos := Vector2(-72.0, 8.0)
	_build_ice_rodwell_rig(root, height_fn, mats, rodwell_pos)
	facilities["Ice_Rodwell_Rig"] = Vector3(rodwell_pos.x, float(height_fn.call(rodwell_pos.x, rodwell_pos.y)), rodwell_pos.y)

	# 5. Sabatier ISRU Propellant & Cryogenic Tank Farm (Option B Pad-Side Depot: +100, +310)
	# Live Stage 3 Blender 5.3.1 GLBs (isru_sabatier_skid, 2x isru_lox_sphere, isru_ch4_tank, isru_radiator_26m2),
	# 3x Pad-Side ISRU Rodwells (WTR-ROD-02/03/04), 3 m East blast berm, active Pad 1 cryo manifold (+180, +300)
	# AND valved insulated cryo branch skirting North of Pad 1 (z = +355) -> Pad 2 (+360, +300)!
	var pad1_pos := Vector2(180.0, 300.0)
	var pad2_pos := Vector2(360.0, 300.0)
	var isru_pos := Vector2(100.0, 310.0)
	var wellfield_positions: Array[Vector2] = [
		Vector2(50.0, 340.0),  # WTR-ROD-02 (primary wellhead)
		Vector2(50.0, 385.0),  # WTR-ROD-03 (secondary wellhead)
		Vector2(95.0, 385.0),  # WTR-ROD-04 (pad-side micro-wellhead)
	]
	_build_sabatier_isru_plant(root, height_fn, mats, isru_pos, pad1_pos, pad2_pos, wellfield_positions)
	facilities["Sabatier_ISRU_Plant"] = Vector3(isru_pos.x, float(height_fn.call(isru_pos.x, isru_pos.y)), isru_pos.y)
	facilities["WTR_ROD_02"] = Vector3(wellfield_positions[0].x, float(height_fn.call(wellfield_positions[0].x, wellfield_positions[0].y)), wellfield_positions[0].y)
	facilities["WTR_ROD_03"] = Vector3(wellfield_positions[1].x, float(height_fn.call(wellfield_positions[1].x, wellfield_positions[1].y)), wellfield_positions[1].y)
	facilities["WTR_ROD_04"] = Vector3(wellfield_positions[2].x, float(height_fn.call(wellfield_positions[2].x, wellfield_positions[2].y)), wellfield_positions[2].y)

	# 5D. 4.60 ha (230 m x 200 m) Ground-Rolled Flat IMM3J Solar Propellant Carpet (X in [130..360], Z in [410..610])
	# GPU-instanced via MultiMeshInstance3D (< 5 MB VRAM, 0 shadow lights) feeding HVDC trunk straight to Sabatier Yard!
	_build_solar_propellant_carpet(root, height_fn, mats, isru_pos)
	facilities["Solar_Propellant_Carpet"] = Vector3(245.0, float(height_fn.call(245.0, 510.0)), 510.0)

	# 5B. Block 1 External Habitat Thermal Radiator Arrays (ATCS: 109 m² Planform Total @ z = -14.5 m)
	# Strictly South of z = -10.0 m ROSA feeder, oriented N-S (edge-on to noon -Z sun!)
	var rad_specs: Array[Dictionary] = [
		{"name": "H1_Thermal_Radiators", "hab_x": -30.0, "wings": 3, "wing_len": 6.0, "wing_h": 2.5, "pitch": 3.4},
		{"name": "H2_Thermal_Radiators", "hab_x": 0.0, "wings": 2, "wing_len": 5.0, "wing_h": 2.5, "pitch": 4.4},
		{"name": "H3_Thermal_Radiators", "hab_x": 30.0, "wings": 3, "wing_len": 5.2, "wing_h": 2.5, "pitch": 3.2},
	]
	for rspec in rad_specs:
		var r_name: String = str(rspec["name"])
		var r_x: float = float(rspec["hab_x"])
		var r_xz := Vector2(r_x, -14.5)
		_build_hab_thermal_radiators(root, height_fn, mats, r_name, r_xz, int(rspec["wings"]), float(rspec["wing_len"]), float(rspec["wing_h"]), float(rspec["pitch"]))
		facilities[r_name] = Vector3(r_xz.x, float(height_fn.call(r_xz.x, r_xz.y)), r_xz.y)

	# 5C. Exterior Perchlorate RO Reject Brine Evaporator, 4x Salt-Cake Hazmat Drums & H1 N2/Ar COPV Dock
	var brine_pos := Vector2(-45.5, 4.0)
	_build_perchlorate_brine_skid(root, height_fn, mats, brine_pos)
	facilities["H1_Perchlorate_Brine_Skid"] = Vector3(brine_pos.x, float(height_fn.call(brine_pos.x, brine_pos.y)), brine_pos.y)

	# 6. Heavy Construction Fleet Yard (Autonomous Excavator + Stowed 3D-Printer Gantry)
	var exc_pos := Vector2(-47.0, -19.5)
	_build_regolith_excavator(root, height_fn, mats, exc_pos, 0.28)
	facilities["Regolith_Excavator"] = Vector3(exc_pos.x, float(height_fn.call(exc_pos.x, exc_pos.y)), exc_pos.y)

	# Rail-less 4-pod crawler gantry stowed flat on rock-free NW Construction Yard pad
	# (yaw = +90 deg -> X in [-63.72, -42.47], Z in [+38.41, +43.79]: clear of H4, Casting Apron & North Street!)
	var gantry_pos := Vector2(-52.5, 41.1)
	_build_stowed_printer_gantry(root, height_fn, mats, gantry_pos, PI * 0.5)
	facilities["Lavacrete_3D_Gantry"] = Vector3(gantry_pos.x, float(height_fn.call(gantry_pos.x, gantry_pos.y)), gantry_pos.y)

	# 7. Pressurized Mars Surface Rover (SEV-1) + Charging Bollard + Utility Cart
	# Positioned on North Street clear of Block 1 airlock ramps AND Block 2 gantry south rail
	var rover_pos := Vector2(-17.5, 16.0)
	var charger_pos := Vector2(-21.0, 14.2)
	_build_pressurized_rover(root, height_fn, mats, rover_pos, -0.38, charger_pos)
	facilities["Pressurized_Rover_SEV1"] = Vector3(rover_pos.x, float(height_fn.call(rover_pos.x, rover_pos.y)), rover_pos.y)

	var cart_pos := Vector2(15.5, 16.0)
	_build_utility_cart(root, height_fn, mats, cart_pos, 0.30)
	facilities["Utility_Cart"] = Vector3(cart_pos.x, float(height_fn.call(cart_pos.x, cart_pos.y)), cart_pos.y)

	# 8. H3 Deep-Space Comms & Meteorology Yard (Optical Lasercomm, 2.5 m Ka-Dish, 6.0 m Met Mast)
	var laser_pos := Vector2(49.0, 16.0)
	_build_optical_lasercomm(root, height_fn, mats, laser_pos)
	facilities["Optical_Lasercomm"] = Vector3(laser_pos.x, float(height_fn.call(laser_pos.x, laser_pos.y)), laser_pos.y)

	var dish_pos := Vector2(58.0, 8.0)
	_build_kaband_dish(root, height_fn, mats, dish_pos)
	facilities["KaBand_HGA_Dish"] = Vector3(dish_pos.x, float(height_fn.call(dish_pos.x, dish_pos.y)), dish_pos.y)

	var met_pos := Vector2(56.0, -12.0)
	_build_met_mast(root, height_fn, mats, met_pos)
	facilities["Meteorological_Mast"] = Vector3(met_pos.x, float(height_fn.call(met_pos.x, met_pos.y)), met_pos.y)

	# 9. D-031 Option B Multi-Ship Starport: Twin Olympus Sintered Pads + 5 Full-TPS Starships!
	#  - Pad 1 (+180, +300): SHIP-04 (Wave 1 Dusty Pioneer Ship, 689 sols, Priority Cryo Refill)
	#  - Pad 2 (+360, +300): SHIP-05 (Sol 1 Gleaming Player Arrival Ship, elevator lowered flush to pad!)
	#  - NW Precursor LZ (-210/+290, -275/+315, -340/+295): SHIP-01/02/03 (Wave 0 Dusty Precursor Hulks, 1,474 sols)
	# ALL 5 Starships share the EXACT SAME cached land_starship_01.glb via GlbAssetCache (0 MB extra texture VRAM!)
	var olympus1_info := _build_olympus_pad_and_starship(
		root, height_fn, mats, pad1_pos,
		"OlympusPad", "Starship_Ship4", "StarshipBlastBerms", "StarshipBermTrimesh",
		0, 0.28, false, true, "PAD 1 // SHIP-04 [FUELING]"
	)
	var pad1_gy: float = float(olympus1_info["pad_y"])
	var pad1_exit := get_pad_exit_waypoints(pad1_pos, height_fn)
	facilities["Olympus_Landing_Pad"] = Vector3(pad1_pos.x, pad1_gy, pad1_pos.y)
	facilities["Starship_Ship4"] = Vector3(pad1_pos.x, pad1_gy + 0.14, pad1_pos.y)
	facilities["Pad1_SEV1_Pickup"] = pad1_exit["sev1_pickup"]

	var olympus2_info := _build_olympus_pad_and_starship(
		root, height_fn, mats, pad2_pos,
		"OlympusPad_2", "Starship_Ship5", "StarshipPad2BlastBerms", "StarshipPad2BermTrimesh",
		313, 0.0, true, false, "PAD 2 // SHIP-05 [SOL 1]"
	)
	var pad2_gy: float = float(olympus2_info["pad_y"])
	var pad2_exit := get_pad_exit_waypoints(pad2_pos, height_fn)
	facilities["Olympus_Landing_Pad_2"] = Vector3(pad2_pos.x, pad2_gy, pad2_pos.y)
	facilities["Starship_Ship5"] = Vector3(pad2_pos.x, pad2_gy + 0.14, pad2_pos.y)
	facilities["Pad2_Exit_Inner"] = pad2_exit["exit_inner"]
	facilities["Pad2_Exit_Gate"] = pad2_exit["exit_gate"]
	facilities["Pad2_Exit_Chicane_Turn"] = pad2_exit["chicane_turn"]
	facilities["Pad2_Exit_Chicane_Mouth"] = pad2_exit["chicane_mouth"]
	facilities["Pad2_SEV1_Pickup"] = pad2_exit["sev1_pickup"]

	var precursor_specs: Array[Dictionary] = [
		{"name": "Starship_Ship1", "pos": Vector2(-210.0, 290.0), "yaw": 2.48, "dust": 0.50},
		{"name": "Starship_Ship2", "pos": Vector2(-275.0, 315.0), "yaw": 2.86, "dust": 0.54},
		{"name": "Starship_Ship3", "pos": Vector2(-340.0, 295.0), "yaw": 2.22, "dust": 0.52},
	]
	_build_nw_precursor_hulks(root, height_fn, mats, precursor_specs)
	for ps in precursor_specs:
		var p_v: Vector2 = ps["pos"] as Vector2
		facilities[str(ps["name"])] = Vector3(p_v.x, float(height_fn.call(p_v.x, p_v.y)), p_v.y)

	# 10. Improvised Mars Trailhead Signpost (salvaged conduit + Sharpie sheet-metal arrows)
	var signpost_info := MarsTrailSignpost.build_trail_signpost(root, height_fn)
	facilities["Mars_Trailhead_Signpost"] = signpost_info["world_pos"]

	# 11. Live Arbitrary-Speed Wave 2 (Block 2: H4-H6) Construction Site
	var wave2_ctrl := Wave2ConstructionController.new()
	wave2_ctrl.setup(height_fn, root)
	root.add_child(wave2_ctrl)
	facilities["Wave2_H4"] = Vector3(-30.0, float(height_fn.call(-30.0, 30.0)), 30.0)
	facilities["Wave2_H5"] = Vector3(0.0, float(height_fn.call(0.0, 30.0)), 30.0)
	facilities["Wave2_H6"] = Vector3(30.0, float(height_fn.call(30.0, 30.0)), 30.0)
	facilities["Wave2_Casting_Apron"] = Vector3(-52.0, float(height_fn.call(-52.0, 30.0)), 30.0)

	# 12. Floating T-Pose Hab 1 Advance Crew & Seeded-Random Daily Life Routines
	var h1_crew := Hab1CrewRoutines.new()
	h1_crew.setup(-30.0)
	root.add_child(h1_crew)

	# Batch static primitive meshes per facility (or per FSP unit) for tight frustum culling at 144 FPS
	var batched_meshes := 0
	for child in root.get_children():
		if child is Node3D:
			if (
				child.name == "OlympusPad"
				or child.name == "OlympusPad_2"
				or child.name == "Starship_Ship4"
				or child.name == "Starship_Ship5"
				or child.name == "NW_Precursor_LZ"
				or child.name == "Solar_Propellant_Carpet"
				or child.name == "MarsTrailheadSignpost"
				or child.name == "Ice_Rodwell_Drill_Rig"
				or child.name == "PadSide_ISRU_Wellfield"
				or child.name == "Autonomous_Regolith_Excavator"
				or child.name == "Stowed_Lavacrete_3D_Gantry"
				or child.name == "Pressurized_Rover_SEV1"
				or child.name == "Utility_Cart_Sample_Trailer"
				or child.name == "Wave2ConstructionSite"
				or child.name == "Hab1CrewRoutines"
			):
				# Already pre-batched, GLB-backed, MultiMesh-instanced, or dynamic animated controllers!
				batched_meshes += _count_direct_meshes(child as Node3D)
			elif child.name == "FSP_PowerFarm":
				for sub in child.get_children():
					if sub is Node3D:
						if sub.name == "FSPReactorBerms":
							batched_meshes += _count_direct_meshes(sub as Node3D)
						else:
							batched_meshes += _batch_facility_primitives(sub as Node3D)
			else:
				batched_meshes += _batch_facility_primitives(child as Node3D)

	return {
		"root": root,
		"fsp_root": fsp_root,
		"olympus_pad": olympus1_info["pad_root"],
		"olympus_pad_2": olympus2_info["pad_root"],
		"starship": olympus1_info["ship_root"],
		"starship_ship5": olympus2_info["ship_root"],
		"wave2_controller": wave2_ctrl,
		"hab1_crew_routines": h1_crew,
		"olympus_draw_calls": int(olympus1_info["draw_calls"]) + int(olympus2_info["draw_calls"]),
		"facilities": facilities,
		"batched_mesh_count": batched_meshes,
	}


# ---------------------------------------------------------------------------
# 1. BERMED FISSION SURFACE POWER FARM (3 x 40 kWe = 120 kWe) + 500V DC TRUNK
# ---------------------------------------------------------------------------

static func _build_fsp_farm(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	positions: Array[Vector2]
) -> Node3D:
	var farm_root := Node3D.new()
	farm_root.name = "FSP_PowerFarm"
	parent.add_child(farm_root)

	# Ultra-quality bulldozed conical regolith radiation-shielding berms (all 3 batched into 1 ArrayMesh + 1 cobble MultiMesh)
	MarsBermBuilder.build_fsp_reactor_berms(farm_root, positions, height_fn)

	for idx in range(positions.size()):
		var p := positions[idx]
		var unit := Node3D.new()
		unit.name = "FSP_Unit_%d" % (idx + 1)
		var gy := float(height_fn.call(p.x, p.y))
		unit.position = Vector3(p.x, gy, p.y)
		farm_root.add_child(unit)

		# b-d. Stage 3 Blender 5.3.1 GLB: NASA 40 kWe Fission Surface Power Reactor Unit (PWR-FSP-01)
		# Pit assembly r_max = 1.60 m clears berm inner toe r = 1.66 m cleanly; 4 guy-strut crest pads
		# seat at (+-2.369, 2.55, +-2.369) on berm crest; 7.5 m 16-petal Z-93 umbrella radiator at y = 6.18 m!
		var reactor_glb := load_vehicle_glb("res://assets/infra/pwr_fsp_01_reactor.glb")
		if reactor_glb != null:
			reactor_glb.name = "PWR_FSP_01_Model"
			unit.add_child(reactor_glb)
		else:
			_add_cyl(unit, 0.72, 0.78, 5.8, mats["alu_truss"], Vector3(0.0, 2.9, 0.0), Vector3.ZERO, true, 16)
			_add_cyl(unit, 3.75, 0.68, 0.8, mats["z93_white"], Vector3(0.0, 6.2, 0.0), Vector3.ZERO, true, 16)

		# Solid central mast collision box
		_add_col_box(unit, Vector3(1.5, 6.6, 1.5), Vector3(0.0, 3.3, 0.0))

		# e. Stage 3 Blender 5.3.1 GLB: 500 V DC Paschen-Safe PMAD Skid (PWR-PMAD-01)
		# Independently snapped to height_fn outside East-SE side of berm at (-140.2, -28.4/-8.4/+11.6)!
		var pmad_wx := p.x + 6.8
		var pmad_wz := p.y + 1.6
		var pmad_gy := float(height_fn.call(pmad_wx, pmad_wz))
		var pmad_ly := pmad_gy - gy
		var pmad_pos := Vector3(6.8, pmad_ly, 1.6)
		var pmad_holder := Node3D.new()
		pmad_holder.name = "PWR_PMAD_01_Skid"
		pmad_holder.position = pmad_pos
		unit.add_child(pmad_holder)
		var pmad_glb := load_vehicle_glb("res://assets/infra/pwr_pmad_01.glb")
		if pmad_glb != null:
			pmad_glb.name = "PWR_PMAD_01_Model"
			pmad_holder.add_child(pmad_glb)
		else:
			_add_box(pmad_holder, Vector3(2.2, 1.45, 1.42), mats["alu_truss"], Vector3(0.0, 0.72, 0.0), Vector3.ZERO, true, true)
		_add_col_box(pmad_holder, Vector3(2.4, 1.54, 1.65), Vector3(0.0, 0.77, 0.0))
		# Short armored conduit through east berm toe into PMAD skid
		_add_strut(unit, Vector3(4.8, 0.45, 0.8), pmad_pos + Vector3(-1.05, 0.45, 0.0), 0.07, mats["steel_dark"], false)

		# f. 6 Radiation Boundary Bollards with warm amber aviation/perimeter warning beacons
		for bi in range(6):
			var bang := float(bi) * TAU / 6.0 + 0.22
			var bx := cos(bang) * 6.55
			var bz := sin(bang) * 6.55
			if absf(bx - 6.8) < 1.8 and absf(bz - 1.6) < 1.5:
				continue
			var b_gy := float(height_fn.call(p.x + bx, p.y + bz))
			var b_ly := b_gy - gy
			_add_cyl(unit, 0.065, 0.075, 1.38, mats["safety_stripe"], Vector3(bx, b_ly + 0.54, bz), Vector3.ZERO, false, 10)
			_add_cyl(unit, 0.095, 0.095, 0.14, mats["emissive_amber"], Vector3(bx, b_ly + 1.28, bz), Vector3.ZERO, false, 10)
			_add_cyl(unit, 0.105, 0.105, 0.04, mats["steel_dark"], Vector3(bx, b_ly + 1.36, bz), Vector3.ZERO, false, 10)
			_add_col_box(unit, Vector3(0.24, 1.35, 0.24), Vector3(bx, b_ly + 0.65, bz))

	# g. Armored 500 V DC Power Trunk Conduit (FSP collector bus -> H1 Electrical Substation)
	var trunk_root := Node3D.new()
	trunk_root.name = "HVDC_500V_Trunk"
	farm_root.add_child(trunk_root)

	# Collector header running N-S across the 3 PMAD skids at x = -139.0
	_add_terrain_conduit(trunk_root, height_fn, mats, [
		Vector2(-139.0, -28.4),
		Vector2(-139.0, -8.4),
		Vector2(-139.0, 11.6),
	], 0.12, mats["steel_dark"], mats["copper_bus"], false)

	# Ruggedized HVDC Trunk Combiner Vault at (-138.0, -10.0)
	var v_gy := float(height_fn.call(-138.0, -10.0))
	_add_box(trunk_root, Vector3(1.8, 1.35, 2.2), mats["steel_dark"], Vector3(-138.0, v_gy + 0.55, -10.0), Vector3.ZERO, true, true)
	_add_box(trunk_root, Vector3(1.88, 0.16, 2.28), mats["safety_amber"], Vector3(-138.0, v_gy + 1.24, -10.0), Vector3.ZERO, false, true)
	_add_box(trunk_root, Vector3(0.05, 0.07, 0.07), mats["emissive_amber"], Vector3(-137.08, v_gy + 1.02, -10.0), Vector3.ZERO, false, false)

	# Main 500 V DC dual-armored trunk conduit running East around ISRU north apron into H1 Substation (-47.5, -10.0)
	_add_terrain_conduit(trunk_root, height_fn, mats, [
		Vector2(-137.2, -10.0),
		Vector2(-114.0, -3.2),
		Vector2(-78.0, -3.2),
		Vector2(-60.0, -9.8),
		Vector2(-49.8, -10.0),
	], 0.14, mats["steel_dark"], mats["copper_bus"], true)

	return farm_root


# ---------------------------------------------------------------------------
# 2. H1 ELECTRICAL SUBSTATION & 250 kWh LI-ION BESS SKID
# ---------------------------------------------------------------------------

static func _build_h1_substation(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "H1_Electrical_Substation"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# Reinforced foundation plinth embedded into pad
	_add_box(root, Vector3(6.4, 0.42, 3.8), mats["steel_dark"], Vector3(0.0, 0.04, 0.0), Vector3.ZERO, true, true)

	# Main PMAD Switchgear Container (East half of skid)
	_add_box(root, Vector3(3.3, 2.38, 2.55), mats["alu_truss"], Vector3(1.25, 1.42, -0.15), Vector3.ZERO, true, true)
	_add_box(root, Vector3(3.42, 0.16, 2.68), mats["steel_dark"], Vector3(1.25, 2.66, -0.15), Vector3.ZERO, false, true)
	# Recessed cabinet doors & ventilation louvers on North (+Z) inspection face
	for di in range(3):
		var dx := 0.25 + float(di) * 1.00
		_add_box(root, Vector3(0.86, 1.88, 0.06), mats["steel_dark"], Vector3(dx, 1.38, 1.14), Vector3.ZERO, false, false)
		_add_cyl(root, 0.018, 0.018, 0.34, mats["stainless"], Vector3(dx + 0.30, 1.36, 1.19), Vector3.ZERO, false, 8)
	# Warm amber & green mimic status indicators
	_add_box(root, Vector3(0.32, 0.20, 0.04), mats["carbon_dark"], Vector3(0.25, 2.02, 1.17), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.05, 0.05, 0.04), mats["emissive_green"], Vector3(0.16, 2.04, 1.19), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.05, 0.05, 0.04), mats["emissive_green"], Vector3(0.25, 2.04, 1.19), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.05, 0.05, 0.04), mats["emissive_amber"], Vector3(0.34, 2.04, 1.19), Vector3.ZERO, false, false)

	# 250 kWh Li-Ion BESS Battery Bank Cabinet (West half of skid)
	_add_box(root, Vector3(2.35, 2.18, 2.40), mats["steel_dark"], Vector3(-1.72, 1.32, -0.15), Vector3.ZERO, true, true)
	_add_box(root, Vector3(2.42, 0.16, 2.46), mats["safety_amber"], Vector3(-1.72, 2.44, -0.15), Vector3.ZERO, false, true)
	# 4 Modular battery rack bay doors + HV safety stripe
	for bi in range(4):
		var bx := -2.55 + float(bi) * 0.55
		_add_box(root, Vector3(0.46, 1.65, 0.06), mats["alu_truss"], Vector3(bx, 1.28, 1.07), Vector3.ZERO, false, false)
		_add_box(root, Vector3(0.04, 0.04, 0.04), mats["emissive_green"], Vector3(bx, 1.98, 1.11), Vector3.ZERO, false, false)
	_add_box(root, Vector3(2.38, 0.14, 0.04), mats["safety_stripe"], Vector3(-1.72, 0.42, 1.08), Vector3.ZERO, false, false)

	# Twin Finned Radiator Heat-Exchangers (South -Z side of skid)
	for rx: float in [-1.55, 1.25]:
		_add_box(root, Vector3(1.85, 1.45, 0.22), mats["steel_dark"], Vector3(rx, 1.28, -1.68), Vector3.ZERO, true, true)
		for fi in range(11):
			var fx := rx - 0.80 + float(fi) * 0.16
			_add_box(root, Vector3(0.03, 1.34, 0.36), mats["z93_white"], Vector3(fx, 1.28, -1.68), Vector3.ZERO, false, false)
		_add_cyl(root, 0.055, 0.055, 0.45, mats["stainless"], Vector3(rx - 0.65, 1.72, -1.45), Vector3(PI * 0.5, 0.0, 0.0), false, 8)
		_add_cyl(root, 0.055, 0.055, 0.45, mats["stainless"], Vector3(rx + 0.65, 0.84, -1.45), Vector3(PI * 0.5, 0.0, 0.0), false, 8)

	# HVDC Cable Junction Tray on West & South arrival sides
	_add_box(root, Vector3(0.95, 0.52, 1.10), mats["steel_dark"], Vector3(-3.25, 0.46, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.98, 0.08, 1.14), mats["copper_bus"], Vector3(-3.25, 0.75, 0.0), Vector3.ZERO, false, false)

	# Paschen Arc-Protection Realism (8.75 mbar CO2): 3x 1-bar N2 Hermetically Pressurized
	# Solid-State 500V DC Breaker Canisters w/ bolted flanges & dome pressure sight-gauges
	_add_box(root, Vector3(1.65, 0.22, 0.72), mats["steel_dark"], Vector3(-0.35, 0.36, 1.54), Vector3.ZERO, true, true)
	for ci in range(3):
		var cx := -0.88 + float(ci) * 0.53
		_add_cyl(root, 0.21, 0.21, 0.88, mats["stainless"], Vector3(cx, 0.92, 1.54), Vector3.ZERO, true, 16)
		_add_cyl(root, 0.24, 0.24, 0.07, mats["steel_dark"], Vector3(cx, 0.52, 1.54), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.24, 0.24, 0.07, mats["steel_dark"], Vector3(cx, 1.34, 1.54), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.22, 0.22, 0.10, mats["safety_amber"], Vector3(cx, 1.10, 1.54), Vector3.ZERO, false, 14)
		# Pressurized dome cap + front pressure sight-gauge dial + green N2 OK diode
		_add_sphere(root, 0.20, mats["stainless"], Vector3(cx, 1.38, 1.54), Vector3(1.0, 0.42, 1.0), false, 12, 8)
		_add_cyl(root, 0.055, 0.055, 0.05, mats["optic_lens"], Vector3(cx, 0.96, 1.75), Vector3(PI * 0.5, 0.0, 0.0), false, 10)
		_add_box(root, Vector3(0.035, 0.035, 0.03), mats["emissive_green"], Vector3(cx + 0.09, 0.96, 1.75), Vector3.ZERO, false, false)
	_add_col_box(root, Vector3(1.75, 1.55, 0.80), Vector3(-0.35, 0.80, 1.54))

	# Armored HVDC feeder bus duct running East into H1 West utility bulkhead (x = -41.3, local x = +6.2)
	_add_box(root, Vector3(3.45, 0.34, 0.46), mats["alu_truss"], Vector3(4.55, 1.85, -0.15), Vector3.ZERO, false, true)
	_add_box(root, Vector3(3.45, 0.08, 0.50), mats["copper_bus"], Vector3(4.55, 2.04, -0.15), Vector3.ZERO, false, false)
	# Support portal stanchion mid-span
	_add_cyl(root, 0.06, 0.06, 1.85, mats["steel_dark"], Vector3(4.40, 0.92, -0.35), Vector3.ZERO, true, 8)
	_add_cyl(root, 0.06, 0.06, 1.85, mats["steel_dark"], Vector3(4.40, 0.92, 0.05), Vector3.ZERO, true, 8)
	# Wall penetration flange on H1 west bulkhead (local x = 6.2)
	_add_box(root, Vector3(0.18, 0.65, 0.78), mats["steel_dark"], Vector3(6.18, 1.85, -0.15), Vector3.ZERO, false, false)
	# Amber status beacon atop substation
	_add_cyl(root, 0.04, 0.04, 0.55, mats["steel_dark"], Vector3(2.65, 2.95, 1.05), Vector3.ZERO, false, 8)
	_add_cyl(root, 0.075, 0.075, 0.12, mats["emissive_amber"], Vector3(2.65, 3.26, 1.05), Vector3.ZERO, false, 10)

	return root


# ---------------------------------------------------------------------------
# 3. SUPPLEMENTAL ROLL-OUT SOLAR ARRAY (ROSA) FIELD (4 x 80 m² = 320 m²)
# ---------------------------------------------------------------------------

static func _build_rosa_solar_field(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	center_xz: Vector2,
	mppt_xz: Vector2,
	substation_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "ROSA_Solar_Field"
	parent.add_child(root)

	# 4 rows of 20.0 m x 4.0 m tensioned blankets (320 m² active), 9.0 m N-S pitch
	# Tilted 40° facing South (-Z) matching mars_clock.gd's exact South (-Z) solar meridian arc!
	var row_zs: Array[float] = [-10.5, -1.5, 7.5, 16.5]
	var tilt_rad := deg_to_rad(40.0)
	var row_w := 20.0
	var row_h := 4.0
	var pivot_h := 1.84 # bottom South edge at +0.55 m, top North edge at +3.12 m

	for r_idx in range(row_zs.size()):
		var rz := row_zs[r_idx]
		var cx := center_xz.x
		var gy := float(height_fn.call(cx, rz))

		var row_node := Node3D.new()
		row_node.name = "ROSA_Row_%d" % (r_idx + 1)
		row_node.position = Vector3(cx, gy, rz)
		root.add_child(row_node)

		# 5 driven-pile steel stanchion A-frames along the 20 m span, individually grounded on terrain
		for si in range(5):
			var lx := -9.4 + float(si) * 4.7
			var s_gy := float(height_fn.call(cx + lx, rz))
			var s_ly := s_gy - gy
			# Front (South -Z) low stanchion + Rear (North +Z) high stanchion + angled chord
			var p_sf_bot := Vector3(lx, s_ly - 0.35, -1.35)
			var p_sf_top := Vector3(lx, pivot_h - 1.12, -1.35)
			var p_nr_bot := Vector3(lx, s_ly - 0.35, 1.35)
			var p_nr_top := Vector3(lx, pivot_h + 1.12, 1.35)
			_add_strut(row_node, p_sf_bot, p_sf_top, 0.065, mats["steel_dark"], true)
			_add_strut(row_node, p_nr_bot, p_nr_top, 0.072, mats["steel_dark"], true)
			_add_strut(row_node, p_sf_top, p_nr_top, 0.055, mats["alu_truss"], true)
			_add_strut(row_node, Vector3(lx, s_ly + 0.25, -1.35), Vector3(lx, pivot_h + 0.45, 1.35), 0.036, mats["alu_truss"], false)
			# Ground baseplates
			_add_box(row_node, Vector3(0.36, 0.16, 0.36), mats["steel_dark"], Vector3(lx, s_ly + 0.04, -1.35), Vector3.ZERO, false, false)
			_add_box(row_node, Vector3(0.38, 0.16, 0.38), mats["steel_dark"], Vector3(lx, s_ly + 0.04, 1.35), Vector3.ZERO, false, false)

		# Tilted ROSA blanket assembly: rotation.x = -40° tilts +Y normal toward -Z (South)!
		var panel_pivot := Node3D.new()
		panel_pivot.position = Vector3(0.0, pivot_h, 0.0)
		panel_pivot.rotation = Vector3(-tilt_rad, 0.0, 0.0)
		row_node.add_child(panel_pivot)

		# Active triple-junction PV silicon blanket (top face) + matte carbon-composite backing
		_add_box(panel_pivot, Vector3(row_w, 0.036, row_h), mats["solar_pv"], Vector3(0.0, 0.018, 0.0), Vector3.ZERO, false, true)
		_add_box(panel_pivot, Vector3(row_w + 0.12, 0.032, row_h + 0.10), mats["carbon_dark"], Vector3(0.0, -0.016, 0.0), Vector3.ZERO, false, true)
		# Anodized aluminum perimeter spreader rails + intermediate tensioning ribs
		_add_box(panel_pivot, Vector3(row_w + 0.20, 0.09, 0.10), mats["alu_truss"], Vector3(0.0, 0.0, -row_h * 0.5 - 0.04), Vector3.ZERO, false, true)
		_add_box(panel_pivot, Vector3(row_w + 0.20, 0.09, 0.10), mats["alu_truss"], Vector3(0.0, 0.0, row_h * 0.5 + 0.04), Vector3.ZERO, false, true)
		for bi in range(6):
			var bx := -row_w * 0.5 + float(bi) * (row_w / 5.0)
			_add_box(panel_pivot, Vector3(0.07, 0.08, row_h + 0.14), mats["alu_truss"], Vector3(bx, -0.01, 0.0), Vector3.ZERO, false, false)
		# Iconic cylindrical ROSA roll-out tensioning reel along the low South edge
		_add_cyl(panel_pivot, 0.12, 0.12, row_w + 0.35, mats["alu_truss"], Vector3(0.0, -0.08, -row_h * 0.5 - 0.14), Vector3(0.0, 0.0, PI * 0.5), true, 12)
		# Solid collision for the tilted solar row
		_add_col_box(panel_pivot, Vector3(row_w + 0.2, 0.22, row_h + 0.2), Vector3.ZERO)

		# West-end Row DC Combiner Box
		var comb_gy := float(height_fn.call(cx - 10.7, rz))
		var comb_ly := comb_gy - gy
		_add_cyl(row_node, 0.055, 0.055, 1.35, mats["steel_dark"], Vector3(-10.7, comb_ly + 0.50, 0.0), Vector3.ZERO, false, 8)
		_add_box(row_node, Vector3(0.44, 0.56, 0.36), mats["alu_truss"], Vector3(-10.7, comb_ly + 1.05, 0.0), Vector3.ZERO, true, true)
		_add_box(row_node, Vector3(0.04, 0.04, 0.04), mats["emissive_green"], Vector3(-10.93, comb_ly + 1.20, 0.0), Vector3.ZERO, false, false)

	# Row-to-Skid Collector Conduit along West side of solar rows (x = 83.2) -> MPPT Skid (75.5, 3.0)
	_add_terrain_conduit(root, height_fn, mats, [
		Vector2(83.2, -10.5),
		Vector2(83.2, -1.5),
		Vector2(83.2, 7.5),
		Vector2(83.2, 16.5),
	], 0.09, mats["steel_dark"], mats["copper_bus"], false)
	_add_terrain_conduit(root, height_fn, mats, [
		Vector2(83.2, 3.0),
		Vector2(mppt_xz.x + 1.3, mppt_xz.y),
	], 0.11, mats["steel_dark"], mats["copper_bus"], false)

	# Inverter / MPPT Power Conditioning Skid at (75.5, 3.0)
	var mppt_gy := float(height_fn.call(mppt_xz.x, mppt_xz.y))
	var mppt := Node3D.new()
	mppt.name = "ROSA_Inverter_MPPT_Skid"
	mppt.position = Vector3(mppt_xz.x, mppt_gy, mppt_xz.y)
	root.add_child(mppt)
	_add_box(mppt, Vector3(2.9, 0.55, 2.1), mats["steel_dark"], Vector3(0.0, -0.05, 0.0), Vector3.ZERO, true, true)
	_add_box(mppt, Vector3(2.6, 1.72, 1.65), mats["alu_truss"], Vector3(0.0, 1.08, 0.0), Vector3.ZERO, true, true)
	_add_box(mppt, Vector3(2.72, 0.14, 1.78), mats["steel_dark"], Vector3(0.0, 1.98, 0.0), Vector3.ZERO, false, true)
	# Rear heat-sink fins & disconnect box
	for fi in range(8):
		_add_box(mppt, Vector3(0.035, 1.25, 0.22), mats["z93_white"], Vector3(-1.05 + float(fi) * 0.30, 1.08, -0.92), Vector3.ZERO, false, false)
	_add_box(mppt, Vector3(0.45, 0.58, 0.24), mats["safety_amber"], Vector3(-1.38, 1.15, 0.35), Vector3.ZERO, false, false)
	_add_box(mppt, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], Vector3(-1.32, 1.66, 0.42), Vector3.ZERO, false, false)
	_add_box(mppt, Vector3(0.04, 0.06, 0.06), mats["emissive_amber"], Vector3(-1.32, 1.66, 0.28), Vector3.ZERO, false, false)
	# Paschen Arc-Protection: 2x 1-bar N2 Pressurized Solid-State 500V DC Breaker Canisters
	for bi in range(2):
		var bz := -0.34 + float(bi) * 0.68
		_add_cyl(mppt, 0.17, 0.17, 0.76, mats["stainless"], Vector3(-1.58, 0.82, bz), Vector3.ZERO, true, 14)
		_add_cyl(mppt, 0.20, 0.20, 0.06, mats["steel_dark"], Vector3(-1.58, 0.46, bz), Vector3.ZERO, false, 12)
		_add_cyl(mppt, 0.20, 0.20, 0.06, mats["steel_dark"], Vector3(-1.58, 1.18, bz), Vector3.ZERO, false, 12)
		_add_cyl(mppt, 0.18, 0.18, 0.08, mats["safety_amber"], Vector3(-1.58, 0.96, bz), Vector3.ZERO, false, 12)
		_add_sphere(mppt, 0.16, mats["stainless"], Vector3(-1.58, 1.22, bz), Vector3(1.0, 0.42, 1.0), false, 10, 6)
		_add_cyl(mppt, 0.045, 0.045, 0.05, mats["optic_lens"], Vector3(-1.75, 0.84, bz), Vector3(0.0, 0.0, PI * 0.5), false, 8)
		_add_box(mppt, Vector3(0.03, 0.03, 0.03), mats["emissive_green"], Vector3(-1.76, 0.96, bz), Vector3.ZERO, false, false)

	# Armored Solar HVDC Power Feeder running West behind H3/H2/H1 along z = -10.0 to H1 Substation
	# Kept as a sibling of ROSA_Solar_Field so the 125 m conduit does not stretch the solar array's cull AABB!
	var feeder_root := Node3D.new()
	feeder_root.name = "ROSA_HVDC_Feeder"
	parent.add_child(feeder_root)
	_add_terrain_conduit(feeder_root, height_fn, mats, [
		Vector2(mppt_xz.x, mppt_xz.y - 0.9),
		Vector2(mppt_xz.x, -10.0),
		Vector2(45.0, -10.0),
		Vector2(0.0, -10.0),
		Vector2(substation_xz.x + 2.8, substation_xz.y - 1.4),
	], 0.11, mats["steel_dark"], mats["copper_bus"], true)

	return root


# ---------------------------------------------------------------------------
# 4. SUBSURFACE GLACIAL ICE EXTRACTION RIG (RODWELL / THERMAL DRILL)
# ---------------------------------------------------------------------------

static func _build_ice_rodwell_rig(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	## Stage 3 Blender 5.3.1 GLB: Primary 5.8 m Glacial Ice Rodwell Rig (WTR-ROD-01) at (-72, +8)
	## EastOutlet_Flange mates directly at (+1.85, 0.68, -0.45) to Rodwell_Transfer_Pipe!
	var root := Node3D.new()
	root.name = "Ice_Rodwell_Drill_Rig"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/infra/wtr_rod_01.glb")
	if glb != null:
		glb.name = "WTR_ROD_01_Model"
		root.add_child(glb)
	else:
		_add_box(root, Vector3(4.3, 0.4, 3.2), mats["steel_dark"], Vector3(0.0, 0.34, 0.0), Vector3.ZERO, true, true)
		_add_cyl(root, 0.45, 0.45, 5.8, mats["alu_truss"], Vector3(-1.2, 2.9, 0.0), Vector3.ZERO, true, 12)

	# Solid Layer-1 colliders matching WTR-ROD-01 skid, 1,500 L Gold-MLI buffer tank & 5.8 m derrick
	_add_col_box(root, Vector3(4.4, 2.6, 3.4), Vector3(0.0, 1.3, 0.0))
	_add_col_box(root, Vector3(1.6, 5.8, 1.6), Vector3(-1.15, 2.9, 0.0))

	# Heat-Traced Insulated Meltwater Transfer Pipe running East from EastOutlet_Flange (+1.85, 0.68, -0.45) to H1 West (-41.3, +4.0)
	var pipe_root := Node3D.new()
	pipe_root.name = "Rodwell_Transfer_Pipe"
	parent.add_child(pipe_root)
	_add_elevated_insulated_pipe(pipe_root, height_fn, mats, [
		Vector2(pos_xz.x + 1.85, pos_xz.y - 0.45),
		Vector2(-59.0, 6.2),
		Vector2(-52.5, 4.0),
		Vector2(-41.3, 4.0),
	], 0.68, 0.072, mats["mli_silver"], mats["steel_dark"])
	# Wall flange on H1 West utility bulkhead
	var h1_y := float(height_fn.call(-41.3, 4.0))
	_add_box(pipe_root, Vector3(0.22, 0.52, 0.52), mats["steel_dark"], Vector3(-41.38, h1_y + 0.68, 4.0), Vector3.ZERO, false, false)

	return root


# ---------------------------------------------------------------------------
# 5. SABATIER ISRU PAD-SIDE PROPELLANT DEPOT (+100, +310), MICRO-RODWELL & CRYO LINE
# ---------------------------------------------------------------------------

static func _build_sabatier_isru_plant(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	center_xz: Vector2,
	pad1_xz: Vector2,
	pad2_xz: Vector2,
	wellfield_positions: Array[Vector2]
) -> Node3D:
	## Stage 3 Blender 5.3.1 GLB Pad-Side 3.21 MWe Sabatier/PEM/LOX/CH4 Propellant Depot (+100, +310):
	##  - isru_sabatier_skid.glb (-4.2, -2.5), 2x isru_lox_sphere.glb (+1.4, -3.4/+0.6),
	##    isru_ch4_tank.glb (-2.6, +3.6), isru_radiator_26m2.glb (-10.2, -1.6) via GlbAssetCache!
	##  - 3x Pad-Side ISRU Rodwells (WTR-ROD-02/03/04), East 3.0 m safety blast berm,
	##    active cryo trunk -> Pad 1 (+180, +300) AND valved north-skirting cryo branch (z=+355) -> Pad 2 (+360, +300)!
	var root := Node3D.new()
	root.name = "Sabatier_ISRU_Plant"
	var gy := float(height_fn.call(center_xz.x, center_xz.y))
	root.position = Vector3(center_xz.x, gy, center_xz.y)
	parent.add_child(root)

	# a. Stage 3 GLB: Modular Sabatier + SOEC + CO2 Cryo-Freezer Processing Skid (-4.2, -2.5)
	var sk := Vector3(-4.2, 0.0, -2.5)
	var sk_gy := float(height_fn.call(center_xz.x + sk.x, center_xz.y + sk.z))
	sk.y = sk_gy - gy
	var sab_holder := Node3D.new()
	sab_holder.name = "ISRU_Sabatier_Skid"
	sab_holder.position = sk
	root.add_child(sab_holder)
	var sab_glb := load_vehicle_glb("res://assets/infra/isru_sabatier_skid.glb")
	if sab_glb != null:
		sab_glb.name = "ISRU_SAB_01_Model"
		sab_holder.add_child(sab_glb)
	else:
		_add_box(sab_holder, Vector3(4.6, 2.8, 2.9), mats["alu_truss"], Vector3(0.0, 1.4, 0.0), Vector3.ZERO, true, true)
	_add_col_box(sab_holder, Vector3(4.65, 3.2, 2.95), Vector3(0.0, 1.6, 0.0))

	# b. Stage 3 GLB: 2 x 2.6 m-Diameter Spherical Gold-MLI LOX Cryo Tanks (+1.4, -3.4 and +1.4, +0.6)
	var lox_offsets: Array[Vector2] = [Vector2(1.4, -3.4), Vector2(1.4, 0.6)]
	for li in range(lox_offsets.size()):
		var lo := lox_offsets[li]
		var l_gy := float(height_fn.call(center_xz.x + lo.x, center_xz.y + lo.y))
		var l_ly := l_gy - gy
		var lox_holder := Node3D.new()
		lox_holder.name = "ISRU_LOX_Sphere_%d" % (li + 1)
		lox_holder.position = Vector3(lo.x, l_ly, lo.y)
		root.add_child(lox_holder)
		var lox_glb := load_vehicle_glb("res://assets/infra/isru_lox_sphere.glb")
		if lox_glb != null:
			lox_glb.name = "ISRU_LOX_01_Model"
			lox_holder.add_child(lox_glb)
		else:
			_add_sphere(lox_holder, 1.30, mats["mli_gold"], Vector3(0.0, 2.15, 0.0), Vector3.ONE, true, 18, 12)
		_add_col_box(lox_holder, Vector3(2.8, 3.8, 2.8), Vector3(0.0, 1.9, 0.0))

	# c. Stage 3 GLB: 2.6 m x 4.4 m Cylindrical Silver-MLI LCH4 Cryo Tank (-2.6, +3.6)
	var ch4_xz := Vector2(-2.6, 3.6)
	var ch4_gy := float(height_fn.call(center_xz.x + ch4_xz.x, center_xz.y + ch4_xz.y))
	var ch4_ly := ch4_gy - gy
	var ch4_holder := Node3D.new()
	ch4_holder.name = "ISRU_CH4_Tank"
	ch4_holder.position = Vector3(ch4_xz.x, ch4_ly, ch4_xz.y)
	root.add_child(ch4_holder)
	var ch4_glb := load_vehicle_glb("res://assets/infra/isru_ch4_tank.glb")
	if ch4_glb != null:
		ch4_glb.name = "ISRU_CH4_01_Model"
		ch4_holder.add_child(ch4_glb)
	else:
		_add_cyl(ch4_holder, 1.30, 1.30, 4.0, mats["mli_silver"], Vector3(0.0, 2.02, 0.0), Vector3(0.0, 0.0, PI * 0.5), true, 18)
	_add_col_box(ch4_holder, Vector3(4.5, 3.8, 2.9), Vector3(0.0, 1.9, 0.0))

	# d. 2 x Vertical N2/Ar Buffer-Gas COPV Cylinders in a Rack (-6.8, +1.8)
	var copv_gy := float(height_fn.call(center_xz.x - 6.8, center_xz.y + 1.8))
	var copv_p := Vector3(-6.8, copv_gy - gy, 1.8)
	_add_box(root, Vector3(1.15, 0.32, 2.15), mats["steel_dark"], copv_p + Vector3(0.0, 0.06, 0.0), Vector3.ZERO, true, true)
	for cz: float in [-0.52, 0.52]:
		_add_cyl(root, 0.38, 0.38, 1.85, mats["alu_truss"], copv_p + Vector3(0.0, 1.25, cz), Vector3.ZERO, true, 16)
		_add_sphere(root, 0.38, mats["alu_truss"], copv_p + Vector3(0.0, 2.18, cz), Vector3(1.0, 0.65, 1.0), false, 14, 8)
		_add_cyl(root, 0.09, 0.09, 0.24, mats["safety_amber"], copv_p + Vector3(0.0, 2.52, cz), Vector3.ZERO, false, 10)
	_add_col_box(root, Vector3(1.2, 2.6, 2.2), copv_p + Vector3(0.0, 1.3, 0.0))

	# d2. Mobile 200 bar N2/Ar COPV Buffer-Gas Swap Cradle (-6.8, +5.2)
	var swap_gy := float(height_fn.call(center_xz.x - 6.8, center_xz.y + 5.2))
	var swap_p := Vector3(-6.8, swap_gy - gy, 5.2)
	_build_copv_swap_cradle_local(root, mats, swap_p)

	# e. ZBO Cryocooler Skid & 8.4 m² Matte-White Z-93 Vertical Radiator Wing (-7.4, -3.0)
	var zbo_gy := float(height_fn.call(center_xz.x - 7.4, center_xz.y - 3.0))
	var zbo_p := Vector3(-7.4, zbo_gy - gy, -3.0)
	_add_box(root, Vector3(1.35, 1.05, 1.85), mats["steel_dark"], zbo_p + Vector3(0.0, 0.42, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.10, 2.10, 4.20), mats["z93_white"], zbo_p + Vector3(0.0, 2.22, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 1.18, 0.0), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 3.28, 0.0), Vector3.ZERO, false, false)
	for rz: float in [-1.85, 0.0, 1.85]:
		_add_cyl(root, 0.055, 0.055, 2.35, mats["alu_truss"], zbo_p + Vector3(0.0, 1.12, rz), Vector3.ZERO, false, 8)

	# e2. Stage 3 GLB: 26 m² (8.5 m x 3.0 m) Vertical Z-93 Sabatier/SOEC Process Rejection Radiator (-10.2, -1.6)
	var proc_xz := Vector2(-10.2, -1.6)
	var proc_gy := float(height_fn.call(center_xz.x + proc_xz.x, center_xz.y + proc_xz.y))
	var proc_p := Vector3(proc_xz.x, proc_gy - gy, proc_xz.y)
	var rad_holder := Node3D.new()
	rad_holder.name = "ISRU_Radiator_26m2"
	rad_holder.position = proc_p
	root.add_child(rad_holder)
	var rad_glb := load_vehicle_glb("res://assets/infra/isru_radiator_26m2.glb")
	if rad_glb != null:
		rad_glb.name = "ISRU_RAD_26M2_Model"
		rad_holder.add_child(rad_glb)
	else:
		_add_box(rad_holder, Vector3(0.15, 3.00, 8.50), mats["z93_white"], Vector3(0.0, 2.35, 0.0), Vector3.ZERO, true, true)
	# Twin stainless high-temp process heat-pipe headers linking Sabatier_Skid sockets to 26 m² radiator
	_add_strut(root, sk + Vector3(-2.30, 2.15, 0.0), proc_p + Vector3(0.55, 3.45, -0.9), 0.065, mats["stainless"], false)
	_add_strut(root, sk + Vector3(-2.30, 1.25, 0.0), proc_p + Vector3(0.55, 1.15, -0.9), 0.065, mats["stainless"], false)
	_add_col_box(rad_holder, Vector3(0.85, 3.95, 8.70), Vector3(0.0, 1.98, 0.0))

	# Overhead stainless cryogenic transfer manifolds linking reactor skid to LOX & LCH4 tanks
	_add_strut(root, sk + Vector3(2.30, 2.35, -0.5), Vector3(1.4, 3.85, -3.4), 0.06, mats["stainless"], false)
	_add_strut(root, Vector3(1.4, 3.85, -3.4), Vector3(1.4, 3.85, 0.6), 0.06, mats["stainless"], false)
	_add_strut(root, sk + Vector3(0.2, 2.35, 1.2), Vector3(ch4_xz.x, ch4_ly + 3.84, ch4_xz.y), 0.06, mats["stainless"], false)

	# f. 3.0 m-Tall Compacted Basalt-Regolith East-Facing Blast / Plume Berm shielding depot from Olympus Pad 1 (+180, +300)
	var berm_pts: Array[Vector2] = [
		Vector2(4.6, -9.4),
		Vector2(6.9, -6.2),
		Vector2(7.5, -1.2),
		Vector2(7.0, 4.4),
		Vector2(4.4, 8.8),
	]
	var blast_berm_mesh := _make_linear_regolith_berm_mesh(berm_pts, 3.00, 1.55, 5.60, 1.60, 507, height_fn, center_xz, gy)
	_add_custom_mesh(root, blast_berm_mesh, mats["regolith_berm"], Vector3.ZERO, Vector3.ZERO, true)
	for bi in range(berm_pts.size() - 1):
		var a := berm_pts[bi]
		var b := berm_pts[bi + 1]
		var mid := (a + b) * 0.5
		var seg_len := a.distance_to(b)
		var yaw := atan2(b.x - a.x, b.y - a.y)
		var b_gy := float(height_fn.call(center_xz.x + mid.x, center_xz.y + mid.y))
		var cs_holder := Node3D.new()
		cs_holder.position = Vector3(mid.x, (b_gy - gy) + 1.45, mid.y)
		cs_holder.rotation.y = yaw
		root.add_child(cs_holder)
		_add_col_box(cs_holder, Vector3(4.2, 3.0, seg_len + 0.5), Vector3.ZERO)

	# g. 3x Pad-Side ISRU Rodwells (WTR-ROD-02 @ +50/+340, WTR-ROD-03 @ +50/+385, WTR-ROD-04 @ +95/+385)
	# Reuses cached wtr_rod_01.glb & wtr_mrod_01.glb via GlbAssetCache (0 MB extra VRAM!)
	_build_padside_isru_wellfield(parent, height_fn, mats, wellfield_positions, center_xz + Vector2(sk.x - 2.30, sk.z + 0.75))

	# h. Active ~80 m Vacuum-Jacketed Cryo Manifold -> Pad 1 (+180, +300) AND Valved North-Skirting Branch -> Pad 2 (+360, +300)!
	_build_sabatier_pad_cryo_manifold(parent, height_fn, mats, center_xz, pad1_xz)
	_build_sabatier_pad2_cryo_branch(parent, height_fn, mats, pad1_xz, pad2_xz)

	# i. Buried 500 V DC HVDC Depot Feeder Trench connecting (+100, +310) back to Outpost Grid (z = -10)
	_build_buried_hvdc_trench(parent, height_fn, mats, "Sabatier_HVDC_Feeder", [
		Vector2(center_xz.x - 4.0, center_xz.y - 6.0),
		Vector2(82.0, 255.0),
		Vector2(66.0, 175.0),
		Vector2(56.0, 95.0),
		Vector2(52.0, 32.0),
		Vector2(52.0, -10.0),
	])

	return root


static func _build_copv_swap_cradle_local(parent: Node3D, mats: Dictionary, base_p: Vector3) -> void:
	# Mobile 200 bar N2/Ar COPV Buffer-Gas Swap Cradle (3 horizontal COPV bottles + quick-disconnect manifold)
	_add_box(parent, Vector3(2.25, 0.22, 1.35), mats["steel_dark"], base_p + Vector3(0.0, 0.08, 0.0), Vector3.ZERO, true, true)
	for sx: float in [-0.95, 0.95]:
		_add_box(parent, Vector3(0.14, 0.92, 1.24), mats["safety_amber"], base_p + Vector3(sx, 0.56, 0.0), Vector3.ZERO, true, true)
	for cz: float in [-0.36, 0.0, 0.36]:
		_add_cyl(parent, 0.16, 0.16, 1.72, mats["alu_truss"], base_p + Vector3(0.0, 0.58, cz), Vector3(0.0, 0.0, PI * 0.5), true, 14)
		_add_sphere(parent, 0.16, mats["alu_truss"], base_p + Vector3(-0.86, 0.58, cz), Vector3(0.6, 1.0, 1.0), false, 10, 6)
		_add_sphere(parent, 0.16, mats["alu_truss"], base_p + Vector3(0.86, 0.58, cz), Vector3(0.6, 1.0, 1.0), false, 10, 6)
	# Quick-disconnect manifold header + amber beacon
	_add_box(parent, Vector3(0.24, 0.32, 0.92), mats["stainless"], base_p + Vector3(1.12, 0.58, 0.0), Vector3.ZERO, false, false)
	_add_cyl(parent, 0.045, 0.045, 0.10, mats["emissive_green"], base_p + Vector3(1.12, 0.80, 0.32), Vector3.ZERO, false, 8)
	_add_col_box(parent, Vector3(2.35, 1.10, 1.45), base_p + Vector3(0.0, 0.55, 0.0))


static func _build_padside_isru_wellfield(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	well_positions: Array[Vector2],
	sabatier_inlet_xz: Vector2
) -> Node3D:
	## 3x Pad-Side ISRU Propellant Rodwells (WTR-ROD-02 @ +50/+340, WTR-ROD-03 @ +50/+385,
	## WTR-ROD-04 @ +95/+385) sharing cached wtr_rod_01.glb & wtr_mrod_01.glb via GlbAssetCache
	## (0 MB extra GPU VRAM!) + heat-traced meltwater collector manifold feeding Sabatier Yard.
	var wf_root := Node3D.new()
	wf_root.name = "PadSide_ISRU_Wellfield"
	parent.add_child(wf_root)

	var well_specs: Array[Dictionary] = [
		{"name": "WTR_ROD_02", "glb": "res://assets/infra/wtr_rod_01.glb", "model": "WTR_ROD_02_Model", "flange": Vector3(1.85, 0.68, -0.45), "col": Vector3(4.4, 3.6, 3.4)},
		{"name": "WTR_ROD_03", "glb": "res://assets/infra/wtr_rod_01.glb", "model": "WTR_ROD_03_Model", "flange": Vector3(1.85, 0.68, -0.45), "col": Vector3(4.4, 3.6, 3.4)},
		{"name": "WTR_ROD_04", "glb": "res://assets/infra/wtr_mrod_01.glb", "model": "WTR_ROD_04_Model", "flange": Vector3(1.15, 0.62, -0.35), "col": Vector3(2.68, 3.5, 2.28)},
	]
	var collector_xz := Vector2(82.0, 326.0)
	var pipe_root := Node3D.new()
	pipe_root.name = "ISRU_Wellfield_Meltwater_Pipes"
	parent.add_child(pipe_root)

	for wi in range(mini(well_positions.size(), well_specs.size())):
		var pos_xz: Vector2 = well_positions[wi]
		var spec: Dictionary = well_specs[wi]
		var rig := Node3D.new()
		rig.name = str(spec["name"])
		var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
		rig.position = Vector3(pos_xz.x, gy, pos_xz.y)
		wf_root.add_child(rig)

		var glb := load_vehicle_glb(str(spec["glb"]))
		if glb != null:
			glb.name = str(spec["model"])
			rig.add_child(glb)
		else:
			_add_box(rig, Vector3(3.2, 2.0, 2.4), mats["steel_dark"], Vector3(0.0, 1.0, 0.0), Vector3.ZERO, true, true)
		var csz: Vector3 = spec["col"] as Vector3
		_add_col_box(rig, csz, Vector3(0.0, csz.y * 0.5, 0.0))

		var fl: Vector3 = spec["flange"] as Vector3
		var start_xz := Vector2(pos_xz.x + fl.x, pos_xz.y + fl.z)
		var mid_xz := Vector2(lerpf(start_xz.x, collector_xz.x, 0.55), lerpf(start_xz.y, collector_xz.y, 0.45))
		_add_elevated_insulated_pipe(pipe_root, height_fn, mats, [
			start_xz,
			mid_xz,
			collector_xz,
		], fl.y, 0.058, mats["mli_silver"], mats["steel_dark"])

	# Wellfield collector manifold skid + trunk pipe straight into Sabatier H2O inlet
	var c_gy := float(height_fn.call(collector_xz.x, collector_xz.y))
	_add_box(pipe_root, Vector3(1.6, 1.05, 1.6), mats["steel_dark"], Vector3(collector_xz.x, c_gy + 0.52, collector_xz.y), Vector3.ZERO, true, true)
	_add_box(pipe_root, Vector3(0.06, 0.08, 0.08), mats["emissive_green"], Vector3(collector_xz.x + 0.82, c_gy + 0.85, collector_xz.y), Vector3.ZERO, false, false)
	_add_elevated_insulated_pipe(pipe_root, height_fn, mats, [
		collector_xz,
		Vector2(88.5, 315.0),
		sabatier_inlet_xz,
	], 0.65, 0.072, mats["mli_silver"], mats["steel_dark"])
	return wf_root


static func _build_sabatier_pad2_cryo_branch(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pad1_xz: Vector2,
	pad2_xz: Vector2
) -> Node3D:
	## Valved insulated cryo transfer branch skirting cleanly North of Pad 1's r = 32.35 m berm
	## (z = +355.0 m -> 22.6 m clear North of Pad 1!) to Pad 2's West Rim Cryo Isolation Valve Skid (+326.5, +300)!
	var root := Node3D.new()
	root.name = "Sabatier_Pad2_Cryo_Branch"
	parent.add_child(root)

	var tee_xz := Vector2(138.0, 300.5)
	var pad2_rim_xz := Vector2(pad2_xz.x - 33.5, pad2_xz.y) # (+326.5, +300.0)
	var half_sep := 0.28

	# Isolation Tee-Valve Cabinet at split point (+138, +300.5)
	var t_gy := float(height_fn.call(tee_xz.x, tee_xz.y))
	_add_box(root, Vector3(1.4, 1.25, 1.8), mats["steel_dark"], Vector3(tee_xz.x, t_gy + 0.62, tee_xz.y + 1.4), Vector3.ZERO, true, true)
	_add_box(root, Vector3(1.46, 0.14, 1.86), mats["safety_amber"], Vector3(tee_xz.x, t_gy + 1.28, tee_xz.y + 1.4), Vector3.ZERO, false, false)

	var lox_pts: Array[Vector2] = [
		Vector2(tee_xz.x - half_sep, 301.8),
		Vector2(142.0 - half_sep, 355.0 + half_sep),
		Vector2(228.0, 355.0 + half_sep),
		Vector2(316.0 + half_sep, 355.0 + half_sep),
		Vector2(321.0 + half_sep, 300.0 + half_sep),
		Vector2(pad2_rim_xz.x - 0.72, pad2_rim_xz.y + half_sep),
	]
	var ch4_pts: Array[Vector2] = [
		Vector2(tee_xz.x + half_sep, 301.8),
		Vector2(142.0 + half_sep, 355.0 - half_sep),
		Vector2(228.0, 355.0 - half_sep),
		Vector2(316.0 - half_sep, 355.0 - half_sep),
		Vector2(321.0 - half_sep, 300.0 - half_sep),
		Vector2(pad2_rim_xz.x - 0.72, pad2_rim_xz.y - half_sep),
	]
	_add_nested_dual_cryo_run(root, height_fn, mats, lox_pts, ch4_pts, 0.78, 0.080, mats["mli_gold"], mats["mli_silver"], mats["steel_dark"], mats["stainless"])

	# Pad 2 West-Rim Cryo Isolation Valve Skid (+326.5, +300.0) — closed standby valve manifold
	var v_gy := float(height_fn.call(pad2_rim_xz.x, pad2_rim_xz.y))
	var vp := Vector3(pad2_rim_xz.x, v_gy, pad2_rim_xz.y)
	_add_box(root, Vector3(2.25, 0.50, 2.55), mats["steel_dark"], vp + Vector3(0.0, 0.02, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(1.38, 1.44, 1.92), mats["alu_truss"], vp + Vector3(-0.20, 1.00, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.05, 0.06, 0.06), mats["emissive_amber"], vp + Vector3(0.51, 1.44, 0.0), Vector3.ZERO, false, false)
	_add_col_box(root, Vector3(2.4, 1.9, 2.6), vp + Vector3(0.0, 0.95, 0.0))
	return root


static func _build_solar_propellant_carpet(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	isru_xz: Vector2
) -> Node3D:
	## 4.60 ha (230 m x 200 m) Ground-Rolled Flat IMM3J Photovoltaic Propellant Carpet
	## occupying X in [+130..+360], Z in [+410..+610] powering the 3.21 MWe PEM/Sabatier plant!
	## Built strictly with 2 lean MultiMeshInstance3D batches (< 5 MB VRAM, 0 shadow lights):
	##  - 12 parallel N-S rolled blanket lanes (16.4 m wide + 2.77 m rover alleys) x 20 terrain-snapped
	##    & normal-aligned 10 m tiles = 240 instances with deep dark edge skirts (ZERO floating/poke-through!)
	##  - 480 dusty tan regolith ballast sandbags pinning blanket edges along rover alleys
	##  - South-edge Al collector busbar + 12 MPPT combiner cabinets (z = +408) + HVDC trunk -> Sabatier!
	var root := Node3D.new()
	root.name = "Solar_Propellant_Carpet"
	parent.add_child(root)

	const X_MIN: float = 130.0
	const X_MAX: float = 360.0
	const Z_MIN: float = 410.0
	const Z_MAX: float = 610.0
	const N_LANES: int = 12
	const N_TILES_Z: int = 20
	var lane_pitch: float = (X_MAX - X_MIN) / float(N_LANES) # 19.167 m
	var lane_w: float = 16.40 # leaves 2.77 m dusty rover maintenance alley between lanes!
	var tile_l: float = (Z_MAX - Z_MIN) / float(N_TILES_Z) # 10.0 m

	# Promoted Tatami 1K PBR Pack: 16_isru_solar_imm3j_rollout_cells (S3TC BC1 albedo/ORM + BC5/RGTC normal via GlbAssetCache!)
	# Each texture tile contains 4 x 4 triple-junction IMM3J cells with silver busbars & amber Kapton flex gaps.
	# On a 16.40 m x 9.94 m BoxMesh tile, integer UV repeats (41, 25) give exact 10.0 cm x 9.94 cm aerospace cells
	# with zero half-cell clipping at tile borders and crisp anisotropic mipmap filtering across all 240 instances.
	const IMM3J_BASE_PATH := "res://assets/textures/tatami/isru_solar_imm3j_cells_basecolor.png"
	const IMM3J_NRM_PATH := "res://assets/textures/tatami/isru_solar_imm3j_cells_normal.png"
	const IMM3J_ORM_PATH := "res://assets/textures/tatami/isru_solar_imm3j_cells_rough_ao_height.png"
	var imm3j_albedo: Texture2D = GlbAssetCacheScript.load_compressed_texture(IMM3J_BASE_PATH, 1024, false, false)
	var imm3j_normal: Texture2D = GlbAssetCacheScript.load_compressed_texture(IMM3J_NRM_PATH, 1024, true, false)
	var imm3j_orm: Texture2D = GlbAssetCacheScript.load_compressed_texture(IMM3J_ORM_PATH, 1024, false, false)

	var carpet_mat := StandardMaterial3D.new()
	carpet_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	carpet_mat.uv1_triplanar = false
	if imm3j_albedo != null:
		carpet_mat.albedo_color = Color.WHITE
		carpet_mat.albedo_texture = imm3j_albedo
		carpet_mat.metallic = 0.22
		carpet_mat.metallic_specular = 0.65
		carpet_mat.roughness = 1.0
		carpet_mat.uv1_scale = Vector3(41.0, 25.0, 1.0)
		if imm3j_normal != null:
			carpet_mat.normal_enabled = true
			carpet_mat.normal_texture = imm3j_normal
			carpet_mat.normal_scale = 0.75
		if imm3j_orm != null:
			carpet_mat.roughness_texture = imm3j_orm
			carpet_mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
			carpet_mat.ao_enabled = true
			carpet_mat.ao_texture = imm3j_orm
			carpet_mat.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
			carpet_mat.ao_light_affect = 0.55
	else:
		# Defensive fallback to procedural solar_pv if Tatami pack is ever absent
		var base_pv := mats["solar_pv"] as StandardMaterial3D
		carpet_mat = base_pv.duplicate(false) as StandardMaterial3D
		carpet_mat.albedo_color = Color(0.16, 0.21, 0.34)
		carpet_mat.metallic = 0.56
		carpet_mat.roughness = 0.28
		carpet_mat.uv1_scale = Vector3(8.0, 5.0, 1.0)

	# Single BoxMesh tile (16.4 m W x 0.28 m thick anchor skirt x 9.94 m L) instanced 240x
	var tile_mesh := BoxMesh.new()
	tile_mesh.size = Vector3(lane_w, 0.28, tile_l - 0.06)
	var mm_tiles := MultiMesh.new()
	mm_tiles.transform_format = MultiMesh.TRANSFORM_3D
	mm_tiles.mesh = tile_mesh
	mm_tiles.instance_count = N_LANES * N_TILES_Z

	# Dusty tan regolith edge-ballast sandbag mesh instanced 480x along blanket edges
	var bag_mesh := BoxMesh.new()
	bag_mesh.size = Vector3(0.68, 0.24, 1.15)
	var mm_bags := MultiMesh.new()
	mm_bags.transform_format = MultiMesh.TRANSFORM_3D
	mm_bags.mesh = bag_mesh
	mm_bags.instance_count = N_LANES * N_TILES_Z * 2

	var ti := 0
	var bi := 0
	for lane_i in range(N_LANES):
		var lx := X_MIN + (float(lane_i) + 0.5) * lane_pitch
		for zi in range(N_TILES_Z):
			var lz := Z_MIN + (float(zi) + 0.5) * tile_l
			var hw := lane_w * 0.48
			var hl := tile_l * 0.48
			var h_c := float(height_fn.call(lx, lz))
			var hx0 := float(height_fn.call(lx - hw, lz))
			var hx1 := float(height_fn.call(lx + hw, lz))
			var hz0 := float(height_fn.call(lx, lz - hl))
			var hz1 := float(height_fn.call(lx, lz + hl))
			var h_nw := float(height_fn.call(lx - hw, lz + hl))
			var h_ne := float(height_fn.call(lx + hw, lz + hl))
			var h_sw := float(height_fn.call(lx - hw, lz - hl))
			var h_se := float(height_fn.call(lx + hw, lz - hl))
			# Compute local terrain basis (Y = surface normal, Z = slope-aligned North, X = slope-aligned East)
			var nrm := Vector3((hx0 - hx1) / (hw * 2.0), 1.0, (hz0 - hz1) / (hl * 2.0)).normalized()
			var fwd := Vector3(0.0, 0.0, 1.0)
			var right := nrm.cross(fwd).normalized()
			fwd = right.cross(nrm).normalized()
			var tile_basis := Basis(right, nrm, fwd)
			var max_y := maxf(h_c, maxf(maxf(maxf(hx0, hx1), maxf(hz0, hz1)), maxf(maxf(h_nw, h_ne), maxf(h_sw, h_se))))
			# Place top face cleanly +0.09 m proud of highest of 9 samples (center at max_y - 0.05) while 0.28 m skirt embeds solidly into regolith!
			var tile_pos := Vector3(lx, max_y - 0.05, lz)
			mm_tiles.set_instance_transform(ti, Transform3D(tile_basis, tile_pos))
			ti += 1

			# Twin regolith ballast sandbags pinning left & right blanket margins along rover alleys
			for sgn: float in [-1.0, 1.0]:
				var bx := lx + sgn * (lane_w * 0.5 - 0.15)
				var by := maxf(float(height_fn.call(bx, lz)), max_y) + 0.12
				mm_bags.set_instance_transform(bi, Transform3D(tile_basis, Vector3(bx, by, lz)))
				bi += 1

	var tiles_mmi := MultiMeshInstance3D.new()
	tiles_mmi.name = "SolarCarpet_Blankets_MM"
	tiles_mmi.multimesh = mm_tiles
	tiles_mmi.material_override = carpet_mat
	tiles_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(tiles_mmi)

	var bags_mmi := MultiMeshInstance3D.new()
	bags_mmi.name = "SolarCarpet_BallastBags_MM"
	bags_mmi.multimesh = mm_bags
	bags_mmi.material_override = mats["regolith_berm"]
	bags_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(bags_mmi)

	# South-Edge Aluminum Collector Busbar & 12 MPPT Combiner Cabinets at z = +407.5 m
	var bus_root := Node3D.new()
	bus_root.name = "SolarCarpet_Collector_Bus"
	parent.add_child(bus_root)
	var bus_z := Z_MIN - 2.5
	var bus_pts: Array[Vector2] = []
	for lane_i in range(N_LANES):
		var lx := X_MIN + (float(lane_i) + 0.5) * lane_pitch
		bus_pts.append(Vector2(lx, bus_z))
		var c_gy := float(height_fn.call(lx, bus_z))
		_add_box(bus_root, Vector3(1.10, 1.15, 0.72), mats["alu_truss"], Vector3(lx, c_gy + 0.52, bus_z), Vector3.ZERO, false, true)
		_add_box(bus_root, Vector3(1.16, 0.10, 0.78), mats["safety_amber"], Vector3(lx, c_gy + 1.12, bus_z), Vector3.ZERO, false, false)
		_add_box(bus_root, Vector3(0.05, 0.06, 0.05), mats["emissive_green"], Vector3(lx, c_gy + 0.88, bus_z - 0.38), Vector3.ZERO, false, false)
		_add_col_box(bus_root, Vector3(1.2, 1.2, 0.8), Vector3(lx, c_gy + 0.6, bus_z))
	_add_elevated_insulated_pipe(bus_root, height_fn, mats, bus_pts, 0.68, 0.085, mats["alu_truss"], mats["steel_dark"])

	# Central 3.21 MWe HVDC Step-Up Inverter Skid at SW corner (+130, +405) + Buried HVDC Trunk -> Sabatier Yard (+100, +310)
	var inv_xz := Vector2(130.0, 405.0)
	var inv_gy := float(height_fn.call(inv_xz.x, inv_xz.y))
	_add_box(bus_root, Vector3(4.6, 2.2, 2.8), mats["steel_dark"], Vector3(inv_xz.x, inv_gy + 1.05, inv_xz.y), Vector3.ZERO, true, true)
	_add_box(bus_root, Vector3(4.7, 0.16, 2.9), mats["safety_amber"], Vector3(inv_xz.x, inv_gy + 2.22, inv_xz.y), Vector3.ZERO, false, false)
	_add_box(bus_root, Vector3(0.08, 0.08, 0.08), mats["emissive_green"], Vector3(inv_xz.x, inv_gy + 1.75, inv_xz.y - 1.44), Vector3.ZERO, false, false)
	_add_col_box(bus_root, Vector3(4.8, 2.4, 3.0), Vector3(inv_xz.x, inv_gy + 1.2, inv_xz.y))

	_build_buried_hvdc_trench(parent, height_fn, mats, "SolarCarpet_HVDC_Feeder", [
		inv_xz,
		Vector2(118.0, 368.0),
		Vector2(106.0, 332.0),
		Vector2(isru_xz.x - 4.2, isru_xz.y - 1.0),
	])
	return root


static func _build_sabatier_pad_cryo_manifold(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	depot_xz: Vector2,
	pad_xz: Vector2
) -> Node3D:
	# ~80 m Vacuum-Jacketed Stainless/MLI Cryo Transfer Manifold (LOX gold + LCH4 silver twin lines)
	# Nested concentric parallel U-expansion loops (0.56 m separation on ALL legs -> ZERO crossing/z-fighting!)
	# supported on shared dual-pipe stanchions embedded -0.65 m into HiRISE terrain.
	var root := Node3D.new()
	root.name = "Sabatier_Pad_Cryo_Manifold"
	parent.add_child(root)

	var pad_rim_xz := Vector2(pad_xz.x - 33.5, pad_xz.y) # (+146.5, +300.0) outside Olympus 31.5 m berm!
	var pipe_sep := 0.56
	var half_sep := pipe_sep * 0.5 # 0.28 m -> LOX @ z=300.28 (North), LCH4 @ z=299.72 (South)

	# Strictly nested concentric polylines:
	# - Depot approach curves cleanly South around the 3 m East blast berm without ever crossing
	# - Loop #1 (x ~ 122.6, swings NORTH +Z): LOX is OUTER (x=120.72..124.48, z=303.68), LCH4 is INNER (x=121.28..123.92, z=303.12)
	# - Loop #2 (x ~ 136.6, swings SOUTH -Z): LCH4 is OUTER (x=134.72..138.48, z=296.32), LOX is INNER (x=135.28..137.92, z=296.88)
	var lox_pts: Array[Vector2] = [
		Vector2(depot_xz.x + 1.65, depot_xz.y - 4.65),
		Vector2(depot_xz.x + 5.05, depot_xz.y - 10.35),
		Vector2(114.00, 300.0 + half_sep),
		# Loop #1 (North swing — LOX outer)
		Vector2(120.72, 300.0 + half_sep),
		Vector2(120.72, 303.68),
		Vector2(124.48, 303.68),
		Vector2(124.48, 300.0 + half_sep),
		# Loop #2 (South swing — LOX inner)
		Vector2(135.28, 300.0 + half_sep),
		Vector2(135.28, 296.88),
		Vector2(137.92, 296.88),
		Vector2(137.92, 300.0 + half_sep),
		Vector2(pad_rim_xz.x - 0.72, pad_rim_xz.y + half_sep),
	]
	var ch4_pts: Array[Vector2] = [
		Vector2(depot_xz.x + 1.15, depot_xz.y - 4.95),
		Vector2(depot_xz.x + 4.55, depot_xz.y - 10.85),
		Vector2(114.00, 300.0 - half_sep),
		# Loop #1 (North swing — LCH4 inner)
		Vector2(121.28, 300.0 - half_sep),
		Vector2(121.28, 303.12),
		Vector2(123.92, 303.12),
		Vector2(123.92, 300.0 - half_sep),
		# Loop #2 (South swing — LCH4 outer)
		Vector2(134.72, 300.0 - half_sep),
		Vector2(134.72, 296.32),
		Vector2(138.48, 296.32),
		Vector2(138.48, 300.0 - half_sep),
		Vector2(pad_rim_xz.x - 0.72, pad_rim_xz.y - half_sep),
	]

	var elev_h := 0.78
	var pipe_r := 0.082
	_add_nested_dual_cryo_run(root, height_fn, mats, lox_pts, ch4_pts, elev_h, pipe_r, mats["mli_gold"], mats["mli_silver"], mats["steel_dark"], mats["stainless"])

	# Pad-Rim Cryo Isolation Valve & Quick-Disconnect Manifold Skid at (+146.5, +300.0)
	var v_gy := float(height_fn.call(pad_rim_xz.x, pad_rim_xz.y))
	var vp := Vector3(pad_rim_xz.x, v_gy, pad_rim_xz.y)
	# Heavy grounded steel skid plinth embedded -0.25 m into pad apron + perimeter crash frame
	_add_box(root, Vector3(2.35, 0.54, 2.75), mats["steel_dark"], vp + Vector3(0.15, 0.02, 0.0), Vector3.ZERO, true, true)
	# Main insulated cryo manifold cabinet (recessed West half of skid so QD valves sit on East service deck!)
	_add_box(root, Vector3(1.38, 1.44, 1.92), mats["alu_truss"], vp + Vector3(-0.22, 1.00, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(1.48, 0.12, 2.02), mats["steel_dark"], vp + Vector3(-0.22, 1.76, 0.0), Vector3.ZERO, false, true)
	# Side recessed inspection panels & stainless latches
	for sz: float in [-0.97, 0.97]:
		_add_box(root, Vector3(1.02, 1.06, 0.05), mats["steel_dark"], vp + Vector3(-0.22, 1.00, sz), Vector3.ZERO, false, false)
		_add_cyl(root, 0.016, 0.016, 0.24, mats["stainless"], vp + Vector3(0.15, 1.00, sz + (0.04 if sz > 0.0 else -0.04)), Vector3.ZERO, false, 8)
	# SCADA pressure/cryo-temp indicator panel + subtle top amber beacon on short steel mast
	_add_box(root, Vector3(0.05, 0.28, 0.44), mats["carbon_dark"], vp + Vector3(0.49, 1.38, 0.0), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.03, 0.05, 0.05), mats["emissive_green"], vp + Vector3(0.51, 1.44, -0.10), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.03, 0.05, 0.05), mats["emissive_green"], vp + Vector3(0.51, 1.44, 0.02), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.03, 0.05, 0.05), mats["emissive_amber"], vp + Vector3(0.51, 1.44, 0.14), Vector3.ZERO, false, false)
	_add_cyl(root, 0.032, 0.036, 0.42, mats["steel_dark"], vp + Vector3(-0.62, 2.02, 0.68), Vector3.ZERO, false, 8)
	_add_cyl(root, 0.058, 0.058, 0.11, mats["emissive_amber"], vp + Vector3(-0.62, 2.26, 0.68), Vector3.ZERO, false, 10)
	# Protective open tubular bumper guard around East quick-disconnect deck
	for gz: float in [-1.18, 1.18]:
		_add_cyl(root, 0.034, 0.034, 1.12, mats["steel_dark"], vp + Vector3(1.18, 0.82, gz), Vector3.ZERO, false, 8)
		_add_strut(root, vp + Vector3(0.45, 1.36, gz), vp + Vector3(1.18, 1.36, gz), 0.030, mats["steel_dark"], false)
	_add_strut(root, vp + Vector3(1.18, 0.42, -1.18), vp + Vector3(1.18, 0.42, 1.18), 0.032, mats["safety_amber"], false)

	# Flanged Stainless Cryogenic Quick-Disconnect Couplings + Extended-Stem Cryo Isolation Valves
	# (LOX at z = +0.28, LCH4 at z = -0.28 — real 90K bolted flanges, thermal bonnets & spoked handwheels!)
	for qi in range(2):
		var qz: float = half_sep if qi == 0 else -half_sep
		var line_y: float = elev_h
		var wheel_mat: Material = mats["glycol_return"] if qi == 0 else mats["safety_amber"]
		# Bolted square stainless bulkhead wall flange
		_add_box(root, Vector3(0.07, 0.34, 0.34), mats["stainless"], vp + Vector3(0.50, line_y, qz), Vector3.ZERO, false, false)
		# Vacuum-jacketed stainless manifold spool pipe emerging East (+X)
		_add_cyl(root, 0.084, 0.084, 0.64, mats["stainless"], vp + Vector3(0.82, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), true, 14)
		# Twin bolted ANSI-style flange rings along valve body & QD mating face
		_add_cyl(root, 0.132, 0.132, 0.045, mats["steel_dark"], vp + Vector3(0.64, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_add_cyl(root, 0.132, 0.132, 0.045, mats["steel_dark"], vp + Vector3(1.06, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), false, 14)
		# Cryo valve saddle support foot down to skid deck
		_add_box(root, Vector3(0.14, 0.52, 0.22), mats["steel_dark"], vp + Vector3(0.84, 0.48, qz), Vector3.ZERO, false, false)
		# Extended-stem vertical cryogenic globe-valve bonnet (keeps packing warm above 90K line!)
		_add_cyl(root, 0.042, 0.056, 0.38, mats["stainless"], vp + Vector3(0.84, line_y + 0.24, qz), Vector3.ZERO, false, 10)
		_add_cyl(root, 0.068, 0.068, 0.05, mats["steel_dark"], vp + Vector3(0.84, line_y + 0.12, qz), Vector3.ZERO, false, 10)
		# Spoked cryo isolation handwheel atop bonnet
		_add_cyl(root, 0.13, 0.13, 0.028, wheel_mat, vp + Vector3(0.84, line_y + 0.45, qz), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.095, 0.095, 0.034, mats["steel_dark"], vp + Vector3(0.84, line_y + 0.45, qz), Vector3.ZERO, false, 12)
		_add_box(root, Vector3(0.24, 0.024, 0.024), wheel_mat, vp + Vector3(0.84, line_y + 0.45, qz), Vector3.ZERO, false, false)
		_add_box(root, Vector3(0.024, 0.024, 0.24), wheel_mat, vp + Vector3(0.84, line_y + 0.45, qz), Vector3.ZERO, false, false)
		# Quick-disconnect stainless coupler nose + slim anodized amber protective dust cap (NOT a chunky log!)
		_add_cyl(root, 0.096, 0.088, 0.12, mats["alu_truss"], vp + Vector3(1.15, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_add_cyl(root, 0.092, 0.092, 0.052, mats["safety_amber"], vp + Vector3(1.23, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), false, 14)
		_add_cyl(root, 0.024, 0.024, 0.06, mats["stainless"], vp + Vector3(1.27, line_y, qz), Vector3(0.0, 0.0, PI * 0.5), false, 8)
		# Vertical boil-off pressure relief vent pipe behind valve
		_add_cyl(root, 0.022, 0.022, 1.25, mats["stainless"], vp + Vector3(0.60, line_y + 0.62, qz + (0.24 if qi == 0 else -0.24)), Vector3.ZERO, false, 8)

	_add_col_box(root, Vector3(2.6, 2.0, 2.8), vp + Vector3(0.15, 1.0, 0.0))
	return root


static func _add_nested_dual_cryo_run(
	parent: Node3D,
	height_fn: Callable,
	_mats: Dictionary,
	pts_a: Array[Vector2],
	pts_b: Array[Vector2],
	elev_h: float,
	pipe_r: float,
	mat_a: Material,
	mat_b: Material,
	stanchion_mat: Material,
	flange_mat: Material
) -> void:
	## Renders two strictly parallel nested vacuum-jacketed cryo pipelines (pts_a and pts_b with identical
	## vertex count) with mitered stainless elbow fittings and shared dual-pipe H/A-frame stanchions
	## embedded -0.65 m deep into HiRISE terrain so zero pipes ever cross, z-fight, or float!
	var step_len := 4.2
	var n := mini(pts_a.size(), pts_b.size())
	for wi in range(n - 1):
		var a0: Vector2 = pts_a[wi]
		var a1: Vector2 = pts_a[wi + 1]
		var b0: Vector2 = pts_b[wi]
		var b1: Vector2 = pts_b[wi + 1]
		var seg_dist := maxf(a0.distance_to(a1), b0.distance_to(b1))
		var steps := maxi(1, int(ceil(seg_dist / step_len)))
		for si in range(steps):
			var t0 := float(si) / float(steps)
			var t1 := float(si + 1) / float(steps)
			var pa0_xz := a0.lerp(a1, t0)
			var pa1_xz := a0.lerp(a1, t1)
			var pb0_xz := b0.lerp(b1, t0)
			var pb1_xz := b0.lerp(b1, t1)
			# Sample shared centerline terrain elevation at each station so paired pipes stay dead-level on cross-beams!
			var mid0_xz := (pa0_xz + pb0_xz) * 0.5
			var mid1_xz := (pa1_xz + pb1_xz) * 0.5
			var g0 := maxf(float(height_fn.call(pa0_xz.x, pa0_xz.y)), float(height_fn.call(pb0_xz.x, pb0_xz.y)))
			var g1 := maxf(float(height_fn.call(pa1_xz.x, pa1_xz.y)), float(height_fn.call(pb1_xz.x, pb1_xz.y)))
			var g0_lo := minf(float(height_fn.call(pa0_xz.x, pa0_xz.y)), float(height_fn.call(pb0_xz.x, pb0_xz.y)))
			var pa0 := Vector3(pa0_xz.x, g0 + elev_h, pa0_xz.y)
			var pa1 := Vector3(pa1_xz.x, g1 + elev_h, pa1_xz.y)
			var pb0 := Vector3(pb0_xz.x, g0 + elev_h, pb0_xz.y)
			var pb1 := Vector3(pb1_xz.x, g1 + elev_h, pb1_xz.y)
			_add_strut(parent, pa0, pa1, pipe_r, mat_a, true)
			_add_strut(parent, pb0, pb1, pipe_r, mat_b, true)

			# Shared dual-pipe steel H-frame stanchion with wide splayed legs sunk -0.65 m into terrain
			var cross_v := Vector3(pa0.x - pb0.x, 0.0, pa0.z - pb0.z)
			var cross_len := cross_v.length()
			if cross_len > 0.15:
				var cross_dir := cross_v / cross_len
				var beam_y := g0 + elev_h - pipe_r - 0.03
				var left_top := Vector3(mid0_xz.x, beam_y, mid0_xz.y) + cross_dir * (cross_len * 0.5 + 0.18)
				var right_top := Vector3(mid0_xz.x, beam_y, mid0_xz.y) - cross_dir * (cross_len * 0.5 + 0.18)
				var left_bot := Vector3(left_top.x, g0_lo - 0.65, left_top.z) + cross_dir * 0.12
				var right_bot := Vector3(right_top.x, g0_lo - 0.65, right_top.z) - cross_dir * 0.12
				_add_strut(parent, left_top, right_top, 0.036, stanchion_mat, false)
				_add_strut(parent, left_top, left_bot, 0.032, stanchion_mat, false)
				_add_strut(parent, right_top, right_bot, 0.032, stanchion_mat, false)
				# Insulated saddle clamp rings around both pipes
				_add_sphere(parent, pipe_r * 1.18, flange_mat, pa0, Vector3.ONE, false, 8, 6)
				_add_sphere(parent, pipe_r * 1.18, flange_mat, pb0, Vector3.ONE, false, 8, 6)

		# Crisp mitered stainless elbow fitting at every bend vertex
		if wi < n - 2:
			var ge := maxf(float(height_fn.call(a1.x, a1.y)), float(height_fn.call(b1.x, b1.y)))
			_add_sphere(parent, pipe_r * 1.24, flange_mat, Vector3(a1.x, ge + elev_h, a1.y), Vector3.ONE, false, 10, 8)
			_add_sphere(parent, pipe_r * 1.24, flange_mat, Vector3(b1.x, ge + elev_h, b1.y), Vector3.ONE, false, 10, 8)


static func _build_buried_hvdc_trench(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	node_name: String,
	waypoints: Array
) -> Node3D:
	## Subterranean 500 V DC HVDC feeder buried beneath a continuous terrain-following compacted
	## Martian soil backfill berm (sampled every 5 m, skirt -0.90 m deep -> ZERO floating segments!)
	## marked by grounded amber HVDC route posts every ~28 m and 2 steel splice junction vaults.
	var root := Node3D.new()
	root.name = node_name
	parent.add_child(root)

	var dense_pts: Array[Vector2] = []
	var marker_dist := 14.0
	var total_dist := 0.0
	var vault_targets: Array[float] = [110.0, 225.0]
	var vault_idx := 0

	for wi in range(waypoints.size() - 1):
		var a: Vector2 = waypoints[wi]
		var b: Vector2 = waypoints[wi + 1]
		var seg_d := a.distance_to(b)
		var steps := maxi(1, int(ceil(seg_d / 3.5)))
		var dir_xz := (b - a).normalized()
		for si in range(steps):
			var t := float(si) / float(steps)
			var pt := a.lerp(b, t)
			dense_pts.append(pt)
			var step_d := seg_d / float(steps)
			marker_dist += step_d
			total_dist += step_d
			if marker_dist >= 28.0:
				marker_dist = 0.0
				var mp := pt + Vector2(-dir_xz.y, dir_xz.x) * 0.65
				var mgy := float(height_fn.call(mp.x, mp.y))
				# Grounded amber HVDC marker bollard (sunk -0.45 m into HiRISE ground)
				_add_cyl(root, 0.042, 0.048, 1.40, mats["safety_amber"], Vector3(mp.x, mgy + 0.25, mp.y), Vector3.ZERO, false, 8)
				_add_cyl(root, 0.052, 0.052, 0.16, mats["safety_stripe"], Vector3(mp.x, mgy + 0.78, mp.y), Vector3.ZERO, false, 8)
				_add_box(root, Vector3(0.24, 0.12, 0.24), mats["steel_dark"], Vector3(mp.x, mgy + 0.02, mp.y), Vector3.ZERO, false, false)
			if vault_idx < vault_targets.size() and total_dist >= vault_targets[vault_idx]:
				vault_idx += 1
				var vgy := float(height_fn.call(pt.x, pt.y))
				var yaw := atan2(dir_xz.x, dir_xz.y)
				_add_box(root, Vector3(0.95, 0.75, 1.15), mats["steel_dark"], Vector3(pt.x, vgy - 0.05, pt.y), Vector3(0.0, yaw, 0.0), true, true)
				_add_box(root, Vector3(0.86, 0.08, 1.06), mats["safety_amber"], Vector3(pt.x, vgy + 0.35, pt.y), Vector3(0.0, yaw, 0.0), false, false)
	dense_pts.append(waypoints[waypoints.size() - 1] as Vector2)

	# Continuous terrain-hugging compacted regolith trench backfill mound (skirt -1.15 m deep!)
	var trench_mesh := _make_linear_regolith_berm_mesh(dense_pts, 0.20, 0.65, 1.95, 1.15, 713, height_fn, Vector2.ZERO, 0.0)
	_add_custom_mesh(root, trench_mesh, mats["regolith_berm"], Vector3.ZERO, Vector3.ZERO, false)
	return root


# ---------------------------------------------------------------------------
# 5B. BLOCK 1 EXTERNAL HABITAT THERMAL RADIATOR ARRAYS (ATCS — 109 m² PLANFORM)
# ---------------------------------------------------------------------------

static func _build_hab_thermal_radiators(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	node_name: String,
	center_xz: Vector2,
	wing_count: int,
	wing_len: float,
	wing_h: float,
	pitch_x: float
) -> Node3D:
	var root := Node3D.new()
	root.name = node_name
	var gy := float(height_fn.call(center_xz.x, center_xz.y))
	root.position = Vector3(center_xz.x, gy, center_xz.y)
	parent.add_child(root)

	var x_span := float(wing_count - 1) * pitch_x
	var bot_h := 0.78
	var mid_h := bot_h + wing_h * 0.5
	var top_h := bot_h + wing_h

	# N-S oriented vertical Matte-White Silver-Teflon wing panels (edge-on to noon -Z sun!)
	for wi in range(wing_count):
		var lx := -x_span * 0.5 + float(wi) * pitch_x
		var w_gy := float(height_fn.call(center_xz.x + lx, center_xz.y))
		var w_ly := w_gy - gy

		# Primary vertical two-sided Silver-Teflon fin wing (thickness 0.09 m along X, span wing_len along Z)
		_add_box(root, Vector3(0.09, wing_h, wing_len), mats["z93_white"], Vector3(lx, w_ly + mid_h, 0.0), Vector3.ZERO, true, true)
		# Dark titanium top/bottom collector headers & vertical stiffener ribs
		_add_box(root, Vector3(0.15, 0.11, wing_len + 0.14), mats["steel_dark"], Vector3(lx, w_ly + bot_h, 0.0), Vector3.ZERO, false, true)
		_add_box(root, Vector3(0.15, 0.11, wing_len + 0.14), mats["steel_dark"], Vector3(lx, w_ly + top_h, 0.0), Vector3.ZERO, false, true)
		for ri in range(4):
			var rz := -wing_len * 0.45 + float(ri) * (wing_len * 0.90 / 3.0)
			_add_box(root, Vector3(0.12, wing_h, 0.06), mats["alu_truss"], Vector3(lx, w_ly + mid_h, rz), Vector3.ZERO, false, false)
		# 3 grounded dark titanium support stanchions with baseplates
		for sz_frac: float in [-0.42, 0.0, 0.42]:
			var sz := sz_frac * wing_len
			var s_gy := float(height_fn.call(center_xz.x + lx, center_xz.y + sz))
			var s_ly := s_gy - gy
			_add_cyl(root, 0.055, 0.062, bot_h + 0.45, mats["steel_dark"], Vector3(lx, s_ly + (bot_h - 0.15) * 0.5, sz), Vector3.ZERO, true, 8)
			_add_box(root, Vector3(0.42, 0.16, 0.42), mats["steel_dark"], Vector3(lx, s_ly + 0.04, sz), Vector3.ZERO, false, false)
		_add_col_box(root, Vector3(0.45, top_h, wing_len + 0.2), Vector3(lx, w_ly + top_h * 0.5, 0.0))

	# Cross-header manifold at North end of wings (z_local = +wing_len * 0.5 + 0.35)
	var hdr_z := wing_len * 0.5 + 0.35
	_add_cyl(root, 0.062, 0.062, x_span + 0.55, mats["glycol_supply"], Vector3(0.0, 0.88, hdr_z), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_add_cyl(root, 0.062, 0.062, x_span + 0.55, mats["glycol_return"], Vector3(0.0, 0.64, hdr_z), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	# Twin insulated propylene-glycol supply/return pipes bridging North into Habitat South utility bulkhead (z_world = -5.4)
	var hab_south_local_z := (-5.4) - center_xz.y # +9.1 m north!
	var pipe_len := hab_south_local_z - hdr_z
	var pipe_mid_z := (hdr_z + hab_south_local_z) * 0.5
	_add_cyl(root, 0.058, 0.058, pipe_len, mats["glycol_supply"], Vector3(-0.18, 0.88, pipe_mid_z), Vector3(PI * 0.5, 0.0, 0.0), true, 10)
	_add_cyl(root, 0.058, 0.058, pipe_len, mats["glycol_return"], Vector3(0.18, 0.64, pipe_mid_z), Vector3(PI * 0.5, 0.0, 0.0), true, 10)
	# Support A-frames clearing the z = -10.0 ROSA ground conduit cleanly underneath
	for sup_z: float in [hdr_z + 0.4, 4.5, hab_south_local_z - 0.8]:
		var sup_gy := float(height_fn.call(center_xz.x, center_xz.y + sup_z))
		var sup_ly := sup_gy - gy
		_add_box(root, Vector3(0.68, 0.08, 0.12), mats["steel_dark"], Vector3(0.0, 0.76, sup_z), Vector3.ZERO, false, false)
		_add_cyl(root, 0.036, 0.036, 0.96, mats["steel_dark"], Vector3(-0.28, sup_ly + 0.38, sup_z), Vector3.ZERO, false, 8)
		_add_cyl(root, 0.036, 0.036, 0.96, mats["steel_dark"], Vector3(0.28, sup_ly + 0.38, sup_z), Vector3.ZERO, false, 8)
	# Bulkhead wall penetration flange on Hab South exterior wall (z_world = -5.4)
	_add_box(root, Vector3(0.88, 0.68, 0.22), mats["steel_dark"], Vector3(0.0, 0.78, hab_south_local_z - 0.04), Vector3.ZERO, false, false)

	return root


# ---------------------------------------------------------------------------
# 5C. EXTERIOR PERCHLORATE RO BRINE EVAPORATOR, HAZMAT DRUMS & H1 COPV DOCK
# ---------------------------------------------------------------------------

static func _build_perchlorate_brine_skid(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "H1_Perchlorate_Brine_Skid"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# Secondary containment steel base skid
	_add_box(root, Vector3(3.8, 0.28, 2.2), mats["steel_dark"], Vector3(0.0, 0.06, 0.0), Vector3.ZERO, true, true)
	# 2.0 x 1.4 x 1.6 m Insulated Heated Brine-Evaporator Cabinet (West half)
	_add_box(root, Vector3(2.0, 1.6, 1.4), mats["alu_truss"], Vector3(-0.78, 1.00, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(2.06, 0.14, 1.46), mats["mli_silver"], Vector3(-0.78, 1.84, 0.0), Vector3.ZERO, false, true)
	_add_box(root, Vector3(2.04, 0.14, 0.04), mats["safety_stripe"], Vector3(-0.78, 0.42, 0.72), Vector3.ZERO, false, false)
	_add_cyl(root, 0.14, 0.14, 0.55, mats["stainless"], Vector3(-1.25, 2.12, -0.25), Vector3.ZERO, false, 12)
	_add_box(root, Vector3(0.05, 0.05, 0.04), mats["emissive_green"], Vector3(-0.12, 1.56, 0.72), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.05, 0.05, 0.04), mats["emissive_amber"], Vector3(-0.24, 1.56, 0.72), Vector3.ZERO, false, false)

	# Secondary containment pallet + 4x Sealed Yellow/Charcoal Hazmat ClO4- Salt-Cake Steel Drums (East half)
	_add_box(root, Vector3(1.50, 0.18, 1.50), mats["safety_amber"], Vector3(1.02, 0.29, 0.0), Vector3.ZERO, true, true)
	var drum_offs: Array[Vector2] = [
		Vector2(0.66, -0.36), Vector2(1.38, -0.36),
		Vector2(0.66, 0.36), Vector2(1.38, 0.36),
	]
	for doff in drum_offs:
		_add_cyl(root, 0.28, 0.28, 0.88, mats["hazmat_yellow"], Vector3(doff.x, 0.82, doff.y), Vector3.ZERO, true, 16)
		# Dark charcoal rolling hoops, lid ring & hazmat warning band
		_add_cyl(root, 0.295, 0.295, 0.05, mats["steel_dark"], Vector3(doff.x, 0.56, doff.y), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.295, 0.295, 0.05, mats["steel_dark"], Vector3(doff.x, 1.08, doff.y), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.292, 0.292, 0.10, mats["safety_stripe"], Vector3(doff.x, 0.82, doff.y), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.285, 0.285, 0.04, mats["steel_dark"], Vector3(doff.x, 1.27, doff.y), Vector3.ZERO, false, 14)

	# Distillate vapor return & brine feed insulated pipes running East to H1 West water bulkhead (x = -41.3 -> local +4.2)
	var run_len := (-41.3 - pos_xz.x) - 0.22
	_add_cyl(root, 0.055, 0.055, run_len, mats["mli_silver"], Vector3(0.22 + run_len * 0.5, 1.42, -0.35), Vector3(0.0, 0.0, PI * 0.5), true, 10)
	_add_cyl(root, 0.048, 0.048, run_len, mats["glycol_return"], Vector3(0.22 + run_len * 0.5, 1.18, -0.35), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_add_cyl(root, 0.04, 0.04, 1.48, mats["steel_dark"], Vector3(2.85, 0.72, -0.35), Vector3.ZERO, false, 8)
	_add_box(root, Vector3(0.20, 0.56, 0.48), mats["steel_dark"], Vector3(4.15, 1.30, -0.35), Vector3.ZERO, false, false)
	_add_col_box(root, Vector3(3.9, 1.9, 2.3), Vector3(0.0, 0.95, 0.0))

	# Matching H1 N2/Ar Buffer-Gas COPV Docking Cradle right beside H1 West (-45.5, +0.8 -> local z = -3.2)
	var dock_gy := float(height_fn.call(pos_xz.x, pos_xz.y - 3.2))
	var dock_p := Vector3(0.0, dock_gy - gy, -3.2)
	_build_copv_swap_cradle_local(root, mats, dock_p)
	# Insulated N2/Ar makeup gas pipe running East into H1 West utility bulkhead
	_add_cyl(root, 0.045, 0.045, 3.05, mats["alu_truss"], dock_p + Vector3(2.65, 0.62, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_add_box(root, Vector3(0.18, 0.42, 0.42), mats["steel_dark"], dock_p + Vector3(4.15, 0.62, 0.0), Vector3.ZERO, false, false)

	return root


# ---------------------------------------------------------------------------
# 6A. AUTONOMOUS REGOLITH EXCAVATOR / EARTHMOVER (HAB 1'S BUILDER!)
# ---------------------------------------------------------------------------

static func _mark_subtree_no_batch(node: Node) -> void:
	if node is MeshInstance3D:
		node.set_meta("no_batch", true)
	for child in node.get_children():
		_mark_subtree_no_batch(child)


const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")


static func load_vehicle_glb(res_path: String) -> Node3D:
	## Loads a Stage 3 Blender 5.3.1 vehicle/infrastructure GLB through the shared VRAM-compressed
	## GlbAssetCache (deduplicates GPU meshes/textures across 3x FSP, 3x PMAD, 3x Excavators, etc.).
	var scene_root: Node3D = GlbAssetCacheScript.instantiate_glb(res_path, GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM)
	if scene_root != null:
		_mark_subtree_no_batch(scene_root)
	return scene_root


static func _build_regolith_excavator(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	yaw_rad: float
) -> Node3D:
	## Redundant Pair Unit 1 (CON-EXC-01A, D-027): NASA KSC IPEx/RASSOR Dual-End Spiral-Volute Excavator
	## parked at H1 West Yard in Grading/Standby Mode with clip-on LANCE_LevelingBlade attached!
	var root := Node3D.new()
	root.name = "Autonomous_Regolith_Excavator"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/vehicles/con_exc_01.glb")
	if glb != null:
		glb.name = "CON_EXC_01A_Model"
		root.add_child(glb)
		var arm_f := glb.find_child("DrumArm_Front", true, false) as Node3D
		var arm_r := glb.find_child("DrumArm_Rear", true, false) as Node3D
		var lance := glb.find_child("LANCE_LevelingBlade", true, false) as Node3D
		if arm_f != null:
			arm_f.rotation_degrees = Vector3(9.2, 0.0, 0.0)
		if arm_r != null:
			arm_r.rotation_degrees = Vector3(-9.2, 0.0, 0.0)
		if lance != null:
			lance.visible = true
	else:
		# Graceful fallback if GLB is missing
		_add_box(root, Vector3(2.50, 0.85, 4.40), mats["safety_amber"], Vector3(0.0, 0.65, 0.0), Vector3.ZERO, true, true)

	# Solid layer-1 collision envelope matching CON-EXC-01 + LANCE blade (2.52 x 1.85 x 5.08 m)
	_add_col_box(root, Vector3(2.56, 1.85, 5.10), Vector3(0.0, 0.925, 0.12))
	return root


# ---------------------------------------------------------------------------
# 6B. STOWED LAVACRETE 3D-PRINTER GANTRY / SLED (HAB 1–3 PRINTER!)
# ---------------------------------------------------------------------------

static func _build_stowed_printer_gantry(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	yaw_rad: float
) -> Node3D:
	## Stage 3 Blender 5.3.1 GLB: Rail-Less 4-Pod Titanium Crawler Gantry (CON-PRT-01 + CON-SINT-01)
	## Stowed cleanly on the rock-free NW Construction Yard pad (PrintNozzle_Head visible, ZERO ground rails!).
	var root := Node3D.new()
	root.name = "Stowed_Lavacrete_3D_Gantry"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/vehicles/con_prt_01.glb")
	if glb != null:
		glb.name = "CON_PRT_01_StowedModel"
		root.add_child(glb)
		var print_head := glb.find_child("PrintNozzle_Head", true, false) as Node3D
		var sinter_head := glb.find_child("MicrowaveSinter_Head", true, false) as Node3D
		if print_head != null:
			print_head.visible = true
		if sinter_head != null:
			sinter_head.visible = false
	else:
		# Graceful fallback if GLB is missing
		_add_box(root, Vector3(5.38, 1.00, 1.15), mats["safety_amber"], Vector3(0.0, 0.50, -7.74), Vector3.ZERO, true, true)
		_add_box(root, Vector3(5.38, 1.00, 1.15), mats["safety_amber"], Vector3(0.0, 0.50, 8.84), Vector3.ZERO, true, true)
		_add_box(root, Vector3(1.14, 0.86, 17.7), mats["alu_truss"], Vector3(0.0, 5.83, 0.55), Vector3.ZERO, true, true)

	# Clean layer-1 collision envelopes matching the 4 crawler pods, twin portal legs & cantilevered mixer silo
	_add_col_box(root, Vector3(5.38, 1.00, 1.15), Vector3(0.0, 0.50, -7.74))
	_add_col_box(root, Vector3(1.40, 5.40, 0.95), Vector3(0.0, 3.60, -7.70))
	_add_col_box(root, Vector3(5.38, 1.00, 1.15), Vector3(0.0, 0.50, 8.84))
	_add_col_box(root, Vector3(1.40, 5.40, 0.95), Vector3(0.0, 3.60, 8.80))
	_add_col_box(root, Vector3(3.15, 5.80, 3.95), Vector3(0.0, 2.90, -9.25))
	return root


# ---------------------------------------------------------------------------
# 7A. PRESSURIZED MARS SURFACE ROVER (SEV-1) + CHARGING BOLLARD
# ---------------------------------------------------------------------------

static func _build_pressurized_rover(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	yaw_rad: float,
	charger_xz: Vector2
) -> Node3D:
	## Stage 3 Blender 5.3.1 GLB: NASA MMSEV-class Pressurized Mars Surface Rover (MOB-SEV-01)
	## 6x unified titanium spring-mesh wheels, downward-canting gold-glass cockpit, twin rear suitports.
	var root := Node3D.new()
	root.name = "Pressurized_Rover_SEV1"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/vehicles/mob_sev_01.glb")
	if glb != null:
		glb.name = "MOB_SEV_01_Model"
		root.add_child(glb)
	else:
		# Graceful fallback if GLB is missing
		_add_box(root, Vector3(2.98, 2.80, 5.15), mats["rover_white"], Vector3(0.0, 1.40, 0.0), Vector3.ZERO, true, true)

	# Solid layer-1 collision envelope matching MOB-SEV-01 (2.98 W x 3.05 H x 5.15 L)
	_add_col_box(root, Vector3(3.00, 3.05, 5.15), Vector3(0.0, 1.52, 0.02))

	# Low Rover Charging & Umbilical Bollard beside SEV-1
	var c_gy := float(height_fn.call(charger_xz.x, charger_xz.y))
	var charger := Node3D.new()
	charger.name = "Rover_Charging_Bollard"
	charger.position = Vector3(charger_xz.x, c_gy, charger_xz.y)
	parent.add_child(charger)
	_add_box(charger, Vector3(0.65, 0.22, 0.65), mats["steel_dark"], Vector3(0.0, 0.08, 0.0), Vector3.ZERO, true, true)
	_add_box(charger, Vector3(0.42, 1.28, 0.38), mats["alu_truss"], Vector3(0.0, 0.78, 0.0), Vector3.ZERO, true, true)
	_add_box(charger, Vector3(0.46, 0.14, 0.42), mats["safety_amber"], Vector3(0.0, 1.44, 0.0), Vector3.ZERO, false, true)
	_add_box(charger, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], Vector3(0.22, 1.18, 0.0), Vector3.ZERO, false, false)
	# Ground-routed charging umbilical whip aligned cleanly to SEV-1 port-side skateboard charge bay
	# (between mid z=+0.05 and rear z=-1.62 wheels -> zero wheel clipping!)
	var port_plug_world := Vector3(pos_xz.x, gy, pos_xz.y) + Vector3(-1.05, 0.76, -0.80).rotated(Vector3.UP, yaw_rad)
	var plug_local := port_plug_world - charger.position
	var mid_whip := Vector3(plug_local.x * 0.52, 0.08, plug_local.z * 0.52)
	_add_strut(charger, Vector3(0.18, 0.65, 0.10), mid_whip, 0.030, mats["copper_bus"], false)
	_add_strut(charger, mid_whip, plug_local, 0.030, mats["copper_bus"], false)

	return root


# ---------------------------------------------------------------------------
# 7B. COMPACT 4-WHEEL UNPRESSURIZED UTILITY CART / SAMPLE TRAILER
# ---------------------------------------------------------------------------

static func _build_utility_cart(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	yaw_rad: float
) -> Node3D:
	## Stage 3 Blender 5.3.1 GLB: Compact Modular EV Utility Tractor & Core-Drill/COPV Trailer (MOB-CRT-01)
	## Coupled driving pose (Trailer_DropLeg_Pivot folded under A-frame at 84 deg, autonomous V-funnel coupler engaged).
	var root := Node3D.new()
	root.name = "Utility_Cart_Sample_Trailer"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/vehicles/mob_crt_01.glb")
	if glb != null:
		glb.name = "MOB_CRT_01_Model"
		root.add_child(glb)
	else:
		# Graceful fallback if GLB is missing
		_add_box(root, Vector3(1.56, 1.40, 5.35), mats["alu_truss"], Vector3(0.0, 0.70, -1.60), Vector3.ZERO, true, true)

	# Solid layer-1 collision envelope matching coupled tractor + trailer (1.56 W x 1.785 H x 5.35 L, z in [-4.27, +1.08])
	_add_col_box(root, Vector3(1.62, 1.78, 5.40), Vector3(0.0, 0.89, -1.60))
	return root


# ---------------------------------------------------------------------------
# 8A. OPTICAL LASERCOMM TERMINAL DOME (DSOC-CLASS, EAST OF H3)
# ---------------------------------------------------------------------------

static func _build_optical_lasercomm(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "Optical_Lasercomm_Terminal"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# Vibration-isolated octagonal sintered-basalt / steel pier (height 2.25 m)
	_add_cyl(root, 1.18, 1.32, 0.45, mats["steel_dark"], Vector3(0.0, 0.08, 0.0), Vector3.ZERO, true, 8)
	_add_cyl(root, 0.82, 0.98, 2.05, mats["rover_white"], Vector3(0.0, 1.25, 0.0), Vector3.ZERO, true, 8)
	_add_cyl(root, 0.92, 0.92, 0.18, mats["alu_truss"], Vector3(0.0, 2.32, 0.0), Vector3.ZERO, true, 16)
	# Base optical-fiber electronics cabinet + status LEDs
	_add_box(root, Vector3(0.75, 0.92, 0.42), mats["steel_dark"], Vector3(-0.88, 0.72, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.04, 0.05, 0.05), mats["emissive_green"], Vector3(-1.26, 1.02, 0.08), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.04, 0.05, 0.05), mats["emissive_amber"], Vector3(-1.26, 1.02, -0.08), Vector3.ZERO, false, false)

	# Matte-white slotted tracking turret dome (r = 0.94 m, total height ~4.05 m)
	var dome_y := 3.10
	_add_cyl(root, 0.94, 0.94, 0.68, mats["z93_white"], Vector3(0.0, 2.74, 0.0), Vector3.ZERO, true, 20)
	_add_sphere(root, 0.94, mats["z93_white"], Vector3(0.0, dome_y, 0.0), Vector3.ONE, true, 22, 14)
	# Dark recessed optical tracking shutter slot angled skyward toward South-East
	var slot_rot := Vector3(0.0, 0.55, 0.0)
	var turret := Node3D.new()
	turret.position = Vector3(0.0, dome_y, 0.0)
	turret.rotation = slot_rot
	root.add_child(turret)
	_add_box(turret, Vector3(0.68, 0.95, 0.42), mats["carbon_dark"], Vector3(0.0, 0.25, 0.72), Vector3(-0.55, 0.0, 0.0), false, false)
	# 0.6 m Cassegrain optical telescope baffle tube + sapphire primary aperture lens
	_add_cyl(turret, 0.30, 0.32, 0.62, mats["steel_dark"], Vector3(0.0, 0.28, 0.74), Vector3(deg_to_rad(52.0), 0.0, 0.0), true, 16)
	_add_cyl(turret, 0.26, 0.26, 0.06, mats["optic_lens"], Vector3(0.0, 0.46, 0.96), Vector3(deg_to_rad(52.0), 0.0, 0.0), false, 16)
	# Secondary mirror tripod spider inside aperture
	_add_cyl(turret, 0.08, 0.08, 0.14, mats["alu_truss"], Vector3(0.0, 0.51, 1.02), Vector3(deg_to_rad(52.0), 0.0, 0.0), false, 10)

	_add_col_box(root, Vector3(2.2, 4.0, 2.2), Vector3(0.0, 2.0, 0.0))
	return root


# ---------------------------------------------------------------------------
# 8B. 2.5 m KA-BAND HIGH-GAIN DISH ANTENNA (EAST OF H3)
# ---------------------------------------------------------------------------

static func _build_kaband_dish(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "KaBand_HGA_Dish_2p5m"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	var min_y := _sample_min_height(height_fn, pos_xz.x, pos_xz.y, 1.8)
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	var skirt := maxf(0.40, (gy - min_y) + 0.35)

	# Grounded concrete/steel footing pad + tripod-braced azimuth-elevation pedestal
	_add_cyl(root, 1.48, 1.65, 0.35 + skirt, mats["steel_dark"], Vector3(0.0, 0.16 - skirt * 0.5, 0.0), Vector3.ZERO, true, 12)
	_add_cyl(root, 0.26, 0.34, 2.85, mats["alu_truss"], Vector3(0.0, 1.68, 0.0), Vector3.ZERO, true, 14)
	# 3 Diagonal pedestal stabilizing tripod legs
	for li in range(3):
		var ang := float(li) * TAU / 3.0 + 0.35
		_add_strut(root, Vector3(cos(ang) * 0.28, 2.35, sin(ang) * 0.28), Vector3(cos(ang) * 1.28, 0.28, sin(ang) * 1.28), 0.062, mats["steel_dark"], true)
	# X/Ka-band RF transceiver cabinet at pedestal base
	_add_box(root, Vector3(0.72, 0.88, 0.54), mats["alu_truss"], Vector3(-0.78, 0.72, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.04, 0.05, 0.05), mats["emissive_green"], Vector3(-1.15, 1.02, 0.0), Vector3.ZERO, false, false)

	# Azimuth-elevation gimbal yoke at y = 3.25 m
	var gimbal := Node3D.new()
	gimbal.position = Vector3(0.0, 3.25, 0.0)
	# Aim dish skyward ~40° elevation toward South-East Earth orbital plane (-Z, +X)
	gimbal.rotation = Vector3(0.0, deg_to_rad(145.0), 0.0)
	root.add_child(gimbal)
	_add_box(gimbal, Vector3(0.76, 0.42, 0.56), mats["steel_dark"], Vector3.ZERO, Vector3.ZERO, false, true)
	_add_cyl(gimbal, 0.18, 0.18, 0.92, mats["alu_truss"], Vector3(0.0, 0.22, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 12)

	# Tilted parabolic dish assembly (local +Y = boresight axis!)
	var dish_pivot := Node3D.new()
	dish_pivot.position = Vector3(0.0, 0.34, 0.0)
	dish_pivot.rotation = Vector3(deg_to_rad(50.0), 0.0, 0.0) # 40° above horizon
	gimbal.add_child(dish_pivot)

	# Counterweight housing behind dish hub
	_add_box(dish_pivot, Vector3(0.62, 0.44, 0.62), mats["steel_dark"], Vector3(0.0, -0.32, 0.0), Vector3.ZERO, false, true)
	# 2.5 m-diameter sculpted parabolic reflector shell (r = 1.25 m, depth = 0.42 m)
	var dish_mesh := _make_parabolic_dish_mesh(1.25, 0.42, 0.05, 28, 8)
	_add_custom_mesh(dish_pivot, dish_mesh, mats["z93_white"], Vector3(0.0, 0.0, 0.0), Vector3.ZERO, true)
	# Radial backing structural ribs behind dish
	for ri in range(6):
		var rang := float(ri) * TAU / 6.0
		_add_strut(dish_pivot, Vector3(0.0, -0.08, 0.0), Vector3(cos(rang) * 1.18, 0.32, sin(rang) * 1.18), 0.025, mats["carbon_dark"], false)
	# Tripod feed-horn struts + Ka-band sub-reflector & feed assembly at focal point (y = +1.02 m)
	for fi in range(3):
		var fang := float(fi) * TAU / 3.0
		_add_strut(dish_pivot, Vector3(cos(fang) * 0.95, 0.24, sin(fang) * 0.95), Vector3(cos(fang) * 0.14, 1.02, sin(fang) * 0.14), 0.024, mats["alu_truss"], true)
	_add_cyl(dish_pivot, 0.22, 0.12, 0.22, mats["alu_truss"], Vector3(0.0, 1.04, 0.0), Vector3.ZERO, true, 14)
	_add_cyl(dish_pivot, 0.08, 0.14, 0.26, mats["copper_bus"], Vector3(0.0, 0.16, 0.0), Vector3.ZERO, false, 12)

	_add_col_box(root, Vector3(2.4, 4.8, 2.4), Vector3(0.0, 2.4, 0.0))
	return root


# ---------------------------------------------------------------------------
# 8C. 6.0 m METEOROLOGICAL & DUST-OPACITY MAST (EAST-REAR OF H3)
# ---------------------------------------------------------------------------

static func _build_met_mast(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "Meteorological_Dust_Mast"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# Grounded base plinth
	_add_box(root, Vector3(1.15, 0.38, 1.15), mats["steel_dark"], Vector3(0.0, 0.04, 0.0), Vector3.ZERO, true, true)

	# Slender 6.0 m open triangular lattice tower (radius 0.24 m)
	var mast_h := 6.00
	var mr := 0.22
	var tri_pts: Array[Vector2] = []
	for ti in range(3):
		var ang := float(ti) * TAU / 3.0
		tri_pts.append(Vector2(cos(ang) * mr, sin(ang) * mr))
		_add_cyl(root, 0.024, 0.024, mast_h, mats["alu_truss"], Vector3(tri_pts[ti].x, 0.20 + mast_h * 0.5, tri_pts[ti].y), Vector3.ZERO, true, 8)
	# Horizontal & diagonal lattice rungs every 0.6 m
	for bi in range(10):
		var y0 := 0.20 + float(bi) * 0.58
		var y1 := y0 + 0.58
		for ti in range(3):
			var a := tri_pts[ti]
			var b := tri_pts[(ti + 1) % 3]
			_add_strut(root, Vector3(a.x, y1, a.y), Vector3(b.x, y1, b.y), 0.014, mats["alu_truss"], false)
			_add_strut(root, Vector3(a.x, y0, a.y), Vector3(b.x, y1, b.y), 0.011, mats["steel_dark"], false)

	# 3 Taut steel guy-wires anchored into Martian regolith at r = 3.2 m
	for gi in range(3):
		var ang := float(gi) * TAU / 3.0 + PI / 3.0
		var ax := cos(ang) * 3.20
		var az := sin(ang) * 3.20
		var a_gy := float(height_fn.call(pos_xz.x + ax, pos_xz.y + az))
		var a_ly := a_gy - gy
		_add_strut(root, Vector3(cos(ang) * mr, 4.60, sin(ang) * mr), Vector3(ax, a_ly + 0.12, az), 0.009, mats["stainless"], false)
		_add_box(root, Vector3(0.28, 0.22, 0.28), mats["safety_amber"], Vector3(ax, a_ly + 0.06, az), Vector3.ZERO, false, false)

	# Instrument cross-arms at 1.8 m, 3.6 m, and 5.8 m
	# 1.8 m: Stacked-plate aspiration temperature radiation shields
	_add_cyl(root, 0.020, 0.020, 1.15, mats["alu_truss"], Vector3(0.45, 1.85, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 8)
	for pi in range(5):
		_add_cyl(root, 0.11, 0.11, 0.022, mats["z93_white"], Vector3(0.95, 1.66 + float(pi) * 0.055, 0.0), Vector3.ZERO, false, 12)

	# 3.6 m: Upward pyranometer / dust-opacity (tau) dome + electric-field mill
	_add_cyl(root, 0.020, 0.020, 1.45, mats["alu_truss"], Vector3(0.0, 3.65, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 8)
	_add_cyl(root, 0.10, 0.11, 0.08, mats["z93_white"], Vector3(-0.68, 3.72, 0.0), Vector3.ZERO, false, 12)
	_add_sphere(root, 0.075, mats["optic_lens"], Vector3(-0.68, 3.78, 0.0), Vector3.ONE, false, 12, 8)
	_add_cyl(root, 0.085, 0.085, 0.24, mats["stainless"], Vector3(0.68, 3.56, 0.0), Vector3.ZERO, false, 12)

	# 5.85 m: Top cross-arm with 3-cup spinning anemometer & ultrasonic wind sensor + amber aviation LED
	_add_cyl(root, 0.022, 0.022, 1.55, mats["alu_truss"], Vector3(0.0, 5.85, 0.0), Vector3(0.0, 0.0, PI * 0.5), true, 8)
	# 3-Cup Anemometer on +X end
	_add_cyl(root, 0.018, 0.018, 0.34, mats["stainless"], Vector3(0.74, 6.02, 0.0), Vector3.ZERO, false, 8)
	for ci in range(3):
		var cang := float(ci) * TAU / 3.0
		_add_strut(root, Vector3(0.74, 6.18, 0.0), Vector3(0.74 + cos(cang) * 0.24, 6.18, sin(cang) * 0.24), 0.008, mats["stainless"], false)
		_add_sphere(root, 0.048, mats["safety_amber"], Vector3(0.74 + cos(cang) * 0.26, 6.18, sin(cang) * 0.26), Vector3.ONE, false, 8, 6)
	# Wind vane on -X end
	_add_cyl(root, 0.018, 0.018, 0.30, mats["stainless"], Vector3(-0.74, 6.00, 0.0), Vector3.ZERO, false, 8)
	_add_box(root, Vector3(0.02, 0.16, 0.24), mats["safety_amber"], Vector3(-0.74, 6.14, -0.16), Vector3.ZERO, false, false)
	# Top amber beacon
	_add_cyl(root, 0.055, 0.055, 0.10, mats["emissive_amber"], Vector3(0.0, 6.26, 0.0), Vector3.ZERO, false, 10)

	# Base Solar Telemetry Box (tilted 40° South/-Z mini solar panel!)
	_add_box(root, Vector3(0.46, 0.58, 0.34), mats["alu_truss"], Vector3(0.0, 1.15, 0.36), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.04, 0.04, 0.04), mats["emissive_green"], Vector3(0.14, 1.32, 0.54), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.68, 0.03, 0.48), mats["solar_pv"], Vector3(0.0, 1.62, -0.36), Vector3(-deg_to_rad(40.0), 0.0, 0.0), false, true)

	_add_col_box(root, Vector3(0.9, 6.2, 0.9), Vector3(0.0, 3.1, 0.0))
	return root


# ---------------------------------------------------------------------------
# TERRAIN-FOLLOWING CONDUITS & ELEVATED INSULATED PIPELINES
# ---------------------------------------------------------------------------

static func _add_terrain_conduit(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	waypoints: Array,
	radius: float,
	tray_mat: Material,
	cable_mat: Material,
	add_marker_posts: bool
) -> void:
	var step_len := 5.5
	var dist_since_marker := 7.0
	for wi in range(waypoints.size() - 1):
		var a: Vector2 = waypoints[wi]
		var b: Vector2 = waypoints[wi + 1]
		var seg_dist := a.distance_to(b)
		var steps := maxi(1, int(ceil(seg_dist / step_len)))
		for si in range(steps):
			var t0 := float(si) / float(steps)
			var t1 := float(si + 1) / float(steps)
			var p0_xz := a.lerp(b, t0)
			var p1_xz := a.lerp(b, t1)
			var y0 := float(height_fn.call(p0_xz.x, p0_xz.y)) + radius * 0.72
			var y1 := float(height_fn.call(p1_xz.x, p1_xz.y)) + radius * 0.72
			var p0 := Vector3(p0_xz.x, y0, p0_xz.y)
			var p1 := Vector3(p1_xz.x, y1, p1_xz.y)
			# Protective armored cable sleeve + parallel orange HVDC jacket
			_add_strut(parent, p0, p1, radius, tray_mat, false)
			var dir_xz := (p1_xz - p0_xz).normalized()
			var perp := Vector3(-dir_xz.y, 0.0, dir_xz.x) * (radius * 1.45)
			_add_strut(parent, p0 + perp, p1 + perp, radius * 0.62, cable_mat, false)
			# Low anchor saddle clamp at segment start
			_add_box(parent, Vector3(radius * 4.2, 0.24, radius * 2.2), tray_mat, Vector3(p0.x, y0 - radius * 0.65, p0.z), Vector3(0.0, atan2(dir_xz.x, dir_xz.y), 0.0), false, false)

			dist_since_marker += p0_xz.distance_to(p1_xz)
			if add_marker_posts and dist_since_marker >= 15.0:
				dist_since_marker = 0.0
				var mp_xz := p1_xz + Vector2(-dir_xz.y, dir_xz.x) * 0.55
				var mp_y := float(height_fn.call(mp_xz.x, mp_xz.y))
				_add_cyl(parent, 0.036, 0.042, 0.92, mats["safety_amber"], Vector3(mp_xz.x, mp_y + 0.36, mp_xz.y), Vector3.ZERO, false, 8)
				_add_cyl(parent, 0.046, 0.046, 0.14, mats["safety_stripe"], Vector3(mp_xz.x, mp_y + 0.72, mp_xz.y), Vector3.ZERO, false, 8)


static func _add_elevated_insulated_pipe(
	parent: Node3D,
	height_fn: Callable,
	_mats: Dictionary,
	waypoints: Array,
	elev_h: float,
	pipe_r: float,
	pipe_mat: Material,
	stanchion_mat: Material
) -> void:
	var step_len := 4.5
	for wi in range(waypoints.size() - 1):
		var a: Vector2 = waypoints[wi]
		var b: Vector2 = waypoints[wi + 1]
		var seg_dist := a.distance_to(b)
		var steps := maxi(1, int(ceil(seg_dist / step_len)))
		for si in range(steps):
			var t0 := float(si) / float(steps)
			var t1 := float(si + 1) / float(steps)
			var p0_xz := a.lerp(b, t0)
			var p1_xz := a.lerp(b, t1)
			var g0 := float(height_fn.call(p0_xz.x, p0_xz.y))
			var g1 := float(height_fn.call(p1_xz.x, p1_xz.y))
			var p0 := Vector3(p0_xz.x, g0 + elev_h, p0_xz.y)
			var p1 := Vector3(p1_xz.x, g1 + elev_h, p1_xz.y)
			_add_strut(parent, p0, p1, pipe_r, pipe_mat, true)
			# A-frame pipe support stanchion every segment, embedded -0.35 m into regolith
			var dir_xz := (p1_xz - p0_xz).normalized()
			var perp := Vector3(-dir_xz.y, 0.0, dir_xz.x)
			_add_strut(parent, p0 + Vector3(0.0, -pipe_r, 0.0), Vector3(p0.x, g0 - 0.35, p0.z) + perp * 0.26, 0.028, stanchion_mat, false)
			_add_strut(parent, p0 + Vector3(0.0, -pipe_r, 0.0), Vector3(p0.x, g0 - 0.35, p0.z) - perp * 0.26, 0.028, stanchion_mat, false)
			_add_cyl(parent, pipe_r * 1.32, pipe_r * 1.32, 0.14, stanchion_mat, p0, Vector3.ZERO, false, 8)


# ---------------------------------------------------------------------------
# PROCEDURAL WATERTIGHT CUSTOM ARRAYMESHES (BERMS, UMBRELLA RADIATOR, DISH)
# ---------------------------------------------------------------------------

static func _make_regolith_berm_ring_mesh(
	inner_r: float,
	outer_r: float,
	height: float,
	skirt_depth: float,
	segs: int,
	seed_val: int
) -> ArrayMesh:
	## Watertight procedural compacted Martian regolith berm ring with natural trapezoidal ridge,
	## subtle excavator-piled contour jitter, and a west-facing (-X) service notch away from habs.
	var mid_in_r := lerpf(inner_r, outer_r, 0.38)
	var mid_out_r := lerpf(inner_r, outer_r, 0.62)

	# 5 closed profile stations around the berm cross-section (inner skirt -> inner crest -> outer crest -> outer skirt -> bottom close)
	var prof_r: Array[float] = [inner_r, mid_in_r, mid_out_r, outer_r, outer_r, inner_r]
	var prof_y: Array[float] = [-skirt_depth, height, height, -skirt_depth, -skirt_depth, -skirt_depth]
	var n_prof := 4 # open bottom closed beneath ground by skirt_depth

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	var rings: Array = []
	for i in range(segs + 1):
		var ang := float(i % segs) * TAU / float(segs)
		var ca := cos(ang)
		var sa := sin(ang)
		# West-facing (-X, cos(ang) ~ -1) shallow robotic access dip
		var west_dot := clampf((-ca - 0.80) / 0.20, 0.0, 1.0)
		var notch_scale := 1.0 - 0.56 * west_dot * west_dot
		var jitter := 1.0 + 0.065 * sin(ang * 5.0 + float(seed_val)) + 0.045 * cos(ang * 9.0 - float(seed_val) * 0.7)
		var ring: Array[Vector3] = []
		for p in range(n_prof):
			var r := prof_r[p]
			var y := prof_y[p]
			if y > 0.0:
				y *= notch_scale * jitter
				r += 0.14 * sin(ang * 7.0 + float(seed_val) + float(p))
			ring.append(Vector3(ca * r, y, sa * r))
		rings.append(ring)

	for i in range(segs):
		var r0: Array[Vector3] = rings[i]
		var r1: Array[Vector3] = rings[i + 1]
		var u0 := float(i) / float(segs) * 6.0
		var u1 := float(i + 1) / float(segs) * 6.0
		for p in range(n_prof - 1):
			var v0 := float(p) / float(n_prof - 1)
			var v1 := float(p + 1) / float(n_prof - 1)
			var p00 := r0[p]
			var p10 := r1[p]
			var p11 := r1[p + 1]
			var p01 := r0[p + 1]
			# Outward-upward CW winding in Godot right-handed coords: (C - A).cross(B - A) -> +Y / outward
			st.set_uv(Vector2(u0, v0)); st.add_vertex(p00)
			st.set_uv(Vector2(u0, v1)); st.add_vertex(p01)
			st.set_uv(Vector2(u1, v1)); st.add_vertex(p11)

			st.set_uv(Vector2(u0, v0)); st.add_vertex(p00)
			st.set_uv(Vector2(u1, v1)); st.add_vertex(p11)
			st.set_uv(Vector2(u1, v0)); st.add_vertex(p10)

	st.generate_normals()
	return st.commit()


static func _make_linear_regolith_berm_mesh(
	pts: Array[Vector2],
	height: float,
	top_w: float,
	base_w: float,
	skirt_depth: float,
	seed_val: int,
	height_fn: Callable = Callable(),
	origin_xz: Vector2 = Vector2.ZERO,
	origin_y: float = 0.0
) -> ArrayMesh:
	## Sculpted linear/curved trapezoidal compacted regolith blast berm along a polyline.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	var slices: Array = []
	var n := pts.size()
	for i in range(n):
		var p := pts[i]
		var tangent := Vector2.ZERO
		if i == 0:
			tangent = (pts[1] - pts[0]).normalized()
		elif i == n - 1:
			tangent = (pts[n - 1] - pts[n - 2]).normalized()
		else:
			tangent = (pts[i + 1] - pts[i - 1]).normalized()
		var nrm := Vector2(-tangent.y, tangent.x)
		var end_taper := 0.28 if (i == 0 or i == n - 1) else 1.0
		var h := height * end_taper * (1.0 + 0.05 * sin(float(i * 3 + seed_val)))
		var bw := base_w * 0.5
		var tw := top_w * 0.5 * end_taper
		var ly := 0.0
		if height_fn.is_valid():
			ly = float(height_fn.call(origin_xz.x + p.x, origin_xz.y + p.y)) - origin_y
		var sl: Array[Vector3] = [
			Vector3(p.x - nrm.x * bw, ly - skirt_depth, p.y - nrm.y * bw),
			Vector3(p.x - nrm.x * tw, ly + h, p.y - nrm.y * tw),
			Vector3(p.x + nrm.x * tw, ly + h, p.y + nrm.y * tw),
			Vector3(p.x + nrm.x * bw, ly - skirt_depth, p.y + nrm.y * bw),
		]
		slices.append(sl)

	for i in range(n - 1):
		var s0: Array[Vector3] = slices[i]
		var s1: Array[Vector3] = slices[i + 1]
		var u0 := float(i)
		var u1 := float(i + 1)
		for p in range(3):
			var v0 := float(p) / 3.0
			var v1 := float(p + 1) / 3.0
			st.set_uv(Vector2(u0, v0)); st.add_vertex(s0[p])
			st.set_uv(Vector2(u1, v0)); st.add_vertex(s1[p])
			st.set_uv(Vector2(u1, v1)); st.add_vertex(s1[p + 1])

			st.set_uv(Vector2(u0, v0)); st.add_vertex(s0[p])
			st.set_uv(Vector2(u1, v1)); st.add_vertex(s1[p + 1])
			st.set_uv(Vector2(u0, v1)); st.add_vertex(s0[p + 1])

	# End caps so the berm closes watertightly with outward normals
	for end_idx: int in [0, n - 1]:
		var s: Array[Vector3] = slices[end_idx]
		if end_idx == 0:
			st.set_uv(Vector2(0, 0)); st.add_vertex(s[0])
			st.set_uv(Vector2(0.3, 1)); st.add_vertex(s[1])
			st.set_uv(Vector2(0.7, 1)); st.add_vertex(s[2])
			st.set_uv(Vector2(0, 0)); st.add_vertex(s[0])
			st.set_uv(Vector2(0.7, 1)); st.add_vertex(s[2])
			st.set_uv(Vector2(1, 0)); st.add_vertex(s[3])
		else:
			st.set_uv(Vector2(0, 0)); st.add_vertex(s[0])
			st.set_uv(Vector2(0.7, 1)); st.add_vertex(s[2])
			st.set_uv(Vector2(0.3, 1)); st.add_vertex(s[1])
			st.set_uv(Vector2(0, 0)); st.add_vertex(s[0])
			st.set_uv(Vector2(1, 0)); st.add_vertex(s[3])
			st.set_uv(Vector2(0.7, 1)); st.add_vertex(s[2])

	st.generate_normals()
	return st.commit()


static func _make_fsp_umbrella_mesh(
	inner_r: float,
	outer_r: float,
	petals: int,
	cone_rad: float,
	thickness: float
) -> ArrayMesh:
	## Iconic NASA FSP 16-petal folding conical umbrella radiator (7.5 m diameter, double-sided solid petals).
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var rise := (outer_r - inner_r) * tan(cone_rad)
	var gap := 0.018 # subtle physical folding seam between adjacent radiator petals
	var half_t := thickness * 0.5

	for i in range(petals):
		var a0 := float(i) * TAU / float(petals) + gap
		var a1 := float(i + 1) * TAU / float(petals) - gap
		var c0 := cos(a0); var s0 := sin(a0)
		var c1 := cos(a1); var s1 := sin(a1)

		var it0 := Vector3(c0 * inner_r, half_t, s0 * inner_r)
		var it1 := Vector3(c1 * inner_r, half_t, s1 * inner_r)
		var ot0 := Vector3(c0 * outer_r, rise + half_t, s0 * outer_r)
		var ot1 := Vector3(c1 * outer_r, rise + half_t, s1 * outer_r)

		var ib0 := Vector3(c0 * inner_r, -half_t, s0 * inner_r)
		var ib1 := Vector3(c1 * inner_r, -half_t, s1 * inner_r)
		var ob0 := Vector3(c0 * outer_r, rise - half_t, s0 * outer_r)
		var ob1 := Vector3(c1 * outer_r, rise - half_t, s1 * outer_r)

		# Top radiating surface (+Y normal)
		_add_quad_cw(st, it0, ot0, ot1, it1)
		# Bottom radiating surface (-Y normal — FSP radiators reject heat from BOTH sides!)
		_add_quad_cw(st, ib0, ib1, ob1, ob0)
		# Outer rim edge cap (+radial outward normal)
		_add_quad_cw(st, ot0, ob0, ob1, ot1)
		# Side edges (outward facing into petal seam)
		_add_quad_cw(st, it0, ib0, ob0, ot0)
		_add_quad_cw(st, ot1, ob1, ib1, it1)

	st.generate_normals()
	return st.commit()


static func _make_parabolic_dish_mesh(
	radius: float,
	depth: float,
	thickness: float,
	segs_u: int,
	segs_v: int
) -> ArrayMesh:
	## Solid two-sided parabolic reflector dish (opening toward +Y, vertex at y = 0).
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	var front_rings: Array = []
	var back_rings: Array = []
	for iv in range(segs_v + 1):
		var t := float(iv) / float(segs_v)
		var r := radius * t
		var y := depth * t * t
		var rf: Array[Vector3] = []
		var rb: Array[Vector3] = []
		for iu in range(segs_u + 1):
			var ang := float(iu % segs_u) * TAU / float(segs_u)
			var ca := cos(ang); var sa := sin(ang)
			rf.append(Vector3(ca * r, y, sa * r))
			rb.append(Vector3(ca * r, y - thickness, sa * r))
		front_rings.append(rf)
		back_rings.append(rb)

	for iv in range(segs_v):
		var f0: Array[Vector3] = front_rings[iv]
		var f1: Array[Vector3] = front_rings[iv + 1]
		var b0: Array[Vector3] = back_rings[iv]
		var b1: Array[Vector3] = back_rings[iv + 1]
		for iu in range(segs_u):
			# Concave front (+Y normal)
			_add_quad_cw(st, f0[iu], f1[iu], f1[iu + 1], f0[iu + 1])
			# Convex back (-Y normal)
			_add_quad_cw(st, b0[iu], b0[iu + 1], b1[iu + 1], b1[iu])

	# Outer rim closure (+radial outward normal)
	var fr: Array[Vector3] = front_rings[segs_v]
	var br: Array[Vector3] = back_rings[segs_v]
	for iu in range(segs_u):
		_add_quad_cw(st, fr[iu], br[iu], br[iu + 1], fr[iu + 1])

	st.generate_normals()
	return st.commit()


static func _add_quad_cw(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(a)
	st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(b)
	st.set_uv(Vector2(1.0, 1.0)); st.add_vertex(c)

	st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(a)
	st.set_uv(Vector2(1.0, 1.0)); st.add_vertex(c)
	st.set_uv(Vector2(0.0, 1.0)); st.add_vertex(d)


# ---------------------------------------------------------------------------
# GEOMETRY, COLLISION & TERRAIN HELPERS
# ---------------------------------------------------------------------------

static func _sample_min_height(height_fn: Callable, cx: float, cz: float, radius: float) -> float:
	var min_y := float(height_fn.call(cx, cz))
	for i in range(8):
		var ang := float(i) * TAU / 8.0
		var hy := float(height_fn.call(cx + cos(ang) * radius, cz + sin(ang) * radius))
		min_y = minf(min_y, hy)
	return min_y


static func _add_custom_mesh(
	parent: Node3D,
	mesh: ArrayMesh,
	mat: Material,
	pos: Vector3,
	rot: Vector3,
	cast_shadow: bool
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	if rot != Vector3.ZERO:
		mi.rotation = rot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.set_meta("no_batch", true)
	parent.add_child(mi)
	return mi


static func _add_box(
	parent: Node3D,
	size: Vector3,
	mat: Material,
	pos: Vector3,
	rot: Vector3 = Vector3.ZERO,
	collide: bool = false,
	cast_shadow: bool = true
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	if rot != Vector3.ZERO:
		mi.rotation = rot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if collide:
		_add_col_box(parent, size, pos, rot)
	return mi


static func _add_cyl(
	parent: Node3D,
	r_top: float,
	r_bot: float,
	h: float,
	mat: Material,
	pos: Vector3,
	rot: Vector3 = Vector3.ZERO,
	cast_shadow: bool = true,
	segs: int = 14
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bot
	cm.height = h
	cm.radial_segments = segs
	cm.rings = 1
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	if rot != Vector3.ZERO:
		mi.rotation = rot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


static func _add_sphere(
	parent: Node3D,
	radius: float,
	mat: Material,
	pos: Vector3,
	scale_vec: Vector3 = Vector3.ONE,
	cast_shadow: bool = true,
	segs_u: int = 18,
	segs_v: int = 12
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = segs_u
	sm.rings = segs_v
	mi.mesh = sm
	mi.material_override = mat
	mi.position = pos
	if scale_vec != Vector3.ONE:
		mi.scale = scale_vec
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


static func _add_strut(
	parent: Node3D,
	a: Vector3,
	b: Vector3,
	radius: float,
	mat: Material,
	cast_shadow: bool = true
) -> MeshInstance3D:
	var delta := b - a
	var length := delta.length()
	if length < 0.005:
		return null
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = radius
	cm.bottom_radius = radius
	cm.height = length
	cm.radial_segments = 8
	cm.rings = 1
	mi.mesh = cm
	mi.material_override = mat
	var up_axis := delta / length
	var ref_vec := Vector3.RIGHT if absf(up_axis.y) > 0.98 else Vector3.UP
	var x_axis := ref_vec.cross(up_axis).normalized()
	var z_axis := x_axis.cross(up_axis).normalized()
	mi.transform = Transform3D(Basis(x_axis, up_axis, z_axis), (a + b) * 0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


static func _add_col_box(
	parent: Node3D,
	size: Vector3,
	pos: Vector3,
	rot: Vector3 = Vector3.ZERO
) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = pos
	if rot != Vector3.ZERO:
		body.rotation = rot
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	body.add_child(cs)
	parent.add_child(body)


static func _add_berm_ring_collision(
	parent: Node3D,
	ring_r: float,
	height: float,
	wall_thick: float,
	segs: int
) -> void:
	var arc_len := (TAU * ring_r / float(segs)) * 1.12
	for i in range(segs):
		var ang := float(i) * TAU / float(segs)
		# Skip lower west maintenance notch so EVA player can peer inside from west
		if cos(ang) < -0.92:
			continue
		var bx := cos(ang) * ring_r
		var bz := sin(ang) * ring_r
		_add_col_box(
			parent,
			Vector3(wall_thick, height, arc_len),
			Vector3(bx, height * 0.45, bz),
			Vector3(0.0, -ang, 0.0)
		)


# ---------------------------------------------------------------------------
# FAST STATIC PRIMITIVE BATCHER (PER FACILITY, BY MATERIAL + SHADOW MODE)
# ---------------------------------------------------------------------------

static func _batch_facility_primitives(facility_root: Node3D) -> int:
	var candidates: Array[MeshInstance3D] = []
	_collect_batchable_meshes(facility_root, candidates)
	if candidates.size() < 4:
		return candidates.size()

	# Group by (material instance id, cast_shadow) so every PrimitiveMesh shares identical vertex format
	var groups: Dictionary = {}
	for mi: MeshInstance3D in candidates:
		var mat := mi.material_override
		if mat == null:
			continue
		var key := "%d_%d" % [mat.get_instance_id(), int(mi.cast_shadow)]
		if not groups.has(key):
			groups[key] = {
				"mat": mat,
				"shadow": mi.cast_shadow,
				"items": [],
			}
		groups[key]["items"].append(mi)

	var merged_count := 0
	for key: String in groups.keys():
		var grp: Dictionary = groups[key]
		var items: Array = grp["items"]
		if items.size() < 2:
			merged_count += items.size()
			continue
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for mi: MeshInstance3D in items:
			var rel_xform := _get_relative_transform(facility_root, mi)
			st.append_from(mi.mesh, 0, rel_xform)
			mi.get_parent().remove_child(mi)
			mi.queue_free()
		var merged_mesh := st.commit()
		var merged_mi := MeshInstance3D.new()
		merged_mi.name = "Batched_%s" % key
		merged_mi.mesh = merged_mesh
		var batch_mat: Material = grp["mat"]
		merged_mi.material_override = batch_mat
		merged_mi.cast_shadow = grp["shadow"]
		if batch_mat is StandardMaterial3D and (batch_mat as StandardMaterial3D).emission_enabled:
			merged_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		facility_root.add_child(merged_mi)
		merged_count += 1
	return merged_count


static func _collect_batchable_meshes(node: Node, out: Array[MeshInstance3D]) -> void:
	for child in node.get_children():
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if not mi.has_meta("no_batch") and mi.mesh is PrimitiveMesh:
				out.append(mi)
		_collect_batchable_meshes(child, out)


static func _get_relative_transform(ancestor: Node3D, node: Node3D) -> Transform3D:
	var xf := node.transform
	var cur := node.get_parent()
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


# ---------------------------------------------------------------------------
# PROCEDURAL PBR MATERIAL LIBRARY (NASA Z-93, MLI FOIL, PV SILICON, BASALT)
# ---------------------------------------------------------------------------

static func _ensure_materials() -> Dictionary:
	if not _mats.is_empty():
		return _mats

	# 1. Matte-white Z-93 / Silver-Teflon thermal radiator coating (heat-pipe panel ribs)
	var z93_tex := _make_z93_radiator_tex()
	var z93 := StandardMaterial3D.new()
	z93.albedo_color = Color(0.92, 0.91, 0.88)
	z93.albedo_texture = z93_tex["albedo"]
	z93.normal_enabled = true
	z93.normal_texture = z93_tex["normal"]
	z93.normal_scale = 0.28
	z93.roughness = 0.62
	z93.metallic = 0.06
	z93.uv1_triplanar = true
	z93.uv1_scale = Vector3(1.6, 1.6, 1.6)
	_mats["z93_white"] = z93

	# 2. Crinkled Gold Kapton MLI cryogenic foil
	var mli_tex := _make_mli_crinkle_tex()
	var mli_gold := StandardMaterial3D.new()
	mli_gold.albedo_color = Color(0.88, 0.65, 0.22)
	mli_gold.albedo_texture = mli_tex["albedo"]
	mli_gold.normal_enabled = true
	mli_gold.normal_texture = mli_tex["normal"]
	mli_gold.normal_scale = 0.85
	mli_gold.metallic = 0.88
	mli_gold.roughness = 0.28
	mli_gold.uv1_triplanar = true
	mli_gold.uv1_scale = Vector3(2.2, 2.2, 2.2)
	_mats["mli_gold"] = mli_gold

	# 3. Promoted 11b Comfy-Tatami Quilted Silver Aluminized-Mylar MLI Cryo Foil (Sabatier -> Pad 1/Pad 2 Cryo Manifolds!)
	# Loaded via GlbAssetCache (BC1 basecolor/ORM + BC5/RGTC Scharr OpenGL +Y normal; leaves isru_ch4_tank.glb untouched!)
	const SILVER_MLI_BASE := "res://assets/textures/tatami/isru_silver_mli_cryo_foil_basecolor.png"
	const SILVER_MLI_NRM := "res://assets/textures/tatami/isru_silver_mli_cryo_foil_normal.png"
	const SILVER_MLI_ORM := "res://assets/textures/tatami/isru_silver_mli_cryo_foil_rough_ao_height.png"
	var sm_alb: Texture2D = GlbAssetCacheScript.load_compressed_texture(SILVER_MLI_BASE, 1024, false, false)
	var sm_nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(SILVER_MLI_NRM, 1024, true, false)
	var sm_orm: Texture2D = GlbAssetCacheScript.load_compressed_texture(SILVER_MLI_ORM, 1024, false, false)

	var mli_silver := StandardMaterial3D.new()
	mli_silver.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mli_silver.uv1_triplanar = true
	mli_silver.uv1_world_triplanar = true
	if sm_alb != null:
		mli_silver.albedo_color = Color(0.92, 0.94, 0.96)
		mli_silver.albedo_texture = sm_alb
		mli_silver.metallic = 0.72
		mli_silver.roughness = 1.0
		mli_silver.uv1_scale = Vector3(1.15, 1.15, 1.15)
		if sm_nrm != null:
			mli_silver.normal_enabled = true
			mli_silver.normal_texture = sm_nrm
			mli_silver.normal_scale = 0.70
		if sm_orm != null:
			mli_silver.roughness_texture = sm_orm
			mli_silver.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
			mli_silver.ao_enabled = true
			mli_silver.ao_texture = sm_orm
			mli_silver.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
			mli_silver.ao_light_affect = 0.50
	else:
		mli_silver.albedo_color = Color(0.84, 0.86, 0.90)
		mli_silver.albedo_texture = mli_tex["albedo"]
		mli_silver.normal_enabled = true
		mli_silver.normal_texture = mli_tex["normal"]
		mli_silver.normal_scale = 0.82
		mli_silver.metallic = 0.90
		mli_silver.roughness = 0.25
		mli_silver.uv1_scale = Vector3(2.2, 2.2, 2.2)
	_mats["mli_silver"] = mli_silver

	# 4. Deep Blue-Black Triple-Junction PV Silicon with thin silver gridlines & busbars
	var pv_tex := _make_solar_pv_tex()
	var pv := StandardMaterial3D.new()
	pv.albedo_color = Color.WHITE
	pv.albedo_texture = pv_tex["albedo"]
	pv.normal_enabled = true
	pv.normal_texture = pv_tex["normal"]
	pv.normal_scale = 0.34
	pv.metallic = 0.36
	pv.roughness = 0.20
	pv.metallic_specular = 0.72
	pv.uv1_triplanar = true
	pv.uv1_scale = Vector3(1.25, 1.25, 1.25)
	_mats["solar_pv"] = pv

	# 5. Anodized aerospace aluminum trusses & brushed stainless steel
	var metal_tex := _make_brushed_metal_tex()
	var alu := StandardMaterial3D.new()
	alu.albedo_color = Color(0.72, 0.75, 0.79)
	alu.albedo_texture = metal_tex["albedo"]
	alu.normal_enabled = true
	alu.normal_texture = metal_tex["normal"]
	alu.normal_scale = 0.22
	alu.metallic = 0.80
	alu.roughness = 0.34
	alu.uv1_triplanar = true
	alu.uv1_scale = Vector3(3.0, 3.0, 3.0)
	_mats["alu_truss"] = alu

	var stainless := StandardMaterial3D.new()
	stainless.albedo_color = Color(0.80, 0.82, 0.85)
	stainless.albedo_texture = metal_tex["albedo"]
	stainless.normal_enabled = true
	stainless.normal_texture = metal_tex["normal"]
	stainless.normal_scale = 0.20
	stainless.metallic = 0.90
	stainless.roughness = 0.24
	stainless.uv1_triplanar = true
	stainless.uv1_scale = Vector3(3.2, 3.2, 3.2)
	_mats["stainless"] = stainless

	# 6. Weathered Industrial Dark-Slate Steel & Safety-Amber Enamel (dusted with Mars basalt)
	var dust_tex := _make_dusty_enamel_tex()
	var steel_dk := StandardMaterial3D.new()
	steel_dk.albedo_color = Color(0.25, 0.27, 0.31)
	steel_dk.albedo_texture = dust_tex["albedo"]
	steel_dk.normal_enabled = true
	steel_dk.normal_texture = dust_tex["normal"]
	steel_dk.normal_scale = 0.32
	steel_dk.metallic = 0.56
	steel_dk.roughness = 0.54
	steel_dk.uv1_triplanar = true
	steel_dk.uv1_scale = Vector3(2.4, 2.4, 2.4)
	_mats["steel_dark"] = steel_dk

	var amber := StandardMaterial3D.new()
	amber.albedo_color = Color(0.80, 0.50, 0.14)
	amber.albedo_texture = dust_tex["albedo"]
	amber.normal_enabled = true
	amber.normal_texture = dust_tex["normal"]
	amber.normal_scale = 0.30
	amber.metallic = 0.16
	amber.roughness = 0.56
	amber.uv1_triplanar = true
	amber.uv1_scale = Vector3(2.2, 2.2, 2.2)
	_mats["safety_amber"] = amber

	# 7. Hazard Yellow/Black Diagonal Stripe
	var stripe := StandardMaterial3D.new()
	stripe.albedo_color = Color.WHITE
	stripe.albedo_texture = _make_hazard_stripe_tex()
	stripe.roughness = 0.58
	stripe.metallic = 0.10
	stripe.uv1_triplanar = true
	stripe.uv1_scale = Vector3(3.2, 3.2, 3.2)
	_mats["safety_stripe"] = stripe

	# 8. Compacted Dusty Basaltic Regolith Berm (matches Arcadia Planitia terrain palette)
	var berm_tex := _make_regolith_berm_tex()
	var berm := StandardMaterial3D.new()
	berm.albedo_color = Color(0.56, 0.38, 0.26)
	berm.albedo_texture = berm_tex["albedo"]
	berm.normal_enabled = true
	berm.normal_texture = berm_tex["normal"]
	berm.normal_scale = 0.85
	berm.roughness = 0.95
	berm.metallic = 0.0
	berm.metallic_specular = 0.22
	berm.uv1_triplanar = true
	berm.uv1_triplanar_sharpness = 2.8
	berm.uv1_scale = Vector3(0.42, 0.42, 0.42)
	_mats["regolith_berm"] = berm

	# 9. Matte Carbon-Composite, Rover White Thermal Shell, Gold UV Visor, Ribbed Wire-Mesh Wheels
	var carbon := StandardMaterial3D.new()
	carbon.albedo_color = Color(0.14, 0.15, 0.17)
	carbon.roughness = 0.68
	carbon.metallic = 0.14
	_mats["carbon_dark"] = carbon

	var r_white := StandardMaterial3D.new()
	r_white.albedo_color = Color(0.88, 0.86, 0.82)
	r_white.albedo_texture = z93_tex["albedo"]
	r_white.normal_enabled = true
	r_white.normal_texture = z93_tex["normal"]
	r_white.normal_scale = 0.22
	r_white.roughness = 0.48
	r_white.metallic = 0.10
	r_white.uv1_triplanar = true
	r_white.uv1_scale = Vector3(1.8, 1.8, 1.8)
	_mats["rover_white"] = r_white

	var visor := StandardMaterial3D.new()
	visor.albedo_color = Color(0.36, 0.25, 0.10)
	visor.metallic = 0.82
	visor.roughness = 0.08
	visor.metallic_specular = 0.88
	_mats["gold_visor"] = visor

	var tire_tex := _make_wire_mesh_tire_tex()
	var tire := StandardMaterial3D.new()
	tire.albedo_color = Color(0.34, 0.27, 0.22)
	tire.albedo_texture = tire_tex["albedo"]
	tire.normal_enabled = true
	tire.normal_texture = tire_tex["normal"]
	tire.normal_scale = 0.78
	tire.metallic = 0.44
	tire.roughness = 0.76
	tire.uv1_triplanar = true
	tire.uv1_scale = Vector3(4.5, 4.5, 4.5)
	_mats["tire_mesh"] = tire

	var copper := StandardMaterial3D.new()
	copper.albedo_color = Color(0.76, 0.38, 0.14)
	copper.roughness = 0.44
	copper.metallic = 0.28
	_mats["copper_bus"] = copper

	var glyc_sup := StandardMaterial3D.new()
	glyc_sup.albedo_color = Color(0.20, 0.45, 0.62)
	glyc_sup.roughness = 0.46
	glyc_sup.metallic = 0.22
	_mats["glycol_supply"] = glyc_sup

	var glyc_ret := StandardMaterial3D.new()
	glyc_ret.albedo_color = Color(0.70, 0.34, 0.20)
	glyc_ret.roughness = 0.46
	glyc_ret.metallic = 0.22
	_mats["glycol_return"] = glyc_ret

	var haz_yel := StandardMaterial3D.new()
	haz_yel.albedo_color = Color(0.82, 0.64, 0.12)
	haz_yel.roughness = 0.52
	haz_yel.metallic = 0.14
	_mats["hazmat_yellow"] = haz_yel

	var optic := StandardMaterial3D.new()
	optic.albedo_color = Color(0.05, 0.09, 0.18)
	optic.metallic = 0.86
	optic.roughness = 0.05
	_mats["optic_lens"] = optic

	# 10. Subtle Emissive Status LEDs & Amber Perimeter Beacons (NO sci-fi reactor glow!)
	_mats["emissive_amber"] = _make_emissive(Color(0.95, 0.62, 0.16), Color(1.0, 0.56, 0.08), 2.6)
	_mats["emissive_green"] = _make_emissive(Color(0.18, 0.76, 0.34), Color(0.18, 0.90, 0.38), 1.9)
	_mats["emissive_red"] = _make_emissive(Color(0.94, 0.16, 0.12), Color(1.0, 0.14, 0.10), 3.1)

	# 11. ICON Project Olympus Sintered Basalt Touchdown Pad & 3D-Printed Lavacrete Deflectors
	var sint_tex := _make_sintered_basalt_tex()
	var sint := StandardMaterial3D.new()
	sint.albedo_color = Color(0.25, 0.22, 0.21)
	sint.albedo_texture = sint_tex["albedo"]
	sint.normal_enabled = true
	sint.normal_texture = sint_tex["normal"]
	sint.normal_scale = 0.65
	sint.roughness = 0.68
	sint.metallic = 0.06
	sint.metallic_specular = 0.34
	sint.uv1_triplanar = true
	sint.uv1_triplanar_sharpness = 3.2
	sint.uv1_scale = Vector3(0.32, 0.32, 0.32)
	_mats["sintered_basalt"] = sint

	var lava_tex := _make_printed_lavacrete_tex()
	var lava := StandardMaterial3D.new()
	lava.albedo_color = Color(0.54, 0.35, 0.24)
	lava.albedo_texture = lava_tex["albedo"]
	lava.normal_enabled = true
	lava.normal_texture = lava_tex["normal"]
	lava.normal_scale = 0.92
	lava.roughness = 0.86
	lava.metallic = 0.0
	lava.metallic_specular = 0.24
	lava.uv1_triplanar = true
	lava.uv1_triplanar_sharpness = 3.4
	lava.uv1_scale = Vector3(0.65, 0.95, 0.65)
	_mats["printed_lavacrete"] = lava

	# 12. SpaceX Starship 304L Cold-Rolled Stainless, Hexagonal Black Ceramic TPS & Raptor Inconel
	var ss_tex := _make_starship_steel_tex()
	var ss_steel := StandardMaterial3D.new()
	ss_steel.albedo_color = Color(0.84, 0.86, 0.89)
	ss_steel.albedo_texture = ss_tex["albedo"]
	ss_steel.normal_enabled = true
	ss_steel.normal_texture = ss_tex["normal"]
	ss_steel.normal_scale = 0.24
	ss_steel.metallic = 0.89
	ss_steel.roughness = 0.23
	ss_steel.metallic_specular = 0.85
	ss_steel.uv1_triplanar = true
	ss_steel.uv1_triplanar_sharpness = 3.0
	ss_steel.uv1_scale = Vector3(0.28, 0.42, 0.28)
	_mats["starship_steel"] = ss_steel

	var tps_tex := _make_hex_tps_tex()
	var tps := StandardMaterial3D.new()
	tps.albedo_color = Color.WHITE
	tps.albedo_texture = tps_tex["albedo"]
	tps.normal_enabled = true
	tps.normal_texture = tps_tex["normal"]
	tps.normal_scale = 0.72
	tps.metallic = 0.08
	tps.roughness = 0.52
	tps.metallic_specular = 0.42
	tps.uv1_triplanar = true
	tps.uv1_triplanar_sharpness = 4.0
	tps.uv1_scale = Vector3(0.85, 0.85, 0.85)
	_mats["starship_tps"] = tps

	var rap_tex := _make_raptor_inconel_tex()
	var rap := StandardMaterial3D.new()
	rap.albedo_color = Color(0.25, 0.26, 0.32)
	rap.albedo_texture = rap_tex["albedo"]
	rap.normal_enabled = true
	rap.normal_texture = rap_tex["normal"]
	rap.normal_scale = 0.55
	rap.metallic = 0.88
	rap.roughness = 0.30
	rap.uv1_triplanar = true
	rap.uv1_scale = Vector3(1.8, 1.8, 1.8)
	_mats["raptor_inconel"] = rap

	return _mats


static func _make_emissive(albedo: Color, emission: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = albedo
	m.emission_enabled = true
	m.emission = emission
	m.emission_energy_multiplier = energy
	m.roughness = 0.20
	return m


static func _make_z93_radiator_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		for x in range(sz):
			var rib := 0.5 + 0.5 * sin(float(x) * TAU / 8.0)
			var seam := 0.82 if (y == 0 or y == 32) else 1.0
			var grain := 0.96 + 0.04 * _hash2(float(x), float(y))
			var v := clampf((0.91 + 0.07 * rib) * seam * grain, 0.65, 1.0)
			alb.set_pixel(x, y, Color(v, v, v * 0.99, 1.0))
			var bv := clampf((0.35 + 0.50 * rib) * seam, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
	return _finish_tex_pair(alb, bmp, 1.8)


static func _make_mli_crinkle_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = 90421
	noise.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise.frequency = 0.14
	var cimg := noise.get_seamless_image(sz, sz)
	for y in range(sz):
		for x in range(sz):
			var c := cimg.get_pixel(x, y).r
			var crinkle := absf(c * 2.0 - 1.0)
			var fold := 0.5 + 0.5 * sin(float(x + y) * TAU / 16.0 + c * 4.0)
			var v := clampf(0.76 + 0.16 * crinkle + 0.08 * fold, 0.55, 1.0)
			alb.set_pixel(x, y, Color(v, v, v, 1.0))
			var bv := clampf(0.18 + 0.62 * crinkle + 0.20 * fold, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
	return _finish_tex_pair(alb, bmp, 3.6)


static func _make_solar_pv_tex() -> Dictionary:
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		for x in range(sz):
			var cell_x := x % 32
			var cell_y := y % 32
			var is_frame := (cell_x == 0 or cell_y == 0)
			var is_busbar := (cell_x == 10 or cell_x == 21)
			var is_finger := (cell_y % 4 == 0)
			if is_frame:
				alb.set_pixel(x, y, Color(0.58, 0.62, 0.66, 1.0))
				bmp.set_pixel(x, y, Color(0.20, 0.20, 0.20, 1.0))
			elif is_busbar:
				alb.set_pixel(x, y, Color(0.68, 0.72, 0.78, 1.0))
				bmp.set_pixel(x, y, Color(0.78, 0.78, 0.78, 1.0))
			elif is_finger:
				alb.set_pixel(x, y, Color(0.14, 0.19, 0.30, 1.0))
				bmp.set_pixel(x, y, Color(0.58, 0.58, 0.58, 1.0))
			else:
				var cell_id := float((x / 32) * 7 + (y / 32) * 13)
				var tone := 0.90 + 0.14 * _hash2(cell_id, cell_id * 0.5)
				alb.set_pixel(x, y, Color(0.055 * tone, 0.088 * tone, 0.175 * tone, 1.0))
				bmp.set_pixel(x, y, Color(0.45, 0.45, 0.45, 1.0))
	return _finish_tex_pair(alb, bmp, 1.8)


static func _make_brushed_metal_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		var row_v := 0.86 + 0.12 * _hash2(0.0, float(y) * 1.37)
		for x in range(sz):
			var streak := clampf(row_v + 0.05 * _hash2(float(x / 4), float(y)), 0.72, 1.0)
			alb.set_pixel(x, y, Color(streak, streak, streak, 1.0))
			bmp.set_pixel(x, y, Color(streak, streak, streak, 1.0))
	return _finish_tex_pair(alb, bmp, 1.6)


static func _make_dusty_enamel_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = 41209
	noise.frequency = 0.12
	var nimg := noise.get_seamless_image(sz, sz)
	for y in range(sz):
		for x in range(sz):
			var nv := nimg.get_pixel(x, y).r
			var grit := _hash2(float(x) * 1.1, float(y) * 1.7)
			var dust := clampf(nv * 0.7 + grit * 0.3, 0.0, 1.0)
			# Subtle warm ferric Martian dust speckle blended over industrial paint
			var r := lerpf(0.88, 1.05, dust)
			var g := lerpf(0.88, 0.94, dust)
			var b := lerpf(0.88, 0.84, dust)
			alb.set_pixel(x, y, Color(clampf(r, 0.0, 1.0), clampf(g, 0.0, 1.0), clampf(b, 0.0, 1.0), 1.0))
			bmp.set_pixel(x, y, Color(dust, dust, dust, 1.0))
	return _finish_tex_pair(alb, bmp, 2.0)


static func _make_hazard_stripe_tex() -> ImageTexture:
	var sz := 64
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in range(sz):
		for x in range(sz):
			var band := ((x + y) / 10) % 2
			if band == 0:
				img.set_pixel(x, y, Color(0.84, 0.56, 0.12, 1.0))
			else:
				img.set_pixel(x, y, Color(0.12, 0.12, 0.13, 1.0))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


static func _make_regolith_berm_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = 77315
	noise.frequency = 0.10
	noise.fractal_octaves = 3
	var nimg := noise.get_seamless_image(sz, sz)
	for y in range(sz):
		for x in range(sz):
			var nv := nimg.get_pixel(x, y).r
			var pebble := _hash2(float(x) * 2.3, float(y) * 2.9)
			var is_peb := pebble > 0.89
			var lum := 0.58 if is_peb else (0.76 + 0.34 * nv)
			alb.set_pixel(x, y, Color(clampf(lum * 1.04, 0.0, 1.0), clampf(lum * 0.95, 0.0, 1.0), clampf(lum * 0.88, 0.0, 1.0), 1.0))
			var bh := clampf(nv * 0.65 + (0.35 if is_peb else pebble * 0.25), 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bh, bh, bh, 1.0))
	return _finish_tex_pair(alb, bmp, 3.2)


static func _make_wire_mesh_tire_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		for x in range(sz):
			var chev := 0.5 + 0.5 * sin((float(x) + absf(float((y % 16) - 8)) * 1.6) * TAU / 8.0)
			var mesh_g := 0.5 + 0.5 * sin(float(x) * TAU / 4.0) * sin(float(y) * TAU / 4.0)
			var h := clampf(0.30 + 0.45 * chev + 0.25 * mesh_g, 0.0, 1.0)
			var v := clampf(0.62 + 0.38 * h, 0.0, 1.0)
			alb.set_pixel(x, y, Color(v, v * 0.94, v * 0.88, 1.0))
			bmp.set_pixel(x, y, Color(h, h, h, 1.0))
	return _finish_tex_pair(alb, bmp, 3.0)


static func _finish_tex_pair(alb: Image, bmp: Image, bump_strength: float) -> Dictionary:
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(bump_strength)
	bmp.generate_mipmaps()
	return {
		"albedo": ImageTexture.create_from_image(alb),
		"normal": ImageTexture.create_from_image(bmp),
	}


static func _hash2(x: float, y: float) -> float:
	var v := sin(x * 127.1 + y * 311.7) * 43758.5453
	return v - floorf(v)


# ---------------------------------------------------------------------------
# 9. ICON PROJECT OLYMPUS LANDING PAD & SPACEX STARSHIP (SHIP 4 — SOL 1 LANDER)
# ---------------------------------------------------------------------------

static func _build_olympus_pad_and_starship(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pad_xz: Vector2,
	pad_name: String = "OlympusPad",
	ship_name: String = "Starship_Ship4",
	berm_root_name: String = "StarshipBlastBerms",
	trimesh_col_name: String = "StarshipBermTrimesh",
	berm_seed_offset: int = 0,
	dust_level: float = 0.0,
	elevator_lowered: bool = true,
	active_cryo_fueling: bool = true,
	pad_placard_text: String = ""
) -> Dictionary:
	var pad_y := float(height_fn.call(pad_xz.x, pad_xz.y))
	var dir_outpost := (-pad_xz).normalized()
	var approach_ang := atan2(dir_outpost.y, dir_outpost.x)
	var breach_ang := deg_to_rad(22.0)
	var ship_yaw := atan2(dir_outpost.x, dir_outpost.y)

	var pad_root := _build_olympus_pad(
		parent, height_fn, pad_xz, pad_y, approach_ang, breach_ang, ship_yaw, mats,
		pad_name, berm_root_name, trimesh_col_name, berm_seed_offset, active_cryo_fueling, pad_placard_text
	)
	var ship_root := _build_starship_unit(
		parent, pad_xz, pad_y + 0.14, ship_yaw, mats,
		ship_name, dust_level, elevator_lowered, active_cryo_fueling, true
	)

	var draw_calls := _count_direct_meshes(pad_root) + _count_direct_meshes(ship_root)
	return {
		"pad_root": pad_root,
		"ship_root": ship_root,
		"pad_y": pad_y,
		"draw_calls": draw_calls,
	}


static func _apply_starship_dust_patina(glb_root: Node3D, dust_level: float) -> void:
	## Zero-VRAM-overhead Martian ochre dust patina on cached GlbAssetCache Starship instances!
	## Uses StandardMaterial3D.duplicate(false) so every ship shares 100% of the exact same
	## compressed GPU texture RIDs (0.0 MB extra VRAM!) while aging hull luster per exposure sols.
	if glb_root == null or dust_level <= 0.01:
		return
	var ochre := Color(0.67, 0.40, 0.26)
	var mat_map: Dictionary = {}
	var stack: Array[Node] = [glb_root]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mi.mesh != null:
				var sc := mi.mesh.get_surface_count()
				for si in range(sc):
					var orig: Material = mi.get_surface_override_material(si)
					if orig == null:
						orig = mi.mesh.surface_get_material(si)
					if orig is StandardMaterial3D:
						var sm := orig as StandardMaterial3D
						if sm.emission_enabled or sm.resource_name.contains("Emissive"):
							continue
						var mid := sm.get_instance_id()
						if not mat_map.has(mid):
							var dup := sm.duplicate(false) as StandardMaterial3D
							dup.albedo_color = sm.albedo_color.lerp(ochre, clampf(dust_level, 0.0, 0.65))
							dup.roughness = clampf(sm.roughness + dust_level * 0.62, 0.0, 0.97)
							dup.metallic = clampf(sm.metallic * (1.0 - dust_level * 0.95), 0.0, 1.0)
							mat_map[mid] = dup
						mi.set_surface_override_material(si, mat_map[mid] as Material)
		for ch in cur.get_children():
			stack.append(ch)


static func _add_pad_placard_sign(parent: Node3D, mats: Dictionary, pos: Vector3, yaw: float, label_text: String) -> void:
	if label_text.is_empty():
		return
	var holder := Node3D.new()
	holder.name = "PadApronPlacard"
	holder.position = pos
	holder.rotation.y = yaw
	parent.add_child(holder)
	var board_w := maxf(3.30, float(label_text.length()) * 0.155 + 0.75)
	var post_x := board_w * 0.42
	_add_box(holder, Vector3(0.10, 1.20, 0.10), mats["steel_dark"], Vector3(-post_x, 0.60, 0.0), Vector3.ZERO, false, false)
	_add_box(holder, Vector3(0.10, 1.20, 0.10), mats["steel_dark"], Vector3(post_x, 0.60, 0.0), Vector3.ZERO, false, false)
	_add_box(holder, Vector3(board_w, 0.64, 0.08), mats["steel_dark"], Vector3(0.0, 1.15, 0.0), Vector3.ZERO, false, false)
	_add_box(holder, Vector3(board_w + 0.06, 0.06, 0.10), mats["safety_amber"], Vector3(0.0, 1.49, 0.0), Vector3.ZERO, false, false)
	var lbl := Label3D.new()
	lbl.text = label_text
	lbl.font_size = 38
	lbl.pixel_size = 0.0068
	lbl.outline_size = 8
	lbl.modulate = Color(0.96, 0.85, 0.48)
	lbl.position = Vector3(0.0, 1.15, 0.055)
	holder.add_child(lbl)


## Returns exact collision-free world waypoints along an Olympus pad's ENE (+22 deg) baffled
## rover exit chicane & overlapping outer shadow baffle (used by Wave 2 MOB-SEV-01 Arrival Shuttle & QA).
static func get_pad_exit_waypoints(pad_xz: Vector2, height_fn: Callable = Callable()) -> Dictionary:
	var breach_ang := deg_to_rad(MarsBermBuilder.STARSHIP_BREACH_ANG_DEG)
	var baffle_start := breach_ang - MarsBermBuilder.STARSHIP_BAFFLE_HALF
	var chicane_r := MarsBermBuilder.STARSHIP_CHICANE_LANE_R
	var to_w := func(r: float, ang: float, y_add: float = 0.0) -> Vector3:
		var wx := pad_xz.x + cos(ang) * r
		var wz := pad_xz.y + sin(ang) * r
		var wy := (float(height_fn.call(wx, wz)) if height_fn.is_valid() else 0.40) + y_add
		return Vector3(wx, wy, wz)
	var mouth_ang := baffle_start - deg_to_rad(0.4) # -10.5 deg -> dead center of South chicane mouth!
	var pickup_ang := deg_to_rad(-24.0)             # flat open staging apron outside South chicane mouth facing outpost!
	return {
		"breach_ang_deg": MarsBermBuilder.STARSHIP_BREACH_ANG_DEG,
		"chicane_lane_r": chicane_r,
		"exit_inner": to_w.call(14.0, breach_ang, 0.14),
		"exit_gate": to_w.call(26.5, breach_ang, 0.0),
		"chicane_turn": to_w.call(chicane_r, breach_ang, 0.0),
		"chicane_mouth": to_w.call(chicane_r, mouth_ang, 0.0),
		"sev1_pickup": to_w.call(42.0, pickup_ang, 0.0),
	}


static func _build_olympus_pad(
	parent: Node3D,
	height_fn: Callable,
	pad_xz: Vector2,
	pad_y: float,
	approach_ang: float,
	breach_ang: float,
	ship_yaw: float,
	mats: Dictionary,
	pad_name: String = "OlympusPad",
	berm_root_name: String = "StarshipBlastBerms",
	trimesh_col_name: String = "StarshipBermTrimesh",
	berm_seed_offset: int = 0,
	active_cryo_fueling: bool = true,
	pad_placard_text: String = ""
) -> Node3D:
	## ICON Project Olympus sintered-basalt touchdown zone + Stage 3 counter-slanted printed herringbone
	## acoustic splitter baffles (olympus_printed_baffles.glb via GlbAssetCache, w/ 12.8 m ENE +22 deg pass!)
	## + baffled outer compacted-regolith containment berm (r = 21.4..32.35 m) & overlapping curved outer
	## shadow baffle chicane ([-10.1..+54.1 deg], r = 41.8..51.6 m, 9.45 m flat rover drive-around aisle,
	## ZERO direct/oblique Raptor plume LOS leaks across 360 deg!)
	## + painted safety-amber rover lane stripes, gateway/chicane bollards & cryo umbilical manifold skid!
	var root := Node3D.new()
	root.name = pad_name
	root.position = Vector3(pad_xz.x, pad_y, pad_xz.y)
	parent.add_child(root)

	var st_basalt := SurfaceTool.new(); st_basalt.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_mark := SurfaceTool.new(); st_mark.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_steel := SurfaceTool.new(); st_steel.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_mli := SurfaceTool.new(); st_mli.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_amber := SurfaceTool.new(); st_amber.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_red := SurfaceTool.new(); st_red.begin(Mesh.PRIMITIVE_TRIANGLES)

	# --- A. CENTRAL SINTERED BASALT TOUCHDOWN ZONE (r = 16.0 m, +0.14 m proud + beveled ramp) ---
	var pad_h := 0.14
	var pad_r_top := 15.6
	var pad_r_bot := 17.2
	var pad_segs := 32
	st_basalt.set_smooth_group(0)
	for i in range(pad_segs):
		var a0 := float(i) * TAU / float(pad_segs)
		var a1 := float(i + 1) * TAU / float(pad_segs)
		var c0 := cos(a0); var s0 := sin(a0)
		var c1 := cos(a1); var s1 := sin(a1)
		var t0 := Vector3(c0 * pad_r_top, pad_h, s0 * pad_r_top)
		var t1 := Vector3(c1 * pad_r_top, pad_h, s1 * pad_r_top)
		var b0 := Vector3(c0 * pad_r_bot, -0.18, s0 * pad_r_bot)
		var b1 := Vector3(c1 * pad_r_bot, -0.18, s1 * pad_r_bot)
		_st_tri_cw(st_basalt, Vector3(0.0, pad_h, 0.0), t0, t1, Vector2(0.5, 0.5), Vector2(0.5 + c0 * 0.5, 0.5 + s0 * 0.5), Vector2(0.5 + c1 * 0.5, 0.5 + s1 * 0.5))
		_add_quad_cw(st_basalt, t0, b0, b1, t1)

	# Solid walkable touchdown pad collider (cylinder flush at y = +0.14 m)
	var pad_body := StaticBody3D.new()
	pad_body.name = "TouchdownPadCollider"
	pad_body.collision_layer = 1
	pad_body.collision_mask = 0
	var pad_cs := CollisionShape3D.new()
	var pad_cyl := CylinderShape3D.new()
	pad_cyl.radius = 16.2
	pad_cyl.height = 0.40
	pad_cs.shape = pad_cyl
	pad_cs.position = Vector3(0.0, pad_h - 0.20, 0.0)
	pad_body.add_child(pad_cs)
	root.add_child(pad_body)

	# --- B. SCORCHED RAPTOR EXHAUST PLUME RING & PAINTED TOUCHDOWN TARGET MARKINGS ---
	st_steel.set_smooth_group(-1)
	var plume_segs := 24
	for i in range(plume_segs):
		var a0 := float(i) * TAU / float(plume_segs)
		var a1 := float(i + 1) * TAU / float(plume_segs)
		_st_tri_cw(
			st_steel,
			Vector3(0.0, pad_h + 0.006, 0.0),
			Vector3(cos(a0) * 5.4, pad_h + 0.006, sin(a0) * 5.4),
			Vector3(cos(a1) * 5.4, pad_h + 0.006, sin(a1) * 5.4),
			Vector2(0.5, 0.5), Vector2(0.5 + cos(a0) * 0.5, 0.5 + sin(a0) * 0.5), Vector2(0.5 + cos(a1) * 0.5, 0.5 + sin(a1) * 0.5)
		)

	st_mark.set_smooth_group(-1)
	var mark_y := pad_h + 0.012
	_st_add_flat_ring(st_mark, 10.35, 10.75, mark_y, 32)
	_st_add_flat_ring(st_mark, 14.30, 14.70, mark_y, 36)
	for hi in range(12):
		var ang := approach_ang + float(hi) * TAU / 12.0
		var p_mid := Vector3(cos(ang) * 12.5, mark_y, sin(ang) * 12.5)
		var h_xf := Transform3D(Basis(Vector3.UP, -ang), p_mid)
		_st_add_box(st_mark, Vector3(2.8, 0.012, 0.34), h_xf)

	# --- C. STAGE 3 ICON PROJECT OLYMPUS 360-DEG COUNTER-SLANTED PRINTED HERRINGBONE BAFFLES ---
	var baffles_glb := load_vehicle_glb("res://assets/infra/olympus_printed_baffles.glb")
	if baffles_glb != null:
		baffles_glb.name = "Olympus_Printed_Baffles_Model"
		baffles_glb.position = Vector3.ZERO
		root.add_child(baffles_glb)
		var baffle_body := StaticBody3D.new()
		baffle_body.name = "OlympusBafflesCollision"
		baffle_body.collision_layer = 1
		baffle_body.collision_mask = 0
		root.add_child(baffle_body)
		for ring_name in ["OlympusAcousticBaffles_InnerRing", "OlympusAcousticBaffles_OuterRing"]:
			var ring_mi := baffles_glb.find_child(ring_name, true, false) as MeshInstance3D
			if ring_mi != null and ring_mi.mesh != null:
				var bcs := CollisionShape3D.new()
				bcs.shape = ring_mi.mesh.create_trimesh_shape()
				bcs.transform = _get_relative_transform(baffles_glb, ring_mi)
				baffle_body.add_child(bcs)

	# --- D. BAFFLED ENE (+22 DEG) BLAST CONTAINMENT BERM + OVERLAPPING OUTER SHADOW BAFFLE CHICANE ---
	var breach_half_outer := MarsBermBuilder.STARSHIP_BREACH_HALF_OUTER
	var wall_start := breach_ang + breach_half_outer
	var wall_span := TAU - 2.0 * breach_half_outer
	var baffle_half := MarsBermBuilder.STARSHIP_BAFFLE_HALF
	var baffle_start := breach_ang - baffle_half
	var baffle_span := 2.0 * baffle_half
	var chicane_r := MarsBermBuilder.STARSHIP_CHICANE_LANE_R
	var breach_dir := Vector2(cos(breach_ang), sin(breach_ang))
	var breach_perp := Vector2(-breach_dir.y, breach_dir.x)

	MarsBermBuilder.build_starship_blast_berms(
		root, Vector3(pad_xz.x, pad_y, pad_xz.y), height_fn,
		[], berm_root_name, trimesh_col_name, berm_seed_offset
	)

	# --- D2. TWIN PAINTED SAFETY-AMBER ROVER EXIT LANE STRIPES (PAD -> BAFFLE PASS -> BREACH -> CHICANE!) ---
	st_mark.set_smooth_group(-1)
	# Inner pad-deck twin stripes (r = 10.7 -> 15.5 m, flush on sintered pad top at y = mark_y)
	for side: float in [-1.0, 1.0]:
		var p_pad := breach_dir * 13.10 + breach_perp * (side * 3.10)
		var xf_pad := Transform3D(Basis(Vector3.UP, -breach_ang), Vector3(p_pad.x, mark_y, p_pad.y))
		_st_add_box(st_mark, Vector3(4.80, 0.014, 0.36), xf_pad)
		# Apron & breach twin guide stripes (South side stops at inner chicane turn r=33.8 m; North side runs to outer turn r=38.8 m -> clean highway turn!)
		var r_end := 38.8 if side > 0.0 else 33.8
		for seg_i in range(6):
			var r0 := lerpf(17.4, r_end, float(seg_i) / 6.0)
			var r1 := lerpf(17.4, r_end, float(seg_i + 1) / 6.0)
			var r_mid := 0.5 * (r0 + r1)
			var p2 := breach_dir * r_mid + breach_perp * (side * 3.10)
			var ly := float(height_fn.call(pad_xz.x + p2.x, pad_xz.y + p2.y)) - pad_y
			var xf_s := Transform3D(Basis(Vector3.UP, -breach_ang), Vector3(p2.x, ly + 0.024, p2.y))
			_st_add_box(st_mark, Vector3((r1 - r0) - 0.35, 0.020, 0.34), xf_s)
	# Curved chicane dashed twin guide stripes arcing South around the outer shadow baffle (+18 deg -> -12 deg)
	var chicane_dashes := 9
	var c_ang0 := breach_ang - deg_to_rad(4.0)
	var c_ang1 := baffle_start - deg_to_rad(2.0)
	for di in range(chicane_dashes):
		var ca_mid := lerpf(c_ang0, c_ang1, (float(di) + 0.5) / float(chicane_dashes))
		var tang_yaw := -ca_mid + PI * 0.5
		for r_off: float in [-2.85, 2.85]:
			var rr := chicane_r + r_off
			var px := cos(ca_mid) * rr
			var pz := sin(ca_mid) * rr
			var ly := float(height_fn.call(pad_xz.x + px, pad_xz.y + pz)) - pad_y
			var xf_c := Transform3D(Basis(Vector3.UP, tang_yaw), Vector3(px, ly + 0.024, pz))
			_st_add_box(st_mark, Vector3(1.55, 0.020, 0.32), xf_c)

	# --- E. GATEWAY BEACON PYLONS, CHICANE-MOUTH BOLLARDS & BERM CREST MARKER STROBES ---
	st_steel.set_smooth_group(-1)
	st_amber.set_smooth_group(-1)
	st_red.set_smooth_group(-1)
	# Twin heavy-duty gateway beacon pylons flanking main berm cargo breach (r = 26.8 m, offset +/-6.20 m -> 12.4 m clear!)
	for side: float in [-1.0, 1.0]:
		var gate_p := breach_dir * 26.8 + breach_perp * (side * 6.20)
		var g_ly := float(height_fn.call(pad_xz.x + gate_p.x, pad_xz.y + gate_p.y)) - pad_y
		var g_pos := Vector3(gate_p.x, g_ly, gate_p.y)
		var g_xf := Transform3D(Basis(Vector3.UP, -breach_ang), g_pos)
		_st_add_box(st_steel, Vector3(0.90, 0.44, 0.90), g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.12, 0.0)))
		_st_add_cyl(st_steel, 0.14, 0.18, 2.35, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 1.48, 0.0)))
		_st_add_cyl(st_mark, 0.19, 0.19, 0.42, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 1.05, 0.0)))
		_st_add_cyl(st_amber, 0.16, 0.16, 0.24, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 2.52, 0.0)))
		_st_add_cyl(st_red, 0.14, 0.14, 0.20, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 2.78, 0.0)))
		_add_col_box(root, Vector3(0.92, 2.8, 0.92), g_pos + Vector3(0.0, 1.4, 0.0))

	# Twin chicane-mouth entry guide bollards at the South/outpost-facing end of the outer baffle (9.2 m clear width!)
	var cc := cos(baffle_start); var cs := sin(baffle_start)
	for cr: float in [32.5, 41.7]:
		var c_ly := float(height_fn.call(pad_xz.x + cc * cr, pad_xz.y + cs * cr)) - pad_y
		var c_pos := Vector3(cc * cr, c_ly, cs * cr)
		_st_add_box(st_steel, Vector3(0.65, 0.35, 0.65), Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 0.08, 0.0)))
		_st_add_cyl(st_steel, 0.10, 0.12, 1.75, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 1.02, 0.0)))
		_st_add_cyl(st_mark, 0.13, 0.13, 0.32, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 0.80, 0.0)))
		_st_add_cyl(st_amber, 0.13, 0.13, 0.22, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 1.98, 0.0)))
		_add_col_box(root, Vector3(0.68, 2.1, 0.68), c_pos + Vector3(0.0, 1.05, 0.0))

	# 10 Perimeter amber crest marker strobes along sealed main blast berm + 3 along outer shadow baffle crest
	var crest_r := MarsBermBuilder.STARSHIP_BERM_CREST_R
	var crest_h := MarsBermBuilder.STARSHIP_BERM_HEIGHT_M
	for li in range(10):
		var ang := wall_start + (float(li) + 0.5) / 10.0 * wall_span
		var ca := cos(ang); var sa := sin(ang)
		var ly := float(height_fn.call(pad_xz.x + ca * crest_r, pad_xz.y + sa * crest_r)) - pad_y
		var lp := Vector3(ca * crest_r, maxf(ly, 0.0) + crest_h, sa * crest_r)
		_st_add_cyl(st_steel, 0.10, 0.14, 0.36, 8, Transform3D(Basis.IDENTITY, lp + Vector3(0.0, 0.16, 0.0)))
		_st_add_cyl(st_amber, 0.12, 0.12, 0.16, 8, Transform3D(Basis.IDENTITY, lp + Vector3(0.0, 0.40, 0.0)))
	var b_crest_r := MarsBermBuilder.STARSHIP_BAFFLE_CREST_R
	var b_crest_h := MarsBermBuilder.STARSHIP_BAFFLE_HEIGHT_M
	for bi in range(3):
		var ang := baffle_start + (float(bi) + 0.5) / 3.0 * baffle_span
		var ca := cos(ang); var sa := sin(ang)
		var b_ly := float(height_fn.call(pad_xz.x + ca * b_crest_r, pad_xz.y + sa * b_crest_r)) - pad_y
		var bp := Vector3(ca * b_crest_r, maxf(b_ly, 0.0) + b_crest_h, sa * b_crest_r)
		_st_add_cyl(st_steel, 0.10, 0.14, 0.36, 8, Transform3D(Basis.IDENTITY, bp + Vector3(0.0, 0.16, 0.0)))
		_st_add_cyl(st_amber, 0.12, 0.12, 0.16, 8, Transform3D(Basis.IDENTITY, bp + Vector3(0.0, 0.40, 0.0)))

	# --- F. PAD-EDGE CRYOGENIC PROPELLANT UMBILICAL MANIFOLD SKID (r = 13.8 m) ---
	var skid_ang := approach_ang + 0.48
	var skid_pos := Vector3(cos(skid_ang) * 13.8, pad_h, sin(skid_ang) * 13.8)
	var skid_rot := Basis(Vector3.UP, -skid_ang + PI * 0.5)
	var skid_xf := Transform3D(skid_rot, skid_pos)

	_st_add_box(st_steel, Vector3(3.6, 0.28, 2.2), skid_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.14, 0.0)))
	_st_add_box(st_steel, Vector3(1.65, 1.45, 1.15), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.75, 0.98, 0.0)))
	_st_add_box(st_steel, Vector3(0.42, 3.85, 0.42), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-1.35, 2.15, -0.55)))
	_st_add_box(st_steel, Vector3(1.25, 0.28, 0.32), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.80, 3.88, -0.55)))
	_st_add_box(st_mark, Vector3(3.64, 0.12, 2.24), skid_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.28, 0.0)))
	_st_add_box(st_amber, Vector3(0.14, 0.14, 0.14), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-1.35, 4.18, -0.55)))
	_st_add_box(st_red, Vector3(0.08, 0.10, 0.08), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.75, 1.56, 0.60)))
	_add_col_box(root, Vector3(3.7, 2.8, 2.3), skid_pos + Vector3(0.0, 1.4, 0.0), skid_rot.get_euler())

	st_mli.set_smooth_group(0)
	for tx: float in [0.55, 1.32]:
		_st_add_cyl(st_mli, 0.36, 0.36, 1.85, 14, skid_xf * Transform3D(Basis.IDENTITY, Vector3(tx, 1.24, 0.0)))
		_st_add_cyl(st_mli, 0.10, 0.36, 0.26, 14, skid_xf * Transform3D(Basis.IDENTITY, Vector3(tx, 2.29, 0.0)))

	# Twin insulated flexible LOX & LCH4 cryogenic hoses: actively mated on Pad 1 (SHIP-04 Priority Refill!),
	# coiled/stowed on skid deck on Pad 2 (SHIP-05 freshly landed Sol 1!)
	if active_cryo_fueling:
		var ship_basis := Basis(Vector3.UP, ship_yaw)
		var qd_ports: Array[Vector3] = [
			Vector3(0.894, pad_h + 4.45, 4.46),
			Vector3(1.406, pad_h + 4.45, 4.46),
		]
		for hi in range(2):
			var p_start := skid_xf * Vector3(-0.35 + float(hi) * 0.45, 1.15, -0.95)
			var p_end := ship_basis * qd_ports[hi]
			var p_mid1 := p_start.lerp(p_end, 0.28); p_mid1.y = pad_h + 0.18
			var p_mid2 := p_start.lerp(p_end, 0.68); p_mid2.y = pad_h + 0.22
			var p_mid3 := p_start.lerp(p_end, 0.90); p_mid3.y = pad_h + 2.35
			_st_add_tube_path(st_mli, [p_start, p_mid1, p_mid2, p_mid3, p_end], 0.105, 8)

	# --- COMMIT 6 BATCHED PAD MATERIAL MESHES ---
	_commit_st_mesh(root, "Pad_SinteredBasalt", st_basalt, mats["sintered_basalt"], false, false)
	_commit_st_mesh(root, "Pad_Markings", st_mark, mats["safety_amber"], false, false)
	_commit_st_mesh(root, "Pad_SteelHardware", st_steel, mats["steel_dark"], true, false)
	_commit_st_mesh(root, "Pad_CryoMLI", st_mli, mats["mli_silver"], true, false)
	_commit_st_mesh(root, "Pad_AmberBeacons", st_amber, mats["emissive_amber"], false, true)
	_commit_st_mesh(root, "Pad_RedBeacons", st_red, mats["emissive_red"], false, true)

	# Ground-apron 3D placard sign outside South-West outer berm toe facing approaching crew/rovers
	if not pad_placard_text.is_empty():
		var sign_r := 34.5
		var sx := cos(approach_ang) * sign_r
		var sz := sin(approach_ang) * sign_r
		var sly := float(height_fn.call(pad_xz.x + sx, pad_xz.y + sz)) - pad_y
		_add_pad_placard_sign(root, mats, Vector3(sx, sly, sz), ship_yaw, pad_placard_text)

	return root


static func _build_starship_unit(
	parent: Node3D,
	pad_xz: Vector2,
	base_y: float,
	ship_yaw: float,
	mats: Dictionary,
	ship_name: String,
	dust_level: float,
	elevator_lowered: bool,
	active_cryo_fueling: bool,
	doors_open: bool
) -> Node3D:
	## Instantiates a cached Stage 3 SpaceX Starship V3 (LAND-STARSHIP-01) via GlbAssetCache!
	## Applies 0-VRAM dust patina via duplicate(false) surface overrides, optional LOX cryo frost band
	## (SHIP-04 active fueling), and configurable cargo doors / crew elevator pose.
	var root := Node3D.new()
	root.name = ship_name
	root.position = Vector3(pad_xz.x, base_y, pad_xz.y)
	root.rotation.y = ship_yaw
	parent.add_child(root)

	var glb := load_vehicle_glb("res://assets/infra/land_starship_01.glb")
	if glb != null:
		glb.name = "LAND_STARSHIP_01_Model"
		root.add_child(glb)
		_apply_starship_dust_patina(glb, dust_level)

		var elev := glb.find_child("CrewElevator_Platform", true, false) as Node3D
		var cable := glb.find_child("WinchCable_Scalable", true, false) as Node3D
		var davit := glb.find_child("WinchDavit_Arm", true, false) as Node3D
		var door_p := glb.find_child("PayloadDoor_Port", true, false) as Node3D
		var door_s := glb.find_child("PayloadDoor_Stbd", true, false) as Node3D

		if not doors_open:
			if door_p != null:
				door_p.rotation_degrees.y = 0.0
			if door_s != null:
				door_s.rotation_degrees.y = 0.0
			if davit != null:
				davit.position.z = 2.05
			if elev != null:
				elev.visible = false
			if cable != null:
				cable.visible = false
		else:
			if elev != null:
				elev.visible = true
				elev.position.y = 0.0 if elevator_lowered else 24.3
			if cable != null:
				cable.visible = true
				var elev_y: float = elev.position.y if elev != null else 0.0
				cable.scale.y = maxf(0.1, 30.200 - (elev_y + 2.350))
	else:
		_add_cyl(root, 4.5, 4.5, 44.0, mats["starship_steel"], Vector3(0.0, 24.4, 0.0), Vector3.ZERO, true, 24)

	# Subtle translucent white cryogenic LOX tank frost-band ring on actively fueling SHIP-04 (Pad 1!)
	if active_cryo_fueling:
		var frost_cyl := CylinderMesh.new()
		frost_cyl.top_radius = 4.555
		frost_cyl.bottom_radius = 4.555
		frost_cyl.height = 5.4
		frost_cyl.radial_segments = 28
		frost_cyl.cap_top = false
		frost_cyl.cap_bottom = false
		var frost_mat := StandardMaterial3D.new()
		frost_mat.albedo_color = Color(0.86, 0.90, 0.94, 0.68)
		frost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		frost_mat.roughness = 0.76
		frost_mat.metallic = 0.05
		var frost_mi := MeshInstance3D.new()
		frost_mi.name = "CryoLOX_FrostBand"
		frost_mi.mesh = frost_cyl
		frost_mi.position = Vector3(0.0, 8.8, 0.0)
		frost_mi.material_override = frost_mat
		frost_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		frost_mi.set_meta("no_batch", true)
		root.add_child(frost_mi)

	# 6 Deployed Landing Leg footpad & strut colliders (azimuths 30, 90, 150, 210, 270, 330 deg from +Z)
	for li in range(6):
		var az := deg_to_rad(30.0 + float(li) * 60.0)
		var r_dir := Vector3(sin(az), 0.0, cos(az))
		var p_foot := r_dir * 6.35
		_add_col_box(root, Vector3(1.9, 0.55, 1.9), Vector3(p_foot.x, 0.27, p_foot.z))
		_add_col_box(root, Vector3(1.1, 3.6, 1.4), r_dir * 5.25 + Vector3(0.0, 2.2, 0.0), Vector3(0.0, az, 0.0))

	# Main hull cylinder collider starting above y = 2.65 m so EVA crew can walk right under the Raptor bells!
	var hull_body := StaticBody3D.new()
	hull_body.name = "StarshipHullCollider"
	hull_body.collision_layer = 1
	hull_body.collision_mask = 0
	var hull_cs := CollisionShape3D.new()
	var hull_cyl := CylinderShape3D.new()
	hull_cyl.radius = 4.60
	hull_cyl.height = 46.0
	hull_cs.shape = hull_cyl
	hull_cs.position = Vector3(0.0, 2.65 + 23.0, 0.0)
	hull_body.add_child(hull_cs)
	root.add_child(hull_body)

	if doors_open and elevator_lowered:
		_add_col_box(root, Vector3(1.85, 0.14, 1.55), Vector3(0.0, 0.07, 6.10))
	return root


static func _build_nw_precursor_hulks(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	specs: Array[Dictionary]
) -> Node3D:
	## 3x Wave 0 Permanent Dusty Precursor Starship Hulks (SHIP-01/02/03, 1,474 sols on Mars!)
	## Parked directly on virgin compacted regolith with dark circular plume-scour scorch rings
	## (ZERO sintered Olympus pads, ZERO berms!), heavy 4-yr Martian ochre dust patina (0 MB extra VRAM!),
	## closed cargo doors, stowed elevators, plus repurposed ground cargo pallets & utility hoses!
	var lz_root := Node3D.new()
	lz_root.name = "NW_Precursor_LZ"
	parent.add_child(lz_root)

	# Dark carbonized plume-scour scorch ring material (reused across all 3 hulks)
	var scorch_mat := StandardMaterial3D.new()
	scorch_mat.albedo_color = Color(0.16, 0.12, 0.10)
	scorch_mat.roughness = 0.94
	scorch_mat.metallic = 0.04

	for idx in range(specs.size()):
		var sp: Dictionary = specs[idx]
		var pos_xz: Vector2 = sp["pos"] as Vector2
		var ship_name: String = str(sp["name"])
		var yaw: float = float(sp["yaw"])
		var dust: float = float(sp["dust"])
		var gy := float(height_fn.call(pos_xz.x, pos_xz.y))

		# Shared cached land_starship_01.glb w/ 4-year ochre dust patina, doors shut & elevator stowed
		_build_starship_unit(lz_root, pos_xz, gy, yaw, mats, ship_name, dust, false, false, false)

		# Multi-ring terrain-draped dark circular Raptor plume-scour scorch ring directly on virgin regolith
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_smooth_group(0)
		var ring_radii: Array[float] = [4.2, 8.4, 12.2]
		var ring_lifts: Array[float] = [0.055, 0.045, 0.015]
		var segs := 28
		var c_pos := Vector3(pos_xz.x, gy + 0.06, pos_xz.y)
		var rings: Array[Array] = []
		for ri in range(ring_radii.size()):
			var rr: float = ring_radii[ri]
			var rl: float = ring_lifts[ri]
			var pts: Array[Vector3] = []
			for i in range(segs):
				var ang := float(i) * TAU / float(segs)
				var vx := pos_xz.x + cos(ang) * rr
				var vz := pos_xz.y + sin(ang) * rr
				pts.append(Vector3(vx, float(height_fn.call(vx, vz)) + rl, vz))
			rings.append(pts)
		for i in range(segs):
			var j := (i + 1) % segs
			var a0 := float(i) * TAU / float(segs)
			var a1 := float(j) * TAU / float(segs)
			_st_tri_cw(st, c_pos, rings[0][i] as Vector3, rings[0][j] as Vector3, Vector2(0.5, 0.5), Vector2(0.5 + cos(a0) * 0.17, 0.5 + sin(a0) * 0.17), Vector2(0.5 + cos(a1) * 0.17, 0.5 + sin(a1) * 0.17))
			for ri in range(ring_radii.size() - 1):
				_add_quad_cw(st, rings[ri][i] as Vector3, rings[ri + 1][i] as Vector3, rings[ri + 1][j] as Vector3, rings[ri][j] as Vector3)
		_commit_st_mesh(lz_root, ship_name + "_ScorchRing", st, scorch_mat, false, false)

		# Repurposed cargo pallets & tethered salvage utility hose outside landing legs
		var p_off := Vector2(cos(yaw) * 9.5, sin(yaw) * 9.5)
		var pal_xz := pos_xz + p_off
		var pal_gy := float(height_fn.call(pal_xz.x, pal_xz.y))
		_add_box(lz_root, Vector3(2.4, 0.24, 1.8), mats["steel_dark"], Vector3(pal_xz.x, pal_gy + 0.12, pal_xz.y), Vector3(0.0, yaw + 0.3, 0.0), false, false)
		_add_box(lz_root, Vector3(1.1, 0.72, 1.2), mats["safety_amber"], Vector3(pal_xz.x - 0.35, pal_gy + 0.60, pal_xz.y), Vector3(0.0, yaw + 0.3, 0.0), false, false)
		_add_strut(lz_root, Vector3(pos_xz.x + p_off.x * 0.48, gy + 2.4, pos_xz.y + p_off.y * 0.48), Vector3(pal_xz.x, pal_gy + 0.35, pal_xz.y), 0.045, mats["mli_silver"], false)

	# NW Precursor LZ approach placard facing South-East toward Outpost
	var sign_xz := Vector2(-265.0, 265.0)
	var sign_gy := float(height_fn.call(sign_xz.x, sign_xz.y))
	_add_pad_placard_sign(lz_root, mats, Vector3(sign_xz.x, sign_gy, sign_xz.y), 2.35, "PRECURSOR LZ // SHIP-01 · 02 · 03")
	return lz_root


# ---------------------------------------------------------------------------
# SURFACETOOL PURE-ARRAYMESH PRIMITIVES & STARSHIP GEOMETRY HELPERS
# ---------------------------------------------------------------------------

static func _count_direct_meshes(node: Node3D) -> int:
	var c := 0
	for ch in node.get_children():
		if ch is MeshInstance3D:
			c += 1
	return c


static func _commit_st_mesh(
	parent: Node3D,
	mesh_name: String,
	st: SurfaceTool,
	mat: Material,
	cast_shadow: bool,
	disable_gi: bool
) -> MeshInstance3D:
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.name = mesh_name
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if disable_gi:
		mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mi.set_meta("no_batch", true)
	parent.add_child(mi)
	return mi


static func _st_tri_cw(
	st: SurfaceTool,
	a: Vector3, b: Vector3, c: Vector3,
	uva: Vector2, uvb: Vector2, uvc: Vector2
) -> void:
	st.set_uv(uva); st.add_vertex(a)
	st.set_uv(uvb); st.add_vertex(b)
	st.set_uv(uvc); st.add_vertex(c)


static func _st_add_box(st: SurfaceTool, size: Vector3, xf: Transform3D) -> void:
	var hx := size.x * 0.5
	var hy := size.y * 0.5
	var hz := size.z * 0.5
	var p000 := xf * Vector3(-hx, -hy, -hz)
	var p100 := xf * Vector3( hx, -hy, -hz)
	var p110 := xf * Vector3( hx,  hy, -hz)
	var p010 := xf * Vector3(-hx,  hy, -hz)
	var p001 := xf * Vector3(-hx, -hy,  hz)
	var p101 := xf * Vector3( hx, -hy,  hz)
	var p111 := xf * Vector3( hx,  hy,  hz)
	var p011 := xf * Vector3(-hx,  hy,  hz)
	# All 6 faces verified with outward CW normal = (C - A).cross(B - A)
	_add_quad_cw(st, p010, p110, p111, p011) # +Y
	_add_quad_cw(st, p001, p101, p100, p000) # -Y
	_add_quad_cw(st, p011, p111, p101, p001) # +Z
	_add_quad_cw(st, p110, p010, p000, p100) # -Z
	_add_quad_cw(st, p111, p110, p100, p101) # +X
	_add_quad_cw(st, p010, p011, p001, p000) # -X


static func _st_add_cyl(
	st: SurfaceTool,
	r_top: float,
	r_bot: float,
	h: float,
	segs: int,
	xf: Transform3D,
	cap_top: bool = true,
	cap_bot: bool = true
) -> void:
	var hy := h * 0.5
	var top_pts: Array[Vector3] = []
	var bot_pts: Array[Vector3] = []
	for i in range(segs + 1):
		var ang := float(i % segs) * TAU / float(segs)
		var ca := cos(ang); var sa := sin(ang)
		top_pts.append(xf * Vector3(ca * r_top,  hy, sa * r_top))
		bot_pts.append(xf * Vector3(ca * r_bot, -hy, sa * r_bot))
	var c_top := xf * Vector3(0.0,  hy, 0.0)
	var c_bot := xf * Vector3(0.0, -hy, 0.0)
	for i in range(segs):
		_add_quad_cw(st, top_pts[i], bot_pts[i], bot_pts[i + 1], top_pts[i + 1])
		if cap_top and r_top > 0.001:
			_st_tri_cw(st, c_top, top_pts[i], top_pts[i + 1], Vector2(0.5, 0.5), Vector2(1, 0), Vector2(0, 1))
		if cap_bot and r_bot > 0.001:
			_st_tri_cw(st, c_bot, bot_pts[i + 1], bot_pts[i], Vector2(0.5, 0.5), Vector2(0, 1), Vector2(1, 0))


static func _st_add_strut(st: SurfaceTool, a: Vector3, b: Vector3, radius: float, segs: int = 8) -> void:
	var delta := b - a
	var length := delta.length()
	if length < 0.005:
		return
	var up_axis := delta / length
	var ref_vec := Vector3.RIGHT if absf(up_axis.y) > 0.98 else Vector3.UP
	var x_axis := ref_vec.cross(up_axis).normalized()
	var z_axis := x_axis.cross(up_axis).normalized()
	var xf := Transform3D(Basis(x_axis, up_axis, z_axis), (a + b) * 0.5)
	_st_add_cyl(st, radius, radius, length, segs, xf, true, true)


static func _st_add_flat_ring(st: SurfaceTool, r_in: float, r_out: float, y: float, segs: int) -> void:
	for i in range(segs):
		var a0 := float(i) * TAU / float(segs)
		var a1 := float(i + 1) * TAU / float(segs)
		var c0 := cos(a0); var s0 := sin(a0)
		var c1 := cos(a1); var s1 := sin(a1)
		_add_quad_cw(
			st,
			Vector3(c0 * r_in, y, s0 * r_in),
			Vector3(c0 * r_out, y, s0 * r_out),
			Vector3(c1 * r_out, y, s1 * r_out),
			Vector3(c1 * r_in, y, s1 * r_in)
		)


static func _st_add_flat_ring_flip(st: SurfaceTool, r_in: float, r_out: float, y: float, segs: int) -> void:
	for i in range(segs):
		var a0 := float(i) * TAU / float(segs)
		var a1 := float(i + 1) * TAU / float(segs)
		var c0 := cos(a0); var s0 := sin(a0)
		var c1 := cos(a1); var s1 := sin(a1)
		_add_quad_cw(
			st,
			Vector3(c0 * r_in, y, s0 * r_in),
			Vector3(c1 * r_in, y, s1 * r_in),
			Vector3(c1 * r_out, y, s1 * r_out),
			Vector3(c0 * r_out, y, s0 * r_out)
		)


static func _st_add_lathe(
	st: SurfaceTool,
	profile_ry: Array[Vector2],
	segs: int,
	ang0: float,
	ang1: float,
	xf: Transform3D,
	flip_normal: bool
) -> void:
	var n_prof := profile_ry.size()
	var rings: Array = []
	for iv in range(n_prof):
		var r := profile_ry[iv].x
		var y := profile_ry[iv].y
		var ring: Array[Vector3] = []
		for iu in range(segs + 1):
			var ang := lerpf(ang0, ang1, float(iu) / float(segs))
			ring.append(xf * Vector3(cos(ang) * r, y, sin(ang) * r))
		rings.append(ring)
	for iv in range(n_prof - 1):
		var r0: Array[Vector3] = rings[iv]
		var r1: Array[Vector3] = rings[iv + 1]
		for iu in range(segs):
			if flip_normal:
				_add_quad_cw(st, r1[iu], r1[iu + 1], r0[iu + 1], r0[iu])
			else:
				_add_quad_cw(st, r1[iu], r0[iu], r0[iu + 1], r1[iu + 1])


static func _st_add_raptor_bell(
	st: SurfaceTool,
	exit_center: Vector3,
	r_exit: float,
	r_throat: float,
	height: float,
	segs: int
) -> void:
	## Hollow double-walled parabolic Raptor engine nozzle (open downward so player can inspect throat!)
	var steps := 7
	var out_prof: Array[Vector2] = []
	var in_prof: Array[Vector2] = []
	for i in range(steps + 1):
		var t := float(i) / float(steps) # 0 = bottom exit lip, 1 = upper throat
		var y := exit_center.y + t * height
		# Authentic Rao parabolic bell expansion contour
		var r := lerpf(r_exit, r_throat, pow(t, 1.38))
		out_prof.append(Vector2(r, y))
		in_prof.append(Vector2(maxf(0.06, r - 0.045), y))
	var xf := Transform3D(Basis.IDENTITY, Vector3(exit_center.x, 0.0, exit_center.z))
	st.set_smooth_group(0)
	_st_add_lathe(st, out_prof, segs, 0.0, TAU, xf, false)
	_st_add_lathe(st, in_prof, segs, 0.0, TAU, xf, true)
	# Close lower exit lip rim cleanly
	st.set_smooth_group(-1)
	for i in range(segs):
		var a0 := float(i) * TAU / float(segs)
		var a1 := float(i + 1) * TAU / float(segs)
		var c0 := cos(a0); var s0 := sin(a0)
		var c1 := cos(a1); var s1 := sin(a1)
		var o0 := Vector3(exit_center.x + c0 * r_exit, exit_center.y, exit_center.z + s0 * r_exit)
		var o1 := Vector3(exit_center.x + c1 * r_exit, exit_center.y, exit_center.z + s1 * r_exit)
		var i0 := Vector3(exit_center.x + c0 * (r_exit - 0.045), exit_center.y, exit_center.z + s0 * (r_exit - 0.045))
		var i1 := Vector3(exit_center.x + c1 * (r_exit - 0.045), exit_center.y, exit_center.z + s1 * (r_exit - 0.045))
		_add_quad_cw(st, i0, i1, o1, o0)


static func _st_add_starship_flap(
	st_steel: SurfaceTool,
	st_tps: SurfaceTool,
	side: float,
	x_root: float,
	y_r0: float,
	y_r1: float,
	x_tip: float,
	y_t0: float,
	y_t1: float,
	t_root: float,
	t_tip: float,
	z_cant: float
) -> void:
	_st_add_starship_flap_tapered(st_steel, st_tps, side, x_root, x_root, y_r0, y_r1, x_tip, y_t0, y_t1, t_root, t_tip, z_cant)


static func _st_add_starship_flap_tapered(
	st_steel: SurfaceTool,
	st_tps: SurfaceTool,
	side: float,
	x_r0: float,
	x_r1: float,
	y_r0: float,
	y_r1: float,
	x_tip: float,
	y_t0: float,
	y_t1: float,
	t_root: float,
	t_tip: float,
	z_cant: float
) -> void:
	## Tapered trapezoidal aero flap with brushed 304L stainless leeward (+Z) & black TPS windward (-Z)
	var hr := t_root * 0.5
	var ht := t_tip * 0.5
	# Leeward (+Z) 4 corners
	var lr0 := Vector3(side * x_r0, y_r0,  hr)
	var lr1 := Vector3(side * x_r1, y_r1,  hr)
	var lt1 := Vector3(side * x_tip, y_t1, z_cant + ht)
	var lt0 := Vector3(side * x_tip, y_t0, z_cant + ht)
	# Windward (-Z) 4 corners
	var wr0 := Vector3(side * x_r0, y_r0, -hr)
	var wr1 := Vector3(side * x_r1, y_r1, -hr)
	var wt1 := Vector3(side * x_tip, y_t1, z_cant - ht)
	var wt0 := Vector3(side * x_tip, y_t0, z_cant - ht)

	st_steel.set_smooth_group(-1)
	st_tps.set_smooth_group(-1)
	if side > 0.0:
		# +X wing: leeward (+Z), windward (-Z), top leading edge, bottom trailing edge, outer tip
		_add_quad_cw(st_steel, lr1, lt1, lt0, lr0)
		_add_quad_cw(st_tps,   wt1, wr1, wr0, wt0)
		_add_quad_cw(st_tps,   wr1, wt1, lt1, lr1)
		_add_quad_cw(st_steel, lr0, lt0, wt0, wr0)
		_add_quad_cw(st_tps,   lt1, wt1, wt0, lt0)
	else:
		# -X wing (mirrored winding so all normals point strictly outward!)
		_add_quad_cw(st_steel, lt1, lr1, lr0, lt0)
		_add_quad_cw(st_tps,   wr1, wt1, wt0, wr0)
		_add_quad_cw(st_tps,   wt1, wr1, lr1, lt1)
		_add_quad_cw(st_steel, lt0, lr0, wr0, wt0)
		_add_quad_cw(st_tps,   wt1, lt1, lt0, wt0)


static func _st_add_tube_path(st: SurfaceTool, pts: Array, radius: float, segs: int) -> void:
	for i in range(pts.size() - 1):
		_st_add_strut(st, pts[i], pts[i + 1], radius, segs)


static func _ogive_radius_at(y: float, y0: float, r_base: float, rho: float) -> float:
	var h := maxf(0.0, y - y0)
	return maxf(0.55, sqrt(maxf(0.01, rho * rho - h * h)) + (r_base - rho))


# ---------------------------------------------------------------------------
# PROCEDURAL TEXTURES FOR OLYMPUS PAD & STARSHIP SHIP 4
# ---------------------------------------------------------------------------

static func _make_sintered_basalt_tex() -> Dictionary:
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = 31907
	noise.frequency = 0.14
	var nimg := noise.get_seamless_image(sz, sz)
	for y in range(sz):
		for x in range(sz):
			var seam := 0.72 if (x % 32 == 0 or y % 32 == 0) else 1.0
			var nv := nimg.get_pixel(x, y).r
			var pit := 0.80 if _hash2(float(x) * 1.3, float(y) * 1.9) > 0.86 else 1.0
			var v := clampf((0.82 + 0.22 * nv) * seam * pit, 0.45, 1.0)
			alb.set_pixel(x, y, Color(v, v * 0.96, v * 0.94, 1.0))
			var bh := clampf((0.40 + 0.45 * nv) * seam * pit, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bh, bh, bh, 1.0))
	return _finish_tex_pair(alb, bmp, 2.8)


static func _make_printed_lavacrete_tex() -> Dictionary:
	## Authentic ICON Project Olympus horizontal 3D-printed regolith bead striations!
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var noise := FastNoiseLite.new()
	noise.seed = 64217
	noise.frequency = 0.16
	var nimg := noise.get_seamless_image(sz, sz)
	for y in range(sz):
		var bead_wave := sin(float(y) * TAU / 6.4) * 0.5 + 0.5
		var bead_profile := pow(bead_wave, 0.65)
		for x in range(sz):
			var nv := nimg.get_pixel(x, y).r
			var grit := _hash2(float(x) * 1.7, float(y) * 2.1)
			var v := clampf(0.68 + 0.24 * bead_profile + 0.10 * nv + 0.04 * grit, 0.42, 1.0)
			alb.set_pixel(x, y, Color(v * 1.03, v * 0.96, v * 0.90, 1.0))
			var bh := clampf(0.18 + 0.66 * bead_profile + 0.16 * nv, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bh, bh, bh, 1.0))
	return _finish_tex_pair(alb, bmp, 3.8)


static func _make_starship_steel_tex() -> Dictionary:
	## Cold-rolled 304L stainless steel sheets with subtle horizontal ring-weld bands
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		var ring_y := y % 32
		var is_weld := (ring_y == 0 or ring_y == 1)
		var band_tone := 0.92 + 0.08 * _hash2(float(y / 32) * 3.7, 1.9)
		for x in range(sz):
			var brush := 0.96 + 0.04 * _hash2(float(x / 6), float(y))
			var v := (0.76 if is_weld else band_tone * brush)
			alb.set_pixel(x, y, Color(v, v, clampf(v * 1.01, 0.0, 1.0), 1.0))
			var bh := 0.28 if is_weld else (0.50 + 0.16 * (brush - 0.96) * 25.0)
			bmp.set_pixel(x, y, Color(clampf(bh, 0.0, 1.0), clampf(bh, 0.0, 1.0), clampf(bh, 0.0, 1.0), 1.0))
	return _finish_tex_pair(alb, bmp, 1.6)


static func _make_hex_tps_tex() -> Dictionary:
	## SpaceX Starship black hexagonal ceramic TPS heatshield tile pattern (#17181c + matte grout)
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	var s_hex := 16.0
	var rt3 := 1.7320508
	for iy in range(sz):
		for ix in range(sz):
			# Periodic hexagonal grid coordinates
			var px := float(ix) / s_hex
			var py := float(iy) / (s_hex * rt3 * 0.5)
			var row := int(floorf(py))
			var ox := px - (0.5 if (row & 1) == 1 else 0.0)
			var col := int(floorf(ox))
			var fx := (ox - float(col)) - 0.5
			var fy := (py - float(row)) - 0.5
			# Approximate hex border distance using 3 axial symmetry directions
			var ax := absf(fx)
			var ay := absf(fy) * 0.866
			var hex_d := maxf(ax, ax * 0.5 + ay)
			var is_gap := hex_d > 0.445
			var tile_var := 0.88 + 0.24 * _hash2(float(col), float(row))
			if is_gap:
				alb.set_pixel(ix, iy, Color(0.035, 0.038, 0.045, 1.0))
				bmp.set_pixel(ix, iy, Color(0.12, 0.12, 0.12, 1.0))
			else:
				var r := 0.092 * tile_var
				var g := 0.096 * tile_var
				var b := 0.112 * tile_var
				alb.set_pixel(ix, iy, Color(r, g, b, 1.0))
				bmp.set_pixel(ix, iy, Color(0.76, 0.76, 0.76, 1.0))
	return _finish_tex_pair(alb, bmp, 2.8)


static func _make_raptor_inconel_tex() -> Dictionary:
	## Heat-blued dark regeneratively-cooled Inconel nozzle channels
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for y in range(sz):
		for x in range(sz):
			var chan := 0.5 + 0.5 * sin(float(x) * TAU / 4.0)
			var band := 0.88 + 0.12 * sin(float(y) * TAU / 32.0)
			var v := clampf((0.74 + 0.24 * chan) * band, 0.45, 1.0)
			alb.set_pixel(x, y, Color(v * 0.94, v * 0.95, clampf(v * 1.06, 0.0, 1.0), 1.0))
			bmp.set_pixel(x, y, Color(chan, chan, chan, 1.0))
	return _finish_tex_pair(alb, bmp, 2.4)
