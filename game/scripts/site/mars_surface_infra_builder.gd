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

	# 5. Sabatier ISRU Propellant & Cryogenic Tank Farm (Option A4 Pad-Side Depot: +100, +310)
	# Relocated 281 m from H6 (meets 20%-TNT NASA-STD-8719.12 IBD) & 81 m West of Olympus Pad,
	# with 3 m East blast berm, 26 m² process radiator, Micro-Rodwell (+90, +316), 80 m cryo manifold & HVDC feeder!
	var pad_pos := Vector2(180.0, 300.0)
	var isru_pos := Vector2(100.0, 310.0)
	var micro_rod_pos := Vector2(90.0, 316.0)
	_build_sabatier_isru_plant(root, height_fn, mats, isru_pos, pad_pos, micro_rod_pos)
	facilities["Sabatier_ISRU_Plant"] = Vector3(isru_pos.x, float(height_fn.call(isru_pos.x, isru_pos.y)), isru_pos.y)
	facilities["PadSide_Micro_Rodwell"] = Vector3(micro_rod_pos.x, float(height_fn.call(micro_rod_pos.x, micro_rod_pos.y)), micro_rod_pos.y)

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

	var gantry_pos := Vector2(-49.0, 16.5)
	_build_stowed_printer_gantry(root, height_fn, mats, gantry_pos, 0.06)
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

	# 9. ICON Project Olympus Sintered-Regolith Landing Pad & SpaceX Starship (Ship 4)
	# Locked landmark coordinates: (x = 180.0, z = 300.0) (~350 m from H2, straight out H2 airlock)
	var olympus_info := _build_olympus_pad_and_starship(root, height_fn, mats, pad_pos)
	var pad_gy: float = float(olympus_info["pad_y"])
	facilities["Olympus_Landing_Pad"] = Vector3(pad_pos.x, pad_gy, pad_pos.y)
	facilities["Starship_Ship4"] = Vector3(pad_pos.x, pad_gy + 0.14, pad_pos.y)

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
				or child.name == "Starship_Ship4"
				or child.name == "MarsTrailheadSignpost"
				or child.name == "Autonomous_Regolith_Excavator"
				or child.name == "Wave2ConstructionSite"
				or child.name == "Hab1CrewRoutines"
			):
				# Already pre-batched, GLB-backed, or dynamic animated controllers!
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
		"olympus_pad": olympus_info["pad_root"],
		"starship": olympus_info["ship_root"],
		"wave2_controller": wave2_ctrl,
		"hab1_crew_routines": h1_crew,
		"olympus_draw_calls": int(olympus_info["draw_calls"]),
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

		# b. Recessed reactor pit liner collar + stainless 316L reactor vessel head + B4C/W biological shield
		_add_cyl(unit, 1.62, 1.62, 0.36, mats["steel_dark"], Vector3(0.0, 0.08, 0.0), Vector3.ZERO, true, 24)
		_add_cyl(unit, 1.44, 1.44, 0.14, mats["carbon_dark"], Vector3(0.0, 0.22, 0.0), Vector3.ZERO, false, 20)
		# Stainless reactor pressure vessel head & bolted flange collar
		_add_cyl(unit, 0.72, 0.78, 1.35, mats["stainless"], Vector3(0.0, 0.72, 0.0), Vector3.ZERO, true, 20)
		_add_cyl(unit, 0.96, 0.96, 0.28, mats["steel_dark"], Vector3(0.0, 1.48, 0.0), Vector3.ZERO, true, 20)
		_add_cyl(unit, 0.88, 0.88, 0.12, mats["alu_truss"], Vector3(0.0, 1.66, 0.0), Vector3.ZERO, true, 20)
		# Circumferential flange bolt bosses around shield collar
		for bi in range(10):
			var bang := float(bi) * TAU / 10.0
			_add_cyl(unit, 0.045, 0.045, 0.16, mats["stainless"], Vector3(cos(bang) * 0.84, 1.64, sin(bang) * 0.84), Vector3.ZERO, false, 8)

		# c. 5.0 m Vertical Stirling / Brayton Power-Conversion Mast (y = 1.65 .. 6.20 m)
		_add_cyl(unit, 0.42, 0.50, 4.45, mats["alu_truss"], Vector3(0.0, 3.92, 0.0), Vector3.ZERO, true, 18)
		# Structural stiffener ribs along mast (sub-11cm detail at 147 m -> shadow off)
		for ry: float in [2.35, 3.45, 4.55, 5.55]:
			_add_cyl(unit, 0.54, 0.54, 0.11, mats["steel_dark"], Vector3(0.0, ry, 0.0), Vector3.ZERO, false, 18)
		# 4 opposing Free-Piston Stirling Engine (FPSE) alternator pods mid-mast
		for si in range(4):
			var sang := float(si) * PI * 0.5 + PI * 0.25
			var pod_dir := Vector3(cos(sang), 0.0, sin(sang))
			_add_cyl(
				unit, 0.22, 0.22, 0.92, mats["stainless"],
				Vector3(pod_dir.x * 0.64, 3.10, pod_dir.z * 0.64),
				Vector3(0.0, -sang, PI * 0.5), true, 14
			)
			_add_cyl(
				unit, 0.26, 0.26, 0.16, mats["steel_dark"],
				Vector3(pod_dir.x * 1.06, 3.10, pod_dir.z * 1.06),
				Vector3(0.0, -sang, PI * 0.5), false, 12
			)
		# Twin vertical coolant riser pipes up the mast to radiator hub (7.5cm detail at 147 m -> shadow off)
		for side: float in [-1.0, 1.0]:
			_add_cyl(unit, 0.075, 0.075, 3.85, mats["stainless"], Vector3(0.0, 4.15, side * 0.56), Vector3.ZERO, false, 10)

		# 4 Diagonal anodized aluminum structural guy-struts anchored to concrete pads on the berm crest
		for gi in range(4):
			var gang := float(gi) * PI * 0.5 + PI * 0.25
			var p_top := Vector3(cos(gang) * 0.46, 5.25, sin(gang) * 0.46)
			var p_berm := Vector3(cos(gang) * 3.35, 2.55, sin(gang) * 3.35)
			_add_strut(unit, p_top, p_berm, 0.055, mats["alu_truss"], false)
			_add_box(unit, Vector3(0.46, 0.24, 0.46), mats["steel_dark"], p_berm + Vector3(0.0, -0.06, 0.0), Vector3.ZERO, false, false)

		# d. Iconic 7.5 m-diameter Folding Conical Umbrella Heat-Rejection Radiator
		# Matte-white Z-93 / Silver-Teflon coating (NO fake sci-fi nuclear glow!)
		var hub_y := 6.18
		_add_cyl(unit, 0.72, 0.64, 0.46, mats["alu_truss"], Vector3(0.0, hub_y, 0.0), Vector3.ZERO, true, 20)
		_add_cyl(unit, 0.36, 0.68, 0.32, mats["z93_white"], Vector3(0.0, hub_y + 0.36, 0.0), Vector3.ZERO, true, 16)

		var umbrella_mesh := _make_fsp_umbrella_mesh(0.68, 3.75, 16, deg_to_rad(15.0), 0.055)
		_add_custom_mesh(unit, umbrella_mesh, mats["z93_white"], Vector3(0.0, hub_y + 0.08, 0.0), Vector3.ZERO, true)

		# Dark carbon-composite radial edge spars + underside deployment bracing struts (16 petals)
		var outer_r := 3.75
		var inner_r := 0.68
		var cone_rise := (outer_r - inner_r) * tan(deg_to_rad(15.0))
		for pi in range(16):
			var ang := float(pi) * TAU / 16.0
			var ca := cos(ang)
			var sa := sin(ang)
			var spar_a := Vector3(ca * inner_r, hub_y + 0.04, sa * inner_r)
			var spar_b := Vector3(ca * outer_r, hub_y + 0.04 + cone_rise, sa * outer_r)
			_add_strut(unit, spar_a, spar_b, 0.026, mats["carbon_dark"], false)
			# Every second rib gets a heavy diagonal brace down to the conversion mast collar
			if pi % 2 == 0:
				var brace_mid := spar_a.lerp(spar_b, 0.66) + Vector3(0.0, -0.05, 0.0)
				var mast_anchor := Vector3(ca * 0.48, 4.95, sa * 0.48)
				_add_strut(unit, mast_anchor, brace_mid, 0.032, mats["alu_truss"], false)

		# Solid central mast collision box
		_add_col_box(unit, Vector3(1.5, 6.6, 1.5), Vector3(0.0, 3.3, 0.0))

		# e. PMAD / 500 V DC Transformer Skid seated cleanly outside East-SE side of berm
		var pmad_wx := p.x + 6.8
		var pmad_wz := p.y + 1.6
		var pmad_gy := float(height_fn.call(pmad_wx, pmad_wz))
		var pmad_ly := pmad_gy - gy
		var pmad_pos := Vector3(6.8, pmad_ly, 1.6)
		_add_box(unit, Vector3(2.4, 0.65, 1.65), mats["steel_dark"], pmad_pos + Vector3(0.0, -0.22, 0.0), Vector3.ZERO, false, false)
		_add_box(unit, Vector3(2.2, 1.32, 1.42), mats["alu_truss"], pmad_pos + Vector3(0.0, 0.76, 0.0), Vector3.ZERO, true, true)
		_add_box(unit, Vector3(2.26, 0.14, 1.48), mats["steel_dark"], pmad_pos + Vector3(0.0, 1.46, 0.0), Vector3.ZERO, false, true)
		# Cooling fins on north/south faces + HVDC bushings on east face
		for fi in range(6):
			var fx := -0.82 + float(fi) * 0.33
			_add_box(unit, Vector3(0.04, 0.96, 1.54), mats["z93_white"], pmad_pos + Vector3(fx, 0.76, 0.0), Vector3.ZERO, false, false)
		for bz: float in [-0.28, 0.28]:
			_add_cyl(unit, 0.06, 0.08, 0.30, mats["copper_bus"], pmad_pos + Vector3(1.18, 0.98, bz), Vector3(0.0, 0.0, PI * 0.5), false, 10)
		# Telemetry status LEDs (subtle, non-shadow-casting)
		_add_box(unit, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], pmad_pos + Vector3(1.11, 1.18, -0.45), Vector3.ZERO, false, false)
		_add_box(unit, Vector3(0.04, 0.06, 0.06), mats["emissive_amber"], pmad_pos + Vector3(1.11, 1.18, -0.34), Vector3.ZERO, false, false)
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
	var root := Node3D.new()
	root.name = "Ice_Rodwell_Drill_Rig"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	var min_y := _sample_min_height(height_fn, pos_xz.x, pos_xz.y, 2.8)
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	var leg_drop := maxf(0.45, (gy - min_y) + 0.35)

	# Heavy steel skid deck + 4 hydraulic leveling outrigger jack legs
	_add_box(root, Vector3(4.3, 0.28, 3.2), mats["steel_dark"], Vector3(0.0, 0.34, 0.0), Vector3.ZERO, true, true)
	for sx: float in [-1.95, 1.95]:
		for sz: float in [-1.45, 1.45]:
			_add_cyl(root, 0.085, 0.085, 0.60 + leg_drop, mats["safety_amber"], Vector3(sx, 0.30 - (0.60 + leg_drop) * 0.5, sz), Vector3.ZERO, true, 10)
			_add_box(root, Vector3(0.48, 0.16, 0.48), mats["steel_dark"], Vector3(sx, -leg_drop + 0.08, sz), Vector3.ZERO, false, false)

	# 5.8 m Vertical Open-Lattice Drill Derrick (west side of skid, local x = -0.95)
	var dx := -0.95
	var bot_half := 0.72
	var top_half := 0.34
	var derrick_h := 5.80
	var corners: Array[Vector2] = [
		Vector2(-1.0, -1.0), Vector2(1.0, -1.0), Vector2(1.0, 1.0), Vector2(-1.0, 1.0)
	]
	for ci in range(4):
		var c := corners[ci]
		var p0 := Vector3(dx + c.x * bot_half, 0.48, c.y * bot_half)
		var p1 := Vector3(dx + c.x * top_half, derrick_h, c.y * top_half)
		_add_strut(root, p0, p1, 0.055, mats["alu_truss"], true)
	# Horizontal tiers & X-bracing up the derrick
	var n_bays := 5
	for bi in range(n_bays):
		var t0 := float(bi) / float(n_bays)
		var t1 := float(bi + 1) / float(n_bays)
		var y0 := lerpf(0.48, derrick_h, t0)
		var y1 := lerpf(0.48, derrick_h, t1)
		var h0 := lerpf(bot_half, top_half, t0)
		var h1 := lerpf(bot_half, top_half, t1)
		for ci in range(4):
			var ca := corners[ci]
			var cb := corners[(ci + 1) % 4]
			var a0 := Vector3(dx + ca.x * h0, y0, ca.y * h0)
			var b0 := Vector3(dx + cb.x * h0, y0, cb.y * h0)
			var a1 := Vector3(dx + ca.x * h1, y1, ca.y * h1)
			var b1 := Vector3(dx + cb.x * h1, y1, cb.y * h1)
			_add_strut(root, a1, b1, 0.032, mats["alu_truss"], false)
			_add_strut(root, a0, b1, 0.024, mats["steel_dark"], false)
	# Crown block sheave & amber obstruction beacon at 5.95 m
	_add_box(root, Vector3(0.84, 0.26, 0.84), mats["safety_amber"], Vector3(dx, derrick_h + 0.10, 0.0), Vector3.ZERO, false, true)
	_add_cyl(root, 0.22, 0.22, 0.16, mats["steel_dark"], Vector3(dx, derrick_h + 0.32, 0.0), Vector3(PI * 0.5, 0.0, 0.0), false, 12)
	_add_cyl(root, 0.075, 0.075, 0.12, mats["emissive_amber"], Vector3(dx, derrick_h + 0.56, 0.0), Vector3.ZERO, false, 10)

	# Rotary Auger / Thermal-Lance Casing Head & Borehole Collar sunk into regolith
	_add_cyl(root, 0.34, 0.42, 0.55 + leg_drop, mats["steel_dark"], Vector3(dx, 0.22 - leg_drop * 0.5, 0.0), Vector3.ZERO, true, 16)
	_add_cyl(root, 0.18, 0.18, 0.42, mats["safety_amber"], Vector3(dx, 0.62, 0.0), Vector3.ZERO, true, 14)
	# Stainless thermal drill stem + rotary top-drive motor carriage
	_add_cyl(root, 0.075, 0.075, 4.95, mats["stainless"], Vector3(dx, 3.05, 0.0), Vector3.ZERO, true, 12)
	_add_box(root, Vector3(0.68, 0.62, 0.64), mats["safety_amber"], Vector3(dx, 3.65, 0.0), Vector3.ZERO, false, true)
	_add_cyl(root, 0.16, 0.16, 0.54, mats["steel_dark"], Vector3(dx + 0.42, 3.65, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_add_col_box(root, Vector3(1.6, 5.8, 1.6), Vector3(dx, 2.9, 0.0))

	# 1,500 L Insulated Meltwater Buffer Tank (1.25 m dia x 1.70 m vertical silver-MLI drum)
	var tx := 1.20
	var tz := -0.45
	_add_cyl(root, 0.62, 0.62, 1.62, mats["mli_silver"], Vector3(tx, 1.48, tz), Vector3.ZERO, true, 20)
	_add_sphere(root, 0.62, mats["mli_silver"], Vector3(tx, 2.28, tz), Vector3(1.0, 0.42, 1.0), true, 18, 10)
	_add_cyl(root, 0.65, 0.65, 0.10, mats["alu_truss"], Vector3(tx, 0.72, tz), Vector3.ZERO, false, 18)
	_add_cyl(root, 0.65, 0.65, 0.10, mats["alu_truss"], Vector3(tx, 2.24, tz), Vector3.ZERO, false, 18)
	_add_col_box(root, Vector3(1.3, 2.2, 1.3), Vector3(tx, 1.5, tz))

	# Glycol Heater / Pump Skid & Hose Reel (local SE quadrant)
	_add_box(root, Vector3(1.35, 1.08, 1.05), mats["alu_truss"], Vector3(1.15, 1.02, 0.88), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], Vector3(1.84, 1.35, 0.88), Vector3.ZERO, false, false)
	# Flexible hose reel drum
	_add_cyl(root, 0.36, 0.36, 0.44, mats["copper_bus"], Vector3(0.15, 0.96, 1.02), Vector3(PI * 0.5, 0.0, 0.0), true, 14)
	# Overhead process pipe from casing head to meltwater buffer tank
	_add_strut(root, Vector3(dx + 0.18, 1.65, 0.0), Vector3(tx - 0.55, 1.95, tz), 0.055, mats["stainless"], false)

	# Heat-Traced Insulated Meltwater Transfer Pipe running East to H1 West Utility Wall (-41.3, +4.0)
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
	pad_xz: Vector2,
	micro_rod_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "Sabatier_ISRU_Plant"
	var gy := float(height_fn.call(center_xz.x, center_xz.y))
	root.position = Vector3(center_xz.x, gy, center_xz.y)
	parent.add_child(root)

	# a. Open-Frame Modular Chemical Processing Skid (Sabatier + SOEC + CO2 Cryo-Freezer)
	var sk := Vector3(-4.2, 0.0, -2.5)
	var sk_gy := float(height_fn.call(center_xz.x + sk.x, center_xz.y + sk.z))
	sk.y = sk_gy - gy
	_add_box(root, Vector3(4.6, 0.55, 2.9), mats["steel_dark"], sk + Vector3(0.0, 0.06, 0.0), Vector3.ZERO, true, true)
	# Tubular open steel frame corners + top perimeter beams
	for sx: float in [-2.18, 2.18]:
		for sz: float in [-1.32, 1.32]:
			_add_cyl(root, 0.055, 0.055, 2.45, mats["steel_dark"], sk + Vector3(sx, 1.50, sz), Vector3.ZERO, true, 8)
	_add_box(root, Vector3(4.48, 0.10, 0.10), mats["steel_dark"], sk + Vector3(0.0, 2.70, -1.32), Vector3.ZERO, false, true)
	_add_box(root, Vector3(4.48, 0.10, 0.10), mats["steel_dark"], sk + Vector3(0.0, 2.70, 1.32), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.10, 0.10, 2.74), mats["steel_dark"], sk + Vector3(-2.18, 2.70, 0.0), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.10, 0.10, 2.74), mats["steel_dark"], sk + Vector3(2.18, 2.70, 0.0), Vector3.ZERO, false, true)

	# Twin vertical Sabatier & SOEC insulated reactor drums
	_add_cyl(root, 0.56, 0.56, 1.85, mats["stainless"], sk + Vector3(-1.25, 1.32, -0.35), Vector3.ZERO, true, 18)
	_add_sphere(root, 0.56, mats["stainless"], sk + Vector3(-1.25, 2.24, -0.35), Vector3(1.0, 0.45, 1.0), false, 14, 8)
	_add_cyl(root, 0.52, 0.52, 1.75, mats["mli_silver"], sk + Vector3(0.05, 1.28, -0.35), Vector3.ZERO, true, 18)
	_add_sphere(root, 0.52, mats["mli_silver"], sk + Vector3(0.05, 2.15, -0.35), Vector3(1.0, 0.45, 1.0), false, 14, 8)
	# CO2 Cryo-Freezer & Atmospheric Dust-Filter Intake Louver Cabinet
	_add_box(root, Vector3(1.35, 1.75, 1.65), mats["alu_truss"], sk + Vector3(1.35, 1.22, 0.0), Vector3.ZERO, false, true)
	for li in range(5):
		_add_box(root, Vector3(0.06, 0.12, 1.15), mats["steel_dark"], sk + Vector3(2.04, 0.72 + float(li) * 0.24, 0.0), Vector3.ZERO, false, false)
	# Multi-stage scroll compressor & SCADA control box
	_add_cyl(root, 0.30, 0.30, 1.15, mats["safety_amber"], sk + Vector3(-0.65, 0.85, 0.78), Vector3(0.0, 0.0, PI * 0.5), true, 12)
	_add_box(root, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], sk + Vector3(1.35, 1.92, 0.85), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.04, 0.06, 0.06), mats["emissive_amber"], sk + Vector3(1.52, 1.92, 0.85), Vector3.ZERO, false, false)
	# 3.8 m CO Exhaust Vent Stack
	_add_cyl(root, 0.11, 0.14, 3.65, mats["stainless"], sk + Vector3(-1.75, 2.20, 0.85), Vector3.ZERO, true, 12)
	_add_cyl(root, 0.18, 0.11, 0.22, mats["steel_dark"], sk + Vector3(-1.75, 4.08, 0.85), Vector3.ZERO, false, 12)
	_add_col_box(root, Vector3(4.6, 2.8, 2.9), sk + Vector3(0.0, 1.4, 0.0))

	# b. 2 x 2.6 m-Diameter Spherical Gold-MLI LOX Cryo Tanks on Tripod/Quad Legs
	var lox_offsets: Array[Vector2] = [Vector2(1.4, -3.4), Vector2(1.4, 0.6)]
	for li in range(lox_offsets.size()):
		var lo := lox_offsets[li]
		var l_gy := float(height_fn.call(center_xz.x + lo.x, center_xz.y + lo.y))
		var l_ly := l_gy - gy
		var sphere_c := Vector3(lo.x, l_ly + 2.15, lo.y)
		# Crinkled gold MLI cryo sphere (2.6 m diameter -> r = 1.30 m)
		_add_sphere(root, 1.30, mats["mli_gold"], sphere_c, Vector3.ONE, true, 24, 16)
		# White Z-93 equatorial sun-shield collar & structural ring
		_add_cyl(root, 1.34, 1.34, 0.22, mats["z93_white"], sphere_c, Vector3.ZERO, true, 24)
		# Polar cryogenic fill/vent domes
		_add_cyl(root, 0.24, 0.34, 0.32, mats["stainless"], sphere_c + Vector3(0.0, 1.34, 0.0), Vector3.ZERO, false, 14)
		_add_cyl(root, 0.28, 0.20, 0.35, mats["stainless"], sphere_c + Vector3(0.0, -1.32, 0.0), Vector3.ZERO, false, 14)
		# 4 angled tubular titanium legs + ground footing pads
		for leg_i in range(4):
			var ang := float(leg_i) * PI * 0.5 + PI * 0.25
			var top_p := sphere_c + Vector3(cos(ang) * 1.18, -0.35, sin(ang) * 1.18)
			var bot_p := Vector3(lo.x + cos(ang) * 1.52, l_ly - 0.35, lo.y + sin(ang) * 1.52)
			_add_strut(root, top_p, bot_p, 0.068, mats["alu_truss"], true)
			_add_box(root, Vector3(0.42, 0.22, 0.42), mats["steel_dark"], Vector3(bot_p.x, l_ly + 0.04, bot_p.z), Vector3.ZERO, false, false)
		_add_col_box(root, Vector3(2.8, 3.6, 2.8), Vector3(lo.x, l_ly + 1.8, lo.y))

	# c. 1 x 2.6 m dia x 4.2 m Cylindrical Silver-MLI LCH4 Tank on Cryo Saddles
	var ch4_xz := Vector2(-2.6, 3.6)
	var ch4_gy := float(height_fn.call(center_xz.x + ch4_xz.x, center_xz.y + ch4_xz.y))
	var ch4_ly := ch4_gy - gy
	var ch4_c := Vector3(ch4_xz.x, ch4_ly + 2.02, ch4_xz.y)
	# Barrel + twin hemispherical domes (2.6 m dia, 4.4 m overall length along X)
	_add_cyl(root, 1.30, 1.30, 2.00, mats["mli_silver"], ch4_c, Vector3(0.0, 0.0, PI * 0.5), true, 24)
	_add_sphere(root, 1.30, mats["mli_silver"], ch4_c + Vector3(-1.00, 0.0, 0.0), Vector3(0.92, 1.0, 1.0), true, 20, 14)
	_add_sphere(root, 1.30, mats["mli_silver"], ch4_c + Vector3(1.00, 0.0, 0.0), Vector3(0.92, 1.0, 1.0), true, 20, 14)
	# White thermal saddle bands + twin heavy structural steel saddles
	for sx: float in [-0.95, 0.95]:
		_add_cyl(root, 1.34, 1.34, 0.16, mats["z93_white"], ch4_c + Vector3(sx, 0.0, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 20)
		_add_box(root, Vector3(0.42, 1.35, 2.15), mats["steel_dark"], Vector3(ch4_xz.x + sx, ch4_ly + 0.42, ch4_xz.y), Vector3.ZERO, true, true)
	# Overhead stainless pressure manifold & relief tree
	_add_cyl(root, 0.065, 0.065, 2.40, mats["stainless"], ch4_c + Vector3(0.0, 1.54, 0.0), Vector3(0.0, 0.0, PI * 0.5), false, 10)
	_add_cyl(root, 0.075, 0.075, 0.40, mats["stainless"], ch4_c + Vector3(0.0, 1.38, 0.0), Vector3.ZERO, false, 10)
	_add_col_box(root, Vector3(4.5, 3.4, 2.7), Vector3(ch4_xz.x, ch4_ly + 1.7, ch4_xz.y))

	# d. 2 x Vertical N2/Ar Buffer-Gas COPV Cylinders in a Rack
	var copv_gy := float(height_fn.call(center_xz.x - 6.8, center_xz.y + 1.8))
	var copv_p := Vector3(-6.8, copv_gy - gy, 1.8)
	_add_box(root, Vector3(1.15, 0.32, 2.15), mats["steel_dark"], copv_p + Vector3(0.0, 0.06, 0.0), Vector3.ZERO, true, true)
	for cz: float in [-0.52, 0.52]:
		_add_cyl(root, 0.38, 0.38, 1.85, mats["alu_truss"], copv_p + Vector3(0.0, 1.25, cz), Vector3.ZERO, true, 16)
		_add_sphere(root, 0.38, mats["alu_truss"], copv_p + Vector3(0.0, 2.18, cz), Vector3(1.0, 0.65, 1.0), false, 14, 8)
		_add_cyl(root, 0.09, 0.09, 0.24, mats["safety_amber"], copv_p + Vector3(0.0, 2.52, cz), Vector3.ZERO, false, 10)
	_add_col_box(root, Vector3(1.2, 2.6, 2.2), copv_p + Vector3(0.0, 1.3, 0.0))

	# d2. Mobile 200 bar N2/Ar COPV Buffer-Gas Swap Cradle (docked beside depot for Utility_Cart pickup)
	var swap_gy := float(height_fn.call(center_xz.x - 6.8, center_xz.y + 5.2))
	var swap_p := Vector3(-6.8, swap_gy - gy, 5.2)
	_build_copv_swap_cradle_local(root, mats, swap_p)

	# e. ZBO Cryocooler Skid & 8.4 m² Matte-White Z-93 Vertical Radiator Wing (4.2 m x 2.0 m)
	var zbo_gy := float(height_fn.call(center_xz.x - 7.4, center_xz.y - 3.0))
	var zbo_p := Vector3(-7.4, zbo_gy - gy, -3.0)
	_add_box(root, Vector3(1.35, 1.05, 1.85), mats["steel_dark"], zbo_p + Vector3(0.0, 0.42, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.10, 2.10, 4.20), mats["z93_white"], zbo_p + Vector3(0.0, 2.22, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 1.18, 0.0), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 3.28, 0.0), Vector3.ZERO, false, false)
	for rz: float in [-1.85, 0.0, 1.85]:
		_add_cyl(root, 0.055, 0.055, 2.35, mats["alu_truss"], zbo_p + Vector3(0.0, 1.12, rz), Vector3.ZERO, false, 8)

	# e2. 26 m² (8.5 m x 3.0 m) Vertical Matte-White Z-93 Sabatier/SOEC Process Rejection Radiator Wing
	# Oriented N-S (edge-on to noon -Z sun) alongside the ZBO wing, rejecting ~28 kWth exothermic heat!
	var proc_xz := Vector2(-10.2, -1.6)
	var proc_gy := float(height_fn.call(center_xz.x + proc_xz.x, center_xz.y + proc_xz.y))
	var proc_p := Vector3(proc_xz.x, proc_gy - gy, proc_xz.y)
	_add_box(root, Vector3(0.11, 3.00, 8.50), mats["z93_white"], proc_p + Vector3(0.0, 2.35, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.16, 0.12, 8.64), mats["alu_truss"], proc_p + Vector3(0.0, 0.85, 0.0), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.16, 0.12, 8.64), mats["alu_truss"], proc_p + Vector3(0.0, 3.88, 0.0), Vector3.ZERO, false, true)
	for pz: float in [-4.0, -2.0, 0.0, 2.0, 4.0]:
		var s_gy := float(height_fn.call(center_xz.x + proc_xz.x, center_xz.y + proc_xz.y + pz))
		var s_ly := s_gy - gy
		_add_cyl(root, 0.065, 0.072, 3.95, mats["steel_dark"], Vector3(proc_xz.x, s_ly + 1.85, proc_xz.y + pz), Vector3.ZERO, true, 8)
		_add_box(root, Vector3(0.45, 0.22, 0.45), mats["steel_dark"], Vector3(proc_xz.x, s_ly + 0.04, proc_xz.y + pz), Vector3.ZERO, false, false)
	# Twin stainless high-temp process heat-pipe headers linking reactor skid to 26 m² radiator
	_add_strut(root, sk + Vector3(-2.15, 2.15, 0.0), proc_p + Vector3(0.0, 3.55, -0.9), 0.065, mats["stainless"], false)
	_add_strut(root, sk + Vector3(-2.15, 1.25, 0.0), proc_p + Vector3(0.0, 1.15, -0.9), 0.065, mats["stainless"], false)
	_add_col_box(root, Vector3(0.55, 3.95, 8.70), proc_p + Vector3(0.0, 1.98, 0.0))

	# Overhead stainless cryogenic transfer manifolds linking reactor skid to LOX & LCH4 tanks
	_add_strut(root, sk + Vector3(1.4, 2.35, -0.5), Vector3(1.4, 3.50, -3.4), 0.06, mats["stainless"], false)
	_add_strut(root, Vector3(1.4, 3.50, -3.4), Vector3(1.4, 3.50, 0.6), 0.06, mats["stainless"], false)
	_add_strut(root, sk + Vector3(-0.2, 2.35, 1.2), ch4_c + Vector3(0.0, 1.54, 0.0), 0.06, mats["stainless"], false)

	# f. 3.0 m-Tall Compacted Basalt-Regolith East-Facing Blast / Plume Berm shielding depot from Olympus Pad (+180, +300)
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

	# g. Dedicated Pad-Side Micro-Rodwell (+90.0, +316.0) feeding Sabatier's 44.2 L/sol H2O stoichiometry
	_build_padside_micro_rodwell(parent, height_fn, mats, micro_rod_xz, center_xz + Vector2(sk.x, sk.z))

	# h. ~80 m Vacuum-Jacketed Stainless/MLI Cryo Transfer Manifold to Olympus Pad West Rim (+146.5, +300.0)
	_build_sabatier_pad_cryo_manifold(parent, height_fn, mats, center_xz, pad_xz)

	# i. Buried 500 V DC HVDC Depot Feeder Trench connecting (+100, +310) back to Outpost Grid (z = -10)
	# Subterranean cable buried beneath a terrain-following compacted regolith backfill ribbon with
	# grounded amber HVDC route marker posts every ~28 m (ZERO floating cable bridges across HiRISE dips!)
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


