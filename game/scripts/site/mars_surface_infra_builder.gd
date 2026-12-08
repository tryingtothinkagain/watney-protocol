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

	# 5. Sabatier ISRU Propellant & Cryogenic Tank Farm (DRA 5.0)
	var isru_pos := Vector2(-89.0, -12.0)
	_build_sabatier_isru_plant(root, height_fn, mats, isru_pos)
	facilities["Sabatier_ISRU_Plant"] = Vector3(isru_pos.x, float(height_fn.call(isru_pos.x, isru_pos.y)), isru_pos.y)

	# 6. Heavy Construction Fleet Yard (Autonomous Excavator + Stowed 3D-Printer Gantry)
	var exc_pos := Vector2(-47.0, -19.5)
	_build_regolith_excavator(root, height_fn, mats, exc_pos, 0.28)
	facilities["Regolith_Excavator"] = Vector3(exc_pos.x, float(height_fn.call(exc_pos.x, exc_pos.y)), exc_pos.y)

	var gantry_pos := Vector2(-49.0, 16.5)
	_build_stowed_printer_gantry(root, height_fn, mats, gantry_pos, 0.06)
	facilities["Lavacrete_3D_Gantry"] = Vector3(gantry_pos.x, float(height_fn.call(gantry_pos.x, gantry_pos.y)), gantry_pos.y)

	# 7. Pressurized Mars Surface Rover (SEV-1) + Charging Bollard + Utility Cart
	var rover_pos := Vector2(-16.0, 21.0)
	var charger_pos := Vector2(-19.6, 18.2)
	_build_pressurized_rover(root, height_fn, mats, rover_pos, -0.38, charger_pos)
	facilities["Pressurized_Rover_SEV1"] = Vector3(rover_pos.x, float(height_fn.call(rover_pos.x, rover_pos.y)), rover_pos.y)

	var cart_pos := Vector2(15.0, 20.0)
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

	# Batch static primitive meshes per facility (or per FSP unit) for tight frustum culling at 144 FPS
	var batched_meshes := 0
	for child in root.get_children():
		if child is Node3D:
			if child.name == "FSP_PowerFarm":
				for sub in child.get_children():
					if sub is Node3D:
						batched_meshes += _batch_facility_primitives(sub as Node3D)
			else:
				batched_meshes += _batch_facility_primitives(child as Node3D)

	return {
		"root": root,
		"fsp_root": fsp_root,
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

	for idx in range(positions.size()):
		var p := positions[idx]
		var unit := Node3D.new()
		unit.name = "FSP_Unit_%d" % (idx + 1)
		var gy := float(height_fn.call(p.x, p.y))
		var min_y := _sample_min_height(height_fn, p.x, p.y, 5.4)
		unit.position = Vector3(p.x, gy, p.y)
		farm_root.add_child(unit)

		var skirt_drop := maxf(0.85, (gy - min_y) + 0.65)

		# a. Compacted basaltic regolith radiation-shielding berm ring (2.65 m tall, 10.8 m OD)
		# U-notch oriented toward -X (away from habs) for robotic maintenance access
		var berm_mesh := _make_regolith_berm_ring_mesh(1.65, 5.40, 2.65, skirt_drop, 32, 101 + idx * 37)
		_add_custom_mesh(unit, berm_mesh, mats["regolith_berm"], Vector3.ZERO, Vector3.ZERO, true)
		_add_berm_ring_collision(unit, 3.52, 2.65, 2.30, 8)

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
# 5. SABATIER ISRU PROPELLANT & CRYOGENIC TANK FARM (DRA 5.0)
# ---------------------------------------------------------------------------

static func _build_sabatier_isru_plant(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	center_xz: Vector2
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
	var copv_p := Vector3(-6.8, sk.y, 1.8)
	_add_box(root, Vector3(1.15, 0.32, 2.15), mats["steel_dark"], copv_p + Vector3(0.0, 0.06, 0.0), Vector3.ZERO, true, true)
	for cz: float in [-0.52, 0.52]:
		_add_cyl(root, 0.38, 0.38, 1.85, mats["alu_truss"], copv_p + Vector3(0.0, 1.25, cz), Vector3.ZERO, true, 16)
		_add_sphere(root, 0.38, mats["alu_truss"], copv_p + Vector3(0.0, 2.18, cz), Vector3(1.0, 0.65, 1.0), false, 14, 8)
		_add_cyl(root, 0.09, 0.09, 0.24, mats["safety_amber"], copv_p + Vector3(0.0, 2.52, cz), Vector3.ZERO, false, 10)
	_add_col_box(root, Vector3(1.2, 2.6, 2.2), copv_p + Vector3(0.0, 1.3, 0.0))

	# e. ZBO Cryocooler Skid & Matte-White Z-93 Vertical Radiator Wing (4.2 m x 2.0 m)
	var zbo_p := Vector3(-7.4, sk.y, -2.8)
	_add_box(root, Vector3(1.35, 1.05, 1.85), mats["steel_dark"], zbo_p + Vector3(0.0, 0.42, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.10, 2.10, 4.20), mats["z93_white"], zbo_p + Vector3(0.0, 2.22, 0.0), Vector3.ZERO, true, true)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 1.18, 0.0), Vector3.ZERO, false, false)
	_add_box(root, Vector3(0.14, 0.10, 4.30), mats["alu_truss"], zbo_p + Vector3(0.0, 3.28, 0.0), Vector3.ZERO, false, false)
	for rz: float in [-1.85, 0.0, 1.85]:
		_add_cyl(root, 0.055, 0.055, 2.35, mats["alu_truss"], zbo_p + Vector3(0.0, 1.12, rz), Vector3.ZERO, false, 8)

	# Overhead stainless cryogenic transfer manifolds linking reactor skid to LOX & LCH4 tanks
	_add_strut(root, sk + Vector3(1.4, 2.35, -0.5), Vector3(1.4, 3.50, -3.4), 0.06, mats["stainless"], false)
	_add_strut(root, Vector3(1.4, 3.50, -3.4), Vector3(1.4, 3.50, 0.6), 0.06, mats["stainless"], false)
	_add_strut(root, sk + Vector3(-0.2, 2.35, 1.2), ch4_c + Vector3(0.0, 1.54, 0.0), 0.06, mats["stainless"], false)

	# f. Low Compacted Regolith Blast / Deflection Berm along hab-facing East edge (x_local = +5.6)
	var berm_pts: Array[Vector2] = [
		Vector2(3.6, -6.8),
		Vector2(5.4, -4.5),
		Vector2(5.8, -0.8),
		Vector2(5.4, 3.2),
		Vector2(3.4, 6.2),
	]
	var blast_berm_mesh := _make_linear_regolith_berm_mesh(berm_pts, 1.85, 1.25, 3.80, 1.05, 507)
	_add_custom_mesh(root, blast_berm_mesh, mats["regolith_berm"], Vector3.ZERO, Vector3.ZERO, true)
	for bi in range(berm_pts.size() - 1):
		var a := berm_pts[bi]
		var b := berm_pts[bi + 1]
		var mid := (a + b) * 0.5
		var seg_len := a.distance_to(b)
		var yaw := atan2(b.x - a.x, b.y - a.y)
		var cs_holder := Node3D.new()
		cs_holder.position = Vector3(mid.x, 0.90, mid.y)
		cs_holder.rotation.y = yaw
		root.add_child(cs_holder)
		_add_col_box(cs_holder, Vector3(2.8, 1.85, seg_len + 0.4), Vector3.ZERO)

	return root


