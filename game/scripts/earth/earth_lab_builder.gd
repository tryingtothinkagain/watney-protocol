class_name EarthLabBuilder
extends Node3D
## Builds the spacious, fully indoor Texas Institute for Science and Technology (TIST)
## Controlled-Environment Agriculture (CEA) Training Bay (Spring 2037) — 24 m W x 16 m D x 4.8 m H
## with insulated architectural walls, solid acoustic roof deck, overhead industrial linear LED bays,
## 4 framed North observation windows looking onto sunlit Texas live oaks, rotated clockwise 5-station
## layout (Station 1 first on player's left), Giant Live 3D Mars Operating Cost Board above Station 5,
## Ship 4 Departure Briefing Desk, and live procedural instructor NPC Dr. Harlan Reeves.

const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")

signal instructor_interacted()
signal briefing_desk_interacted()

const HALL_WIDTH := 24.0   # x in [-12.0, +12.0]
const HALL_DEPTH := 16.0   # z in [-8.0, +8.0]
const WALL_H := 4.80
const FLOOR_Y := 0.0

const PLAYER_SPAWN_POS := Vector3(0.0, 0.12, 6.2)
const HARLAN_POS := Vector3(-1.8, 0.0, 3.6)
const AUTOCLAVE_POS := Vector3(-8.6, 0.0, 0.2)
const PREP_BENCH_POS := Vector3(-3.2, 0.0, -5.4)
const BRIEFING_DESK_POS := Vector3(2.8, 0.0, 4.6)

var harlan_node: Node3D = null
var briefing_desk_node: Node3D = null
var mars_cost_board_node: Node3D = null
var mars_cost_body_label: Label3D = null
var mars_cost_total_label: Label3D = null
var mix_timer_sign_label: Label3D = null

var _harlan_torso: Node3D = null
var _harlan_head: Node3D = null
var _harlan_mug_arm: Node3D = null
var _fan_rotors: Array[Node3D] = []
var _anim_time: float = 0.0
var _mats: Dictionary = {}
var _last_cost_board_total_sol: float = -1.0


static func get_station_positions() -> Dictionary:
	## Canonical clockwise 5-station coordinates (rotated counter-clockwise so Station 1 is
	## immediately on the player's LEFT upon spawning at South entrance (0.0, 0.12, +6.2)).
	return {
		# Station 1 (Front-Left): 2-Tier NFT Lifecycle Rack (Autoclave relocated right beside at x=-8.6, z=0.2)
		"lifecycle_rack": {"pos": Vector3(-8.2, 0.0, 2.6), "yaw": PI * 0.5},
		# Station 2 (Back-Left): Mixing Bench + Mini-DWC Starter Tray
		"mix_rack": {"pos": Vector3(-8.0, 0.0, -3.4), "yaw": deg_to_rad(55.0)},
		"starter_tray": {"pos": Vector3(-6.8, 0.0, -5.0), "yaw": deg_to_rad(30.0)},
		# Station 3 (Back-Center): Calibration & Diagnostics Rack (Prep Bench right beside at x=-3.2, z=-5.4)
		"diag_rack": {"pos": Vector3(-0.4, 0.0, -5.4), "yaw": 0.0},
		# Station 4 (Back-Right): Scientific Method Control vs. Test Potato DWCs + Unarmed 4-Head Doser Rack
		"sci_control_dwc": {"pos": Vector3(5.4, 0.0, -5.0), "yaw": deg_to_rad(-25.0)},
		"sci_test_dwc": {"pos": Vector3(7.2, 0.0, -4.6), "yaw": deg_to_rad(-35.0)},
		"sci_doser_rack": {"pos": Vector3(8.8, 0.0, -3.0), "yaw": deg_to_rad(-80.0)},
		# Station 5 (Front-Right): Real-Time Mars Cost Showcase Bay (2 NFT Racks + 4 DWC Tanks)
		"econ_rack_1": {"pos": Vector3(9.2, 0.0, 0.4), "yaw": -PI * 0.5},
		"econ_rack_2": {"pos": Vector3(9.2, 0.0, 2.6), "yaw": -PI * 0.5},
		"econ_tomato_1": {"pos": Vector3(6.8, 0.0, 0.3), "yaw": -PI * 0.5},
		"econ_tomato_2": {"pos": Vector3(6.8, 0.0, 1.5), "yaw": -PI * 0.5},
		"econ_potato_1": {"pos": Vector3(6.8, 0.0, 2.7), "yaw": -PI * 0.5},
		"econ_potato_2": {"pos": Vector3(6.8, 0.0, 3.9), "yaw": -PI * 0.5},
		# Compatibility aliases for any legacy lookup
		"diag_potato_dwc": {"pos": Vector3(7.2, 0.0, -4.6), "yaw": deg_to_rad(-35.0)},
		"tomato_dwc": {"pos": Vector3(6.8, 0.0, 0.3), "yaw": -PI * 0.5},
	}


func _ready() -> void:
	name = "EarthLabBuilder"
	build_all()


func build_all() -> void:
	if get_child_count() > 0:
		return
	_build_sky_and_lighting()
	_build_exterior_texas_vista()
	_build_indoor_facility_shell()
	_build_overhead_banner_lights_and_fans()
	_build_station_markings_and_stanchions()
	_build_station5_mars_cost_board()
	_build_briefing_desk()
	_build_harlan_reeves()


func _process(delta: float) -> void:
	_anim_time += delta
	for i in range(_fan_rotors.size()):
		var rotor := _fan_rotors[i]
		if is_instance_valid(rotor):
			rotor.rotation.z += delta * (6.8 + float(i % 2) * 0.5)

	if _harlan_torso != null and is_instance_valid(_harlan_torso):
		var breath := sin(_anim_time * 1.45)
		_harlan_torso.position.y = 1.13 + breath * 0.006
		_harlan_torso.scale = Vector3(1.0 + breath * 0.006, 1.0, 1.0 + breath * 0.008)
	if _harlan_head != null and is_instance_valid(_harlan_head):
		_harlan_head.rotation.y = sin(_anim_time * 0.42) * 0.11
		_harlan_head.rotation.x = sin(_anim_time * 0.68 + 0.8) * 0.035 - 0.02
	if _harlan_mug_arm != null and is_instance_valid(_harlan_mug_arm):
		_harlan_mug_arm.rotation.x = deg_to_rad(-44.0) + sin(_anim_time * 0.95) * 0.03


func update_mars_cost_board(report: Dictionary) -> void:
	## Update the giant 3D overhead Mars Operating Cost Meter above Station 5 in real time.
	if mars_cost_body_label == null or mars_cost_total_label == null:
		return
	const MARS_SOL_H := 24.6229
	const MARS_KWH_USD := 145.46
	var led_w := float(report.get("led_w", 0.0))
	var pump_w := float(report.get("pump_w", 0.0))
	var doser_w := float(report.get("doser_w", 0.0))
	var pump_sol := float(report.get("pump_cost_sol", (pump_w * MARS_SOL_H / 1000.0) * MARS_KWH_USD))
	var doser_sol := float(report.get("doser_cost_sol", (doser_w * MARS_SOL_H / 1000.0) * MARS_KWH_USD))
	var power_sol := float(report.get("power_usd_per_sol", 0.0))
	var led_sol := float(report.get("led_cost_sol", maxf(0.0, power_sol - pump_sol - doser_sol)))
	var water_l_sol := float(report.get("water_l_per_sol", report.get("water_l_sol", 0.0)))
	var water_sol := float(report.get("water_usd_per_sol", report.get("water_cost_sol", 0.0)))
	var fill_l := float(report.get("water_fill_l", report.get("fill_water_l", 0.0)))
	var fill_usd := float(report.get("water_fill_usd", report.get("fill_water_usd", 0.0)))
	var total_sol := float(report.get("total_usd_per_sol", report.get("total_cost_sol", power_sol + water_sol)))
	var total_month := float(report.get("total_usd_per_month", report.get("total_cost_month", total_sol * 30.0)))
	_last_cost_board_total_sol = total_sol

	mars_cost_body_label.text = (
		"LED Grow Bars:   %5.0f W   →   $%7.0f / sol\n"
		+ "Pumps & Air:     %5.0f W   →   $%7.0f / sol\n"
		+ "4-Head Dosers:   %5.0f W   →   $%7.0f / sol\n"
		+ "Water Use:      %5.2f L/sol  →  $%6.0f / sol  (Fill %.0f L = $%s)"
	) % [
		led_w, led_sol,
		pump_w, pump_sol,
		doser_w, doser_sol,
		water_l_sol, water_sol,
		fill_l, _format_usd_int(fill_usd),
	]
	mars_cost_total_label.text = "TOTAL MARS BURN:  $%s / sol   ·   $%s / month" % [
		_format_usd_int(total_sol),
		_format_usd_int(total_month),
	]


func get_last_cost_board_total_sol() -> float:
	return _last_cost_board_total_sol


func update_mix_timer_sign(status_text: String, active: bool, ready: bool) -> void:
	if mix_timer_sign_label == null:
		return
	mix_timer_sign_label.text = status_text
	if ready:
		mix_timer_sign_label.modulate = Color(0.45, 0.98, 0.64)
	elif active:
		mix_timer_sign_label.modulate = Color(1.0, 0.78, 0.36)
	else:
		mix_timer_sign_label.modulate = Color(0.76, 0.86, 0.92)