static func _build_padside_micro_rodwell(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	sabatier_skid_xz: Vector2
) -> Node3D:
	var root := Node3D.new()
	root.name = "PadSide_Micro_Rodwell"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# Compact 2.6 x 2.2 m skid base embedded into HiRISE terrain
	_add_box(root, Vector3(2.6, 0.45, 2.2), mats["steel_dark"], Vector3(0.0, 0.04, 0.0), Vector3.ZERO, true, true)
	# 3.5 m vertical lattice thermal drill mast + casing head
	var mast_h := 3.5
	for sx: float in [-0.28, 0.28]:
		for sz: float in [-0.28, 0.28]:
			_add_cyl(root, 0.032, 0.035, mast_h, mats["alu_truss"], Vector3(-0.55 + sx, 0.25 + mast_h * 0.5, sz), Vector3.ZERO, true, 8)
	for bi in range(4):
		var by := 0.75 + float(bi) * 0.82
		_add_box(root, Vector3(0.62, 0.06, 0.62), mats["steel_dark"], Vector3(-0.55, by, 0.0), Vector3.ZERO, false, false)
	_add_cyl(root, 0.11, 0.14, 0.55, mats["stainless"], Vector3(-0.55, 0.35, 0.0), Vector3.ZERO, true, 12)
	_add_cyl(root, 0.045, 0.045, 3.25, mats["stainless"], Vector3(-0.55, 1.85, 0.0), Vector3.ZERO, true, 10)
	_add_box(root, Vector3(0.45, 0.42, 0.45), mats["safety_amber"], Vector3(-0.55, 3.55, 0.0), Vector3.ZERO, true, true)
	# 500 L Gold-MLI Vertical Meltwater Buffer Tank (r = 0.46 m, h = 1.05 m)
	_add_cyl(root, 0.46, 0.46, 1.05, mats["mli_gold"], Vector3(0.62, 0.88, -0.15), Vector3.ZERO, true, 16)
	_add_sphere(root, 0.46, mats["mli_gold"], Vector3(0.62, 1.40, -0.15), Vector3(1.0, 0.45, 1.0), false, 12, 8)
	_add_box(root, Vector3(0.62, 0.58, 0.56), mats["alu_truss"], Vector3(0.62, 0.54, 0.65), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.04, 0.05, 0.05), mats["emissive_green"], Vector3(0.62, 0.74, 0.95), Vector3.ZERO, false, false)
	_add_col_box(root, Vector3(2.6, 3.7, 2.2), Vector3(0.0, 1.85, 0.0))

	# Short ~12 m foil-wrapped heat-traced meltwater line feeding Sabatier skid directly
	var pipe_root := Node3D.new()
	pipe_root.name = "MicroRodwell_Transfer_Pipe"
	parent.add_child(pipe_root)
	_add_elevated_insulated_pipe(pipe_root, height_fn, mats, [
		Vector2(pos_xz.x + 1.15, pos_xz.y - 0.35),
		Vector2(sabatier_skid_xz.x - 1.5, sabatier_skid_xz.y + 1.2),
		Vector2(sabatier_skid_xz.x, sabatier_skid_xz.y),
	], 0.62, 0.058, mats["mli_silver"], mats["steel_dark"])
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
		var steps := maxi(1, int(ceil(seg_d / 5.0)))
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

	# Continuous terrain-hugging compacted regolith trench backfill mound (skirt -0.90 m deep!)
	var trench_mesh := _make_linear_regolith_berm_mesh(dense_pts, 0.13, 0.55, 1.65, 0.90, 713, height_fn, Vector2.ZERO, 0.0)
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

