class_name EarthLabBuilder
extends Node3D
## Builds the bright, sunlit Texas Institute for Science and Technology (TIST)
## Controlled-Environment Agriculture (CEA) Training Greenhouse Bay (Spring 2037),
## exterior Texas live-oak campus vista, Station 5 Arcadia Planitia Briefing Desk,
## and live procedural instructor NPC Dr. Harlan Reeves.

const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")

signal instructor_interacted()
signal briefing_desk_interacted()

const HALL_WIDTH := 22.0   # x in [-11.0, +11.0]
const HALL_DEPTH := 14.0   # z in [-7.0, +7.0]
const KNEE_WALL_H := 0.95
const EAVE_H := 4.15
const RIDGE_H := 5.45
const FLOOR_Y := 0.0

const PLAYER_SPAWN_POS := Vector3(0.0, 0.12, 4.8)
const HARLAN_POS := Vector3(-2.0, 0.0, 1.5)
const BRIEFING_DESK_POS := Vector3(-4.4, 0.0, 2.7)
const PREP_BENCH_POS := Vector3(-9.5, 0.0, -1.8)
const UTILITY_SINK_POS := Vector3(-9.9, 0.0, 1.2)
const AUTOCLAVE_POS := Vector3(8.2, 0.0, 1.4)

var harlan_node: Node3D = null
var briefing_desk_node: Node3D = null

var _harlan_torso: Node3D = null
var _harlan_head: Node3D = null
var _harlan_mug_arm: Node3D = null
var _fan_rotors: Array[Node3D] = []
var _anim_time: float = 0.0
var _mats: Dictionary = {}


static func get_station_positions() -> Dictionary:
	## Canonical spacious 5-station coordinates on the 22 m x 14 m Earth greenhouse floor (y = 0.0).
	return {
		"lifecycle_rack": {"pos": Vector3(-5.6, 0.0, -4.0), "yaw": 0.0},
		"mix_rack": {"pos": Vector3(-0.6, 0.0, -4.2), "yaw": 0.0},
		"starter_tray": {"pos": Vector3(1.15, 0.0, -4.0), "yaw": 0.0},
		"diag_rack": {"pos": Vector3(5.4, 0.0, -4.2), "yaw": 0.0},
		"diag_potato_dwc": {"pos": Vector3(7.55, 0.0, -3.8), "yaw": 0.0},
		"tomato_dwc": {"pos": Vector3(6.2, 0.0, 1.4), "yaw": PI},
	}


func _ready() -> void:
	name = "EarthLabBuilder"
	build_all()


func build_all() -> void:
	if get_child_count() > 0:
		return
	_build_sky_and_lighting()
	_build_exterior_texas_vista()
	_build_greenhouse_shell()
	_build_overhead_banner_and_fans()
	_build_station_markings_and_stanchions()
	_build_abundance_pallets()
	_build_briefing_desk()
	_build_harlan_reeves()


func _process(delta: float) -> void:
	_anim_time += delta
	# Gentle greenhouse HAF circulation fan rotation
	for i in range(_fan_rotors.size()):
		var rotor := _fan_rotors[i]
		if is_instance_valid(rotor):
			rotor.rotation.z += delta * (7.2 + float(i % 2) * 0.6)

	# Subtle idle breathing & coffee-mug poise on Dr. Harlan Reeves
	if _harlan_torso != null and is_instance_valid(_harlan_torso):
		var breath := sin(_anim_time * 1.45)
		_harlan_torso.position.y = 1.13 + breath * 0.006
		_harlan_torso.scale = Vector3(1.0 + breath * 0.006, 1.0, 1.0 + breath * 0.008)
	if _harlan_head != null and is_instance_valid(_harlan_head):
		_harlan_head.rotation.y = sin(_anim_time * 0.42) * 0.11
		_harlan_head.rotation.x = sin(_anim_time * 0.68 + 0.8) * 0.035 - 0.02
	if _harlan_mug_arm != null and is_instance_valid(_harlan_mug_arm):
		_harlan_mug_arm.rotation.x = deg_to_rad(-44.0) + sin(_anim_time * 0.95) * 0.03


# ==============================================================================
# 1. EARTH SKY & BRIGHT TEXAS DAYLIGHT
# ==============================================================================

func _build_sky_and_lighting() -> void:
	var env_root := Node3D.new()
	env_root.name = "EarthEnvironment"
	add_child(env_root)

	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.16, 0.46, 0.86)
	sky_mat.sky_horizon_color = Color(0.74, 0.87, 0.97)
	sky_mat.sky_curve = 0.14
	sky_mat.sky_energy_multiplier = 1.15
	sky_mat.ground_bottom_color = Color(0.24, 0.35, 0.21)
	sky_mat.ground_horizon_color = Color(0.64, 0.74, 0.58)
	sky_mat.ground_curve = 0.05
	sky_mat.sun_angle_max = 26.0
	sky_mat.sun_curve = 0.08

	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_256

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.80
	env.ambient_light_energy = 0.88
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.04
	env.ssao_enabled = true
	env.ssao_intensity = 0.65
	env.glow_enabled = true
	env.glow_intensity = 0.28
	env.glow_bloom = 0.05
	env.fog_enabled = true
	env.fog_light_color = Color(0.78, 0.88, 0.96)
	env.fog_density = 0.0014
	env.fog_sky_affect = 0.20

	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = env
	env_root.add_child(we)

	# Bright overhead late-morning Texas sun slanting cleanly through the glass roof
	var sun := DirectionalLight3D.new()
	sun.name = "TexasSun"
	sun.rotation_degrees = Vector3(-48.0, 34.0, 0.0)
	sun.light_color = Color(1.0, 0.97, 0.91)
	sun.light_energy = 2.35
	sun.shadow_enabled = true
	sun.shadow_bias = 0.035
	sun.shadow_normal_bias = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 75.0
	env_root.add_child(sun)

	# Two lean shadow-off sky-bounce fill lights so greenhouse interior is uniformly crisp at 144 Hz
	for fx in [-5.2, 5.2]:
		var fill := OmniLight3D.new()
		fill.name = "DaylightBounce_%d" % int(roundf(fx))
		fill.position = Vector3(fx, 3.85, 0.0)
		fill.light_color = Color(0.95, 0.98, 1.0)
		fill.light_energy = 0.65
		fill.omni_range = 14.5
		fill.omni_attenuation = 1.4
		fill.shadow_enabled = false
		env_root.add_child(fill)