func _format_usd_int(val: float) -> String:
	var n := int(roundf(maxf(0.0, val)))
	var s := str(n)
	var out := ""
	var cnt := 0
	for i in range(s.length() - 1, -1, -1):
		if cnt > 0 and cnt % 3 == 0:
			out = "," + out
		out = s[i] + out
		cnt += 1
	return out


# ==============================================================================
# 1. EARTH SKY (THROUGH 4 NORTH WINDOWS) & BRIGHT INDOOR HIGH-BAY LIGHTING
# ==============================================================================

func _build_sky_and_lighting() -> void:
	var env_root := Node3D.new()
	env_root.name = "EarthEnvironment"
	add_child(env_root)

	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.16, 0.48, 0.88)
	sky_mat.sky_horizon_color = Color(0.74, 0.88, 0.98)
	sky_mat.sky_curve = 0.14
	sky_mat.sky_energy_multiplier = 1.15
	sky_mat.ground_bottom_color = Color(0.24, 0.35, 0.21)
	sky_mat.ground_horizon_color = Color(0.64, 0.74, 0.58)
	sky_mat.ground_curve = 0.05
	sky_mat.sun_angle_max = 24.0
	sky_mat.sun_curve = 0.08

	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_256

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.88, 0.92, 0.96)
	env.ambient_light_energy = 0.58
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.04
	env.ssao_enabled = true
	env.ssao_intensity = 0.65
	env.glow_enabled = true
	env.glow_intensity = 0.24
	env.glow_bloom = 0.04

	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	env_root.add_child(we)

	# Outdoor Texas sun visible through the 4 North observation windows (casting crisp sunlight onto lawn & oaks)
	var sun := DirectionalLight3D.new()
	sun.name = "TexasSun"
	sun.rotation_degrees = Vector3(-42.0, 26.0, 0.0)
	sun.light_color = Color(1.0, 0.97, 0.90)
	sun.light_energy = 2.0
	sun.shadow_enabled = true
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 75.0
	env_root.add_child(sun)

	# Four clean indoor high-bay fill lights (shadow-off for locked 144 Hz!) giving crisp uniform lab illumination
	var bay_lights: Array[Vector3] = [
		Vector3(-6.2, 4.15, -3.2),
		Vector3(6.2, 4.15, -3.2),
		Vector3(-6.2, 4.15, 3.2),
		Vector3(6.2, 4.15, 3.2),
	]
	for li in range(bay_lights.size()):
		var fill := OmniLight3D.new()
		fill.name = "HighBayLight_%d" % li
		fill.position = bay_lights[li]
		fill.light_color = Color(0.96, 0.98, 1.0)
		fill.light_energy = 1.15
		fill.omni_range = 14.5
		fill.omni_attenuation = 1.35
		fill.shadow_enabled = false
		env_root.add_child(fill)


# ==============================================================================
# 2. EXTERIOR SUNLIT TEXAS LAWN & LIVE OAKS (FRAMED BY THE 4 NORTH WINDOWS)
# ==============================================================================

func _build_exterior_texas_vista() -> void:
	var ext := Node3D.new()
	ext.name = "ExteriorTexasVista"
	add_child(ext)

	var lawn_mat := _make_lawn_material()
	var lawn := MeshInstance3D.new()
	lawn.name = "TexasMeadow"
	var lawn_mesh := PlaneMesh.new()
	lawn_mesh.size = Vector2(200.0, 200.0)
	lawn.mesh = lawn_mesh
	lawn.material_override = lawn_mat
	lawn.position = Vector3(0.0, -0.14, -40.0)
	lawn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ext.add_child(lawn)

	var apron_mat := _std_mat("apron", Color(0.79, 0.77, 0.72), 0.85, 0.0)
	_add_box(ext, "ConcreteApron", Vector3(28.0, 0.14, 20.0), Vector3(0.0, -0.11, 0.0), apron_mat, false)

	# Sunlit Texas Live Oaks framed specifically outside the 4 North observation windows (2 MultiMesh draw calls!)
	var tree_specs: Array[Dictionary] = [
		{"pos": Vector3(-13.5, -0.14, -15.5), "scale": 1.25, "rot": 0.4},
		{"pos": Vector3(-6.2, -0.14, -16.8), "scale": 1.12, "rot": 1.8},
		{"pos": Vector3(1.2, -0.14, -18.5), "scale": 1.32, "rot": 2.9},
		{"pos": Vector3(9.4, -0.14, -15.2), "scale": 1.18, "rot": 0.9},
		{"pos": Vector3(15.5, -0.14, -17.5), "scale": 1.28, "rot": 4.1},
		{"pos": Vector3(-19.0, -0.14, -24.0), "scale": 1.45, "rot": 1.5},
		{"pos": Vector3(18.0, -0.14, -25.0), "scale": 1.42, "rot": 4.4},
	]

	var trunk_xforms: Array[Transform3D] = []
	var canopy_xforms: Array[Transform3D] = []
	var canopy_colors: Array[Color] = []
	var canopy_palette: Array[Color] = [
		Color(0.24, 0.44, 0.21),
		Color(0.29, 0.50, 0.23),
		Color(0.35, 0.56, 0.26),
		Color(0.21, 0.39, 0.19),
	]

	for ti in range(tree_specs.size()):
		var ts: Dictionary = tree_specs[ti]
		var base_p: Vector3 = ts["pos"]
		var sc: float = float(ts["scale"])
		var yaw: float = float(ts["rot"])
		var rot_b := Basis(Vector3.UP, yaw)

		trunk_xforms.append(Transform3D(rot_b.scaled(Vector3(0.42 * sc, 2.9 * sc, 0.42 * sc)), base_p + Vector3(0.0, 1.45 * sc, 0.0)))
		for bi in range(3):
			var ba := yaw + float(bi) * (TAU / 3.0) + 0.3
			var lean := Basis(Vector3.UP, ba) * Basis(Vector3.RIGHT, deg_to_rad(36.0))
			var boff := Vector3(sin(ba), 0.0, cos(ba)) * (0.95 * sc) + Vector3(0.0, 2.85 * sc, 0.0)
			trunk_xforms.append(Transform3D(lean.scaled(Vector3(0.20 * sc, 1.9 * sc, 0.20 * sc)), base_p + boff))

		var cloud_offsets: Array[Vector4] = [
			Vector4(0.0, 4.4, 0.0, 2.65),
			Vector4(1.85, 3.7, 0.9, 2.15),
			Vector4(-1.75, 3.85, 1.15, 2.25),
			Vector4(0.65, 3.65, -1.9, 2.20),
			Vector4(-1.35, 3.55, -1.45, 2.05),
			Vector4(0.3, 5.15, 0.2, 1.85),
		]
		for ci in range(cloud_offsets.size()):
			var co := cloud_offsets[ci]
			var off_xz := rot_b * Vector3(co.x * sc, co.y * sc, co.z * sc)
			var r := co.w * sc
			var c_basis := Basis(Vector3.UP, yaw + float(ci) * 0.9).scaled(Vector3(r * 1.18, r * 0.72, r * 1.12))
			canopy_xforms.append(Transform3D(c_basis, base_p + off_xz))
			canopy_colors.append(canopy_palette[(ti + ci) % canopy_palette.size()])

	var bark_mat := _std_mat("oak_bark", Color(0.36, 0.28, 0.21), 0.92, 0.0)
	var trunk_cyl := CylinderMesh.new()
	trunk_cyl.top_radius = 0.38
	trunk_cyl.bottom_radius = 0.62
	trunk_cyl.height = 1.0
	trunk_cyl.radial_segments = 8
	_add_multimesh(ext, "LiveOakTrunks", trunk_cyl, bark_mat, trunk_xforms, [], true)

	var leaf_mat := _std_mat("oak_canopy", Color.WHITE, 0.82, 0.0)
	leaf_mat.vertex_color_use_as_albedo = true
	var canopy_sphere := SphereMesh.new()
	canopy_sphere.radius = 1.0
	canopy_sphere.height = 2.0
	canopy_sphere.radial_segments = 12
	canopy_sphere.rings = 6
	_add_multimesh(ext, "LiveOakCanopies", canopy_sphere, leaf_mat, canopy_xforms, canopy_colors, true)

	var campus_mat := _std_mat("campus_limestone", Color(0.84, 0.80, 0.72), 0.86, 0.0)
	var bldg_box := BoxMesh.new()
	bldg_box.size = Vector3.ONE
	var campus_xforms: Array[Transform3D] = [
		Transform3D(Basis().scaled(Vector3(34.0, 11.0, 16.0)), Vector3(-42.0, 5.3, -46.0)),
		Transform3D(Basis().scaled(Vector3(28.0, 9.5, 14.0)), Vector3(40.0, 4.6, -50.0)),
		Transform3D(Basis().scaled(Vector3(22.0, 13.0, 16.0)), Vector3(0.0, 6.3, -64.0)),
	]
	_add_multimesh(ext, "TistCampusHorizon", bldg_box, campus_mat, campus_xforms, [], false)