static func load_vehicle_glb(res_path: String) -> Node3D:
	## Loads a Stage 3 Blender 5.3.1 vehicle GLB directly via GLTFDocument (zero .import PNG extraction bloat)
	## while preserving all embedded 2K/4K PBR maps, node hierarchy, and articulated pivots.
	var abs_path := ProjectSettings.globalize_path(res_path)
	if not FileAccess.file_exists(abs_path):
		push_warning("MarsSurfaceInfraBuilder: vehicle GLB not found at %s" % res_path)
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(abs_path, state)
	if err != OK:
		push_warning("MarsSurfaceInfraBuilder: failed to parse %s (err=%d)" % [res_path, err])
		return null
	return doc.generate_scene(state) as Node3D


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
	var root := Node3D.new()
	root.name = "Stowed_Lavacrete_3D_Gantry"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	# Heavy 10.8 m flatbed transport sled aligned along local Z
	_add_box(root, Vector3(2.45, 0.26, 10.80), mats["steel_dark"], Vector3(0.0, 0.26, 0.0), Vector3.ZERO, true, true)
	# Twin steel ski runners resting flush on Martian pad
	for sx: float in [-0.95, 0.95]:
		_add_box(root, Vector3(0.28, 0.16, 11.10), mats["steel_dark"], Vector3(sx, 0.08, 0.0), Vector3.ZERO, false, true)

	# Two stacked 10.2 m disassembled triangular anodized-aluminum 3D-printer bridge truss sections!
	for stack_i in range(2):
		var tx := -0.52 + float(stack_i) * 1.04
		var base_y := 0.42
		var tri_h := 0.82
		var tri_w := 0.40
		var len_z := 10.0
		var z0 := -len_z * 0.5
		var z1 := len_z * 0.5
		# 3 longitudinal main truss chords
		_add_strut(root, Vector3(tx - tri_w, base_y, z0), Vector3(tx - tri_w, base_y, z1), 0.042, mats["alu_truss"], true)
		_add_strut(root, Vector3(tx + tri_w, base_y, z0), Vector3(tx + tri_w, base_y, z1), 0.042, mats["alu_truss"], true)
		_add_strut(root, Vector3(tx, base_y + tri_h, z0), Vector3(tx, base_y + tri_h, z1), 0.048, mats["alu_truss"], true)
		# Diagonal lattice lacing along the 10 m gantry beam
		var bays := 10
		for bi in range(bays):
			var za := lerpf(z0, z1, float(bi) / float(bays))
			var zb := lerpf(z0, z1, float(bi + 1) / float(bays))
			_add_strut(root, Vector3(tx - tri_w, base_y, za), Vector3(tx, base_y + tri_h, zb), 0.022, mats["alu_truss"], false)
			_add_strut(root, Vector3(tx + tri_w, base_y, za), Vector3(tx, base_y + tri_h, zb), 0.022, mats["alu_truss"], false)
			_add_strut(root, Vector3(tx - tri_w, base_y, za), Vector3(tx + tri_w, base_y, za), 0.022, mats["steel_dark"], false)
		# End-carriage rail bogie blocks in safety amber
		_add_box(root, Vector3(0.92, 0.52, 0.58), mats["safety_amber"], Vector3(tx, base_y + 0.30, z0 - 0.15), Vector3.ZERO, false, true)
		_add_box(root, Vector3(0.92, 0.52, 0.58), mats["safety_amber"], Vector3(tx, base_y + 0.30, z1 + 0.15), Vector3.ZERO, false, true)

	# Cylindrical Basalt-Regolith Lavacrete Mixer Hopper Silo (beside north half of sled, local x = +2.35, z = -1.6)
	var mx := 2.35
	var mz := -1.60
	# 4 structural support legs + steel base ring
	for li in range(4):
		var ang := float(li) * PI * 0.5 + PI * 0.25
		_add_cyl(root, 0.065, 0.065, 1.55, mats["steel_dark"], Vector3(mx + cos(ang) * 0.82, 0.78, mz + sin(ang) * 0.82), Vector3.ZERO, true, 8)
	# Conical discharge hopper + vertical mixer silo drum (1.75 m dia, 3.4 m tall)
	_add_cyl(root, 0.88, 0.26, 0.95, mats["steel_dark"], Vector3(mx, 1.18, mz), Vector3.ZERO, true, 18)
	_add_cyl(root, 0.88, 0.88, 1.55, mats["alu_truss"], Vector3(mx, 2.42, mz), Vector3.ZERO, true, 18)
	_add_cyl(root, 0.92, 0.92, 0.14, mats["safety_amber"], Vector3(mx, 3.22, mz), Vector3.ZERO, false, 18)
	# Dust-coated concrete feed auger & electric drive motor
	_add_strut(root, Vector3(mx, 0.72, mz + 0.25), Vector3(mx - 0.35, 1.32, mz + 2.65), 0.11, mats["stainless"], true)
	_add_cyl(root, 0.22, 0.22, 0.55, mats["safety_amber"], Vector3(mx, 0.55, mz - 0.20), Vector3(PI * 0.5, 0.0, 0.0), false, 10)

	# Articulated Lavacrete Extrusion Print-Nozzle Sled parked on maintenance cradle (local x = +2.1, z = +2.4)
	var nx := 2.15
	var nz := 2.45
	_add_box(root, Vector3(1.45, 0.24, 1.95), mats["steel_dark"], Vector3(nx, 0.16, nz), Vector3.ZERO, true, true)
	_add_box(root, Vector3(1.10, 0.72, 1.35), mats["safety_amber"], Vector3(nx, 0.64, nz), Vector3.ZERO, true, true)
	_add_cyl(root, 0.26, 0.10, 0.92, mats["stainless"], Vector3(nx, 1.42, nz + 0.15), Vector3(0.22, 0.0, 0.0), true, 14)
	_add_box(root, Vector3(0.32, 0.10, 0.22), mats["regolith_berm"], Vector3(nx, 1.90, nz + 0.26), Vector3.ZERO, false, false)

	_add_col_box(root, Vector3(2.6, 1.45, 11.2), Vector3(0.0, 0.72, 0.0))
	_add_col_box(root, Vector3(2.1, 3.3, 2.1), Vector3(mx, 1.65, mz))
	_add_col_box(root, Vector3(1.6, 1.9, 2.0), Vector3(nx, 0.95, nz))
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
	var root := Node3D.new()
	root.name = "Pressurized_Rover_SEV1"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	# Local +Z = forward (panoramic cockpit bubble), -Z = aft (twin EVA suitports)
	# Dimensions: 5.2 m L x 3.0 m W x 3.1 m H (NASA MMSEV / DRA 5.0 class)

	# a. 6-Wheel Active-Suspension Chassis + Wide Ribbed Titanium Wire-Mesh Mars Wheels
	_add_box(root, Vector3(2.05, 0.34, 4.45), mats["steel_dark"], Vector3(0.0, 0.78, 0.0), Vector3.ZERO, true, true)
	# Gold MLI thermal belly pan underneath chassis
	_add_box(root, Vector3(1.85, 0.08, 3.85), mats["mli_gold"], Vector3(0.0, 0.58, -0.05), Vector3.ZERO, false, false)

	var wheel_zs: Array[float] = [-1.62, 0.05, 1.68]
	for wz: float in wheel_zs:
		for sx: float in [-1.28, 1.28]:
			# Wide ribbed wire-mesh Mars wheel (r = 0.50 m, width = 0.42 m -> sits flush at y = 0.0!)
			_add_cyl(root, 0.50, 0.50, 0.42, mats["tire_mesh"], Vector3(sx, 0.50, wz), Vector3(0.0, 0.0, PI * 0.5), true, 18)
			# Anodized wheel hub motor & lug flange
			_add_cyl(root, 0.24, 0.24, 0.46, mats["alu_truss"], Vector3(sx, 0.50, wz), Vector3(0.0, 0.0, PI * 0.5), false, 12)
			_add_cyl(root, 0.11, 0.11, 0.50, mats["safety_amber"], Vector3(sx, 0.50, wz), Vector3(0.0, 0.0, PI * 0.5), false, 10)
			# Articulated rocker-arm suspension strut + top fender mudguard
			_add_strut(root, Vector3(sx * 0.72, 0.84, wz), Vector3(sx * 0.86, 0.50, wz), 0.055, mats["alu_truss"], true)
			_add_box(root, Vector3(0.48, 0.06, 0.86), mats["steel_dark"], Vector3(sx, 1.06, wz), Vector3.ZERO, false, true)

	# b. Pressurized White Thermal-Blanket Cabin Hull (y = 0.96 .. 2.74 m)
	_add_box(root, Vector3(2.42, 1.72, 3.25), mats["rover_white"], Vector3(0.0, 1.84, -0.35), Vector3.ZERO, true, true)
	# Chamfered upper roof shoulder & side anodized beltline trim
	_add_box(root, Vector3(2.12, 0.24, 3.45), mats["rover_white"], Vector3(0.0, 2.76, -0.25), Vector3.ZERO, false, true)
	_add_box(root, Vector3(2.48, 0.14, 3.28), mats["steel_dark"], Vector3(0.0, 1.12, -0.35), Vector3.ZERO, false, false)
	_add_box(root, Vector3(2.46, 0.08, 3.26), mats["safety_amber"], Vector3(0.0, 1.24, -0.35), Vector3.ZERO, false, false)
	# Side circular pressurized viewports
	for sx: float in [-1.22, 1.22]:
		for vz: float in [-0.75, 0.45]:
			_add_cyl(root, 0.26, 0.26, 0.06, mats["steel_dark"], Vector3(sx, 1.98, vz), Vector3(0.0, 0.0, PI * 0.5), false, 14)
			_add_cyl(root, 0.21, 0.21, 0.08, mats["gold_visor"], Vector3(sx, 1.98, vz), Vector3(0.0, 0.0, PI * 0.5), false, 14)

	# c. Angled Forward Panoramic Cockpit Canopy with Dark Gold-Tinted UV Visor
	# Lower sloped nose fairing + dramatic angled panoramic bubble glazing
	_add_box(root, Vector3(2.24, 0.68, 1.18), mats["rover_white"], Vector3(0.0, 1.32, 1.76), Vector3(0.28, 0.0, 0.0), true, true)
	# Panoramic UV gold-tinted cockpit windshield & side wraparound windows
	_add_box(root, Vector3(2.04, 1.18, 0.92), mats["gold_visor"], Vector3(0.0, 2.04, 1.72), Vector3(-0.34, 0.0, 0.0), false, true)
	# Crisp dark structural window mullions & brow visor
	for mx: float in [-1.02, -0.42, 0.42, 1.02]:
		_add_box(root, Vector3(0.07, 1.22, 0.08), mats["steel_dark"], Vector3(mx, 2.04, 2.12), Vector3(-0.34, 0.0, 0.0), false, false)
	_add_box(root, Vector3(2.14, 0.10, 0.34), mats["steel_dark"], Vector3(0.0, 2.66, 1.56), Vector3(0.0, 0.0, 0.0), false, true)
	# Front bumper bar + twin forward LED headlamps (subtle warm-white markers)
	_add_box(root, Vector3(2.38, 0.16, 0.22), mats["steel_dark"], Vector3(0.0, 0.88, 2.48), Vector3.ZERO, false, true)
	for lx: float in [-0.82, 0.82]:
		_add_box(root, Vector3(0.26, 0.11, 0.08), mats["emissive_amber"], Vector3(lx, 1.12, 2.38), Vector3.ZERO, false, false)

	# d. Twin Rear EVA Suitport Docking Hatches (iconic rear-entry dust-mitigation plates!)
	for sx: float in [-0.58, 0.58]:
		# Sloped aft suitport shroud & docking plate ring
		_add_box(root, Vector3(0.76, 1.28, 0.28), mats["alu_truss"], Vector3(sx, 1.82, -2.08), Vector3(0.14, 0.0, 0.0), true, true)
		_add_box(root, Vector3(0.60, 1.08, 0.10), mats["steel_dark"], Vector3(sx, 1.82, -2.22), Vector3(0.14, 0.0, 0.0), false, false)
		_add_box(root, Vector3(0.50, 0.96, 0.08), mats["rover_white"], Vector3(sx, 1.82, -2.26), Vector3(0.14, 0.0, 0.0), false, false)
		# Suitport locking bar & rear grab rails
		_add_cyl(root, 0.018, 0.018, 0.62, mats["safety_amber"], Vector3(sx, 1.82, -2.33), Vector3(0.0, 0.0, PI * 0.5), false, 8)
	# Fold-down aft step deck
	_add_box(root, Vector3(1.88, 0.08, 0.45), mats["steel_dark"], Vector3(0.0, 0.84, -2.38), Vector3.ZERO, false, true)

	# e. Roof Equipment Rack, Thermal Radiator Strip, Stereo Mastcam & Antennas
	for sx: float in [-0.96, 0.96]:
		_add_cyl(root, 0.032, 0.032, 3.10, mats["alu_truss"], Vector3(sx, 2.98, -0.30), Vector3(PI * 0.5, 0.0, 0.0), false, 8)
	_add_box(root, Vector3(1.65, 0.06, 1.75), mats["z93_white"], Vector3(0.0, 2.94, -0.82), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.75, 0.34, 0.62), mats["safety_amber"], Vector3(-0.42, 3.06, 0.48), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.72, 0.30, 0.62), mats["alu_truss"], Vector3(0.42, 3.04, 0.48), Vector3.ZERO, false, true)
	# Stereo Nav Mastcam rising +0.80 m above front roof
	_add_cyl(root, 0.042, 0.052, 0.82, mats["alu_truss"], Vector3(0.62, 3.22, 1.05), Vector3.ZERO, true, 10)
	_add_box(root, Vector3(0.46, 0.14, 0.16), mats["rover_white"], Vector3(0.62, 3.66, 1.05), Vector3.ZERO, false, true)
	_add_cyl(root, 0.045, 0.045, 0.08, mats["optic_lens"], Vector3(0.46, 3.66, 1.13), Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_add_cyl(root, 0.045, 0.045, 0.08, mats["optic_lens"], Vector3(0.78, 3.66, 1.13), Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	# Low-profile Ka-band roof patch & UHF whip
	_add_cyl(root, 0.32, 0.32, 0.08, mats["z93_white"], Vector3(-0.48, 2.98, -1.25), Vector3.ZERO, false, 14)
	_add_cyl(root, 0.012, 0.018, 1.25, mats["stainless"], Vector3(-0.88, 3.45, -1.55), Vector3.ZERO, false, 6)

	_add_col_box(root, Vector3(3.02, 3.05, 5.15), Vector3(0.0, 1.52, 0.05))

	# f. Low Rover Charging & Umbilical Bollard beside SEV-1
	var c_gy := float(height_fn.call(charger_xz.x, charger_xz.y))
	var charger := Node3D.new()
	charger.name = "Rover_Charging_Bollard"
	charger.position = Vector3(charger_xz.x, c_gy, charger_xz.y)
	parent.add_child(charger)
	_add_box(charger, Vector3(0.65, 0.22, 0.65), mats["steel_dark"], Vector3(0.0, 0.08, 0.0), Vector3.ZERO, true, true)
	_add_box(charger, Vector3(0.42, 1.28, 0.38), mats["alu_truss"], Vector3(0.0, 0.78, 0.0), Vector3.ZERO, true, true)
	_add_box(charger, Vector3(0.46, 0.14, 0.42), mats["safety_amber"], Vector3(0.0, 1.44, 0.0), Vector3.ZERO, false, true)
	_add_box(charger, Vector3(0.04, 0.06, 0.06), mats["emissive_green"], Vector3(0.22, 1.18, 0.0), Vector3.ZERO, false, false)
	# Ground-routed charging umbilical whip from bollard toward SEV-1
	var to_rover := Vector3(pos_xz.x - charger_xz.x, gy - c_gy, pos_xz.y - charger_xz.y)
	var mid_whip := to_rover * 0.42
	_add_strut(charger, Vector3(0.18, 0.65, 0.10), Vector3(mid_whip.x, 0.08, mid_whip.z), 0.032, mats["copper_bus"], false)
	_add_strut(charger, Vector3(mid_whip.x, 0.08, mid_whip.z), Vector3(to_rover.x * 0.72, 0.85, to_rover.z * 0.72), 0.032, mats["copper_bus"], false)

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
	var root := Node3D.new()
	root.name = "Utility_Cart_Sample_Trailer"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	# 4 Ribbed Mars wire-mesh wheels (r = 0.34 m, width = 0.26 m -> flush on pad y = 0)
	for wz: float in [-0.88, 0.88]:
		for sx: float in [-0.78, 0.78]:
			_add_cyl(root, 0.34, 0.34, 0.26, mats["tire_mesh"], Vector3(sx, 0.34, wz), Vector3(0.0, 0.0, PI * 0.5), true, 14)
			_add_cyl(root, 0.15, 0.15, 0.29, mats["alu_truss"], Vector3(sx, 0.34, wz), Vector3(0.0, 0.0, PI * 0.5), false, 10)
		_add_cyl(root, 0.045, 0.045, 1.56, mats["steel_dark"], Vector3(0.0, 0.34, wz), Vector3(0.0, 0.0, PI * 0.5), false, 8)

	# Tubular aluminum flatbed deck & side cargo rails
	_add_box(root, Vector3(1.52, 0.12, 2.55), mats["steel_dark"], Vector3(0.0, 0.56, 0.0), Vector3.ZERO, true, true)
	for sx: float in [-0.72, 0.72]:
		_add_cyl(root, 0.024, 0.024, 2.48, mats["alu_truss"], Vector3(sx, 0.96, 0.0), Vector3(PI * 0.5, 0.0, 0.0), false, 8)
		for pz: float in [-1.18, 0.0, 1.18]:
			_add_cyl(root, 0.024, 0.024, 0.38, mats["alu_truss"], Vector3(sx, 0.78, pz), Vector3.ZERO, false, 8)
	# Front A-frame tow tongue resting on jack foot
	_add_strut(root, Vector3(-0.45, 0.54, 1.25), Vector3(0.0, 0.42, 2.05), 0.032, mats["steel_dark"], false)
	_add_strut(root, Vector3(0.45, 0.54, 1.25), Vector3(0.0, 0.42, 2.05), 0.032, mats["steel_dark"], false)
	_add_cyl(root, 0.024, 0.024, 0.42, mats["steel_dark"], Vector3(0.0, 0.21, 1.88), Vector3.ZERO, false, 8)

	# Cargo load: geological sample crates, core-tube rack, portable battery pack
	_add_box(root, Vector3(0.62, 0.48, 0.85), mats["safety_amber"], Vector3(-0.34, 0.86, -0.58), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.58, 0.42, 0.78), mats["alu_truss"], Vector3(0.34, 0.83, -0.55), Vector3.ZERO, false, true)
	_add_box(root, Vector3(0.95, 0.36, 0.65), mats["rover_white"], Vector3(0.0, 0.80, 0.52), Vector3.ZERO, false, true)
	# 4 Stainless geological core sample tubes on rack
	for ti in range(4):
		_add_cyl(root, 0.045, 0.045, 0.72, mats["stainless"], Vector3(-0.27 + float(ti) * 0.18, 1.06, 0.52), Vector3(0.0, 0.0, PI * 0.5), false, 8)

	_add_col_box(root, Vector3(1.85, 1.25, 2.75), Vector3(0.0, 0.65, 0.0))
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

	# 3. Crinkled Silver Mylar MLI cryogenic foil
	var mli_silver := StandardMaterial3D.new()
	mli_silver.albedo_color = Color(0.84, 0.86, 0.90)
	mli_silver.albedo_texture = mli_tex["albedo"]
	mli_silver.normal_enabled = true
	mli_silver.normal_texture = mli_tex["normal"]
	mli_silver.normal_scale = 0.82
	mli_silver.metallic = 0.90
	mli_silver.roughness = 0.25
	mli_silver.uv1_triplanar = true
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
	berm.albedo_color = Color(0.47, 0.28, 0.17)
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
	pad_xz: Vector2
) -> Dictionary:
	var pad_y := float(height_fn.call(pad_xz.x, pad_xz.y))
	# Polar angle from pad (180, 300) toward outpost (0, 0) in (cos, sin) XZ coordinates:
	# dir_to_outpost = (-0.5145, -0.8575) -> approach_ang ~ -2.1112 rad (-120.96 deg)
	var dir_outpost := (-pad_xz).normalized()
	var approach_ang := atan2(dir_outpost.y, dir_outpost.x)
	# Relocated baffled rover cargo breach on the East-North-East side (+22 deg), pointing
	# ~143 deg AWAY from H2 (~128 deg from ROSA, ~158 deg from FSP) into empty open plains!
	var breach_ang := deg_to_rad(22.0)
	# Godot Node3D yaw so local +Z (sin(yaw), 0, cos(yaw)) faces directly toward outpost (0, 0)
	var ship_yaw := atan2(dir_outpost.x, dir_outpost.y)

	var pad_root := _build_olympus_pad(parent, height_fn, pad_xz, pad_y, approach_ang, breach_ang, ship_yaw, mats)
	var ship_root := _build_starship_ship4(parent, pad_xz, pad_y + 0.14, ship_yaw, mats)

	var draw_calls := _count_direct_meshes(pad_root) + _count_direct_meshes(ship_root)
	return {
		"pad_root": pad_root,
		"ship_root": ship_root,
		"pad_y": pad_y,
		"draw_calls": draw_calls,
	}