# ==============================================================================
# 2. LUSH SUNLIT TEXAS LAWN, LIVE OAK GROVE & CAMPUS HORIZON
# ==============================================================================

func _build_exterior_texas_vista() -> void:
	var ext := Node3D.new()
	ext.name = "ExteriorTexasVista"
	add_child(ext)

	# Vast sunlit Texas meadow/lawn surrounding the greenhouse
	var lawn_mat := _make_lawn_material()
	var lawn := MeshInstance3D.new()
	lawn.name = "TexasMeadow"
	var lawn_mesh := PlaneMesh.new()
	lawn_mesh.size = Vector2(220.0, 220.0)
	lawn.mesh = lawn_mesh
	lawn.material_override = lawn_mat
	lawn.position = Vector3(0.0, -0.14, 0.0)
	lawn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ext.add_child(lawn)

	# Sunlit concrete exterior perimeter apron & entry walkway
	var apron_mat := _std_mat("apron", Color(0.79, 0.77, 0.72), 0.85, 0.0)
	_add_box(ext, "ConcreteApron", Vector3(26.4, 0.14, 18.4), Vector3(0.0, -0.11, 0.0), apron_mat, false)
	_add_box(ext, "EntryWalkway", Vector3(4.2, 0.12, 24.0), Vector3(0.0, -0.10, 21.0), apron_mat, false)

	# Batched Texas Live Oak Grove (2 MultiMeshInstance3D draw calls total!)
	var tree_specs: Array[Dictionary] = [
		{"pos": Vector3(-16.5, -0.14, -12.0), "scale": 1.25, "rot": 0.4},
		{"pos": Vector3(-8.5, -0.14, -14.2), "scale": 1.10, "rot": 1.8},
		{"pos": Vector3(0.8, -0.14, -16.5), "scale": 1.35, "rot": 2.9},
		{"pos": Vector3(10.5, -0.14, -13.8), "scale": 1.18, "rot": 0.9},
		{"pos": Vector3(17.5, -0.14, -10.5), "scale": 1.30, "rot": 4.1},
		{"pos": Vector3(16.8, -0.14, -1.5), "scale": 1.12, "rot": 2.1},
		{"pos": Vector3(18.2, -0.14, 7.5), "scale": 1.28, "rot": 5.0},
		{"pos": Vector3(12.2, -0.14, 14.5), "scale": 1.05, "rot": 1.1},
		{"pos": Vector3(-12.5, -0.14, 14.0), "scale": 1.22, "rot": 3.4},
		{"pos": Vector3(-17.8, -0.14, 6.2), "scale": 1.15, "rot": 0.7},
		{"pos": Vector3(-16.2, -0.14, -3.4), "scale": 1.28, "rot": 2.6},
		{"pos": Vector3(-25.0, -0.14, -19.0), "scale": 1.50, "rot": 1.5},
		{"pos": Vector3(24.0, -0.14, -18.5), "scale": 1.45, "rot": 4.4},
		{"pos": Vector3(-6.0, -0.14, 21.5), "scale": 1.32, "rot": 3.1},
	]

	# 2A. Trunks + spreading boughs MultiMesh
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

		# Main trunk
		var t_xf := Transform3D(rot_b.scaled(Vector3(0.42 * sc, 2.9 * sc, 0.42 * sc)), base_p + Vector3(0.0, 1.45 * sc, 0.0))
		trunk_xforms.append(t_xf)

		# 3 angled live-oak boughs
		for bi in range(3):
			var ba := yaw + float(bi) * (TAU / 3.0) + 0.3
			var lean := Basis(Vector3.UP, ba) * Basis(Vector3.RIGHT, deg_to_rad(36.0))
			var boff := Vector3(sin(ba), 0.0, cos(ba)) * (0.95 * sc) + Vector3(0.0, 2.85 * sc, 0.0)
			trunk_xforms.append(Transform3D(lean.scaled(Vector3(0.20 * sc, 1.9 * sc, 0.20 * sc)), base_p + boff))

		# 6 lush wide layered live-oak foliage clouds per tree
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

	# Distant TIST Campus Research Halls (warm limestone/brick horizon silhouettes, 1 batched MultiMesh!)
	var campus_mat := _std_mat("campus_limestone", Color(0.84, 0.80, 0.72), 0.86, 0.0)
	var bldg_box := BoxMesh.new()
	bldg_box.size = Vector3.ONE
	var campus_xforms: Array[Transform3D] = [
		Transform3D(Basis().scaled(Vector3(34.0, 11.0, 16.0)), Vector3(-46.0, 5.3, -44.0)),
		Transform3D(Basis().scaled(Vector3(28.0, 9.5, 14.0)), Vector3(42.0, 4.6, -48.0)),
		Transform3D(Basis().scaled(Vector3(22.0, 14.0, 18.0)), Vector3(0.0, 6.8, -64.0)),
		Transform3D(Basis().scaled(Vector3(18.0, 8.0, 28.0)), Vector3(52.0, 3.8, 12.0)),
		Transform3D(Basis().scaled(Vector3(20.0, 9.0, 26.0)), Vector3(-54.0, 4.3, 8.0)),
	]
	_add_multimesh(ext, "TistCampusHorizon", bldg_box, campus_mat, campus_xforms, [], false)


# ==============================================================================
# 3. BIG DAMN TIST GREENHOUSE SHELL (22 m W x 14 m D x 5 m H)
# ==============================================================================