# ==============================================================================
# 3. FULLY INDOOR HIGH-BAY FACILITY SHELL (24 m W x 16 m D x 4.8 m H)
#    Solid insulated walls & acoustic roof deck + 4 framed North observation windows
# ==============================================================================

func _build_indoor_facility_shell() -> void:
	var shell := Node3D.new()
	shell.name = "FacilityShell"
	add_child(shell)

	var hw := HALL_WIDTH * 0.5   # 12.0
	var hd := HALL_DEPTH * 0.5   # 8.0
	var wall_t := 0.30
	var wainscot_h := 1.25

	# 3A. Polished concrete floor slab (top flush at y = 0.0) + solid Layer-1 collider
	var floor_mat := _make_concrete_floor_material()
	var slab := _add_box(shell, "ConcreteFloorSlab", Vector3(HALL_WIDTH + 0.4, 0.24, HALL_DEPTH + 0.4), Vector3(0.0, -0.12, 0.0), floor_mat, false)
	slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var floor_body := StaticBody3D.new()
	floor_body.name = "FloorCollider"
	floor_body.collision_layer = 1
	floor_body.collision_mask = 0
	var floor_cs := CollisionShape3D.new()
	var floor_box := BoxShape3D.new()
	floor_box.size = Vector3(HALL_WIDTH + 0.6, 0.40, HALL_DEPTH + 0.6)
	floor_cs.shape = floor_box
	floor_cs.position = Vector3(0.0, -0.20, 0.0)
	floor_body.add_child(floor_cs)
	shell.add_child(floor_body)

	# Brushed stainless linear floor drain channels
	var drain_mat := _std_mat("floor_drain", Color(0.56, 0.60, 0.64), 0.38, 0.55)
	_add_box(shell, "FloorDrainWest", Vector3(0.16, 0.004, HALL_DEPTH - 2.6), Vector3(-5.8, 0.002, 0.0), drain_mat, false)
	_add_box(shell, "FloorDrainEast", Vector3(0.16, 0.004, HALL_DEPTH - 2.6), Vector3(5.8, 0.002, 0.0), drain_mat, false)

	# Materials for insulated architectural steel/concrete interior walls & roof deck
	var wainscot_mat := _std_mat("precast_wainscot", Color(0.75, 0.74, 0.71), 0.80, 0.04)
	var upper_wall_mat := _std_mat("insulated_panel", Color(0.89, 0.91, 0.93), 0.62, 0.08)
	var trim_mat := _std_mat("dado_trim", Color(0.14, 0.34, 0.42), 0.46, 0.22)
	var ceiling_mat := _std_mat("acoustic_roof", Color(0.84, 0.86, 0.89), 0.74, 0.08)
	var steel_mat := _std_mat("structural_steel", Color(0.76, 0.79, 0.83), 0.38, 0.42)
	var frame_dark := _std_mat("window_frame", Color(0.18, 0.21, 0.25), 0.36, 0.52)

	# 3B. SOLID West, East & South Walls (100% indoor insulated panels — NO glass walls!)
	_add_box(shell, "WallSouthWainscot", Vector3(HALL_WIDTH + wall_t, wainscot_h, wall_t), Vector3(0.0, wainscot_h * 0.5, hd), wainscot_mat, true)
	_add_box(shell, "WallSouthUpper", Vector3(HALL_WIDTH + wall_t, WALL_H - wainscot_h, wall_t), Vector3(0.0, wainscot_h + (WALL_H - wainscot_h) * 0.5, hd), upper_wall_mat, true)
	_add_box(shell, "DadoSouth", Vector3(HALL_WIDTH, 0.08, 0.04), Vector3(0.0, wainscot_h, hd - wall_t * 0.5 - 0.01), trim_mat, false)

	# Industrial double-leaf steel facility entry doors centered on South wall behind spawn
	var door_mat := _std_mat("entry_door", Color(0.32, 0.37, 0.43), 0.42, 0.45)
	_add_box(shell, "SouthEntryDoor", Vector3(2.4, 2.55, 0.08), Vector3(0.0, 1.275, hd - wall_t * 0.5 - 0.03), door_mat, false)
	_add_box(shell, "SouthDoorFrame", Vector3(2.6, 2.65, 0.05), Vector3(0.0, 1.325, hd - wall_t * 0.5 - 0.01), frame_dark, false)

	_add_box(shell, "WallWestWainscot", Vector3(wall_t, wainscot_h, HALL_DEPTH), Vector3(-hw, wainscot_h * 0.5, 0.0), wainscot_mat, true)
	_add_box(shell, "WallWestUpper", Vector3(wall_t, WALL_H - wainscot_h, HALL_DEPTH), Vector3(-hw, wainscot_h + (WALL_H - wainscot_h) * 0.5, 0.0), upper_wall_mat, true)
	_add_box(shell, "DadoWest", Vector3(0.04, 0.08, HALL_DEPTH), Vector3(-hw + wall_t * 0.5 + 0.01, wainscot_h, 0.0), trim_mat, false)

	_add_box(shell, "WallEastWainscot", Vector3(wall_t, wainscot_h, HALL_DEPTH), Vector3(hw, wainscot_h * 0.5, 0.0), wainscot_mat, true)
	_add_box(shell, "WallEastUpper", Vector3(wall_t, WALL_H - wainscot_h, HALL_DEPTH), Vector3(hw, wainscot_h + (WALL_H - wainscot_h) * 0.5, 0.0), upper_wall_mat, true)
	_add_box(shell, "DadoEast", Vector3(0.04, 0.08, HALL_DEPTH), Vector3(hw - wall_t * 0.5 - 0.01, wainscot_h, 0.0), trim_mat, false)

	# 3C. North Wall (z = -8.0): Solid insulated wall with ONLY 4 framed observation windows!
	# Window openings: y in [1.65, 3.30] (h = 1.65 m), 4 bays centered at x = -8.1, -2.7, +2.7, +8.1 (each 2.80 m W)
	const WIN_Y0 := 1.65
	const WIN_Y1 := 3.30
	const WIN_W := 2.80
	var win_centers: Array[float] = [-8.1, -2.7, 2.7, 8.1]

	# Lower continuous solid band below window sills (y = 0.0 -> 1.65)
	_add_box(shell, "WallNorthWainscot", Vector3(HALL_WIDTH + wall_t, wainscot_h, wall_t), Vector3(0.0, wainscot_h * 0.5, -hd), wainscot_mat, true)
	_add_box(shell, "WallNorthUnderWin", Vector3(HALL_WIDTH + wall_t, WIN_Y0 - wainscot_h, wall_t), Vector3(0.0, wainscot_h + (WIN_Y0 - wainscot_h) * 0.5, -hd), upper_wall_mat, true)
	_add_box(shell, "DadoNorth", Vector3(HALL_WIDTH, 0.08, 0.04), Vector3(0.0, wainscot_h, -hd + wall_t * 0.5 + 0.01), trim_mat, false)

	# Upper continuous solid band above window heads (y = 3.30 -> 4.80)
	_add_box(shell, "WallNorthHeader", Vector3(HALL_WIDTH + wall_t, WALL_H - WIN_Y1, wall_t), Vector3(0.0, WIN_Y1 + (WALL_H - WIN_Y1) * 0.5, -hd), upper_wall_mat, true)

	# Solid wall piers between the 4 windows across y in [1.65, 3.30]
	var pier_spans: Array[Vector2] = [
		Vector2(-hw - wall_t * 0.5, win_centers[0] - WIN_W * 0.5),
		Vector2(win_centers[0] + WIN_W * 0.5, win_centers[1] - WIN_W * 0.5),
		Vector2(win_centers[1] + WIN_W * 0.5, win_centers[2] - WIN_W * 0.5),
		Vector2(win_centers[2] + WIN_W * 0.5, win_centers[3] - WIN_W * 0.5),
		Vector2(win_centers[3] + WIN_W * 0.5, hw + wall_t * 0.5),
	]
	for pi in range(pier_spans.size()):
		var span := pier_spans[pi]
		var pw := span.y - span.x
		var px := (span.x + span.y) * 0.5
		_add_box(shell, "WallNorthPier_%d" % pi, Vector3(pw, WIN_Y1 - WIN_Y0, wall_t), Vector3(px, (WIN_Y0 + WIN_Y1) * 0.5, -hd), upper_wall_mat, true)

	# Framed clear observation glazing inside the 4 North windows
	var glass_mat := StandardMaterial3D.new()
	glass_mat.albedo_color = Color(0.84, 0.94, 0.99, 0.16)
	glass_mat.roughness = 0.08
	glass_mat.metallic = 0.10
	glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	var win_h := WIN_Y1 - WIN_Y0
	var win_cy := (WIN_Y0 + WIN_Y1) * 0.5
	for wi in range(win_centers.size()):
		var wx := win_centers[wi]
		_add_box(shell, "ObsWindowGlass_%d" % wi, Vector3(WIN_W - 0.10, win_h - 0.10, 0.025), Vector3(wx, win_cy, -hd), glass_mat, false)
		# Dark aluminum perimeter frame & center mullion
		_add_box(shell, "WinSill_%d" % wi, Vector3(WIN_W + 0.08, 0.07, wall_t + 0.06), Vector3(wx, WIN_Y0, -hd), frame_dark, false)
		_add_box(shell, "WinHead_%d" % wi, Vector3(WIN_W + 0.08, 0.07, wall_t + 0.04), Vector3(wx, WIN_Y1, -hd), frame_dark, false)
		_add_box(shell, "WinJambL_%d" % wi, Vector3(0.07, win_h, wall_t + 0.04), Vector3(wx - WIN_W * 0.5, win_cy, -hd), frame_dark, false)
		_add_box(shell, "WinJambR_%d" % wi, Vector3(0.07, win_h, wall_t + 0.04), Vector3(wx + WIN_W * 0.5, win_cy, -hd), frame_dark, false)
		_add_box(shell, "WinCenterMullion_%d" % wi, Vector3(0.05, win_h, 0.10), Vector3(wx, win_cy, -hd), frame_dark, false)

	# 3D. Solid Acoustic Roof Deck (100% indoor solid ceiling — NO glass roof!)
	_add_box(shell, "SolidAcousticRoofDeck", Vector3(HALL_WIDTH + 0.6, 0.22, HALL_DEPTH + 0.6), Vector3(0.0, WALL_H + 0.11, 0.0), ceiling_mat, true)

	# Structural Steel Columns & Overhead Ceiling Bar Joists (batched in 1 MultiMesh!)
	var steel_xforms: Array[Transform3D] = []
	var col_xs: Array[float] = [-11.8, -5.4, 0.0, 5.4, 11.8]
	for cx in col_xs:
		steel_xforms.append(_box_xform(Vector3(cx, WALL_H * 0.5, -hd + 0.22), Vector3(0.22, WALL_H, 0.22)))
		steel_xforms.append(_box_xform(Vector3(cx, WALL_H * 0.5, hd - 0.22), Vector3(0.22, WALL_H, 0.22)))
		steel_xforms.append(_box_xform(Vector3(cx, WALL_H - 0.16, 0.0), Vector3(0.18, 0.26, HALL_DEPTH)))
	for jz in [-5.4, -1.8, 1.8, 5.4]:
		steel_xforms.append(_box_xform(Vector3(0.0, WALL_H - 0.09, jz), Vector3(HALL_WIDTH, 0.12, 0.12)))
	var unit_box := BoxMesh.new()
	unit_box.size = Vector3.ONE
	_add_multimesh(shell, "SteelStructureBatch", unit_box, steel_mat, steel_xforms, [], false)

	# Solid perimeter Layer-1 wall colliders
	_add_wall_collider(shell, "NorthWallCollider", Vector3(HALL_WIDTH + 0.6, WALL_H + 0.4, 0.36), Vector3(0.0, WALL_H * 0.5, -hd))
	_add_wall_collider(shell, "SouthWallCollider", Vector3(HALL_WIDTH + 0.6, WALL_H + 0.4, 0.36), Vector3(0.0, WALL_H * 0.5, hd))
	_add_wall_collider(shell, "WestWallCollider", Vector3(0.36, WALL_H + 0.4, HALL_DEPTH + 0.6), Vector3(-hw, WALL_H * 0.5, 0.0))
	_add_wall_collider(shell, "EastWallCollider", Vector3(0.36, WALL_H + 0.4, HALL_DEPTH + 0.6), Vector3(hw, WALL_H * 0.5, 0.0))