# ---------------------------------------------------------------------------
# 6A. AUTONOMOUS REGOLITH EXCAVATOR / EARTHMOVER (HAB 1'S BUILDER!)
# ---------------------------------------------------------------------------

static func _build_regolith_excavator(
	parent: Node3D,
	height_fn: Callable,
	mats: Dictionary,
	pos_xz: Vector2,
	yaw_rad: float
) -> Node3D:
	var root := Node3D.new()
	root.name = "Autonomous_Regolith_Excavator"
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	root.rotation.y = yaw_rad
	parent.add_child(root)

	# Local +Z = forward (bucket drum), -Z = rear (basalt hopper), X = width (2.5 m)
	# Twin articulated heavy caterpillar tracks (length 3.3 m, width 0.56 m, height 0.78 m)
	for sx: float in [-0.94, 0.94]:
		# Track pod armor beam & upper/lower rubber-steel grouser belt
		_add_box(root, Vector3(0.56, 0.54, 2.55), mats["tire_mesh"], Vector3(sx, 0.39, -0.15), Vector3.ZERO, true, true)
		_add_box(root, Vector3(0.46, 0.40, 2.30), mats["steel_dark"], Vector3(sx, 0.40, -0.15), Vector3.ZERO, false, true)
		# Front & rear heavy drive sprockets (cylinders flush with ground y = 0)
		_add_cyl(root, 0.38, 0.38, 0.58, mats["tire_mesh"], Vector3(sx, 0.38, 1.12), Vector3(0.0, 0.0, PI * 0.5), true, 14)
		_add_cyl(root, 0.38, 0.38, 0.58, mats["tire_mesh"], Vector3(sx, 0.38, -1.42), Vector3(0.0, 0.0, PI * 0.5), true, 14)
		_add_cyl(root, 0.16, 0.16, 0.62, mats["safety_amber"], Vector3(sx, 0.38, 1.12), Vector3(0.0, 0.0, PI * 0.5), false, 10)
		_add_cyl(root, 0.16, 0.16, 0.62, mats["safety_amber"], Vector3(sx, 0.38, -1.42), Vector3(0.0, 0.0, PI * 0.5), false, 10)
		# 4 lower bogie road wheels
		for bi in range(4):
			var bz := -0.95 + float(bi) * 0.58
			_add_cyl(root, 0.16, 0.16, 0.60, mats["steel_dark"], Vector3(sx, 0.19, bz), Vector3(0.0, 0.0, PI * 0.5), false, 10)

	# Lower heavy structural bridge chassis + safety-amber weathered power-pack hull
	_add_box(root, Vector3(1.65, 0.34, 2.85), mats["steel_dark"], Vector3(0.0, 0.66, -0.10), Vector3.ZERO, true, true)
	_add_box(root, Vector3(1.78, 0.88, 1.75), mats["safety_amber"], Vector3(0.0, 1.24, 0.38), Vector3.ZERO, true, true)
	# Sloped top thermal radiator louvers on power pack
	_add_box(root, Vector3(1.48, 0.12, 1.25), mats["z93_white"], Vector3(0.0, 1.72, 0.35), Vector3.ZERO, false, true)
	for li in range(5):
		_add_box(root, Vector3(1.82, 0.06, 0.14), mats["steel_dark"], Vector3(0.0, 1.10 + float(li) * 0.12, 0.38), Vector3.ZERO, false, false)

	# Rear sloped regolith dust dump hopper (partially filled with dusty dark regolith)
	_add_box(root, Vector3(1.92, 0.92, 1.38), mats["steel_dark"], Vector3(0.0, 1.26, -1.16), Vector3(-0.10, 0.0, 0.0), true, true)
	_add_box(root, Vector3(1.74, 0.42, 1.18), mats["regolith_berm"], Vector3(0.0, 1.52, -1.16), Vector3(-0.10, 0.0, 0.0), false, false)
	# Rear safety hazard bumper
	_add_box(root, Vector3(2.18, 0.24, 0.14), mats["safety_stripe"], Vector3(0.0, 0.68, -1.86), Vector3.ZERO, false, false)

	# Articulated hydraulic lift arms + piston rams + counter-rotating RASSOR regolith bucket drum
	for sx: float in [-0.98, 0.98]:
		_add_strut(root, Vector3(sx, 1.28, 0.85), Vector3(sx, 0.62, 2.18), 0.085, mats["safety_amber"], true)
		_add_strut(root, Vector3(sx * 0.86, 0.78, 1.05), Vector3(sx * 0.94, 0.88, 1.82), 0.048, mats["stainless"], false)
	# Wide counter-rotating cylindrical bucket drum (2.35 m wide, r = 0.44 m)
	_add_cyl(root, 0.44, 0.44, 2.32, mats["steel_dark"], Vector3(0.0, 0.56, 2.24), Vector3(0.0, 0.0, PI * 0.5), true, 16)
	_add_cyl(root, 0.48, 0.48, 0.12, mats["safety_amber"], Vector3(-1.12, 0.56, 2.24), Vector3(0.0, 0.0, PI * 0.5), false, 14)
	_add_cyl(root, 0.48, 0.48, 0.12, mats["safety_amber"], Vector3(1.12, 0.56, 2.24), Vector3(0.0, 0.0, PI * 0.5), false, 14)
	# Angled hardened scoop blades around the digging drum
	for bi in range(6):
		var bang := float(bi) * TAU / 6.0
		_add_box(
			root, Vector3(2.15, 0.06, 0.16), mats["alu_truss"],
			Vector3(0.0, 0.56 + sin(bang) * 0.46, 2.24 + cos(bang) * 0.46),
			Vector3(bang, 0.0, 0.0), false, false
		)

	# Stereo autonomy mast, LiDAR puck, UHF antenna & amber work beacons
	_add_cyl(root, 0.045, 0.055, 0.85, mats["alu_truss"], Vector3(0.55, 2.02, 0.88), Vector3.ZERO, true, 10)
	_add_box(root, Vector3(0.52, 0.14, 0.16), mats["rover_white"], Vector3(0.55, 2.48, 0.88), Vector3.ZERO, false, true)
	_add_cyl(root, 0.05, 0.05, 0.08, mats["optic_lens"], Vector3(0.36, 2.48, 0.96), Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_add_cyl(root, 0.05, 0.05, 0.08, mats["optic_lens"], Vector3(0.74, 2.48, 0.96), Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_add_cyl(root, 0.075, 0.075, 0.12, mats["emissive_amber"], Vector3(-0.68, 1.82, 0.88), Vector3.ZERO, false, 10)
	_add_cyl(root, 0.075, 0.075, 0.12, mats["emissive_amber"], Vector3(0.68, 1.82, -1.45), Vector3.ZERO, false, 10)

	_add_col_box(root, Vector3(2.55, 2.15, 4.45), Vector3(0.0, 1.08, 0.25))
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
	seed_val: int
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
		var sl: Array[Vector3] = [
			Vector3(p.x - nrm.x * bw, -skirt_depth, p.y - nrm.y * bw),
			Vector3(p.x - nrm.x * tw, h, p.y - nrm.y * tw),
			Vector3(p.x + nrm.x * tw, h, p.y + nrm.y * tw),
			Vector3(p.x + nrm.x * bw, -skirt_depth, p.y + nrm.y * bw),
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

	var optic := StandardMaterial3D.new()
	optic.albedo_color = Color(0.05, 0.09, 0.18)
	optic.metallic = 0.86
	optic.roughness = 0.05
	_mats["optic_lens"] = optic

	# 10. Subtle Emissive Status LEDs & Amber Perimeter Beacons (NO sci-fi reactor glow!)
	_mats["emissive_amber"] = _make_emissive(Color(0.95, 0.62, 0.16), Color(1.0, 0.56, 0.08), 2.6)
	_mats["emissive_green"] = _make_emissive(Color(0.18, 0.76, 0.34), Color(0.18, 0.90, 0.38), 1.9)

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