func _build_greenhouse_shell() -> void:
	var shell := Node3D.new()
	shell.name = "GreenhouseShell"
	add_child(shell)

	var hw := HALL_WIDTH * 0.5   # 11.0
	var hd := HALL_DEPTH * 0.5   # 7.0

	# 3A. Polished concrete slab floor (top flush at y = 0.0) + full Layer-1 collider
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

	# Subtle brushed stainless linear drain channels flush with floor (y = 0.002)
	var drain_mat := _std_mat("floor_drain", Color(0.56, 0.60, 0.64), 0.38, 0.55)
	_add_box(shell, "FloorDrainNorth", Vector3(HALL_WIDTH - 2.0, 0.004, 0.16), Vector3(0.0, 0.002, -1.75), drain_mat, false)
	_add_box(shell, "FloorDrainSouth", Vector3(HALL_WIDTH - 2.0, 0.004, 0.16), Vector3(0.0, 0.002, 3.65), drain_mat, false)

	# 3B. Architectural Texas limestone/concrete lower knee-walls (0.95 m H) + aluminum sills
	var knee_mat := _std_mat("limestone_knee", Color(0.84, 0.81, 0.74), 0.82, 0.0)
	var sill_mat := _std_mat("alu_sill", Color(0.86, 0.89, 0.92), 0.34, 0.45)
	var wall_t := 0.26

	# North & South knee-walls (leaving clean entry double-door glazing bay at South center)
	_add_box(shell, "KneeNorth", Vector3(HALL_WIDTH + wall_t, KNEE_WALL_H, wall_t), Vector3(0.0, KNEE_WALL_H * 0.5, -hd), knee_mat, true)
	_add_box(shell, "SillNorth", Vector3(HALL_WIDTH + wall_t, 0.05, wall_t + 0.06), Vector3(0.0, KNEE_WALL_H + 0.025, -hd), sill_mat, false)

	# South knee-wall split around 2.6 m wide entrance glass doors at x in [-1.3, +1.3]
	var south_seg_w := (HALL_WIDTH - 2.6) * 0.5
	_add_box(shell, "KneeSouthW", Vector3(south_seg_w, KNEE_WALL_H, wall_t), Vector3(-1.3 - south_seg_w * 0.5, KNEE_WALL_H * 0.5, hd), knee_mat, true)
	_add_box(shell, "KneeSouthE", Vector3(south_seg_w, KNEE_WALL_H, wall_t), Vector3(1.3 + south_seg_w * 0.5, KNEE_WALL_H * 0.5, hd), knee_mat, true)
	_add_box(shell, "SillSouthW", Vector3(south_seg_w, 0.05, wall_t + 0.06), Vector3(-1.3 - south_seg_w * 0.5, KNEE_WALL_H + 0.025, hd), sill_mat, false)
	_add_box(shell, "SillSouthE", Vector3(south_seg_w, 0.05, wall_t + 0.06), Vector3(1.3 + south_seg_w * 0.5, KNEE_WALL_H + 0.025, hd), sill_mat, false)

	# West & East knee-walls
	_add_box(shell, "KneeWest", Vector3(wall_t, KNEE_WALL_H, HALL_DEPTH), Vector3(-hw, KNEE_WALL_H * 0.5, 0.0), knee_mat, true)
	_add_box(shell, "KneeEast", Vector3(wall_t, KNEE_WALL_H, HALL_DEPTH), Vector3(hw, KNEE_WALL_H * 0.5, 0.0), knee_mat, true)
	_add_box(shell, "SillWest", Vector3(wall_t + 0.06, 0.05, HALL_DEPTH), Vector3(-hw, KNEE_WALL_H + 0.025, 0.0), sill_mat, false)
	_add_box(shell, "SillEast", Vector3(wall_t + 0.06, 0.05, HALL_DEPTH), Vector3(hw, KNEE_WALL_H + 0.025, 0.0), sill_mat, false)

	# Solid perimeter Layer-1 wall colliders (so player never clips through glass curtain walls)
	_add_wall_collider(shell, "NorthWallCollider", Vector3(HALL_WIDTH + 0.6, 5.2, 0.34), Vector3(0.0, 2.6, -hd))
	_add_wall_collider(shell, "SouthWallCollider", Vector3(HALL_WIDTH + 0.6, 5.2, 0.34), Vector3(0.0, 2.6, hd))
	_add_wall_collider(shell, "WestWallCollider", Vector3(0.34, 5.2, HALL_DEPTH + 0.6), Vector3(-hw, 2.6, 0.0))
	_add_wall_collider(shell, "EastWallCollider", Vector3(0.34, 5.2, HALL_DEPTH + 0.6), Vector3(hw, 2.6, 0.0))

	# 3C. White Painted Steel Portal Frames, Trusses & Mullions (batched in 1 MultiMeshInstance3D!)
	var steel_mat := _std_mat("white_steel", Color(0.93, 0.95, 0.97), 0.36, 0.25)
	var steel_xforms: Array[Transform3D] = []
	var bay_xs: Array[float] = [-11.0, -5.5, 0.0, 5.5, 11.0]
	var roof_rise := RIDGE_H - EAVE_H
	var roof_half_len := sqrt(hd * hd + roof_rise * roof_rise)
	var roof_pitch := atan2(roof_rise, hd)

	for bx in bay_xs:
		# North & South structural steel columns
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H * 0.5, -hd), Vector3(0.20, EAVE_H, 0.22)))
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H * 0.5, hd), Vector3(0.20, EAVE_H, 0.22)))
		# Bottom horizontal truss tie-chord across the 14 m span
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H, 0.0), Vector3(0.14, 0.14, HALL_DEPTH)))
		# King post at ridge + two side web struts
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H + roof_rise * 0.5, 0.0), Vector3(0.10, roof_rise, 0.10)))
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H + roof_rise * 0.25, -hd * 0.5), Vector3(0.08, roof_rise * 0.5, 0.08)))
		steel_xforms.append(_box_xform(Vector3(bx, EAVE_H + roof_rise * 0.25, hd * 0.5), Vector3(0.08, roof_rise * 0.5, 0.08)))
		# Pitched North & South rafters
		var rafter_n_b := Basis(Vector3.RIGHT, roof_pitch).scaled(Vector3(0.16, 0.18, roof_half_len))
		steel_xforms.append(Transform3D(rafter_n_b, Vector3(bx, EAVE_H + roof_rise * 0.5, -hd * 0.5)))
		var rafter_s_b := Basis(Vector3.RIGHT, -roof_pitch).scaled(Vector3(0.16, 0.18, roof_half_len))
		steel_xforms.append(Transform3D(rafter_s_b, Vector3(bx, EAVE_H + roof_rise * 0.5, hd * 0.5)))

	# Longitudinal eave beams, ridge beam, and roof purlins
	steel_xforms.append(_box_xform(Vector3(0.0, EAVE_H, -hd), Vector3(HALL_WIDTH + 0.24, 0.18, 0.18)))
	steel_xforms.append(_box_xform(Vector3(0.0, EAVE_H, hd), Vector3(HALL_WIDTH + 0.24, 0.18, 0.18)))
	steel_xforms.append(_box_xform(Vector3(0.0, RIDGE_H, 0.0), Vector3(HALL_WIDTH + 0.24, 0.20, 0.18)))
	for pz_frac in [-0.5, 0.5]:
		var py := EAVE_H + roof_rise * (1.0 - absf(pz_frac))
		steel_xforms.append(_box_xform(Vector3(0.0, py, pz_frac * hd), Vector3(HALL_WIDTH, 0.10, 0.10)))

	# Vertical curtain-wall mullions along North, South, West, East glazing
	var glass_h := EAVE_H - KNEE_WALL_H
	var glass_cy := KNEE_WALL_H + glass_h * 0.5
	for mi in range(1, 12):
		var mx := -hw + float(mi) * (HALL_WIDTH / 12.0)
		steel_xforms.append(_box_xform(Vector3(mx, glass_cy, -hd), Vector3(0.06, glass_h, 0.08)))
		if absf(mx) > 1.25:
			steel_xforms.append(_box_xform(Vector3(mx, glass_cy, hd), Vector3(0.06, glass_h, 0.08)))
	# South entry door frame header & jambs
	steel_xforms.append(_box_xform(Vector3(-1.3, 1.35, hd), Vector3(0.09, 2.7, 0.12)))
	steel_xforms.append(_box_xform(Vector3(1.3, 1.35, hd), Vector3(0.09, 2.7, 0.12)))
	steel_xforms.append(_box_xform(Vector3(0.0, 2.7, hd), Vector3(2.7, 0.10, 0.12)))

	# Horizontal transom rail around glass curtain walls
	steel_xforms.append(_box_xform(Vector3(0.0, 2.65, -hd), Vector3(HALL_WIDTH, 0.06, 0.08)))
	steel_xforms.append(_box_xform(Vector3(0.0, 2.65, hd), Vector3(HALL_WIDTH, 0.06, 0.08)))
	for mz_i in range(1, 7):
		var mz := -hd + float(mz_i) * (HALL_DEPTH / 7.0)
		var end_h := EAVE_H + roof_rise * (1.0 - absf(mz) / hd) - KNEE_WALL_H
		var end_cy := KNEE_WALL_H + end_h * 0.5
		steel_xforms.append(_box_xform(Vector3(-hw, end_cy, mz), Vector3(0.08, end_h, 0.06)))
		steel_xforms.append(_box_xform(Vector3(hw, end_cy, mz), Vector3(0.08, end_h, 0.06)))
	steel_xforms.append(_box_xform(Vector3(-hw, 2.65, 0.0), Vector3(0.08, 0.06, HALL_DEPTH)))
	steel_xforms.append(_box_xform(Vector3(hw, 2.65, 0.0), Vector3(0.08, 0.06, HALL_DEPTH)))

	var unit_box := BoxMesh.new()
	unit_box.size = Vector3.ONE
	_add_multimesh(shell, "SteelStructureBatch", unit_box, steel_mat, steel_xforms, [], true)

	# 3D. Clear Tinted Low-Iron Glass Curtain Walls & Pitched Glass Skylight Roof (cast_shadow = OFF!)
	var glass_mat := StandardMaterial3D.new()
	glass_mat.albedo_color = Color(0.84, 0.94, 0.99, 0.15)
	glass_mat.roughness = 0.08
	glass_mat.metallic = 0.12
	glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	_add_box(shell, "GlassNorth", Vector3(HALL_WIDTH, glass_h, 0.025), Vector3(0.0, glass_cy, -hd), glass_mat, false)
	_add_box(shell, "GlassSouth", Vector3(HALL_WIDTH, glass_h, 0.025), Vector3(0.0, glass_cy, hd), glass_mat, false)
	_add_box(shell, "GlassWest", Vector3(0.025, glass_h, HALL_DEPTH), Vector3(-hw, glass_cy, 0.0), glass_mat, false)
	_add_box(shell, "GlassEast", Vector3(0.025, glass_h, HALL_DEPTH), Vector3(hw, glass_cy, 0.0), glass_mat, false)

	# Pitched glass skylight panes (North & South roof slopes)
	var roof_n := MeshInstance3D.new()
	roof_n.name = "SkylightRoofNorth"
	var roof_box := BoxMesh.new()
	roof_box.size = Vector3(HALL_WIDTH, 0.025, roof_half_len)
	roof_n.mesh = roof_box
	roof_n.material_override = glass_mat
	roof_n.position = Vector3(0.0, EAVE_H + roof_rise * 0.5, -hd * 0.5)
	roof_n.rotation.x = roof_pitch
	roof_n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shell.add_child(roof_n)

	var roof_s := MeshInstance3D.new()
	roof_s.name = "SkylightRoofSouth"
	roof_s.mesh = roof_box
	roof_s.material_override = glass_mat
	roof_s.position = Vector3(0.0, EAVE_H + roof_rise * 0.5, hd * 0.5)
	roof_s.rotation.x = -roof_pitch
	roof_s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shell.add_child(roof_s)