# ==============================================================================
# 4. OVERHEAD TIST BANNER, INDUSTRIAL LINEAR LED BAYS & HAF FANS
# ==============================================================================

func _build_overhead_banner_lights_and_fans() -> void:
	var overhead := Node3D.new()
	overhead.name = "OverheadFixtures"
	add_child(overhead)

	# Crisp TIST Overhead Signage Banner mounted high on North Wall above the 4 observation windows
	var banner_root := Node3D.new()
	banner_root.name = "TistOverheadBanner"
	banner_root.position = Vector3(0.0, 4.05, -7.72)
	overhead.add_child(banner_root)

	var navy_mat := _std_mat("tist_navy", Color(0.09, 0.17, 0.26), 0.42, 0.15)
	var accent_mat := _std_mat("tist_accent", Color(0.68, 0.24, 0.16), 0.45, 0.10)
	_add_box(banner_root, "BannerBackplate", Vector3(12.2, 0.84, 0.08), Vector3.ZERO, navy_mat, false)
	_add_box(banner_root, "BannerAccentStripe", Vector3(12.2, 0.07, 0.09), Vector3(0.0, -0.38, 0.005), accent_mat, false)

	var main_lbl := Label3D.new()
	main_lbl.name = "BannerTitle"
	main_lbl.text = "TIST · CONTROLLED-ENVIRONMENT AGRICULTURE TRAINING BAY · SPRING 2037"
	main_lbl.font_size = 56
	main_lbl.pixel_size = 0.0045
	main_lbl.modulate = Color(0.97, 0.98, 1.0)
	main_lbl.outline_size = 4
	main_lbl.outline_modulate = Color(0.04, 0.08, 0.13)
	main_lbl.position = Vector3(0.0, 0.11, 0.055)
	banner_root.add_child(main_lbl)

	var sub_lbl := Label3D.new()
	sub_lbl.name = "BannerSubtitle"
	sub_lbl.text = "TEXAS INSTITUTE FOR SCIENCE AND TECHNOLOGY  ·  SHIP 4 PRE-DEPLOYMENT CERTIFICATION"
	sub_lbl.font_size = 34
	sub_lbl.pixel_size = 0.0040
	sub_lbl.modulate = Color(0.76, 0.90, 0.96)
	sub_lbl.outline_size = 2
	sub_lbl.outline_modulate = Color(0.04, 0.08, 0.13)
	sub_lbl.position = Vector3(0.0, -0.17, 0.055)
	banner_root.add_child(sub_lbl)

	# 12 Overhead Industrial Linear LED High-Bay Fixtures (2 batched MultiMeshes: housings + emissive diffusers!)
	var housing_mat := _std_mat("led_housing", Color(0.24, 0.27, 0.31), 0.42, 0.48)
	var diffuser_mat := StandardMaterial3D.new()
	diffuser_mat.albedo_color = Color(0.98, 0.99, 1.0)
	diffuser_mat.emission_enabled = true
	diffuser_mat.emission = Color(0.95, 0.98, 1.0)
	diffuser_mat.emission_energy_multiplier = 1.65
	diffuser_mat.roughness = 0.25

	var house_xforms: Array[Transform3D] = []
	var diff_xforms: Array[Transform3D] = []
	for lx in [-8.2, -2.7, 2.7, 8.2]:
		for lz in [-4.5, 0.0, 4.5]:
			house_xforms.append(_box_xform(Vector3(lx, 4.56, lz), Vector3(2.4, 0.08, 0.34)))
			diff_xforms.append(_box_xform(Vector3(lx, 4.51, lz), Vector3(2.28, 0.025, 0.26)))
	var unit_box := BoxMesh.new()
	unit_box.size = Vector3.ONE
	_add_multimesh(overhead, "LinearLedHousings", unit_box, housing_mat, house_xforms, [], false)
	_add_multimesh(overhead, "LinearLedDiffusers", unit_box, diffuser_mat, diff_xforms, [], false)

	# 4 Overhead HAF circulation fans
	var shroud_mat := _std_mat("fan_shroud", Color(0.86, 0.88, 0.90), 0.35, 0.45)
	var blade_mat := _std_mat("fan_blade", Color(0.22, 0.25, 0.29), 0.42, 0.35)
	var fan_positions: Array[Vector3] = [
		Vector3(-5.4, 4.05, -2.2),
		Vector3(5.4, 4.05, -2.2),
		Vector3(-5.4, 4.05, 2.2),
		Vector3(5.4, 4.05, 2.2),
	]
	_fan_rotors.clear()
	for fi in range(fan_positions.size()):
		var froot := Node3D.new()
		froot.name = "HafFan_%d" % fi
		froot.position = fan_positions[fi]
		froot.rotation_degrees = Vector3(0.0, 90.0 if fi < 2 else -90.0, 0.0)
		overhead.add_child(froot)
		_add_cyl(froot, "HangRod", 0.02, 0.02, 0.56, Vector3(0.0, 0.46, 0.0), shroud_mat, Vector3.ZERO, 8)
		_add_cyl(froot, "Shroud", 0.30, 0.30, 0.18, Vector3.ZERO, shroud_mat, Vector3(90.0, 0.0, 0.0), 16)
		var rotor := Node3D.new()
		rotor.name = "FanRotor"
		froot.add_child(rotor)
		_add_cyl(rotor, "Hub", 0.055, 0.055, 0.08, Vector3.ZERO, blade_mat, Vector3(90.0, 0.0, 0.0), 10)
		for bi in range(4):
			var b := _add_box(rotor, "Blade_%d" % bi, Vector3(0.08, 0.24, 0.012), Vector3.ZERO, blade_mat, false)
			var ang := float(bi) * (PI * 0.5)
			b.position = Vector3(cos(ang) * 0.14, sin(ang) * 0.14, 0.0)
			b.rotation.z = ang + PI * 0.5
		_fan_rotors.append(rotor)