static func _build_olympus_pad(
	parent: Node3D,
	height_fn: Callable,
	pad_xz: Vector2,
	pad_y: float,
	approach_ang: float,
	breach_ang: float,
	ship_yaw: float,
	mats: Dictionary
) -> Node3D:
	## ICON Project Olympus sintered-basalt touchdown zone + 14 radial 3D-printed chevron
	## blast deflector vanes + unbroken hab-shielding 3.2 m containment blast berm wall +
	## baffled ENE (+22 deg) rover access chicane with overlapping curved outer shadow baffle berm
	## + pad-edge cryogenic propellant umbilical manifold skid (7 batched MeshInstance3D draw calls).
	var root := Node3D.new()
	root.name = "OlympusPad"
	root.position = Vector3(pad_xz.x, pad_y, pad_xz.y)
	parent.add_child(root)

	var st_basalt := SurfaceTool.new(); st_basalt.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_mark := SurfaceTool.new(); st_mark.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_lava := SurfaceTool.new(); st_lava.begin(Mesh.PRIMITIVE_TRIANGLES)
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
		# Top sintered basalt deck (+Y normal)
		_st_tri_cw(st_basalt, Vector3(0.0, pad_h, 0.0), t0, t1, Vector2(0.5, 0.5), Vector2(0.5 + c0 * 0.5, 0.5 + s0 * 0.5), Vector2(0.5 + c1 * 0.5, 0.5 + s1 * 0.5))
		# Beveled ramp apron sloping seamlessly into graded regolith
		_add_quad_cw(st_basalt, t0, b0, b1, t1)

	# Solid walkable touchdown pad collider (cylinder flush at y = +0.14 m + ramp apron box along breach)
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
	# Subtle dark carbonized engine plume center ring (r = 5.4 m, 0.008 m proud) in steel_dark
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

	# Painted safety-amber touchdown target rings (r = 10.6 m & r = 14.6 m), alignment ticks & breach guide lines
	st_mark.set_smooth_group(-1)
	var mark_y := pad_h + 0.012
	_st_add_flat_ring(st_mark, 10.35, 10.75, mark_y, 32)
	_st_add_flat_ring(st_mark, 14.30, 14.70, mark_y, 36)
	# 12 radial perimeter alignment hash marks around target ring
	for hi in range(12):
		var ang := approach_ang + float(hi) * TAU / 12.0
		var p_mid := Vector3(cos(ang) * 12.5, mark_y, sin(ang) * 12.5)
		var h_xf := Transform3D(Basis(Vector3.UP, -ang), p_mid)
		_st_add_box(st_mark, Vector3(2.8, 0.012, 0.34), h_xf)
	# Twin painted rover access lane guide stripes through the baffled ENE (+22 deg) cargo breach
	var breach_dir := Vector2(cos(breach_ang), sin(breach_ang))
	var breach_perp := Vector2(-breach_dir.y, breach_dir.x)
	for side: float in [-1.0, 1.0]:
		var lane_c := breach_dir * 24.5 + breach_perp * (side * 4.8)
		var lane_xf := Transform3D(Basis(Vector3.UP, -breach_ang), Vector3(lane_c.x, 0.03, lane_c.y))
		_st_add_box(st_mark, Vector3(17.5, 0.03, 0.32), lane_xf)

	# --- C. ICON PROJECT OLYMPUS RADIAL CHEVRON BLAST DEFLECTOR ARRAY (14 PRINTED VANES) ---
	# 14 angled V-chevron 3D-printed basaltic-lavacrete vanes (r = 17.4 .. 24.4 m, rising 0.26 -> 2.48 m)
	# Continuous unbroken deflector arc shields H1/H2/H3, ROSA solar farm & FSP reactors!
	# 12 m cargo breach relocated to ENE (breach_ang = +22 deg) into open plains behind shadow baffle.
	var breach_half_inner := 0.29 # ~12 m clear at r = 20.5 m
	var arc_start := breach_ang + breach_half_inner
	var arc_span := TAU - 2.0 * breach_half_inner
	var vane_count := 14
	st_lava.set_smooth_group(-1)
	for vi in range(vane_count):
		var frac := (float(vi) + 0.5) / float(vane_count)
		var vang := arc_start + frac * arc_span
		var d_ang := 0.145 # chevron vane half-angle (~3.0 m inner -> ~4.4 m outer base width)
		var r_in := 17.4
		var r_mid := 21.2
		var r_out := 24.4

		var cv := cos(vang); var sv := sin(vang)
		var cl := cos(vang - d_ang); var sl := sin(vang - d_ang)
		var cr := cos(vang + d_ang); var sr := sin(vang + d_ang)

		# 3D chevron plow geometry: inner leading prow splits supersonic exhaust upward & laterally
		var p_nose_top := Vector3(cv * r_in, 0.26, sv * r_in)
		var p_nose_bot := Vector3(cv * (r_in - 0.55), -0.35, sv * (r_in - 0.55))
		var p_crest_mid := Vector3(cv * r_mid, 1.48, sv * r_mid)
		var p_crest_out := Vector3(cv * r_out, 2.48, sv * r_out)
		var p_back_bot := Vector3(cv * (r_out + 1.05), -0.40, sv * (r_out + 1.05))

		var p_l_in := Vector3(cl * (r_in + 0.8), -0.35, sl * (r_in + 0.8))
		var p_l_mid := Vector3(cl * r_mid, 0.62, sl * r_mid)
		var p_l_out := Vector3(cl * r_out, 1.68, sl * r_out)
		var p_l_back := Vector3(cl * (r_out + 0.85), -0.40, sl * (r_out + 0.85))

		var p_r_in := Vector3(cr * (r_in + 0.8), -0.35, sr * (r_in + 0.8))
		var p_r_mid := Vector3(cr * r_mid, 0.62, sr * r_mid)
		var p_r_out := Vector3(cr * r_out, 1.68, sr * r_out)
		var p_r_back := Vector3(cr * (r_out + 0.85), -0.40, sr * (r_out + 0.85))

		# Left sloped chevron ramp (angled upward + inward + left-lateral)
		_add_quad_cw(st_lava, p_nose_top, p_l_in, p_l_mid, p_crest_mid)
		_add_quad_cw(st_lava, p_crest_mid, p_l_mid, p_l_out, p_crest_out)
		# Right sloped chevron ramp (angled upward + inward + right-lateral)
		_add_quad_cw(st_lava, p_nose_top, p_crest_mid, p_r_mid, p_r_in)
		_add_quad_cw(st_lava, p_crest_mid, p_crest_out, p_r_out, p_r_mid)
		# Front prow bevels
		_st_tri_cw(st_lava, p_nose_bot, p_l_in, p_nose_top, Vector2(0, 0), Vector2(1, 0), Vector2(0.5, 1))
		_st_tri_cw(st_lava, p_nose_bot, p_nose_top, p_r_in, Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0))
		# Outer deflector back cheek walls descending to buried toe
		_add_quad_cw(st_lava, p_crest_out, p_l_out, p_l_back, p_back_bot)
		_add_quad_cw(st_lava, p_crest_out, p_back_bot, p_r_back, p_r_out)
		# Side cheek skirts grounding the left/right edges cleanly into regolith
		var p_l_mid_bot := Vector3(p_l_mid.x, -0.38, p_l_mid.z)
		var p_r_mid_bot := Vector3(p_r_mid.x, -0.38, p_r_mid.z)
		_st_tri_cw(st_lava, p_l_in, p_l_mid_bot, p_l_mid, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1))
		_add_quad_cw(st_lava, p_l_mid, p_l_mid_bot, p_l_back, p_l_out)
		_st_tri_cw(st_lava, p_r_in, p_r_mid, p_r_mid_bot, Vector2(0, 0), Vector2(1, 1), Vector2(1, 0))
		_add_quad_cw(st_lava, p_r_mid, p_r_out, p_r_back, p_r_mid_bot)

		# Solid layer-1 collision box on each chevron vane
		var col_r := 21.4
		_add_col_box(
			root,
			Vector3(6.6, 2.2, 3.4),
			Vector3(cv * col_r, 1.05, sv * col_r),
			Vector3(0.0, -vang, 0.0)
		)

	# --- D & D2. ULTRA-QUALITY BULLDOZED BLAST CONTAINMENT BERM + OVERLAPPING OUTER SHADOW BAFFLE CHICANE ---
	# 100% continuous unbroken 3.28 m earthen containment berm across the entire Hab/ROSA/FSP-facing arc,
	# preserving the exact +22 deg ENE cargo breach (breach_half_outer = 0.225) and overlapping [-3.2..+47.2 deg]
	# outer shadow baffle chicane (0 direct/oblique Raptor LOS leaks!) with seamless mars_berm.gdshader toe blend!
	var breach_half_outer := MarsBermBuilder.STARSHIP_BREACH_HALF_OUTER # ~13.0 m clear opening at r = 29.0 m, ENE +22 deg
	var wall_start := breach_ang + breach_half_outer
	var wall_span := TAU - 2.0 * breach_half_outer
	var baffle_half := MarsBermBuilder.STARSHIP_BAFFLE_HALF
	var baffle_start := breach_ang - baffle_half
	var baffle_span := 2.0 * baffle_half

	MarsBermBuilder.build_starship_blast_berms(root, Vector3(pad_xz.x, pad_y, pad_xz.y), height_fn)

	# Low 3D-printed safety curbs guiding rovers smoothly through the baffled ENE (+22 deg) breach
	st_lava.set_smooth_group(-1)
	for side: float in [-1.0, 1.0]:
		var curb_c := breach_dir * 23.0 + breach_perp * (side * 5.85)
		var curb_xf := Transform3D(Basis(Vector3.UP, -breach_ang), Vector3(curb_c.x, 0.22, curb_c.y))
		_st_add_box(st_lava, Vector3(13.5, 0.56, 0.72), curb_xf)
		_add_col_box(root, Vector3(13.5, 0.65, 0.78), Vector3(curb_c.x, 0.28, curb_c.y), Vector3(0.0, -breach_ang, 0.0))

	# --- E. BAFFLED CARGO GATE BEACON BOLLARDS, CHICANE ENTRY MARKERS & PERIMETER STROBES ---
	st_steel.set_smooth_group(-1)
	st_amber.set_smooth_group(-1)
	st_red.set_smooth_group(-1)
	# Twin heavy-duty gateway beacon pylons flanking the main berm cargo breach (+22 deg)
	for side: float in [-1.0, 1.0]:
		var gate_p := breach_dir * 28.8 + breach_perp * (side * 6.55)
		var g_pos := Vector3(gate_p.x, 0.0, gate_p.y)
		var g_xf := Transform3D(Basis(Vector3.UP, -breach_ang), g_pos)
		_st_add_box(st_steel, Vector3(0.95, 0.45, 0.95), g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.12, 0.0)))
		_st_add_cyl(st_steel, 0.14, 0.18, 2.35, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 1.48, 0.0)))
		_st_add_cyl(st_mark, 0.19, 0.19, 0.42, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 1.05, 0.0)))
		_st_add_cyl(st_amber, 0.16, 0.16, 0.24, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 2.52, 0.0)))
		_st_add_cyl(st_red, 0.14, 0.14, 0.20, 10, g_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 2.78, 0.0)))
		_add_col_box(root, Vector3(0.95, 2.8, 0.95), Vector3(gate_p.x, 1.4, gate_p.y))

	# Twin chicane-mouth entry guide bollards at the south/outpost-facing end of the baffle (-3.2 deg)
	var chicane_ang := baffle_start
	var cc := cos(chicane_ang); var cs := sin(chicane_ang)
	for cr: float in [32.8, 39.4]:
		var c_ly := float(height_fn.call(pad_xz.x + cc * cr, pad_xz.y + cs * cr)) - pad_y
		var c_pos := Vector3(cc * cr, c_ly, cs * cr)
		_st_add_box(st_steel, Vector3(0.65, 0.35, 0.65), Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 0.08, 0.0)))
		_st_add_cyl(st_steel, 0.10, 0.12, 1.75, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 1.02, 0.0)))
		_st_add_cyl(st_mark, 0.13, 0.13, 0.32, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 0.80, 0.0)))
		_st_add_cyl(st_amber, 0.13, 0.13, 0.22, 8, Transform3D(Basis.IDENTITY, c_pos + Vector3(0.0, 1.98, 0.0)))
		_add_col_box(root, Vector3(0.70, 2.1, 0.70), c_pos + Vector3(0.0, 1.05, 0.0))

	# 8 Low-profile amber perimeter marker lights along the main blast berm crest + 3 on the shadow baffle crest
	for li in range(8):
		var ang := wall_start + (float(li) + 0.5) / 8.0 * wall_span
		var lp := Vector3(cos(ang) * 28.75, 3.20, sin(ang) * 28.75)
		_st_add_cyl(st_steel, 0.10, 0.14, 0.36, 8, Transform3D(Basis.IDENTITY, lp + Vector3(0.0, 0.16, 0.0)))
		_st_add_cyl(st_amber, 0.12, 0.12, 0.16, 8, Transform3D(Basis.IDENTITY, lp + Vector3(0.0, 0.40, 0.0)))
	for bi in range(3):
		var ang := baffle_start + (float(bi) + 0.5) / 3.0 * baffle_span
		var ca := cos(ang); var sa := sin(ang)
		var b_ly := float(height_fn.call(pad_xz.x + ca * 42.75, pad_xz.y + sa * 42.75)) - pad_y
		var bp := Vector3(ca * 42.75, b_ly + 3.20, sa * 42.75)
		_st_add_cyl(st_steel, 0.10, 0.14, 0.36, 8, Transform3D(Basis.IDENTITY, bp + Vector3(0.0, 0.16, 0.0)))
		_st_add_cyl(st_amber, 0.12, 0.12, 0.16, 8, Transform3D(Basis.IDENTITY, bp + Vector3(0.0, 0.40, 0.0)))

	# --- F. PAD-EDGE CRYOGENIC PROPELLANT UMBILICAL MANIFOLD SKID (r = 13.8 m) ---
	# Positioned just outside landing leg ring on the East-SE pad rim, ready for ISRU LOX/LCH4 refueling!
	var skid_ang := approach_ang + 0.48
	var skid_pos := Vector3(cos(skid_ang) * 13.8, pad_h, sin(skid_ang) * 13.8)
	var skid_rot := Basis(Vector3.UP, -skid_ang + PI * 0.5)
	var skid_xf := Transform3D(skid_rot, skid_pos)

	# Heavy steel skid deck + valve manifold rack + 4.0 m QD umbilical stanchion
	_st_add_box(st_steel, Vector3(3.6, 0.28, 2.2), skid_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.14, 0.0)))
	_st_add_box(st_steel, Vector3(1.65, 1.45, 1.15), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.75, 0.98, 0.0)))
	_st_add_box(st_steel, Vector3(0.42, 3.85, 0.42), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-1.35, 2.15, -0.55)))
	_st_add_box(st_steel, Vector3(1.25, 0.28, 0.32), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.80, 3.88, -0.55)))
	# Safety bumper & amber/red armed telemetry beacons on skid
	_st_add_box(st_mark, Vector3(3.64, 0.12, 2.24), skid_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.28, 0.0)))
	_st_add_box(st_amber, Vector3(0.14, 0.14, 0.14), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-1.35, 4.18, -0.55)))
	_st_add_box(st_red, Vector3(0.08, 0.10, 0.08), skid_xf * Transform3D(Basis.IDENTITY, Vector3(-0.75, 1.56, 0.60)))
	_add_col_box(root, Vector3(3.7, 2.8, 2.3), skid_pos + Vector3(0.0, 1.4, 0.0), skid_rot.get_euler())

	# Twin vertical MLI-wrapped cryogenic surge/accumulator tanks on East half of skid
	st_mli.set_smooth_group(0)
	for tx: float in [0.55, 1.32]:
		_st_add_cyl(st_mli, 0.36, 0.36, 1.85, 14, skid_xf * Transform3D(Basis.IDENTITY, Vector3(tx, 1.24, 0.0)))
		_st_add_cyl(st_mli, 0.10, 0.36, 0.26, 14, skid_xf * Transform3D(Basis.IDENTITY, Vector3(tx, 2.29, 0.0)))

	# Twin insulated flexible LOX & LCH4 cryogenic hoses snaking from manifold skid to Starship aft QD port!
	var ship_basis := Basis(Vector3.UP, ship_yaw)
	for hi in range(2):
		var h_off := -0.32 + float(hi) * 0.64
		var p_start := skid_xf * Vector3(-0.35 + float(hi) * 0.45, 1.15, -0.95)
		var p_end := ship_basis * Vector3(h_off * 0.8 + 1.15, pad_h + 4.45, 4.46)
		var p_mid1 := p_start.lerp(p_end, 0.28); p_mid1.y = pad_h + 0.18
		var p_mid2 := p_start.lerp(p_end, 0.68); p_mid2.y = pad_h + 0.22
		var p_mid3 := p_start.lerp(p_end, 0.90); p_mid3.y = pad_h + 2.35
		_st_add_tube_path(st_mli, [p_start, p_mid1, p_mid2, p_mid3, p_end], 0.105, 8)

	# --- COMMIT 7 BATCHED MATERIAL MESHES (<= 7 DRAW CALLS FOR ENTIRE OLYMPUS PAD) ---
	_commit_st_mesh(root, "Pad_SinteredBasalt", st_basalt, mats["sintered_basalt"], false, false)
	_commit_st_mesh(root, "Pad_Markings", st_mark, mats["safety_amber"], false, false)
	_commit_st_mesh(root, "Pad_OlympusLavacrete", st_lava, mats["printed_lavacrete"], true, false)
	_commit_st_mesh(root, "Pad_SteelHardware", st_steel, mats["steel_dark"], true, false)
	_commit_st_mesh(root, "Pad_CryoMLI", st_mli, mats["mli_silver"], true, false)
	_commit_st_mesh(root, "Pad_AmberBeacons", st_amber, mats["emissive_amber"], false, true)
	_commit_st_mesh(root, "Pad_RedBeacons", st_red, mats["emissive_red"], false, true)
	return root