# ==============================================================================
# 4. OVERHEAD TIST BANNER & GREENHOUSE HAF CIRCULATION FANS
# ==============================================================================

func _build_overhead_banner_and_fans() -> void:
	var overhead := Node3D.new()
	overhead.name = "OverheadFixtures"
	add_child(overhead)

	# Crisp TIST Overhead Signage Banner mounted on North truss facing spawn (+Z)
	var banner_root := Node3D.new()
	banner_root.name = "TistOverheadBanner"
	banner_root.position = Vector3(0.0, 4.30, -6.72)
	overhead.add_child(banner_root)

	var navy_mat := _std_mat("tist_navy", Color(0.09, 0.17, 0.26), 0.42, 0.15)
	var accent_mat := _std_mat("tist_maroon_gold", Color(0.68, 0.24, 0.16), 0.45, 0.10)
	_add_box(banner_root, "BannerBackplate", Vector3(11.4, 0.84, 0.08), Vector3.ZERO, navy_mat, false)
	_add_box(banner_root, "BannerAccentStripe", Vector3(11.4, 0.07, 0.09), Vector3(0.0, -0.38, 0.005), accent_mat, false)

	var main_lbl := Label3D.new()
	main_lbl.name = "BannerTitle"
	main_lbl.text = "TIST · CONTROLLED-ENVIRONMENT AGRICULTURE TRAINING BAY · SPRING 2037"
	main_lbl.font_size = 56
	main_lbl.pixel_size = 0.0044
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

	# 4 cheerful overhead HAF circulation fans hung from the roof trusses
	var shroud_mat := _std_mat("fan_shroud", Color(0.86, 0.88, 0.90), 0.35, 0.45)
	var blade_mat := _std_mat("fan_blade", Color(0.22, 0.25, 0.29), 0.42, 0.35)
	var fan_positions: Array[Vector3] = [
		Vector3(-5.5, 3.68, -2.2),
		Vector3(5.5, 3.68, -2.2),
		Vector3(-5.5, 3.68, 2.2),
		Vector3(5.5, 3.68, 2.2),
	]
	_fan_rotors.clear()
	for fi in range(fan_positions.size()):
		var froot := Node3D.new()
		froot.name = "HafFan_%d" % fi
		froot.position = fan_positions[fi]
		froot.rotation_degrees = Vector3(0.0, 90.0 if fi < 2 else -90.0, 0.0)
		overhead.add_child(froot)

		# Hanging rod + cylindrical shroud
		_add_cyl(froot, "HangRod", 0.02, 0.02, 0.50, Vector3(0.0, 0.48, 0.0), shroud_mat, Vector3.ZERO, 8)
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
# 5. FLOOR STATION MARKINGS, LANE STRIPES & BAY PLACARDS
# ==============================================================================