# ==============================================================================
# 5. CLOCKWISE STATION MARKINGS, CONTROL vs TEST PLACARDS & STANCHIONS
# ==============================================================================

func _build_station_markings_and_stanchions() -> void:
	var marks := Node3D.new()
	marks.name = "StationMarkings"
	add_child(marks)

	var teal_line := _std_mat("floor_teal", Color(0.14, 0.56, 0.52), 0.65, 0.0)
	var amber_line := _std_mat("floor_amber", Color(0.84, 0.54, 0.16), 0.65, 0.0)
	var red_line := _std_mat("floor_red", Color(0.84, 0.26, 0.20), 0.65, 0.0)
	var post_mat := _std_mat("stanchion_steel", Color(0.74, 0.78, 0.82), 0.32, 0.55)
	var plate_mat := _std_mat("stanchion_plate", Color(0.10, 0.16, 0.23), 0.45, 0.12)

	# Clean central aisle guide stripes
	_add_box(marks, "AisleLineW", Vector3(0.08, 0.004, 9.6), Vector3(-2.6, 0.002, 1.4), teal_line, false)
	_add_box(marks, "AisleLineE", Vector3(0.08, 0.004, 9.6), Vector3(2.6, 0.002, 1.4), teal_line, false)

	var stations: Array[Dictionary] = [
		{
			"num": "STATION 1",
			"title": "NFT LIFECYCLE & AUTOCLAVE",
			"sub": "Harvest Day-28 Lettuce · 121 °C Sterilize Plugs",
			"zone_pos": Vector3(-8.4, 0.0, 1.5),
			"zone_sz": Vector2(3.0, 4.4),
			"sign_pos": Vector3(-6.2, 0.0, 3.6),
			"sign_yaw": deg_to_rad(68.0),
			"accent": teal_line,
			"is_mix": false,
		},
		{
			"num": "STATION 2",
			"title": "MIXING, GYPSUM & TIMER",
			"sub": "A+B Fallout · Flush · Part A -> Wait -> Part B",
			"zone_pos": Vector3(-7.6, 0.0, -4.1),
			"zone_sz": Vector2(3.6, 3.4),
			"sign_pos": Vector3(-5.6, 0.0, -2.3),
			"sign_yaw": deg_to_rad(52.0),
			"accent": amber_line,
			"is_mix": true,
		},
		{
			"num": "STATION 3",
			"title": "CALIBRATION & DIAGNOSTICS",
			"sub": "Prep Desk Buffers · Fe-EDTA Lockout · pH-Down",
			"zone_pos": Vector3(-1.8, 0.0, -5.4),
			"zone_sz": Vector2(5.4, 2.4),
			"sign_pos": Vector3(1.5, 0.0, -4.2),
			"sign_yaw": deg_to_rad(-16.0),
			"accent": teal_line,
			"is_mix": false,
		},
		{
			"num": "STATION 4",
			"title": "SCIENTIFIC METHOD & DOSER",
			"sub": "Control vs. Test Potato · 4-Head Auto-Doser",
			"zone_pos": Vector3(7.1, 0.0, -4.2),
			"zone_sz": Vector2(5.4, 3.4),
			"sign_pos": Vector3(4.3, 0.0, -3.2),
			"sign_yaw": deg_to_rad(-42.0),
			"accent": amber_line,
			"is_mix": false,
		},
		{
			"num": "STATION 5",
			"title": "MARS OPERATING COST BAY",
			"sub": "2 NFT Racks + 4 DWC Tanks · Live $/sol Meter",
			"zone_pos": Vector3(8.0, 0.0, 2.0),
			"zone_sz": Vector2(4.4, 5.2),
			"sign_pos": Vector3(5.2, 0.0, 4.4),
			"sign_yaw": deg_to_rad(-115.0),
			"accent": amber_line,
			"is_mix": false,
		},
	]

	for si in range(stations.size()):
		var st: Dictionary = stations[si]
		var zp: Vector3 = st["zone_pos"]
		var zsz: Vector2 = st["zone_sz"]
		var ac: StandardMaterial3D = st["accent"]
		var hx := zsz.x * 0.5
		var hz := zsz.y * 0.5

		_add_box(marks, "ZoneN_%d" % si, Vector3(zsz.x, 0.004, 0.06), Vector3(zp.x, 0.002, zp.z - hz), ac, false)
		_add_box(marks, "ZoneS_%d" % si, Vector3(zsz.x, 0.004, 0.06), Vector3(zp.x, 0.002, zp.z + hz), ac, false)
		_add_box(marks, "ZoneW_%d" % si, Vector3(0.06, 0.004, zsz.y), Vector3(zp.x - hx, 0.002, zp.z), ac, false)
		_add_box(marks, "ZoneE_%d" % si, Vector3(0.06, 0.004, zsz.y), Vector3(zp.x + hx, 0.002, zp.z), ac, false)

		var flbl := Label3D.new()
		flbl.text = "%s · %s" % [String(st["num"]), String(st["title"])]
		flbl.font_size = 32
		flbl.pixel_size = 0.0038
		flbl.modulate = Color(0.16, 0.24, 0.30)
		flbl.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
		flbl.position = Vector3(zp.x, 0.006, zp.z + hz + 0.24)
		marks.add_child(flbl)

		var sroot := Node3D.new()
		sroot.name = "StationPlacard_%d" % (si + 1)
		sroot.position = st["sign_pos"]
		sroot.rotation.y = float(st["sign_yaw"])
		marks.add_child(sroot)

		_add_cyl(sroot, "Base", 0.16, 0.18, 0.03, Vector3(0.0, 0.015, 0.0), post_mat, Vector3.ZERO, 12)
		_add_cyl(sroot, "Post", 0.022, 0.022, 1.12, Vector3(0.0, 0.57, 0.0), post_mat, Vector3.ZERO, 10)
		var board := Node3D.new()
		board.position = Vector3(0.0, 1.16, 0.0)
		board.rotation_degrees = Vector3(-24.0, 0.0, 0.0)
		sroot.add_child(board)
		var plate_h := 0.40 if bool(st["is_mix"]) else 0.32
		_add_box(board, "Plate", Vector3(0.78, plate_h, 0.022), Vector3.ZERO, plate_mat, false)
		_add_box(board, "TopBar", Vector3(0.78, 0.04, 0.026), Vector3(0.0, plate_h * 0.5 - 0.02, 0.002), ac, false)

		var p_num := Label3D.new()
		p_num.text = String(st["num"])
		p_num.font_size = 28
		p_num.pixel_size = 0.0028
		p_num.modulate = Color(0.95, 0.80, 0.45)
		p_num.position = Vector3(0.0, plate_h * 0.5 - 0.075, 0.016)
		board.add_child(p_num)

		var p_tit := Label3D.new()
		p_tit.text = String(st["title"])
		p_tit.font_size = 28
		p_tit.pixel_size = 0.0026
		p_tit.modulate = Color(0.96, 0.98, 1.0)
		p_tit.position = Vector3(0.0, plate_h * 0.5 - 0.155, 0.016)
		board.add_child(p_tit)

		var p_sub := Label3D.new()
		p_sub.text = String(st["sub"])
		p_sub.font_size = 20
		p_sub.pixel_size = 0.0023
		p_sub.modulate = Color(0.76, 0.86, 0.92)
		p_sub.position = Vector3(0.0, plate_h * 0.5 - 0.235, 0.016)
		board.add_child(p_sub)

		if bool(st["is_mix"]):
			mix_timer_sign_label = Label3D.new()
			mix_timer_sign_label.name = "MixTimerSignLabel"
			mix_timer_sign_label.text = "MIX TIMER: Standby"
			mix_timer_sign_label.font_size = 24
			mix_timer_sign_label.pixel_size = 0.0024
			mix_timer_sign_label.modulate = Color(0.76, 0.86, 0.92)
			mix_timer_sign_label.position = Vector3(0.0, -plate_h * 0.5 + 0.065, 0.018)
			board.add_child(mix_timer_sign_label)

	# Dedicated Bold Station 4 Science-Fair CONTROL vs. TEST Placards right in front of the two potato DWCs!
	_build_experiment_placard(
		marks, "ControlPlacard",
		Vector3(5.05, 0.0, -4.15), deg_to_rad(-25.0),
		"CONTROL: 12L Air-Gap",
		"Baseline Light, EC & pH\nHealthy Rose-Red Tubers",
		teal_line, post_mat, plate_mat
	)
	_build_experiment_placard(
		marks, "TestPlacard",
		Vector3(6.85, 0.0, -3.75), deg_to_rad(-35.0),
		"TEST: 17.8L Submerged",
		"ONLY Variable Changed: Depth\nTuber Lenticel Hypoxia!",
		red_line, post_mat, plate_mat
	)