static func _build_starship_ship4(
	parent: Node3D,
	pad_xz: Vector2,
	base_y: float,
	ship_yaw: float,
	mats: Dictionary
) -> Node3D:
	## Full-scale SpaceX Starship (Ship 4 — Arrived 2037-12-17, Sol 1 Crew Lander):
	##  - 50.0 m total height, 9.0 m diameter (r = 4.50 m), tangent-ogive nosecone (33.5..50.0 m)
	##  - Brushed 304L stainless leeward face (+Z, facing the habs!) + windward black hex ceramic TPS (-Z)
	##  - 6 deployed telescoping Mars landing legs + wide crush-core footpads (walkable under skirt!)
	##  - 6 Raptor engines (3 center sea-level + 3 outer large RVac bells) in heat-blued Inconel
	##  - 4 articulated aero flaps (2 forward + 2 aft) with stainless backs & black TPS fronts
	##  - Crew viewports, leeward cargo bay hatch + overhead winch davit + crew access ladder truss
	##  - Pre-batched into strictly 6 MeshInstance3D draw calls!
	var root := Node3D.new()
	root.name = "Starship_Ship4"
	root.position = Vector3(pad_xz.x, base_y, pad_xz.y)
	root.rotation.y = ship_yaw
	parent.add_child(root)

	var st_steel := SurfaceTool.new(); st_steel.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_tps := SurfaceTool.new(); st_tps.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_rap := SurfaceTool.new(); st_rap.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_visor := SurfaceTool.new(); st_visor.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_amber := SurfaceTool.new(); st_amber.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_red := SurfaceTool.new(); st_red.begin(Mesh.PRIMITIVE_TRIANGLES)

	# --- A. 50.0 m BRUSHED 304L STAINLESS HULL + TANGENT-OGIVE NOSECONE ---
	# Build exact vertical profile (radius, y) from aft skirt lip y=2.4 m to rounded nosecap y=50.0 m
	var hull_r := 4.50
	var skirt_y := 2.40
	var ogive_y0 := 33.50
	var hull_profile: Array[Vector2] = [
		Vector2(hull_r, skirt_y),
		Vector2(hull_r, 6.2),
		Vector2(hull_r, 12.8),
		Vector2(hull_r, 19.6),
		Vector2(hull_r, 26.8),
		Vector2(hull_r, ogive_y0),
	]
	# Smooth tangent-ogive from y = 33.5 m to y = 49.1 m (rho = 33.80 m -> exact C1 join at 33.5 m)
	var rho := 33.80
	var og_steps := 12
	for oi in range(1, og_steps + 1):
		var h := lerpf(0.0, 15.65, float(oi) / float(og_steps))
		var r_og := maxf(0.55, sqrt(maxf(0.01, rho * rho - h * h)) + (hull_r - rho))
		hull_profile.append(Vector2(r_og, ogive_y0 + h))
	# Rounded hemispherical nosecap (r = 0.55 m -> 0.0 m at y = 50.0 m)
	var cap_r0 := hull_profile[hull_profile.size() - 1].x
	var cap_y0 := hull_profile[hull_profile.size() - 1].y
	var cap_h := 50.0 - cap_y0
	for ci in range(1, 5):
		var phi := float(ci) / 4.0 * PI * 0.5
		hull_profile.append(Vector2(maxf(0.02, cap_r0 * cos(phi)), cap_y0 + cap_h * sin(phi)))

	st_steel.set_smooth_group(0)
	_st_add_lathe(st_steel, hull_profile, 36, 0.0, TAU, Transform3D.IDENTITY, false)

	# Subtle horizontal circumferential weld-ring ribs separating LOX, LCH4 & payload sections
	for wy: float in [2.52, 11.4, 20.6, 28.4, 33.5]:
		_st_add_cyl(st_steel, hull_r + 0.05, hull_r + 0.05, 0.14, 36, Transform3D(Basis.IDENTITY, Vector3(0.0, wy, 0.0)), false, false)

	# Dark inner aft skirt liner + engine bay thrust-structure bulkhead dome (y = 2.4 .. 4.1 m)
	st_rap.set_smooth_group(0)
	var skirt_in_prof: Array[Vector2] = [
		Vector2(hull_r - 0.16, skirt_y),
		Vector2(hull_r - 0.16, 4.10),
		Vector2(0.10, 4.25),
	]
	_st_add_lathe(st_rap, skirt_in_prof, 28, 0.0, TAU, Transform3D.IDENTITY, true)
	# Solid bottom skirt lip rim closing outer hull to inner liner
	_st_add_flat_ring_flip(st_steel, hull_r - 0.16, hull_r, skirt_y, 32)

	# --- B. WINDWARD 180° BLACK HEXAGONAL CERAMIC TPS HEATSHIELD SHELL (-Z HALF) ---
	# Wraps exact windward half (angle in [PI - 0.04 .. TAU + 0.04], where z = sin(ang) <= 0!)
	# Offset +0.048 m proud of stainless hull with zero z-fighting at any distance
	var tps_profile: Array[Vector2] = []
	for pt: Vector2 in hull_profile:
		if pt.y <= 49.85:
			tps_profile.append(Vector2(pt.x + 0.048, pt.y))
	st_tps.set_smooth_group(0)
	var tps_a0 := PI - 0.03
	var tps_a1 := TAU + 0.03
	_st_add_lathe(st_tps, tps_profile, 20, tps_a0, tps_a1, Transform3D.IDENTITY, false)
	# Side thickness closure ribbons sealing TPS edge cleanly back to stainless hull
	st_tps.set_smooth_group(-1)
	for edge_idx in range(2):
		var e_ang := tps_a0 if edge_idx == 0 else tps_a1
		var ca := cos(e_ang); var sa := sin(e_ang)
		for iv in range(tps_profile.size() - 1):
			var r_out0 := tps_profile[iv].x; var y0 := tps_profile[iv].y
			var r_out1 := tps_profile[iv + 1].x; var y1 := tps_profile[iv + 1].y
			var r_in0 := r_out0 - 0.055; var r_in1 := r_out1 - 0.055
			var a := Vector3(ca * r_out0, y0, sa * r_out0)
			var b := Vector3(ca * r_in0, y0, sa * r_in0)
			var c := Vector3(ca * r_in1, y1, sa * r_in1)
			var d := Vector3(ca * r_out1, y1, sa * r_out1)
			if edge_idx == 0:
				_add_quad_cw(st_tps, a, d, c, b)
			else:
				_add_quad_cw(st_tps, a, b, c, d)

	# --- C. 6 DEPLOYED TELESCOPING MARS LANDING LEGS + WIDE CRUSH-CORE FOOTPADS ---
	# 60° spacing (30°, 90°, 150°, 210°, 270°, 330°) leaves clear walkable bays on +Z/+X/-X!
	st_steel.set_smooth_group(-1)
	st_amber.set_smooth_group(-1)
	for li in range(6):
		var lang := deg_to_rad(30.0 + float(li) * 60.0)
		var ca := cos(lang); var sa := sin(lang)
		var r_dir := Vector3(ca, 0.0, sa)
		var t_dir := Vector3(-sa, 0.0, ca)
		var leg_basis := Basis(r_dir, Vector3.UP, t_dir)

		# Aerodynamic upper leg fairing housing bolted to aft skirt (y = 2.6..5.4 m)
		_st_add_box(st_steel, Vector3(0.72, 2.85, 0.96), Transform3D(leg_basis, r_dir * 4.58 + Vector3(0.0, 4.05, 0.0)))
		# Main telescoping stainless/titanium oleo strut (hull -> wide footpad at r = 6.35 m)
		var p_top := r_dir * 4.55 + Vector3(0.0, 4.75, 0.0)
		var p_foot := r_dir * 6.35 + Vector3(0.0, 0.24, 0.0)
		_st_add_strut(st_steel, p_top, p_foot, 0.23, 12)
		# Lower telescoping inner piston sleeve + safety-amber crush-core indicator ring
		var p_mid := p_top.lerp(p_foot, 0.56)
		_st_add_strut(st_steel, p_mid, p_foot, 0.17, 10)
		_st_add_strut(st_amber, p_mid - (p_foot - p_top).normalized() * 0.14, p_mid + (p_foot - p_top).normalized() * 0.14, 0.255, 10)
		# Twin A-frame lateral drag braces anchoring back into aft skirt ring
		for sgn: float in [-1.0, 1.0]:
			var p_anchor := r_dir * 4.35 + t_dir * (sgn * 0.88) + Vector3(0.0, 2.58, 0.0)
			_st_add_strut(st_steel, p_anchor, p_foot + Vector3(0.0, 0.28, 0.0), 0.10, 8)
		# Wide circular self-leveling crush-core footpad resting solidly at y = 0.0 on sintered pad!
		_st_add_cyl(st_steel, 0.78, 0.96, 0.24, 14, Transform3D(Basis.IDENTITY, Vector3(p_foot.x, 0.12, p_foot.z)))
		_st_add_cyl(st_rap, 0.42, 0.48, 0.20, 12, Transform3D(Basis.IDENTITY, Vector3(p_foot.x, 0.30, p_foot.z)))

		# Solid layer-1 colliders on footpad and leg strut (keeping archways between legs walkable!)
		_add_col_box(root, Vector3(1.9, 0.55, 1.9), Vector3(p_foot.x, 0.27, p_foot.z))
		_add_col_box(root, Vector3(1.4, 3.6, 1.1), r_dir * 5.25 + Vector3(0.0, 2.2, 0.0), Vector3(0.0, -lang, 0.0))

	# Main hull cylinder collider starting above y = 2.65 m so player can walk right under the skirt!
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

	# --- D. 6 RAPTOR ENGINES UNDER THE SKIRT (3 CENTER SEA-LEVEL + 3 OUTER RVAC) ---
	# 3 Center Sea-Level Raptors (r_ring = 1.08 m, exit r = 0.65 m, exit lip y = 2.15 m)
	for ri in range(3):
		var ang := deg_to_rad(30.0 + float(ri) * 120.0)
		var r_pos := Vector3(cos(ang) * 1.08, 2.15, sin(ang) * 1.08)
		_st_add_raptor_bell(st_rap, r_pos, 0.65, 0.24, 1.55, 18)
		_st_add_cyl(st_steel, 0.34, 0.34, 0.55, 10, Transform3D(Basis.IDENTITY, r_pos + Vector3(0.0, 1.78, 0.0)))
	# 3 Outer Large Raptor Vacuum (RVac) Engines (r_ring = 2.74 m, exit r = 1.15 m, exit lip y = 1.65 m)
	for ri in range(3):
		var ang := deg_to_rad(90.0 + float(ri) * 120.0)
		var r_pos := Vector3(cos(ang) * 2.74, 1.65, sin(ang) * 2.74)
		_st_add_raptor_bell(st_rap, r_pos, 1.15, 0.30, 2.25, 22)
		_st_add_cyl(st_steel, 0.42, 0.42, 0.52, 10, Transform3D(Basis.IDENTITY, r_pos + Vector3(0.0, 2.42, 0.0)))

	# --- E. 4 ARTICULATED AERO FLAPS (2 LARGE AFT + 2 FORWARD CANARDS) ---
	# Symmetrical on ±X, canted slightly leeward (+Z) at parked landed attitude
	for side: float in [-1.0, 1.0]:
		# Large Aft Flap (y = 3.2 .. 14.8 m, span out to x = ±8.65 m)
		_st_add_starship_flap(st_steel, st_tps, side, 4.42, 3.20, 14.80, 8.65, 3.85, 10.60, 0.60, 0.24, 1.05)
		# Aft flap cylindrical root hinge pod fairing
		st_steel.set_smooth_group(0)
		_st_add_cyl(st_steel, 0.44, 0.44, 11.4, 12, Transform3D(Basis.IDENTITY, Vector3(side * 4.48, 9.0, 0.05)))

		# Forward Canard Flap (y = 37.4 .. 44.6 m, following ogive taper out to x = ±6.55 m)
		var r_f0 := _ogive_radius_at(37.4, ogive_y0, hull_r, rho)
		var r_f1 := _ogive_radius_at(44.6, ogive_y0, hull_r, rho)
		_st_add_starship_flap_tapered(st_steel, st_tps, side, r_f0 - 0.12, r_f1 - 0.12, 37.4, 44.6, 6.55, 38.0, 42.1, 0.42, 0.18, 0.78)
		# Forward hinge pod along tapered ogive root
		_st_add_strut(st_steel, Vector3(side * r_f0, 37.4, 0.04), Vector3(side * r_f1, 44.6, 0.04), 0.28, 10)

	# --- F. CREW VIEWPORTS, LEEWARD CARGO BAY HATCH, WINCH DAVIT & CREW ACCESS TRUSS ---
	# 1. Forward Crew Deck Panoramic UV Gold-Tinted Viewport Band (leeward +Z, y = 32.0..34.4 m)
	st_visor.set_smooth_group(-1)
	for vi in range(-1, 2):
		var vang := float(vi) * 0.34
		var vx := sin(vang) * (hull_r + 0.04)
		var vz := cos(vang) * (hull_r + 0.04)
		var v_xf := Transform3D(Basis(Vector3.UP, vang), Vector3(vx, 32.95, vz))
		_st_add_box(st_visor, Vector3(1.26, 1.55, 0.14), v_xf)
		_st_add_box(st_rap, Vector3(1.42, 1.72, 0.09), v_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, -0.02)))

	# 2. Recessed Leeward Cargo Bay Payload Hatch (y = 22.0 .. 27.6 m, w = 3.2 m) + Overhead Winch Davit
	st_steel.set_smooth_group(-1)
	st_rap.set_smooth_group(-1)
	_st_add_box(st_rap, Vector3(3.45, 5.75, 0.18), Transform3D(Basis.IDENTITY, Vector3(0.0, 24.8, hull_r - 0.04)))
	for sx: float in [-0.78, 0.78]:
		_st_add_box(st_steel, Vector3(1.48, 5.42, 0.12), Transform3D(Basis.IDENTITY, Vector3(sx, 24.8, hull_r + 0.04)))
	# Overhead cargo winch davit boom protruding +2.5 m from upper cargo bay + twin hoist cables + spreader bar
	_st_add_box(st_steel, Vector3(0.42, 0.38, 2.75), Transform3D(Basis.IDENTITY, Vector3(0.0, 27.95, hull_r + 1.25)))
	_st_add_strut(st_steel, Vector3(0.0, 29.55, hull_r - 0.05), Vector3(0.0, 28.05, hull_r + 2.45), 0.075, 8)
	# Twin steel hoist cables descending to parked cargo spreader bar near the pad
	for cx: float in [-0.55, 0.55]:
		_st_add_strut(st_steel, Vector3(cx, 27.85, hull_r + 2.25), Vector3(cx, 1.95, hull_r + 2.25), 0.022, 6)
	_st_add_box(st_amber, Vector3(1.65, 0.22, 0.42), Transform3D(Basis.IDENTITY, Vector3(0.0, 1.85, hull_r + 2.25)))
	_st_add_box(st_steel, Vector3(1.35, 0.14, 0.28), Transform3D(Basis.IDENTITY, Vector3(0.0, 1.66, hull_r + 2.25)))

	# 3. Deployed External Crew Access Ladder / Lift Truss (leeward +Z right flank, y = 0 .. 20.4 m)
	var lx := 1.48
	var lz := hull_r + 0.62
	var truss_h := 20.4
	# Base boarding platform & handrails on sintered pad
	_st_add_box(st_steel, Vector3(1.55, 0.22, 1.65), Transform3D(Basis.IDENTITY, Vector3(lx, 0.11, lz)))
	# 4 vertical lattice rails + horizontal ladder rungs + safety hoops
	for dx: float in [-0.46, 0.46]:
		for dz: float in [-0.38, 0.38]:
			_st_add_strut(st_steel, Vector3(lx + dx, 0.20, lz + dz), Vector3(lx + dx, truss_h, lz + dz), 0.042, 6)
	for ri in range(18):
		var ry := 1.15 + float(ri) * 1.10
		_st_add_strut(st_steel, Vector3(lx - 0.46, ry, lz - 0.38), Vector3(lx + 0.46, ry, lz - 0.38), 0.024, 6)
		_st_add_strut(st_steel, Vector3(lx - 0.46, ry, lz + 0.38), Vector3(lx + 0.46, ry, lz + 0.38), 0.024, 6)
		if ri % 3 == 0:
			_st_add_strut(st_steel, Vector3(lx - 0.46, ry, lz - 0.38), Vector3(lx - 0.46, ry, lz + 0.38), 0.028, 6)
			_st_add_strut(st_steel, Vector3(lx + 0.46, ry, lz - 0.38), Vector3(lx + 0.46, ry, lz + 0.38), 0.028, 6)
	# Mid-hull crew airlock landing platform (y = 19.6 m) & parked personnel lift basket (y = 0.6..2.6 m)
	_st_add_box(st_steel, Vector3(1.75, 0.18, 1.45), Transform3D(Basis.IDENTITY, Vector3(lx, 19.65, lz - 0.20)))
	_st_add_box(st_rap, Vector3(1.25, 2.05, 0.14), Transform3D(Basis.IDENTITY, Vector3(lx, 20.68, hull_r - 0.02)))
	# Suspended yellow/amber crew lift basket parked near the base for EVA boarding
	_st_add_box(st_amber, Vector3(1.18, 0.14, 1.05), Transform3D(Basis.IDENTITY, Vector3(lx, 0.42, lz)))
	_st_add_box(st_amber, Vector3(1.18, 0.10, 1.05), Transform3D(Basis.IDENTITY, Vector3(lx, 1.52, lz)))
	_add_col_box(root, Vector3(1.6, 20.4, 1.6), Vector3(lx, 10.2, lz))

	# 4. Red Aviation Obstruction Beacon on Nosecone Tip (y = 50.15 m) & Airlock Marker
	st_red.set_smooth_group(-1)
	_st_add_cyl(st_steel, 0.06, 0.10, 0.32, 8, Transform3D(Basis.IDENTITY, Vector3(0.0, 50.08, 0.0)))
	_st_add_cyl(st_red, 0.14, 0.14, 0.24, 10, Transform3D(Basis.IDENTITY, Vector3(0.0, 50.32, 0.0)))
	_st_add_box(st_red, Vector3(0.18, 0.12, 0.10), Transform3D(Basis.IDENTITY, Vector3(lx, 21.82, hull_r + 0.08)))

	# --- COMMIT 6 BATCHED MATERIAL MESHES (6 DRAW CALLS FOR ENTIRE STARSHIP SHIP 4!) ---
	_commit_st_mesh(root, "Ship4_Stainless304L", st_steel, mats["starship_steel"], true, false)
	_commit_st_mesh(root, "Ship4_CeramicTPS", st_tps, mats["starship_tps"], true, false)
	_commit_st_mesh(root, "Ship4_RaptorInconel", st_rap, mats["raptor_inconel"], true, false)
	_commit_st_mesh(root, "Ship4_GoldViewports", st_visor, mats["gold_visor"], false, false)
	_commit_st_mesh(root, "Ship4_SafetyAccents", st_amber, mats["safety_amber"], false, false)
	_commit_st_mesh(root, "Ship4_NoseBeacon", st_red, mats["emissive_red"], false, true)
	return root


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