func _build_station_markings_and_stanchions() -> void:
	var marks := Node3D.new()
	marks.name = "StationMarkings"
	add_child(marks)

	var teal_line := _std_mat("floor_teal", Color(0.14, 0.56, 0.52), 0.65, 0.0)
	var amber_line := _std_mat("floor_amber", Color(0.84, 0.54, 0.16), 0.65, 0.0)
	var post_mat := _std_mat("stanchion_steel", Color(0.74, 0.78, 0.82), 0.32, 0.55)
	var plate_mat := _std_mat("stanchion_plate", Color(0.10, 0.16, 0.23), 0.45, 0.12)

	# Central sunlit walkway aisle borders (z = +0.1 to +5.8)
	_add_box(marks, "AisleLineW", Vector3(0.08, 0.004, 7.6), Vector3(-1.45, 0.002, 2.2), teal_line, false)
	_add_box(marks, "AisleLineE", Vector3(0.08, 0.004, 7.6), Vector3(1.45, 0.002, 2.2), teal_line, false)
	_add_box(marks, "CrossAisleN", Vector3(18.0, 0.004, 0.08), Vector3(0.0, 0.002, -1.6), teal_line, false)

	var stations: Array[Dictionary] = [
		{
			"num": "STATION 1",
			"title": "LIFECYCLE & FIRST HARVEST",
			"sub": "2-Tier Lettuce NFT · Day 3 / 14 / 28",
			"zone_pos": Vector3(-5.6, 0.0, -4.0),
			"zone_sz": Vector2(3.2, 2.5),
			"sign_pos": Vector3(-7.3, 0.0, -2.55),
			"sign_yaw": deg_to_rad(25.0),
			"accent": teal_line,
		},
		{
			"num": "STATION 2",
			"title": "MIXING & TRANSPLANTING",
			"sub": "Utility Fill · A->B Dosing · Starter Tray",
			"zone_pos": Vector3(0.25, 0.0, -4.1),
			"zone_sz": Vector2(4.4, 2.5),
			"sign_pos": Vector3(-2.15, 0.0, -2.55),
			"sign_yaw": 0.0,
			"accent": teal_line,
		},
		{
			"num": "STATION 3",
			"title": "SCIENTIFIC METHOD BAY",
			"sub": "Calibrate Probe · Diagnose 2 Sick Rigs",
			"zone_pos": Vector3(6.45, 0.0, -4.0),
			"zone_sz": Vector2(4.6, 2.5),
			"sign_pos": Vector3(3.85, 0.0, -2.55),
			"sign_yaw": deg_to_rad(-20.0),
			"accent": amber_line,
		},
		{
			"num": "STATION 4",
			"title": "FRUITING & AUTOMATION",
			"sub": "Red Robin Tomato · 4-Head Doser · Autoclave",
			"zone_pos": Vector3(7.2, 0.0, 1.4),
			"zone_sz": Vector2(4.2, 2.6),
			"sign_pos": Vector3(4.85, 0.0, 2.65),
			"sign_yaw": deg_to_rad(-145.0),
			"accent": teal_line,
		},
		{
			"num": "STATION 5",
			"title": "ARCADIA BRIEFING DESK",
			"sub": "Ship 4 Deployment · Earth vs. Mars Math",
			"zone_pos": Vector3(-4.4, 0.0, 2.7),
			"zone_sz": Vector2(3.4, 2.6),
			"sign_pos": Vector3(-6.15, 0.0, 3.85),
			"sign_yaw": deg_to_rad(35.0),
			"accent": amber_line,
		},
	]

	for si in range(stations.size()):
		var st: Dictionary = stations[si]
		var zp: Vector3 = st["zone_pos"]
		var zsz: Vector2 = st["zone_sz"]
		var ac: StandardMaterial3D = st["accent"]
		var hx := zsz.x * 0.5
		var hz := zsz.y * 0.5

		# Painted floor perimeter rectangle
		_add_box(marks, "ZoneN_%d" % si, Vector3(zsz.x, 0.004, 0.06), Vector3(zp.x, 0.002, zp.z - hz), ac, false)
		_add_box(marks, "ZoneS_%d" % si, Vector3(zsz.x, 0.004, 0.06), Vector3(zp.x, 0.002, zp.z + hz), ac, false)
		_add_box(marks, "ZoneW_%d" % si, Vector3(0.06, 0.004, zsz.y), Vector3(zp.x - hx, 0.002, zp.z), ac, false)
		_add_box(marks, "ZoneE_%d" % si, Vector3(0.06, 0.004, zsz.y), Vector3(zp.x + hx, 0.002, zp.z), ac, false)

		# Floor stencil label along front edge of bay
		var flbl := Label3D.new()
		flbl.text = "%s · %s" % [String(st["num"]), String(st["title"])]
		flbl.font_size = 34
		flbl.pixel_size = 0.0040
		flbl.modulate = Color(0.16, 0.24, 0.30)
		flbl.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
		flbl.position = Vector3(zp.x, 0.006, zp.z + hz + 0.22)
		marks.add_child(flbl)

		# Sleek stainless pedestal stanchion placard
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
		_add_box(board, "Plate", Vector3(0.74, 0.32, 0.022), Vector3.ZERO, plate_mat, false)
		_add_box(board, "TopBar", Vector3(0.74, 0.04, 0.026), Vector3(0.0, 0.14, 0.002), ac, false)

		var p_num := Label3D.new()
		p_num.text = String(st["num"])
		p_num.font_size = 28
		p_num.pixel_size = 0.0028
		p_num.modulate = Color(0.95, 0.80, 0.45)
		p_num.position = Vector3(0.0, 0.075, 0.016)
		board.add_child(p_num)

		var p_tit := Label3D.new()
		p_tit.text = String(st["title"])
		p_tit.font_size = 30
		p_tit.pixel_size = 0.0026
		p_tit.modulate = Color(0.96, 0.98, 1.0)
		p_tit.position = Vector3(0.0, -0.01, 0.016)
		board.add_child(p_tit)

		var p_sub := Label3D.new()
		p_sub.text = String(st["sub"])
		p_sub.font_size = 20
		p_sub.pixel_size = 0.0024
		p_sub.modulate = Color(0.76, 0.86, 0.92)
		p_sub.position = Vector3(0.0, -0.095, 0.016)
		board.add_child(p_sub)