func _build_experiment_placard(
	parent: Node3D,
	node_name: String,
	pos: Vector3,
	yaw: float,
	headline: String,
	subline: String,
	accent: StandardMaterial3D,
	post_mat: StandardMaterial3D,
	plate_mat: StandardMaterial3D
) -> void:
	var root := Node3D.new()
	root.name = node_name
	root.position = pos
	root.rotation.y = yaw
	parent.add_child(root)

	_add_cyl(root, "Base", 0.11, 0.13, 0.024, Vector3(0.0, 0.012, 0.0), post_mat, Vector3.ZERO, 10)
	_add_cyl(root, "Post", 0.016, 0.016, 0.72, Vector3(0.0, 0.37, 0.0), post_mat, Vector3.ZERO, 8)
	var board := Node3D.new()
	board.position = Vector3(0.0, 0.76, 0.0)
	board.rotation_degrees = Vector3(-28.0, 0.0, 0.0)
	root.add_child(board)
	_add_box(board, "Plate", Vector3(0.68, 0.25, 0.018), Vector3.ZERO, plate_mat, false)
	_add_box(board, "Accent", Vector3(0.68, 0.036, 0.022), Vector3(0.0, 0.107, 0.002), accent, false)

	var hl := Label3D.new()
	hl.text = headline
	hl.font_size = 28
	hl.pixel_size = 0.0024
	hl.modulate = Color(1.0, 0.96, 0.88)
	hl.position = Vector3(0.0, 0.038, 0.014)
	board.add_child(hl)

	var sl := Label3D.new()
	sl.text = subline
	sl.font_size = 19
	sl.pixel_size = 0.0021
	sl.modulate = Color(0.82, 0.90, 0.95)
	sl.position = Vector3(0.0, -0.055, 0.014)
	board.add_child(sl)


# ==============================================================================
# 6. STATION 5: GIANT LIVE 3D OVERHEAD MARS OPERATING COST BOARD
# ==============================================================================

func _build_station5_mars_cost_board() -> void:
	var board := Node3D.new()
	board.name = "Station5MarsCostBoard"
	board.position = Vector3(7.6, 3.22, 2.0)
	board.rotation.y = -PI * 0.5 # Faces -X directly toward the center aisle!
	add_child(board)
	mars_cost_board_node = board

	var frame_mat := _std_mat("cost_board_frame", Color(0.14, 0.17, 0.21), 0.35, 0.55)
	var screen_bg := _std_mat("cost_board_bg", Color(0.05, 0.08, 0.12), 0.42, 0.10)
	var amber_bar := _std_mat("cost_board_amber", Color(0.92, 0.54, 0.16), 0.36, 0.15)
	amber_bar.emission_enabled = true
	amber_bar.emission = Color(0.92, 0.54, 0.16)
	amber_bar.emission_energy_multiplier = 0.45
	var rod_mat := _std_mat("cost_board_rod", Color(0.68, 0.72, 0.76), 0.32, 0.65)

	# Suspended 3.60 m W x 1.38 m H overhead live telemetry board
	_add_box(board, "OuterFrame", Vector3(3.68, 1.44, 0.10), Vector3.ZERO, frame_mat, false)
	_add_box(board, "FaceScreen", Vector3(3.54, 1.30, 0.02), Vector3(0.0, 0.0, 0.05), screen_bg, false)
	_add_box(board, "TopAccent", Vector3(3.56, 0.06, 0.03), Vector3(0.0, 0.63, 0.052), amber_bar, false)
	_add_box(board, "BotAccent", Vector3(3.56, 0.04, 0.03), Vector3(0.0, -0.64, 0.052), amber_bar, false)

	# Suspension rods to solid ceiling deck (y = 4.80 -> +1.58 m above center)
	_add_cyl(board, "RodL", 0.022, 0.022, 1.0, Vector3(-1.45, 1.15, 0.0), rod_mat, Vector3.ZERO, 8)
	_add_cyl(board, "RodR", 0.022, 0.022, 1.0, Vector3(1.45, 1.15, 0.0), rod_mat, Vector3.ZERO, 8)

	var header := Label3D.new()
	header.name = "CostBoardHeader"
	header.text = "MARS OPERATING COST · LIVE METER (ARCADIA PLANITIA RATES)"
	header.font_size = 44
	header.pixel_size = 0.0029
	header.modulate = Color(1.0, 0.80, 0.42)
	header.outline_size = 3
	header.outline_modulate = Color(0.03, 0.05, 0.08)
	header.position = Vector3(0.0, 0.49, 0.068)
	board.add_child(header)

	var rates_sub := Label3D.new()
	rates_sub.name = "CostBoardRatesSub"
	rates_sub.text = "Power: $145.46 / kWh (Fission + ROSA)   ·   DI Water: $212.11 / L (Rodwell Glacial Ice)"
	rates_sub.font_size = 28
	rates_sub.pixel_size = 0.0025
	rates_sub.modulate = Color(0.68, 0.86, 0.96)
	rates_sub.position = Vector3(0.0, 0.34, 0.068)
	board.add_child(rates_sub)

	mars_cost_body_label = Label3D.new()
	mars_cost_body_label.name = "CostBoardBody"
	mars_cost_body_label.text = "Initializing live Station 5 telemetry..."
	mars_cost_body_label.font_size = 36
	mars_cost_body_label.pixel_size = 0.0026
	mars_cost_body_label.modulate = Color(0.92, 0.96, 1.0)
	mars_cost_body_label.outline_size = 2
	mars_cost_body_label.outline_modulate = Color(0.02, 0.04, 0.07)
	mars_cost_body_label.position = Vector3(0.0, -0.02, 0.068)
	board.add_child(mars_cost_body_label)

	mars_cost_total_label = Label3D.new()
	mars_cost_total_label.name = "CostBoardTotal"
	mars_cost_total_label.text = "TOTAL MARS BURN:  $0 / sol   ·   $0 / month"
	mars_cost_total_label.font_size = 46
	mars_cost_total_label.pixel_size = 0.0030
	mars_cost_total_label.modulate = Color(0.45, 0.98, 0.72)
	mars_cost_total_label.outline_size = 4
	mars_cost_total_label.outline_modulate = Color(0.02, 0.06, 0.05)
	mars_cost_total_label.position = Vector3(0.0, -0.45, 0.068)
	board.add_child(mars_cost_total_label)


# ==============================================================================
# 7. DEPARTURE BRIEFING DESK (SOUTH-RIGHT EXIT)
# ==============================================================================

func _build_briefing_desk() -> void:
	var desk := Node3D.new()
	desk.name = "ArcadiaBriefingDesk"
	desk.position = BRIEFING_DESK_POS
	desk.rotation.y = deg_to_rad(-28.0)
	add_child(desk)
	briefing_desk_node = desk

	var steel := _std_mat("desk_steel", Color(0.26, 0.29, 0.34), 0.36, 0.52)
	var oak := _make_butcher_block_material()
	var bezel := _std_mat("mon_bezel", Color(0.11, 0.13, 0.16), 0.38, 0.35)
	var poster_frame := _std_mat("poster_frame", Color(0.18, 0.22, 0.28), 0.40, 0.45)

	var tw := 1.85
	var td := 0.86
	var th := 1.00
	for sx in [-tw * 0.45, tw * 0.45]:
		for sz in [-td * 0.40, td * 0.40]:
			_add_cyl(desk, "Leg", 0.026, 0.026, th - 0.04, Vector3(sx, (th - 0.04) * 0.5, sz), steel, Vector3.ZERO, 10)
	_add_box(desk, "CrossRail", Vector3(tw - 0.12, 0.035, 0.035), Vector3(0.0, 0.28, 0.0), steel, false)
	_add_box(desk, "OakTop", Vector3(tw, 0.048, td), Vector3(0.0, th, 0.0), oak, true)

	var mon := Node3D.new()
	mon.name = "BriefingMonitor"
	mon.position = Vector3(-0.34, th + 0.024, -0.14)
	mon.rotation_degrees = Vector3(-8.0, 6.0, 0.0)
	desk.add_child(mon)
	_add_box(mon, "StandBase", Vector3(0.32, 0.022, 0.22), Vector3(0.0, 0.011, 0.0), bezel, false)
	_add_box(mon, "StandNeck", Vector3(0.07, 0.24, 0.05), Vector3(0.0, 0.13, -0.04), bezel, false)
	_add_box(mon, "MonitorBody", Vector3(0.84, 0.50, 0.036), Vector3(0.0, 0.44, 0.0), bezel, true)

	var screen_mat := _make_briefing_screen_material()
	var screen := _add_box(mon, "MonitorScreen", Vector3(0.79, 0.45, 0.008), Vector3(0.0, 0.44, 0.020), screen_mat, false)
	screen.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var mon_lbl := Label3D.new()
	mon_lbl.text = "SHIP 4 DEPLOYMENT BRIEFING · ARCADIA PLANITIA\nLAUNCH 2037-06-25  ·  LANDING 2037-12-17 (SOL 1)\n[Click / F] Open Mission Briefing & Board Ship 4"
	mon_lbl.font_size = 23
	mon_lbl.pixel_size = 0.0020
	mon_lbl.modulate = Color(0.95, 0.98, 1.0)
	mon_lbl.outline_size = 2
	mon_lbl.outline_modulate = Color(0.04, 0.07, 0.12)
	mon_lbl.position = Vector3(0.0, 0.45, 0.028)
	mon.add_child(mon_lbl)

	# Earth vs. Mars Utility Comparison Poster (strictly Power & Water rates!)
	var poster := Node3D.new()
	poster.name = "UtilityComparisonPoster"
	poster.position = Vector3(0.50, th + 0.024, -0.10)
	poster.rotation_degrees = Vector3(-12.0, -10.0, 0.0)
	desk.add_child(poster)
	_add_box(poster, "EaselFoot", Vector3(0.56, 0.024, 0.20), Vector3(0.0, 0.012, 0.0), poster_frame, false)
	_add_box(poster, "PosterBoard", Vector3(0.62, 0.54, 0.024), Vector3(0.0, 0.29, -0.02), poster_frame, false)

	var paper_mat := _std_mat("poster_paper", Color(0.95, 0.94, 0.90), 0.78, 0.0)
	_add_box(poster, "PosterFace", Vector3(0.57, 0.49, 0.006), Vector3(0.0, 0.29, -0.005), paper_mat, false)

	var rate_lbl := Label3D.new()
	rate_lbl.text = "MERIDIAN SITE SERVICES · RATE CARD\nEARTH (TIST)  vs.  MARS (ARCADIA)\n─────────────────────────\nPower:  $0.10/kWh  →  $145.46/kWh\nWater:  $0.002/L   →  $212.11/L\n\nEvery watt & drop counts on Sol 1!"
	rate_lbl.font_size = 20
	rate_lbl.pixel_size = 0.0018
	rate_lbl.modulate = Color(0.11, 0.14, 0.19)
	rate_lbl.position = Vector3(0.0, 0.30, 0.004)
	poster.add_child(rate_lbl)

	var clip_mat := _std_mat("clipboard", Color(0.48, 0.35, 0.22), 0.75, 0.0)
	_add_box(desk, "Clipboard", Vector3(0.24, 0.012, 0.32), Vector3(0.06, th + 0.030, 0.22), clip_mat, false)
	_add_box(desk, "ChecklistSheet", Vector3(0.21, 0.004, 0.28), Vector3(0.06, th + 0.038, 0.22), paper_mat, false)

	var inter := HydroInteractableScript.new()
	inter.name = "BriefingDeskInteractable"
	inter.setup(
		"earth_briefing_desk",
		"briefing_desk",
		func(_k: String, _id: String, _aux: int) -> String:
			return "Ship 4 Deployment Briefing Desk",
		func(_k: String, _id: String, _aux: int) -> void:
			briefing_desk_interacted.emit(),
		-1,
		true
	)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(tw + 0.08, 1.66, td + 0.10)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.83, 0.0)
	inter.add_child(cs)
	desk.add_child(inter)