# ==============================================================================
# 6. EARTH ABUNDANCE PROPS (WAREHOUSE PALLETS OF ROCKWOOL & FERTILIZER BAGS)
# ==============================================================================

func _build_abundance_pallets() -> void:
	var pallets := Node3D.new()
	pallets.name = "EarthAbundancePallets"
	pallets.position = Vector3(-9.3, 0.0, 4.7)
	add_child(pallets)

	var wood_mat := _std_mat("pallet_wood", Color(0.68, 0.54, 0.36), 0.88, 0.0)
	var box_mat := _std_mat("rockwool_carton", Color(0.76, 0.65, 0.48), 0.84, 0.0)
	var bag_mat := _std_mat("fert_bag", Color(0.88, 0.90, 0.92), 0.72, 0.0)

	# Wooden warehouse pallet + stacked bulk rockwool cartons + 20 kg Hoagland salt bags
	_add_box(pallets, "PalletBase1", Vector3(1.25, 0.14, 1.05), Vector3(0.0, 0.07, 0.0), wood_mat, true)
	_add_box(pallets, "RockwoolBox1", Vector3(0.56, 0.46, 0.46), Vector3(-0.30, 0.37, -0.24), box_mat, true)
	_add_box(pallets, "RockwoolBox2", Vector3(0.56, 0.46, 0.46), Vector3(0.30, 0.37, -0.24), box_mat, true)
	_add_box(pallets, "RockwoolBox3", Vector3(0.56, 0.46, 0.46), Vector3(-0.28, 0.83, -0.22), box_mat, true)
	_add_box(pallets, "RockwoolBox4", Vector3(0.56, 0.46, 0.46), Vector3(0.28, 0.37, 0.25), box_mat, true)
	_add_box(pallets, "SaltBag1", Vector3(0.52, 0.16, 0.38), Vector3(-0.30, 0.22, 0.26), bag_mat, false)
	_add_box(pallets, "SaltBag2", Vector3(0.50, 0.16, 0.36), Vector3(-0.28, 0.38, 0.26), bag_mat, false)
	_add_box(pallets, "SaltBag3", Vector3(0.50, 0.16, 0.36), Vector3(-0.30, 0.54, 0.25), bag_mat, false)

	var lbl := Label3D.new()
	lbl.text = "BULK CAMPUS SUPPLY\nRockwool: $0.15/plug · Hoagland 20 kg\n(Not so cheap on Mars!)"
	lbl.font_size = 26
	lbl.pixel_size = 0.0028
	lbl.modulate = Color(0.20, 0.16, 0.12)
	lbl.position = Vector3(0.60, 0.72, 0.0)
	lbl.rotation_degrees = Vector3(0.0, 90.0, 0.0)
	pallets.add_child(lbl)

	# Solid collider over the pallet stack
	_add_wall_collider(pallets, "PalletCollider", Vector3(1.30, 1.15, 1.10), Vector3(0.0, 0.575, 0.0))


# ==============================================================================
# 7. STATION 5: ARCADIA PLANITIA MISSION BRIEFING DESK
# ==============================================================================