# ==============================================================================
# 8. LIVE INSTRUCTOR NPC — DR. HARLAN REEVES (1.78 m TALL)
# ==============================================================================

func _build_harlan_reeves() -> void:
	var npc := Node3D.new()
	npc.name = "DrHarlanReeves"
	npc.position = HARLAN_POS
	var to_spawn := Vector2(PLAYER_SPAWN_POS.x - HARLAN_POS.x, PLAYER_SPAWN_POS.z - HARLAN_POS.z)
	npc.rotation.y = atan2(to_spawn.x, to_spawn.y)
	add_child(npc)
	harlan_node = npc

	var skin := _std_mat("harlan_skin", Color(0.84, 0.68, 0.56), 0.72, 0.0)
	var khaki := _std_mat("harlan_khaki", Color(0.73, 0.66, 0.51), 0.85, 0.0)
	var khaki_dark := _std_mat("harlan_khaki_dark", Color(0.62, 0.55, 0.42), 0.88, 0.0)
	var jeans := _std_mat("harlan_jeans", Color(0.24, 0.33, 0.46), 0.88, 0.0)
	var leather := _std_mat("harlan_boots", Color(0.35, 0.24, 0.16), 0.78, 0.05)
	var belt_brass := _std_mat("harlan_buckle", Color(0.78, 0.64, 0.30), 0.32, 0.75)
	var hair_grey := _std_mat("harlan_hair", Color(0.46, 0.45, 0.44), 0.86, 0.0)
	var beard_warm := _std_mat("harlan_beard", Color(0.52, 0.49, 0.46), 0.90, 0.0)
	var eye_dark := _std_mat("harlan_eye", Color(0.12, 0.14, 0.16), 0.30, 0.0)
	var card_white := _std_mat("ph_card", Color(0.97, 0.98, 0.99), 0.28, 0.05)
	var card_stripe := _std_mat("ph_card_stripe", Color(0.18, 0.64, 0.48), 0.35, 0.0)
	var mug_cream := _std_mat("tist_mug", Color(0.93, 0.91, 0.86), 0.26, 0.05)
	var mug_band := _std_mat("tist_mug_maroon", Color(0.52, 0.14, 0.14), 0.32, 0.05)
	var coffee_mat := _std_mat("coffee_dark", Color(0.14, 0.08, 0.05), 0.14, 0.0)
	var chip_mat := _std_mat("mug_chip", Color(0.44, 0.40, 0.36), 0.88, 0.0)

	for side in [-1.0, 1.0]:
		var sx: float = side * 0.115
		_add_box(npc, "BootFoot", Vector3(0.105, 0.09, 0.24), Vector3(sx, 0.045, 0.04), leather, true)
		_add_cyl(npc, "BootAnkle", 0.056, 0.058, 0.14, Vector3(sx, 0.11, -0.01), leather, Vector3.ZERO, 10)
		_add_cyl(npc, "Shin", 0.068, 0.060, 0.38, Vector3(sx, 0.35, -0.005), jeans, Vector3.ZERO, 12)
		_add_cyl(npc, "Thigh", 0.082, 0.070, 0.38, Vector3(sx, 0.70, 0.0), jeans, Vector3.ZERO, 12)

	_add_box(npc, "Hips", Vector3(0.34, 0.14, 0.21), Vector3(0.0, 0.88, 0.0), jeans, true)
	_add_box(npc, "Belt", Vector3(0.355, 0.042, 0.222), Vector3(0.0, 0.94, 0.0), leather, false)
	_add_box(npc, "BeltBuckle", Vector3(0.055, 0.048, 0.018), Vector3(0.0, 0.94, 0.115), belt_brass, false)

	var torso := Node3D.new()
	torso.name = "Torso"
	torso.position = Vector3(0.0, 1.13, 0.0)
	npc.add_child(torso)
	_harlan_torso = torso

	_add_box(torso, "ShirtChest", Vector3(0.38, 0.46, 0.23), Vector3(0.0, 0.06, 0.0), khaki, true)
	_add_box(torso, "ShirtPlacket", Vector3(0.045, 0.44, 0.012), Vector3(0.0, 0.06, 0.118), khaki_dark, false)
	_add_cyl(torso, "Collar", 0.088, 0.095, 0.065, Vector3(0.0, 0.30, 0.0), khaki, Vector3.ZERO, 12)

	_add_box(torso, "BreastPocket", Vector3(0.095, 0.105, 0.016), Vector3(0.105, 0.10, 0.118), khaki_dark, false)
	_add_box(torso, "PhBufferCard", Vector3(0.072, 0.058, 0.006), Vector3(0.105, 0.158, 0.121), card_white, false)
	_add_box(torso, "PhBufferStripe", Vector3(0.068, 0.014, 0.008), Vector3(0.105, 0.174, 0.123), card_stripe, false)

	var left_arm := Node3D.new()
	left_arm.position = Vector3(0.24, 0.24, 0.0)
	left_arm.rotation_degrees = Vector3(6.0, 0.0, -8.0)
	torso.add_child(left_arm)
	_add_cyl(left_arm, "LUpperArm", 0.056, 0.050, 0.28, Vector3(0.0, -0.14, 0.0), khaki, Vector3.ZERO, 10)
	_add_cyl(left_arm, "LForearm", 0.044, 0.036, 0.25, Vector3(0.0, -0.38, 0.02), skin, Vector3(8.0, 0.0, 0.0), 10)
	_add_sphere(left_arm, "LHand", 0.044, Vector3(0.0, -0.52, 0.04), skin)

	var right_shoulder := Node3D.new()
	right_shoulder.position = Vector3(-0.24, 0.24, 0.0)
	torso.add_child(right_shoulder)
	_add_cyl(right_shoulder, "RUpperArm", 0.056, 0.050, 0.27, Vector3(0.0, -0.13, 0.02), khaki, Vector3(-12.0, 0.0, 6.0), 10)

	var mug_arm := Node3D.new()
	mug_arm.name = "MugForearm"
	mug_arm.position = Vector3(-0.02, -0.25, 0.05)
	mug_arm.rotation_degrees = Vector3(-44.0, 14.0, 0.0)
	right_shoulder.add_child(mug_arm)
	_harlan_mug_arm = mug_arm

	_add_cyl(mug_arm, "RForearm", 0.044, 0.036, 0.24, Vector3(0.0, -0.11, 0.02), skin, Vector3.ZERO, 10)
	_add_sphere(mug_arm, "RHand", 0.045, Vector3(0.0, -0.24, 0.03), skin)

	var mug := Node3D.new()
	mug.name = "TistCoffeeMug"
	mug.position = Vector3(0.0, -0.25, 0.085)
	mug.rotation_degrees = Vector3(44.0, 0.0, 0.0)
	mug_arm.add_child(mug)
	_add_cyl(mug, "MugBody", 0.043, 0.041, 0.105, Vector3.ZERO, mug_cream, Vector3.ZERO, 14)
	_add_cyl(mug, "MugBand", 0.044, 0.044, 0.026, Vector3(0.0, 0.005, 0.0), mug_band, Vector3.ZERO, 14)
	_add_cyl(mug, "CoffeeSurface", 0.036, 0.036, 0.006, Vector3(0.0, 0.044, 0.0), coffee_mat, Vector3.ZERO, 12)
	_add_box(mug, "MugHandle", Vector3(0.014, 0.056, 0.032), Vector3(0.0, 0.0, -0.050), mug_cream, false)
	_add_box(mug, "RimChip", Vector3(0.015, 0.012, 0.010), Vector3(0.026, 0.050, 0.032), chip_mat, false)

	var head := Node3D.new()
	head.name = "Head"
	head.position = Vector3(0.0, 0.36, 0.0)
	torso.add_child(head)
	_harlan_head = head

	_add_cyl(head, "Neck", 0.055, 0.062, 0.09, Vector3(0.0, 0.02, 0.0), skin, Vector3.ZERO, 10)
	_add_sphere(head, "Cranium", 0.112, Vector3(0.0, 0.155, 0.0), skin)
	_add_sphere(head, "HairCrown", 0.116, Vector3(0.0, 0.185, -0.018), hair_grey)
	_add_box(head, "SideburnL", Vector3(0.022, 0.06, 0.04), Vector3(0.104, 0.145, 0.005), hair_grey, false)
	_add_box(head, "SideburnR", Vector3(0.022, 0.06, 0.04), Vector3(-0.104, 0.145, 0.005), hair_grey, false)
	_add_sphere(head, "BeardChin", 0.084, Vector3(0.0, 0.095, 0.045), beard_warm)
	_add_box(head, "Mustache", Vector3(0.072, 0.022, 0.028), Vector3(0.0, 0.125, 0.096), beard_warm, false)
	_add_box(head, "Nose", Vector3(0.024, 0.036, 0.030), Vector3(0.0, 0.150, 0.108), skin, false)
	_add_sphere(head, "EyeL", 0.011, Vector3(0.038, 0.168, 0.098), eye_dark)
	_add_sphere(head, "EyeR", 0.011, Vector3(-0.038, 0.168, 0.098), eye_dark)
	_add_box(head, "BrowL", Vector3(0.032, 0.009, 0.014), Vector3(0.038, 0.184, 0.098), hair_grey, false)
	_add_box(head, "BrowR", Vector3(0.032, 0.009, 0.014), Vector3(-0.038, 0.184, 0.098), hair_grey, false)

	var inter := HydroInteractableScript.new()
	inter.name = "HarlanInteractable"
	inter.setup(
		"earth_instructor",
		"harlan_reeves",
		func(_k: String, _id: String, _aux: int) -> String:
			return "Dr. Harlan Reeves (TIST Instructor)",
		func(_k: String, _id: String, _aux: int) -> void:
			instructor_interacted.emit(),
		-1,
		true
	)
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.78
	cs.shape = cap
	cs.position = Vector3(0.0, 0.89, 0.0)
	inter.add_child(cs)
	npc.add_child(inter)