func _build_briefing_desk() -> void:
	var desk := Node3D.new()
	desk.name = "ArcadiaBriefingDesk"
	desk.position = BRIEFING_DESK_POS
	desk.rotation.y = deg_to_rad(22.0)
	add_child(desk)
	briefing_desk_node = desk

	var steel := _std_mat("desk_steel", Color(0.26, 0.29, 0.34), 0.36, 0.52)
	var oak := _make_butcher_block_material()
	var bezel := _std_mat("mon_bezel", Color(0.11, 0.13, 0.16), 0.38, 0.35)
	var poster_frame := _std_mat("poster_frame", Color(0.18, 0.22, 0.28), 0.40, 0.45)

	# Standing briefing conference table (1.85 m W x 0.86 m D x 1.00 m H)
	var tw := 1.85
	var td := 0.86
	var th := 1.00
	for sx in [-tw * 0.45, tw * 0.45]:
		for sz in [-td * 0.40, td * 0.40]:
			_add_cyl(desk, "Leg", 0.026, 0.026, th - 0.04, Vector3(sx, (th - 0.04) * 0.5, sz), steel, Vector3.ZERO, 10)
	_add_box(desk, "CrossRail", Vector3(tw - 0.12, 0.035, 0.035), Vector3(0.0, 0.28, 0.0), steel, false)
	_add_box(desk, "OakTop", Vector3(tw, 0.048, td), Vector3(0.0, th, 0.0), oak, true)

	# Sleek upright 32" Arcadia Deployment Monitor on left-center of desk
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
	mon_lbl.text = "SHIP 4 DEPLOYMENT · ARCADIA PLANITIA 39.8° N\nLAUNCH 2037-06-25  ·  ARRIVAL 2037-12-17\n[Click / F] Open Mission Briefing & Board Ship 4"
	mon_lbl.font_size = 24
	mon_lbl.pixel_size = 0.0020
	mon_lbl.modulate = Color(0.95, 0.98, 1.0)
	mon_lbl.outline_size = 2
	mon_lbl.outline_modulate = Color(0.04, 0.07, 0.12)
	mon_lbl.position = Vector3(0.0, 0.45, 0.028)
	mon.add_child(mon_lbl)

	# Upright Mars vs. Earth Utility Rate Comparison Poster on right side of desk
	var poster := Node3D.new()
	poster.name = "UtilityComparisonPoster"
	poster.position = Vector3(0.50, th + 0.024, -0.10)
	poster.rotation_degrees = Vector3(-12.0, -10.0, 0.0)
	desk.add_child(poster)
	_add_box(poster, "EaselFoot", Vector3(0.56, 0.024, 0.20), Vector3(0.0, 0.012, 0.0), poster_frame, false)
	_add_box(poster, "PosterBoard", Vector3(0.62, 0.56, 0.024), Vector3(0.0, 0.30, -0.02), poster_frame, false)

	var paper_mat := _std_mat("poster_paper", Color(0.95, 0.94, 0.90), 0.78, 0.0)
	_add_box(poster, "PosterFace", Vector3(0.57, 0.51, 0.006), Vector3(0.0, 0.30, -0.005), paper_mat, false)

	var rate_lbl := Label3D.new()
	rate_lbl.text = "MERIDIAN SITE SERVICES · RATE CARD\nEARTH (TIST)  vs.  MARS (ARCADIA)\n─────────────────────────\nPower:   $0.10/kWh  →  $145.46/kWh\nWater:   $0.002/L   →  $212.00/L\nPlug:    $0.15/ea   →  $228.00/ea\nAutoclave Recycled Plug: $37/ea"
	rate_lbl.font_size = 20
	rate_lbl.pixel_size = 0.0018
	rate_lbl.modulate = Color(0.11, 0.14, 0.19)
	rate_lbl.position = Vector3(0.0, 0.31, 0.004)
	poster.add_child(rate_lbl)

	# Ceramic clipboard & pen on desk front
	var clip_mat := _std_mat("clipboard", Color(0.48, 0.35, 0.22), 0.75, 0.0)
	_add_box(desk, "Clipboard", Vector3(0.24, 0.012, 0.32), Vector3(0.06, th + 0.030, 0.22), clip_mat, false)
	_add_box(desk, "ChecklistSheet", Vector3(0.21, 0.004, 0.28), Vector3(0.06, th + 0.038, 0.22), paper_mat, false)

	# Clickable & Solid HydroInteractable (collision_layer = 3)
	var inter := HydroInteractableScript.new()
	inter.name = "BriefingDeskInteractable"
	inter.setup(
		"earth_briefing_desk",
		"briefing_desk",
		func(_k: String, _id: String, _aux: int) -> String:
			return "Station 5: Arcadia Planitia Mission Briefing Desk",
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
	# Face directly toward player spawn (0.0, 4.8) from (-2.0, 1.5)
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

	# Boots & Legs (height 0.00 -> 0.88 m)
	for side in [-1.0, 1.0]:
		var sx: float = side * 0.115
		# Weathered work boot
		_add_box(npc, "BootFoot", Vector3(0.105, 0.09, 0.24), Vector3(sx, 0.045, 0.04), leather, true)
		_add_cyl(npc, "BootAnkle", 0.056, 0.058, 0.14, Vector3(sx, 0.11, -0.01), leather, Vector3.ZERO, 10)
		# Work jeans leg
		_add_cyl(npc, "Shin", 0.068, 0.060, 0.38, Vector3(sx, 0.35, -0.005), jeans, Vector3.ZERO, 12)
		_add_cyl(npc, "Thigh", 0.082, 0.070, 0.38, Vector3(sx, 0.70, 0.0), jeans, Vector3.ZERO, 12)

	# Pelvis / waist + leather belt & brass buckle
	_add_box(npc, "Hips", Vector3(0.34, 0.14, 0.21), Vector3(0.0, 0.88, 0.0), jeans, true)
	_add_box(npc, "Belt", Vector3(0.355, 0.042, 0.222), Vector3(0.0, 0.94, 0.0), leather, false)
	_add_box(npc, "BeltBuckle", Vector3(0.055, 0.048, 0.018), Vector3(0.0, 0.94, 0.115), belt_brass, false)

	# Animated Torso (faded khaki button-down work shirt)
	var torso := Node3D.new()
	torso.name = "Torso"
	torso.position = Vector3(0.0, 1.13, 0.0)
	npc.add_child(torso)
	_harlan_torso = torso

	_add_box(torso, "ShirtChest", Vector3(0.38, 0.46, 0.23), Vector3(0.0, 0.06, 0.0), khaki, true)
	_add_box(torso, "ShirtPlacket", Vector3(0.045, 0.44, 0.012), Vector3(0.0, 0.06, 0.118), khaki_dark, false)
	_add_cyl(torso, "Collar", 0.088, 0.095, 0.065, Vector3(0.0, 0.30, 0.0), khaki, Vector3.ZERO, 12)

	# Left breast pocket + signature laminated white pH-buffer chart tucked inside!
	_add_box(torso, "BreastPocket", Vector3(0.095, 0.105, 0.016), Vector3(0.105, 0.10, 0.118), khaki_dark, false)
	_add_box(torso, "PhBufferCard", Vector3(0.072, 0.058, 0.006), Vector3(0.105, 0.158, 0.121), card_white, false)
	_add_box(torso, "PhBufferStripe", Vector3(0.068, 0.014, 0.008), Vector3(0.105, 0.174, 0.123), card_stripe, false)

	# Left arm (relaxed at side with rolled-up sleeve showing forearm)
	var left_arm := Node3D.new()
	left_arm.position = Vector3(0.24, 0.24, 0.0)
	left_arm.rotation_degrees = Vector3(6.0, 0.0, -8.0)
	torso.add_child(left_arm)
	_add_cyl(left_arm, "LUpperArm", 0.056, 0.050, 0.28, Vector3(0.0, -0.14, 0.0), khaki, Vector3.ZERO, 10)
	_add_cyl(left_arm, "LForearm", 0.044, 0.036, 0.25, Vector3(0.0, -0.38, 0.02), skin, Vector3(8.0, 0.0, 0.0), 10)
	_add_sphere(left_arm, "LHand", 0.044, Vector3(0.0, -0.52, 0.04), skin)

	# Right arm (bent naturally forward holding his chipped ceramic TIST coffee mug!)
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

	# Chipped ceramic TIST coffee mug held upright in right hand
	var mug := Node3D.new()
	mug.name = "TistCoffeeMug"
	mug.position = Vector3(0.0, -0.25, 0.085)
	mug.rotation_degrees = Vector3(44.0, 0.0, 0.0)
	mug_arm.add_child(mug)
	_add_cyl(mug, "MugBody", 0.043, 0.041, 0.105, Vector3.ZERO, mug_cream, Vector3.ZERO, 14)
	_add_cyl(mug, "MugBand", 0.044, 0.044, 0.026, Vector3(0.0, 0.005, 0.0), mug_band, Vector3.ZERO, 14)
	_add_cyl(mug, "CoffeeSurface", 0.036, 0.036, 0.006, Vector3(0.0, 0.044, 0.0), coffee_mat, Vector3.ZERO, 12)
	_add_box(mug, "MugHandle", Vector3(0.014, 0.056, 0.032), Vector3(0.0, 0.0, -0.050), mug_cream, false)
	# Tiny trademark chip on the ceramic rim!
	_add_box(mug, "RimChip", Vector3(0.015, 0.012, 0.010), Vector3(0.026, 0.050, 0.032), chip_mat, false)

	# Animated Head (total standing eye/crown height = 1.78 m!)
	var head := Node3D.new()
	head.name = "Head"
	head.position = Vector3(0.0, 0.36, 0.0)
	torso.add_child(head)
	_harlan_head = head

	_add_cyl(head, "Neck", 0.055, 0.062, 0.09, Vector3(0.0, 0.02, 0.0), skin, Vector3.ZERO, 10)
	_add_sphere(head, "Cranium", 0.112, Vector3(0.0, 0.155, 0.0), skin)
	# Grey-templed hair cap & sideburns
	_add_sphere(head, "HairCrown", 0.116, Vector3(0.0, 0.185, -0.018), hair_grey)
	_add_box(head, "SideburnL", Vector3(0.022, 0.06, 0.04), Vector3(0.104, 0.145, 0.005), hair_grey, false)
	_add_box(head, "SideburnR", Vector3(0.022, 0.06, 0.04), Vector3(-0.104, 0.145, 0.005), hair_grey, false)
	# Warm trimmed beard & mustache
	_add_sphere(head, "BeardChin", 0.084, Vector3(0.0, 0.095, 0.045), beard_warm)
	_add_box(head, "Mustache", Vector3(0.072, 0.022, 0.028), Vector3(0.0, 0.125, 0.096), beard_warm, false)
	# Nose, eyes, warm eyebrows
	_add_box(head, "Nose", Vector3(0.024, 0.036, 0.030), Vector3(0.0, 0.150, 0.108), skin, false)
	_add_sphere(head, "EyeL", 0.011, Vector3(0.038, 0.168, 0.098), eye_dark)
	_add_sphere(head, "EyeR", 0.011, Vector3(-0.038, 0.168, 0.098), eye_dark)
	_add_box(head, "BrowL", Vector3(0.032, 0.009, 0.014), Vector3(0.038, 0.184, 0.098), hair_grey, false)
	_add_box(head, "BrowR", Vector3(0.032, 0.009, 0.014), Vector3(-0.038, 0.184, 0.098), hair_grey, false)

	# Clickable & Solid HydroInteractable compatible with WalkCamera hover highlight & floating pill!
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
# PROCEDURAL PBR MATERIAL & GEOMETRY HELPERS (LEAN DRAW CALLS)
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
	m.uv1_scale = Vector3(11.0, 7.0, 1.0)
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
	m.uv1_scale = Vector3(36.0, 36.0, 1.0)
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
			# Subtle topographic Mars Arcadia map grid on bottom half
			if y > 44:
				if x % 24 == 0 or y % 20 == 0:
					c = Color(0.13, 0.22, 0.30, 1.0)
				# Warm terracotta Arcadia site highlight circle
				var dx := float(x - 128) / 48.0
				var dy := float(y - 96) / 28.0
				var d := sqrt(dx * dx + dy * dy)
				if d < 1.0:
					c = c.lerp(Color(0.58, 0.27, 0.16, 1.0), (1.0 - d) * 0.55)
				if absf(d - 0.85) < 0.06:
					c = Color(0.95, 0.62, 0.30, 1.0)
			# Top accent bar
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