# ==============================================================================
# PROCEDURAL PBR MATERIAL & GEOMETRY HELPERS
# ==============================================================================

func _std_mat(key: String, col: Color, rough: float, met: float) -> StandardMaterial3D:
	if _mats.has(key):
		return _mats[key] as StandardMaterial3D
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = met
	_mats[key] = m
	return m


func _make_concrete_floor_material() -> StandardMaterial3D:
	if _mats.has("concrete_floor"):
		return _mats["concrete_floor"] as StandardMaterial3D
	var sz := 256
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in range(sz):
		for x in range(sz):
			var fx := float(x)
			var fy := float(y)
			var h := sin(fx * 12.9898 + fy * 78.233) * 43758.5453
			var g := h - floorf(h)
			var swirl := 0.5 + 0.5 * sin(fx * 0.06 + cos(fy * 0.05) * 2.2)
			var is_joint := (x < 2 or y < 2)
			var base_v := 0.72 if is_joint else clampf(0.84 + swirl * 0.05 + (g - 0.5) * 0.04, 0.76, 0.92)
			alb.set_pixel(x, y, Color(base_v, base_v * 0.995, base_v * 0.98, 1.0))
			var bv := 0.25 if is_joint else clampf(0.48 + (g - 0.5) * 0.14, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bv, bv, bv, 1.0))
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(1.2)
	bmp.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(alb)
	m.normal_enabled = true
	m.normal_texture = ImageTexture.create_from_image(bmp)
	m.normal_scale = 0.35
	m.roughness = 0.42
	m.metallic = 0.04
	m.uv1_scale = Vector3(12.0, 8.0, 1.0)
	_mats["concrete_floor"] = m
	return m


func _make_lawn_material() -> StandardMaterial3D:
	if _mats.has("texas_lawn"):
		return _mats["texas_lawn"] as StandardMaterial3D
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in range(sz):
		var stripe := 1.0 if (y / 32) % 2 == 0 else 0.93
		for x in range(sz):
			var h := sin(float(x) * 19.13 + float(y) * 47.71) * 29183.7
			var g := h - floorf(h)
			var r := clampf((0.26 + g * 0.08) * stripe, 0.0, 1.0)
			var gr := clampf((0.48 + g * 0.11) * stripe, 0.0, 1.0)
			var b := clampf((0.18 + g * 0.05) * stripe, 0.0, 1.0)
			alb.set_pixel(x, y, Color(r, gr, b, 1.0))
	alb.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(alb)
	m.roughness = 0.92
	m.uv1_scale = Vector3(32.0, 32.0, 1.0)
	_mats["texas_lawn"] = m
	return m


func _make_butcher_block_material() -> StandardMaterial3D:
	if _mats.has("oak_top"):
		return _mats["oak_top"] as StandardMaterial3D
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in range(sz):
		var plank := (y / 16) % 4
		var tone := 0.92 + float(plank) * 0.03
		for x in range(sz):
			var grain := 0.94 + 0.06 * sin(float(x) * 0.14 + float(y) * 0.55)
			alb.set_pixel(x, y, Color(0.68 * tone * grain, 0.52 * tone * grain, 0.34 * tone * grain, 1.0))
	alb.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(alb)
	m.roughness = 0.46
	m.uv1_scale = Vector3(2.0, 2.0, 1.0)
	_mats["oak_top"] = m
	return m


func _make_briefing_screen_material() -> StandardMaterial3D:
	if _mats.has("briefing_screen"):
		return _mats["briefing_screen"] as StandardMaterial3D
	var w := 256
	var h := 144
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in range(h):
		for x in range(w):
			var c := Color(0.06, 0.10, 0.16, 1.0)
			if y > 44:
				if x % 24 == 0 or y % 20 == 0:
					c = Color(0.13, 0.22, 0.30, 1.0)
				var dx := float(x - 128) / 48.0
				var dy := float(y - 96) / 28.0
				var d := sqrt(dx * dx + dy * dy)
				if d < 1.0:
					c = c.lerp(Color(0.58, 0.27, 0.16, 1.0), (1.0 - d) * 0.55)
				if absf(d - 0.85) < 0.06:
					c = Color(0.95, 0.62, 0.30, 1.0)
			if y < 14:
				c = Color(0.12, 0.34, 0.44, 1.0)
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.emission_enabled = true
	m.emission_texture = tex
	m.emission_energy_multiplier = 0.85
	m.roughness = 0.22
	_mats["briefing_screen"] = m
	return m


func _box_xform(pos: Vector3, sz: Vector3) -> Transform3D:
	return Transform3D(Basis().scaled(sz), pos)


func _add_box(parent: Node3D, node_name: String, sz: Vector3, pos: Vector3, mat: Material, cast_sh: bool) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


func _add_cyl(parent: Node3D, node_name: String, r_top: float, r_bot: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO, segs: int = 12) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var cm := CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bot
	cm.height = h
	cm.radial_segments = segs
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func _add_sphere(parent: Node3D, node_name: String, radius: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = 14
	sm.rings = 8
	mi.mesh = sm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


func _add_wall_collider(parent: Node3D, node_name: String, sz: Vector3, pos: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = node_name
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = sz
	cs.shape = bs
	cs.position = pos
	body.add_child(cs)
	parent.add_child(body)
	return body


func _add_multimesh(
	parent: Node3D,
	node_name: String,
	mesh: Mesh,
	mat: Material,
	xforms: Array[Transform3D],
	colors: Array[Color],
	cast_sh: bool
) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not colors.is_empty()
	mm.mesh = mesh
	mm.instance_count = xforms.size()
	for i in range(xforms.size()):
		mm.set_instance_transform(i, xforms[i])
		if i < colors.size():
			mm.set_instance_color(i, colors[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.name = node_name
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mmi)
	return mmi
