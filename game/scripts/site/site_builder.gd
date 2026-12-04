extends Node3D
## H2 program mockup — vault shells, walkable floors, program from docs/art/HAB_PROGRAM.md

const SlideDoorScript := preload("res://scripts/site/slide_door.gd")
const LightSwitchScript := preload("res://scripts/site/light_switch.gd")
const LavacreteShader := preload("res://shaders/lavacrete.gdshader")
const HabFloorShader := preload("res://shaders/hab_floor.gdshader")
const TunnelBrickShader := preload("res://shaders/tunnel_brick.gdshader")

const MARS := Color(0.55, 0.32, 0.18)
const CONCRETE := Color(0.62, 0.58, 0.52)
const CONCRETE_DARK := Color(0.42, 0.38, 0.34)
const PLAYER_TINT := Color(0.55, 0.62, 0.48)
const STEEL := Color(0.35, 0.38, 0.42)
const DOOR := Color(0.85, 0.55, 0.15)
const OPEN_FLOOR := Color(0.58, 0.52, 0.42)
const LAB_FLOOR := Color(0.35, 0.5, 0.38)
const UTIL_FLOOR := Color(0.45, 0.42, 0.38)
const LABEL_COLOR := Color(0.95, 0.92, 0.85)
## E–W stair in center common near private/common line (constant Z, run along X)
const STAIR_Z := 1.35
const LIVING_Y := 0.12
const LIVING_WALL_H := 2.55
const ROOF_WALL_EXTRA_H := 1.55 ## Extend printed walls/coves past max vault crown so CSG roof cutter trims them seamlessly
const BASEMENT_Y := -2.75
const FLOOR_T := 0.14
const LIVING_FLOOR_T := 0.34 ## 34 cm real structural inter-floor deck (precast planks + joists; top=+0.19, underside=-0.15)
const BASEMENT_CEIL_Y := LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T ## -0.15 m basement ceiling soffit
const STAIR_WIDTH := 1.25
const STAIR_RISE := 0.24
const STAIR_RUN := 0.16
## H2 clear interior (inner faces of the continuous printed shell)
const H2_X0 := -11.0
const H2_X1 := 11.0
const H2_Z0 := -5.1
const H2_Z1 := 5.5
const WALL_T := 0.30
const CORNER_R := WALL_T * 0.5 ## exterior + interior fillet radius = half wall width
const PART_R := WALL_T * 0.5
const PRINT := Color(0.58, 0.42, 0.32) # lavacrete — shell + partitions same print
const HAB_SPACING_X := 30.0 ## Center-to-center spacing for aligned H1 (-30), H2 (0), H3 (+30)
const TUNNEL_R_IN := 1.32 ## Circular brick tunnel inner radius (2.34 m headroom, 1.68 m flat floor)
const TUNNEL_R_OUT := 1.50
const TUNNEL_Y_C := -1.66
const TUNNEL_DOOR_W := 1.00
const TUNNEL_DOOR_H := 2.10
const SPINE_FLOOR_COL := Color(0.38, 0.37, 0.36)

## All H2-class print walls union into one CSG per hab so the player sees no seams
var _print_csg: CSGCombiner3D = null
var _print_csgs: Array[CSGCombiner3D] = []
var _print_mat: Material = null
var _roof_print_mat: Material = null
var _tunnel_brick_mat: Material = null
var _floor_mats: Dictionary = {}
var _std_mats: Dictionary = {}
var _emissive_mats: Dictionary = {}
var _cove_keys: Dictionary = {}
var _bullnose_keys: Dictionary = {}
var _stair_bounces: Array[Dictionary] = []

func _ready() -> void:
	print("SiteBuilder: building blockout…")
	_build_ground()
	_build_hab_instance("H1", -HAB_SPACING_X, false, true)
	_build_hab_instance("H2 PLAYER", 0.0, true, true)
	_build_hab_instance("H3", HAB_SPACING_X, true, false)
	var ox := H2_X1 + WALL_T # outer E/W shell offset from hab center (11.30 m)
	_build_tunnel(-HAB_SPACING_X + ox, -ox, "Tunnel_H1_H2", "← H1  ·  TUNNEL  ·  H2 →")
	_build_tunnel(ox, HAB_SPACING_X - ox, "Tunnel_H2_H3", "← H2  ·  TUNNEL  ·  H3 →")
	_build_hud_hint()
	_mount_npc_morning_test()
	_sanity_log()
	print("SiteBuilder: done. children=", get_child_count())
	call_deferred("_bake_static_shell")

func _build_hab_instance(hab_name: String, offset_x: float, has_west_tunnel: bool, has_east_tunnel: bool) -> void:
	var hab_root := Node3D.new()
	hab_root.name = hab_name.replace(" ", "_")
	hab_root.position = Vector3(offset_x, 0.0, 0.0)
	add_child(hab_root)
	_cove_keys.clear()
	_bullnose_keys.clear()
	_print_csg = null
	_build_hab_shell(hab_root, hab_name, Vector3(24, 3.5, 11.5))
	var living_root := _build_h2_living(hab_root)
	_build_h2_roof(hab_root)
	var basement_root := _build_h2_basement(hab_root, has_west_tunnel, has_east_tunnel)
	_trim_csg_to_roof()
	_cut_csg_tunnel_portals(has_west_tunnel, has_east_tunnel)
	if _print_csg != null:
		_print_csgs.append(_print_csg)
	var stair_root := _build_stair_stack(hab_root)
	_build_interior_lights(hab_root)
	_batch_static_boxes(living_root)
	_batch_static_boxes(basement_root)
	_batch_static_boxes(stair_root)
	var shell_root := hab_root.get_node_or_null("ShellProps") as Node3D
	if shell_root != null:
		_batch_static_boxes(shell_root)

func _mat(color: Color, rough: float = 0.9) -> StandardMaterial3D:
	var key := "%d_%d_%d_%d_%d" % [
		roundi(color.r * 255.0),
		roundi(color.g * 255.0),
		roundi(color.b * 255.0),
		roundi(color.a * 255.0),
		roundi(rough * 100.0),
	]
	if _std_mats.has(key):
		return _std_mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	if color.a < 0.99:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_std_mats[key] = m
	return m

func _ensure_tunnel_brick_mat() -> Material:
	if _tunnel_brick_mat == null:
		var sm := ShaderMaterial.new()
		sm.shader = TunnelBrickShader
		sm.set_shader_parameter("y_center", TUNNEL_Y_C)
		sm.set_shader_parameter("z_center", 0.0)
		sm.set_shader_parameter("tunnel_radius", TUNNEL_R_IN)
		_tunnel_brick_mat = sm
	return _tunnel_brick_mat

func _ensure_print_mat() -> Material:
	if _print_mat == null:
		var sm := ShaderMaterial.new()
		sm.shader = LavacreteShader
		sm.set_shader_parameter("roof_mode", 0)
		_print_mat = sm
	return _print_mat

func _ensure_roof_print_mat() -> Material:
	if _roof_print_mat == null:
		var sm := ShaderMaterial.new()
		sm.shader = LavacreteShader
		sm.set_shader_parameter("roof_mode", 1)
		# Slightly lighter warm lavacrete so vaulted ceiling reflects localized cabin light gracefully
		sm.set_shader_parameter("base_color", Color(0.62, 0.46, 0.36))
		sm.set_shader_parameter("dust_color", Color(0.50, 0.35, 0.27))
		sm.set_shader_parameter("groove_color", Color(0.34, 0.23, 0.18))
		sm.set_shader_parameter("bead_depth", 0.46)
		_roof_print_mat = sm
	return _roof_print_mat

func _ensure_floor_mat(color: Color, style: int) -> Material:
	var key := "%d_%d_%d_%d" % [style, roundi(color.r * 255.0), roundi(color.g * 255.0), roundi(color.b * 255.0)]
	if _floor_mats.has(key):
		return _floor_mats[key]
	var sm := ShaderMaterial.new()
	sm.shader = HabFloorShader
	sm.set_shader_parameter("floor_style", style)
	sm.set_shader_parameter("base_color", color)
	if style == 0:
		# CHAPEA raised-access UFAD modular concrete tiles (60 cm)
		sm.set_shader_parameter("grout_color", color.darkened(0.56))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.011)
		sm.set_shader_parameter("roughness_base", 0.68)
		sm.set_shader_parameter("tile_variation", 0.075)
		sm.set_shader_parameter("bevel_strength", 0.22)
	elif style == 1:
		# Wet-room ceramic/slate tiles (30 cm) for hygiene pods
		sm.set_shader_parameter("grout_color", Color(0.28, 0.30, 0.33))
		sm.set_shader_parameter("tile_size", 0.30)
		sm.set_shader_parameter("seam_width", 0.008)
		sm.set_shader_parameter("roughness_base", 0.50)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.18)
	elif style == 3:
		# Cheap ISRU inter-floor deck: precast basalt-fiber-reinforced concrete floor planks
		# topped with a smooth sealed mineral screed (ribbed precast basalt soffit underneath)
		sm.set_shader_parameter("floor_style", 3)
		sm.set_shader_parameter("grout_color", color.darkened(0.50))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.009)
		sm.set_shader_parameter("roughness_base", 0.64)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.18)
	elif style == 4:
		# Crew berths: pressed plant-fiber / cork-composite acoustic mats (cheap agronomy byproduct)
		sm.set_shader_parameter("floor_style", 4)
		sm.set_shader_parameter("grout_color", color.darkened(0.42))
		sm.set_shader_parameter("tile_size", 0.60)
		sm.set_shader_parameter("seam_width", 0.007)
		sm.set_shader_parameter("roughness_base", 0.86)
		sm.set_shader_parameter("tile_variation", 0.05)
		sm.set_shader_parameter("bevel_strength", 0.12)
	else:
		# Industrial sealed basalt-concrete / cleanroom epoxy deck (basement)
		sm.set_shader_parameter("grout_color", color.darkened(0.54))
		sm.set_shader_parameter("tile_size", 1.10)
		sm.set_shader_parameter("seam_width", 0.010)
		sm.set_shader_parameter("roughness_base", 0.54)
		sm.set_shader_parameter("tile_variation", 0.055)
		sm.set_shader_parameter("bevel_strength", 0.16)
	_floor_mats[key] = sm
	return sm

func _csg_box(size: Vector3, pos: Vector3, rot_y: float = 0.0) -> void:
	if _print_csg == null:
		return
	var b := CSGBox3D.new()
	b.size = size
	b.position = pos
	b.rotation.y = rot_y
	b.material = _ensure_print_mat()
	_print_csg.add_child(b)

func _csg_cove(
	ix: float, iz: float, y0: float, h: float, dir_x: float, dir_z: float, r: float = PART_R
) -> void:
	## ADD (R×R square − quarter-cylinder) into a reentrant corner.
	## Anchor flange embeds 0.01 m inside the walls so CSG never leaves a coplanar seam.
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var key := "%d_%d_%d_%d_%d_%d" % [
		roundi(ix * 100.0),
		roundi(iz * 100.0),
		roundi(y0 * 100.0),
		roundi(h * 100.0),
		int(signf(dir_x)),
		int(signf(dir_z)),
	]
	if _cove_keys.has(key):
		return
	_cove_keys[key] = true
	var mat := _ensure_print_mat()
	var eps := 0.01
	var nest := CSGCombiner3D.new()
	nest.operation = CSGShape3D.OPERATION_UNION
	var box := CSGBox3D.new()
	box.size = Vector3(r + eps, h, r + eps)
	box.position = Vector3(
		ix + dir_x * (r - eps) * 0.5,
		y0 + h * 0.5,
		iz + dir_z * (r - eps) * 0.5
	)
	box.material = mat
	nest.add_child(box)
	var cyl := CSGCylinder3D.new()
	cyl.operation = CSGShape3D.OPERATION_SUBTRACTION
	cyl.radius = r
	cyl.height = h + 0.04
	cyl.sides = 24
	cyl.position = Vector3(ix + dir_x * r, y0 + h * 0.5, iz + dir_z * r)
	cyl.material = mat
	nest.add_child(cyl)
	_print_csg.add_child(nest)

func _csg_bullnose(cx: float, cz: float, y0: float, h: float, r: float = PART_R) -> void:
	## Convex free end / outer L — flush with wall faces when walls end at (cx, cz) and r = WALL_T/2
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var key := "%d_%d_%d_%d" % [
		roundi(cx * 100.0),
		roundi(cz * 100.0),
		roundi(y0 * 100.0),
		roundi(h * 100.0),
	]
	if _bullnose_keys.has(key):
		return
	_bullnose_keys[key] = true
	var c := CSGCylinder3D.new()
	c.radius = r
	c.height = h
	c.sides = 24
	c.position = Vector3(cx, y0 + h * 0.5, cz)
	c.material = _ensure_print_mat()
	_print_csg.add_child(c)

func _fillet_room_corners(
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	part_x0: bool,
	part_x1: bool,
	part_z0: bool,
	part_z1: bool
) -> void:
	## Inside coves only. No outer bullnose here — that grooved T far-faces (divots).
	## T both-sides → _csg_t_into_*; free ends → _csg_bullnose at jambs; shell outers → bullnose.
	var t2 := WALL_T * 0.5
	var ix0 := (x0 + t2) if part_x0 else x0
	var ix1 := (x1 - t2) if part_x1 else x1
	var iz0 := (z0 + t2) if part_z0 else z0
	var iz1 := (z1 - t2) if part_z1 else z1
	_csg_cove(ix0, iz0, y0, h, 1.0, 1.0)
	_csg_cove(ix1, iz0, y0, h, -1.0, 1.0)
	_csg_cove(ix0, iz1, y0, h, 1.0, -1.0)
	_csg_cove(ix1, iz1, y0, h, -1.0, -1.0)

func _csg_t_into_z(stem_x: float, cross_z: float, y0: float, h: float, stem_from_minus_z: bool) -> void:
	## Stem centerline X=stem_x butts into crossbar centerline z=cross_z.
	## BOTH reentrants get □−¼cyl coves on the stem side; far face of crossbar stays flat.
	var t2 := WALL_T * 0.5
	# Inner tip = intersection of crossbar face (toward stem) and stem side faces
	var iz := (cross_z - t2) if stem_from_minus_z else (cross_z + t2)
	var dir_z := -1.0 if stem_from_minus_z else 1.0
	_csg_cove(stem_x - t2, iz, y0, h, -1.0, dir_z)
	_csg_cove(stem_x + t2, iz, y0, h, 1.0, dir_z)

func _csg_t_into_x(stem_z: float, cross_x: float, y0: float, h: float, stem_from_minus_x: bool) -> void:
	## Stem centerline Z=stem_z butts into crossbar centerline x=cross_x. BOTH reentrants.
	var t2 := WALL_T * 0.5
	var ix := (cross_x - t2) if stem_from_minus_x else (cross_x + t2)
	var dir_x := -1.0 if stem_from_minus_x else 1.0
	_csg_cove(ix, stem_z - t2, y0, h, dir_x, -1.0)
	_csg_cove(ix, stem_z + t2, y0, h, dir_x, 1.0)

func _csg_outer_l(cx: float, cz: float, y0: float, h: float) -> void:
	## Free outer L / hallway mouth — convex bullnose at wall-centerline junction.
	_csg_bullnose(cx, cz, y0, h)

func _box(
	size: Vector3,
	color: Color,
	pos: Vector3,
	parent: Node3D = self,
	alpha: float = 1.0,
	collide: bool = true
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	var c := color
	c.a = alpha
	mi.material_override = _mat(c)
	mi.position = pos
	parent.add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		col.shape = shape
		body.add_child(col)
		mi.add_child(body)
	return mi

func _prop_box(
	size: Vector3,
	color: Color,
	pos: Vector3,
	parent: Node3D,
	rough: float = 0.78,
	collide: bool = false,
	shadow: bool = true,
	rot_y: float = 0.0
) -> MeshInstance3D:
	## Static furniture / architectural detail box using pooled materials (auto-batched per hab)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _mat(color, rough)
	mi.position = pos
	if absf(rot_y) > 0.0001:
		mi.rotation.y = rot_y
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		col.shape = shape
		body.add_child(col)
		mi.add_child(body)
	return mi

func _emissive_box(
	size: Vector3,
	albedo: Color,
	emission: Color,
	energy: float,
	pos: Vector3,
	parent: Node3D,
	rot_y: float = 0.0
) -> MeshInstance3D:
	## Non-shadow-casting glowing indicator strip or display screen (pooled materials for static batching)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var key := "%d_%d_%d_%d_%d_%d_%d" % [
		roundi(albedo.r * 255.0),
		roundi(albedo.g * 255.0),
		roundi(albedo.b * 255.0),
		roundi(emission.r * 255.0),
		roundi(emission.g * 255.0),
		roundi(emission.b * 255.0),
		roundi(energy * 100.0)
	]
	if not _emissive_mats.has(key):
		var m := StandardMaterial3D.new()
		m.albedo_color = albedo
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = energy
		m.roughness = 0.22
		_emissive_mats[key] = m
	mi.material_override = _emissive_mats[key]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mi.position = pos
	if absf(rot_y) > 0.0001:
		mi.rotation.y = rot_y
	parent.add_child(mi)
	return mi

func _label(text: String, pos: Vector3, parent: Node3D = self, size_px: int = 48) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = size_px
	l.modulate = LABEL_COLOR
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = pos
	l.outline_modulate = Color(0, 0, 0, 0.85)
	l.outline_size = 8
	parent.add_child(l)
	return l

func _build_ground() -> void:
	# Cut all 3 aligned hab footprints (H1=-30, H2=0, H3=+30) past exterior shell faces so Mars grade
	# never overlaps any basement wall, while keeping solid overburden ground above both tunnels.
	var half_x := H2_X1 + WALL_T + 0.02 # 11.32 m
	var gz0 := H2_Z0 - WALL_T - 0.02 # -5.42 m
	var gz1 := H2_Z1 + WALL_T + 0.02 # +5.82 m
	var world_x0 := -85.0
	var world_x1 := 85.0
	var world_z0 := -45.0
	var world_z1 := 45.0
	# Grade top at -0.02, bottom at -0.14 (clears buried circular tunnel outer crown at -0.16!)
	var ground_h := 0.12
	var ground_yc := -0.08
	var g_root := Node3D.new()
	g_root.name = "MarsGround"
	add_child(g_root)
	# Full-width south & north aprons
	_box(Vector3(world_x1 - world_x0, ground_h, gz0 - world_z0), MARS, Vector3((world_x0 + world_x1) * 0.5, ground_yc, (world_z0 + gz0) * 0.5), g_root)
	_box(Vector3(world_x1 - world_x0, ground_h, world_z1 - gz1), MARS, Vector3((world_x0 + world_x1) * 0.5, ground_yc, (gz1 + world_z1) * 0.5), g_root)
	# Mid-band strips flanking H1, H2, H3 (and spanning over the H1-H2 and H2-H3 buried tunnels)
	var mid_zc := (gz0 + gz1) * 0.5
	var mid_dz := gz1 - gz0
	var x_strips := [
		[world_x0, -HAB_SPACING_X - half_x],
		[-HAB_SPACING_X + half_x, -half_x],
		[half_x, HAB_SPACING_X - half_x],
		[HAB_SPACING_X + half_x, world_x1],
	]
	for s: Array in x_strips:
		var sx0: float = float(s[0])
		var sx1: float = float(s[1])
		_box(Vector3(sx1 - sx0, ground_h, mid_dz), MARS, Vector3((sx0 + sx1) * 0.5, ground_yc, mid_zc), g_root)
	_batch_static_boxes(g_root)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, 20, 0)
	sun.light_energy = 1.3
	sun.light_indirect_energy = 0.0
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 120.0
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.5
	sun.light_bake_mode = Light3D.BAKE_DISABLED
	add_child(sun)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.68, 0.44, 0.25)
	# Zero ambient & zero background sky reflections: 100% pitch black inside when all switches are OFF
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.0, 0.0, 0.0)
	e.ambient_light_energy = 0.0
	e.ambient_light_sky_contribution = 0.0
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	e.ssao_enabled = true
	e.ssao_radius = 0.65
	e.ssao_intensity = 1.10
	e.ssao_power = 1.6
	# Real-time Screen-Space Indirect Lighting (SSIL): genuine warm wall/floor bounce with ZERO
	# bleed through solid walls, floors, ceilings, or closed doors
	e.ssil_enabled = true
	e.ssil_radius = 4.5
	e.ssil_intensity = 1.45
	e.ssil_sharpness = 0.98
	e.ssil_normal_rejection = 1.0
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 1.12
	e.glow_enabled = true
	e.glow_intensity = 0.25
	e.glow_bloom = 0.08
	e.glow_hdr_threshold = 1.15
	env.environment = e
	add_child(env)

func _build_hab_shell(hab_root: Node3D, hab_name: String, living_size: Vector3) -> void:
	var root := Node3D.new()
	root.name = "ShellProps"
	hab_root.add_child(root)
	# Continuous printed shell: rounded corners, no segment gaps. Spans basement→living→vault.
	var wall_y0 := BASEMENT_Y - 0.10
	var wall_h := (LIVING_Y + LIVING_WALL_H + ROOF_WALL_EXTRA_H) - wall_y0
	_print_csg = CSGCombiner3D.new()
	_print_csg.name = "PrintShellCSG"
	_print_csg.use_collision = true
	_print_csg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	hab_root.add_child(_print_csg)
	_printed_shell(root, H2_X0, H2_X1, H2_Z0, H2_Z1, wall_y0, wall_h, PRINT, 3.6, true)
	_regolith_berm(root, living_size.x, living_size.z)
	_airlock_node(root, living_size.z * 0.5)
	_box(Vector3(living_size.x + 2.5, 0.22, living_size.z + 2.5), CONCRETE_DARK, Vector3(0, -2.8, 0), root)
	_label(hab_name, Vector3(0, 5.1, 0), root, 48)

func _printed_shell(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	color: Color,
	airlock_gap: float,
	use_csg: bool
) -> void:
	## Continuous print loop. Walls end at exact corner centerlines (wx/wz) so
	## r = WALL_T/2 bullnoses cap outer corners flush (zero step-out, zero V-gap).
	var t := WALL_T
	var r := minf(CORNER_R, minf(x1 - x0, z1 - z0) * 0.2)
	var wx0 := x0 - t * 0.5
	var wx1 := x1 + t * 0.5
	var wz0 := z0 - t * 0.5
	var wz1 := z1 + t * 0.5
	var yc := y0 + h * 0.5
	var span_x := wx1 - wx0
	var span_z := wz1 - wz0
	var gap_half := airlock_gap * 0.5
	if use_csg and _print_csg != null:
		# West, East, South: exact centerline-to-centerline spans
		_csg_box(Vector3(t, h, span_z), Vector3(wx0, yc, (wz0 + wz1) * 0.5))
		_csg_box(Vector3(t, h, span_z), Vector3(wx1, yc, (wz0 + wz1) * 0.5))
		_csg_box(Vector3(span_x, h, t), Vector3((wx0 + wx1) * 0.5, yc, wz0))
		# North wall: printed continuously floor-to-vault just like interior walls, with a clean
		# rough opening cut on the ground floor for the beefy bolted-in prefab airlock cassette.
		_csg_box(Vector3(span_x, h, t), Vector3((wx0 + wx1) * 0.5, yc, wz1))
		if airlock_gap > 0.0:
			var air_ftop := LIVING_Y + FLOOR_T * 0.5
			var air_h := 2.26
			var cut_air := CSGBox3D.new()
			cut_air.operation = CSGShape3D.OPERATION_SUBTRACTION
			cut_air.size = Vector3(1.64, air_h, t + 0.16)
			cut_air.position = Vector3(0.0, air_ftop + air_h * 0.5, wz1)
			cut_air.material = _ensure_print_mat()
			_print_csg.add_child(cut_air)
		# Exterior L_OUT corners: bullnose at exact centerline intersections
		_csg_bullnose(wx0, wz0, y0, h, r)
		_csg_bullnose(wx1, wz0, y0, h, r)
		_csg_bullnose(wx1, wz1, y0, h, r)
		_csg_bullnose(wx0, wz1, y0, h, r)
		# Inner shell L_IN corners: ADD cove (□ − ¼cyl)
		_csg_cove(x0, z0, y0, h, 1.0, 1.0, r)
		_csg_cove(x1, z0, y0, h, -1.0, 1.0, r)
		_csg_cove(x0, z1, y0, h, 1.0, -1.0, r)
		_csg_cove(x1, z1, y0, h, -1.0, -1.0, r)
	else:
		_box(Vector3(t, h, span_z + t), color, Vector3(wx0, yc, (wz0 + wz1) * 0.5), parent)
		_box(Vector3(t, h, span_z + t), color, Vector3(wx1, yc, (wz0 + wz1) * 0.5), parent)
		_box(Vector3(span_x + t, h, t), color, Vector3((wx0 + wx1) * 0.5, yc, wz0), parent)
		if -gap_half > wx0:
			_box(
				Vector3((-gap_half) - wx0, h, t),
				color,
				Vector3((wx0 + (-gap_half)) * 0.5, yc, wz1),
				parent
			)
		if wx1 > gap_half:
			_box(
				Vector3(wx1 - gap_half, h, t),
				color,
				Vector3((gap_half + wx1) * 0.5, yc, wz1),
				parent
			)
	# Background habs keep simple visual beads; H2 uses real normal-mapped lavacrete shader
	if not use_csg:
		var bead_h := 0.09
		var n_beads := int(h / bead_h)
		for bi in range(n_beads):
			var ly := y0 + bead_h * (float(bi) + 0.5)
			var stripe := color.lightened(0.05 if (bi % 2) == 0 else 0.0)
			var bz := (z1 - z0) - 2.0 * r
			_box(Vector3(0.05, bead_h * 0.7, bz), stripe, Vector3(wx0 - t * 0.5 - 0.02, ly, (z0 + z1) * 0.5), parent, 1.0, false)
			_box(Vector3(0.05, bead_h * 0.7, bz), stripe, Vector3(wx1 + t * 0.5 + 0.02, ly, (z0 + z1) * 0.5), parent, 1.0, false)
	var glass := Color(0.45, 0.62, 0.75)
	for wz in [-2.5, 0.0, 2.5]:
		if wz > z0 + r and wz < z1 - r:
			_box(Vector3(0.05, 0.85, 1.4), glass, Vector3(wx0 - t * 0.5 - 0.02, (LIVING_Y + 1.45 if use_csg else y0 + 1.45), wz), parent, 0.55, false)
			_box(Vector3(0.05, 0.85, 1.4), glass, Vector3(wx1 + t * 0.5 + 0.02, (LIVING_Y + 1.45 if use_csg else y0 + 1.45), wz), parent, 0.55, false)

func _shell_corner_csg(cx: float, cz: float, yc: float, h: float, r: float, t: float, a0: float, a1: float) -> void:
	var segs := 8
	for i in range(segs):
		var u0 := lerpf(a0, a1, float(i) / float(segs))
		var u1 := lerpf(a0, a1, float(i + 1) / float(segs))
		var um := (u0 + u1) * 0.5
		_csg_box(
			Vector3(t, h, absf(u1 - u0) * r * 1.15),
			Vector3(cx + cos(um) * r, yc, cz + sin(um) * r),
			-um + PI * 0.5
		)

func _shell_corner_mesh(
	parent: Node3D, cx: float, cz: float, yc: float, h: float, r: float, t: float, a0: float, a1: float, color: Color
) -> void:
	var segs := 8
	for i in range(segs):
		var u0 := lerpf(a0, a1, float(i) / float(segs))
		var u1 := lerpf(a0, a1, float(i + 1) / float(segs))
		var um := (u0 + u1) * 0.5
		var leaf := _box(
			Vector3(t, h, absf(u1 - u0) * r * 1.15),
			color,
			Vector3(cx + cos(um) * r, yc, cz + sin(um) * r),
			parent
		)
		leaf.rotation.y = -um + PI * 0.5

func _regolith_berm(parent: Node3D, w: float, d: float) -> void:
	## Exterior ring only — never a slab through the interior (that blocked upstairs).
	var thick := 2.4
	var h1 := 0.55
	var h2 := 0.95
	# ±Z skirts
	_box(Vector3(w + thick * 2.0, h1, thick), MARS.darkened(0.05), Vector3(0, h1 * 0.35, d * 0.5 + thick * 0.45), parent)
	_box(Vector3(w + thick * 2.0, h1, thick), MARS.darkened(0.05), Vector3(0, h1 * 0.35, -d * 0.5 - thick * 0.45), parent)
	# ±X skirts
	_box(Vector3(thick, h1, d + thick), MARS.darkened(0.08), Vector3(w * 0.5 + thick * 0.45, h1 * 0.35, 0), parent)
	_box(Vector3(thick, h1, d + thick), MARS.darkened(0.08), Vector3(-w * 0.5 - thick * 0.45, h1 * 0.35, 0), parent)
	# Outer corner piles (outside the footprint)
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			_box(
				Vector3(2.6, h2, 2.6),
				MARS.darkened(0.18),
				Vector3(sx * (w * 0.5 + 1.1), h2 * 0.4, sz * (d * 0.5 + 1.1)),
				parent
			)

func _airlock_node(parent: Node3D, half_depth: float) -> void:
	## Exterior pressurized EVA airlock vestibule module docked to the prefab north bulkhead
	var z := half_depth + 0.15
	_prop_box(Vector3(2.85, 2.66, 1.35), CONCRETE_DARK, Vector3(0, 1.33, z + 0.42), parent, 0.78, true, true)
	var r := 1.48
	for i in range(6):
		var ang := float(i) * TAU / 6.0
		var px := cos(ang) * r * 0.84
		var pz := z + 1.55 + sin(ang) * r * 0.35
		_prop_box(Vector3(1.10, 2.40, 0.22), STEEL, Vector3(px, 1.24, pz), parent, 0.48, true, true, -ang)
	_prop_box(Vector3(2.1, 0.18, 2.1), STEEL, Vector3(0, 2.52, z + 1.55), parent, 0.48, false, true)
	_door_marker(parent, Vector3(0, 1.15, z + 0.08), 1.36, 2.10, "HATCH")
	_label("AIRLOCK", Vector3(0, 3.25, z + 1.4), parent, 32)

func _door_marker(
	parent: Node3D,
	pos: Vector3,
	width: float,
	height: float,
	kind: String,
	face_axis: String = "z"
) -> void:
	## Static exterior hatch marker (used for exterior airlock node)
	var col := DOOR if kind == "SLIDE" else STEEL
	var leaf_size := Vector3(width, height, 0.08) if face_axis == "z" else Vector3(0.08, height, width)
	_box(leaf_size, col, pos, parent)
	_label(kind, pos + Vector3(0, height * 0.52, 0.2), parent, 26)

func _add_prefab_door(
	parent: Node3D,
	center_xz: Vector2,
	floor_top: float,
	open_w: float,
	open_h: float,
	kind: String,
	face_axis: String = "z",
	slide_sign: float = 1.0
) -> void:
	## Sleek unified prefabbed door cassette inserted into the printed wall opening:
	## low-profile moulding wraps both jambs + top on both wall faces; leaf seals flush when closed
	## and retracts completely inside the 0.30 m wall pocket along slide_sign when open.
	var door_root := Node3D.new()
	door_root.name = "PrefabDoor_%s" % kind
	door_root.position = Vector3(center_xz.x, floor_top, center_xz.y)
	door_root.rotation.y = 0.0 if face_axis == "z" else -PI * 0.5
	parent.add_child(door_root)

	var jamb_t := 0.035
	var clear_w := open_w - 2.0 * jamb_t
	var head_t := 0.055
	var clear_h := open_h - head_t
	var trim_over := 0.055 # sleek overlap onto flat printed wall face
	var jamb_u_w := jamb_t + trim_over # 0.09 m total side moulding width
	var jamb_u_off := clear_w * 0.5 + jamb_u_w * 0.5
	var total_w := clear_w + 2.0 * jamb_u_w
	var trim_proud := 0.018
	var head_outer_h := head_t + 0.03
	var frame_col := Color(0.26, 0.28, 0.31) if kind == "SLIDE" else Color(0.22, 0.24, 0.27)
	var accent_col := Color(0.16, 0.18, 0.20)
	var leaf_col := DOOR if kind == "SLIDE" else STEEL.lightened(0.06)

	# Sleek outer casing/moulding on both wall faces (left & right jambs)
	for side: float in [-1.0, 1.0]:
		for face: float in [-1.0, 1.0]:
			_box(
				Vector3(jamb_u_w, open_h + 0.03, trim_proud),
				frame_col,
				Vector3(side * jamb_u_off, (open_h + 0.03) * 0.5, face * (WALL_T * 0.5 + trim_proud * 0.5)),
				door_root,
				1.0,
				false
			)

	# Unified top header moulding + track beam capping both side casings
	var head_mi := _box(
		Vector3(total_w, head_outer_h, WALL_T + trim_proud * 2.0),
		frame_col,
		Vector3(0.0, clear_h + head_outer_h * 0.5, 0.0),
		door_root,
		1.0,
		true
	)
	head_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	# Dark recessed top track rail under header soffit
	_box(
		Vector3(clear_w + 0.04, 0.018, 0.072),
		accent_col,
		Vector3(0.0, clear_h + 0.004, 0.0),
		door_root,
		1.0,
		false
	)

	# Strike-side inner jamb liner (solid) + gasket receiver
	var strike_dir := -slide_sign
	var strike_mi := _box(
		Vector3(jamb_t, clear_h, WALL_T + 0.006),
		frame_col.darkened(0.08),
		Vector3(strike_dir * (clear_w * 0.5 + jamb_t * 0.5), clear_h * 0.5, 0.0),
		door_root,
		1.0,
		true
	)
	strike_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	_box(
		Vector3(0.012, clear_h, 0.068),
		accent_col,
		Vector3(strike_dir * (clear_w * 0.5 + 0.003), clear_h * 0.5, 0.0),
		door_root,
		1.0,
		false
	)

	# Pocket-side split inner jamb cheeks flanking the 0.072 m door pocket slot
	var slot_half := 0.036
	var cheek_d := (WALL_T + 0.006) * 0.5 - slot_half
	for face: float in [-1.0, 1.0]:
		var cz := face * (slot_half + cheek_d * 0.5)
		var cheek_mi := _box(
			Vector3(jamb_t, clear_h, cheek_d),
			frame_col.darkened(0.08),
			Vector3(slide_sign * (clear_w * 0.5 + jamb_t * 0.5), clear_h * 0.5, cz),
			door_root,
			1.0,
			true
		)
		cheek_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED

	# Brushed steel floor threshold plate
	_box(
		Vector3(clear_w + 0.02, 0.012, WALL_T + 0.024),
		STEEL.lightened(0.1),
		Vector3(0.0, 0.006, 0.0),
		door_root,
		1.0,
		false
	)

	# Sliding door leaf: wider than clear_w by 0.045 m so it seals flush into both jamb channels when closed
	var leaf_w := clear_w + 0.045
	var leaf_h := clear_h + 0.02
	var leaf_t := 0.050
	var door: Node3D = SlideDoorScript.new()
	door.name = "SlideDoor"
	door.position = Vector3(0.0, clear_h * 0.5 + 0.005, 0.0)
	door_root.add_child(door)
	var leaf := _box(Vector3(leaf_w, leaf_h, leaf_t), leaf_col, Vector3.ZERO, door, 1.0, true)
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	leaf.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	# Recessed vertical pull handles on both sides of the leaf near the strike edge
	for face: float in [-1.0, 1.0]:
		_box(
			Vector3(0.028, 0.34, 0.016),
			accent_col,
			Vector3(strike_dir * (clear_w * 0.5 - 0.08), -0.04, face * (leaf_t * 0.5 + 0.008)),
			leaf,
			1.0,
			false
		)
	if kind == "HATCH":
		_box(Vector3(leaf_w - 0.06, 0.07, leaf_t + 0.008), Color(0.82, 0.65, 0.22), Vector3(0.0, 0.05, 0.0), leaf, 1.0, false)
		_label("HATCH", Vector3(0.0, clear_h + head_outer_h + 0.12, WALL_T * 0.5 + 0.05), door_root, 24)
	door.call("setup", leaf, Vector3(slide_sign, 0.0, 0.0), clear_w + 0.015)

func _draw_tunnel_rect(parent: Node3D, wall_x: float, inward_sign: float, base_y: float, width: float, height: float, title: String) -> void:
	## Flat non-colliding rectangle drawn on the basement end wall to mark future tunnel opening
	var x_face := wall_x + inward_sign * 0.015
	var x_frame := wall_x + inward_sign * 0.025
	var cy := base_y + height * 0.5
	var border := 0.055
	var frame_col := Color(0.88, 0.72, 0.28)
	_box(Vector3(0.01, height, width), Color(0.22, 0.24, 0.28), Vector3(x_face, cy, 0.0), parent, 0.55, false)
	# Top & bottom horizontal bars
	_box(Vector3(0.02, border, width), frame_col, Vector3(x_frame, base_y + height - border * 0.5, 0.0), parent, 1.0, false)
	_box(Vector3(0.02, border, width), frame_col, Vector3(x_frame, base_y + border * 0.5, 0.0), parent, 1.0, false)
	# Left & right vertical bars
	_box(Vector3(0.02, height, border), frame_col, Vector3(x_frame, cy, -width * 0.5 + border * 0.5), parent, 1.0, false)
	_box(Vector3(0.02, height, border), frame_col, Vector3(x_frame, cy, width * 0.5 - border * 0.5), parent, 1.0, false)
	_label(title, Vector3(wall_x + inward_sign * 0.12, cy, 0.0), parent, 26)

func _wall_x(parent: Node3D, x: float, z0: float, z1: float, y0: float, h: float) -> void:
	## Interior partition — unions into print CSG (corners filleted separately)
	if absf(z1 - z0) < 0.05:
		return
	var zc := (z0 + z1) * 0.5
	var size := Vector3(WALL_T, h, absf(z1 - z0))
	var pos := Vector3(x, y0 + h * 0.5, zc)
	if _print_csg != null:
		_csg_box(size, pos)
	else:
		_box(size, PRINT.darkened(0.04), pos, parent)

func _wall_z(parent: Node3D, z: float, x0: float, x1: float, y0: float, h: float) -> void:
	if absf(x1 - x0) < 0.05:
		return
	var xc := (x0 + x1) * 0.5
	var size := Vector3(absf(x1 - x0), h, WALL_T)
	var pos := Vector3(xc, y0 + h * 0.5, z)
	if _print_csg != null:
		_csg_box(size, pos)
	else:
		_box(size, PRINT.darkened(0.04), pos, parent)

func _floor(parent: Node3D, x0: float, x1: float, z0: float, z1: float, y: float, color: Color, style: int = 0) -> void:
	var is_living := absf(y - LIVING_Y) < 0.01
	var slab_t := LIVING_FLOOR_T if is_living else FLOOR_T
	var yc := (LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T * 0.5) if is_living else y
	var mi := _box(
		Vector3(absf(x1 - x0), slab_t, absf(z1 - z0)),
		color,
		Vector3((x0 + x1) * 0.5, yc, (z0 + z1) * 0.5),
		parent
	)
	mi.material_override = _ensure_floor_mat(color, style)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED

func _stair_dims() -> Dictionary:
	## West–East stair: centered in common near private/common line; descends west (−X) → east (+X)
	var living_top := LIVING_Y + FLOOR_T * 0.5
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	var drop := living_top - basement_top
	var steps := int(ceili(drop / STAIR_RISE))
	var rise := drop / float(steps)
	var run := STAIR_RUN
	var run_len := float(steps) * run
	var start_x := -run_len * 0.5 ## top west (−X); spans ≈ −2.24…+2.24
	var end_x := start_x + run_len
	return {
		"living_top": living_top,
		"basement_top": basement_top,
		"drop": drop,
		"steps": steps,
		"rise": rise,
		"run": run,
		"start_x": start_x,
		"end_x": end_x,
		"z": STAIR_Z,
		"width": STAIR_WIDTH,
	}

func _build_h2_living(hab_root: Node3D) -> Node3D:
	var root := Node3D.new()
	root.name = "H2_Living"
	root.add_to_group("review_living")
	hab_root.add_child(root)
	var y0 := LIVING_Y
	var h := LIVING_WALL_H
	var wall_h := LIVING_WALL_H + ROOF_WALL_EXTRA_H
	var sd: Dictionary = _stair_dims()
	var well_x0: float = sd.start_x
	var well_x1: float = sd.end_x + 0.15
	var well_z0: float = STAIR_Z - sd.width * 0.5 - 0.1
	var well_z1: float = STAIR_Z + sd.width * 0.5 + 0.1

	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	const BERTH_DIV_Z := -2.475 # exact midpoint between SHELL_S (-5.10) and B2_N inner face (+0.15) -> 2.475 m clear each
	# Berth doors shifted identically toward north of each equalized berth (0.25 m from north wall)
	const B1_DOOR_Z := -3.375
	const B2_DOOR_Z := -0.60
	# Hygiene door slightly north of center, centered in the middle low-privacy sink vestibule
	const HYG_DOOR_Z := -2.25
	var door_jamb := 0.5 # crisp rough opening for prefabbed door cassette
	var living_top := y0 + FLOOR_T * 0.5
	const LIVING_DOOR_H := 2.10
	var door_top_y := living_top + LIVING_DOOR_H
	var header_h := (y0 + wall_h) - door_top_y

	# Continuous walls extending seamlessly into the vaulted ceiling (trimmed by _trim_csg_to_roof)
	_wall_z(root, BERTH_DIV_Z, wx0, -4.6, y0, wall_h) # B1/B2 divider
	_wall_z(root, 0.3, wx0, -4.6, y0, wall_h) # B2 north
	_wall_x(root, -4.6, wz0, B1_DOOR_Z - door_jamb, y0, wall_h) # CORR_W south
	_wall_x(root, -4.6, B1_DOOR_Z - door_jamb, B1_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -4.6, B1_DOOR_Z + door_jamb, B2_DOOR_Z - door_jamb, y0, wall_h) # CORR_W mid (spans divider)
	_wall_x(root, -4.6, B2_DOOR_Z - door_jamb, B2_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -4.6, B2_DOOR_Z + door_jamb, 0.3, y0, wall_h) # CORR_W north

	_wall_z(root, BERTH_DIV_Z, 4.6, wx1, y0, wall_h) # B3/B4 divider
	_wall_z(root, 0.3, 4.6, wx1, y0, wall_h) # B4 north
	_wall_x(root, 4.6, wz0, B1_DOOR_Z - door_jamb, y0, wall_h) # CORR_E south
	_wall_x(root, 4.6, B1_DOOR_Z - door_jamb, B1_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 4.6, B1_DOOR_Z + door_jamb, B2_DOOR_Z - door_jamb, y0, wall_h) # CORR_E mid (spans divider)
	_wall_x(root, 4.6, B2_DOOR_Z - door_jamb, B2_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 4.6, B2_DOOR_Z + door_jamb, 0.3, y0, wall_h) # CORR_E north

	_wall_z(root, 0.3, -2.15, 2.15, y0, wall_h) # HYG_N continuous crossbar
	_wall_x(root, 0.0, wz0, 0.3, y0, wall_h) # shared wet wall
	_wall_x(root, -2.15, wz0, HYG_DOOR_Z - door_jamb, y0, wall_h) # HW_W south
	_wall_x(root, -2.15, HYG_DOOR_Z - door_jamb, HYG_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, -2.15, HYG_DOOR_Z + door_jamb, 0.3, y0, wall_h) # HW_W north
	_wall_x(root, 2.15, wz0, HYG_DOOR_Z - door_jamb, y0, wall_h) # HE_E south
	_wall_x(root, 2.15, HYG_DOOR_Z - door_jamb, HYG_DOOR_Z + door_jamb, door_top_y, header_h)
	_wall_x(root, 2.15, HYG_DOOR_Z + door_jamb, 0.3, y0, wall_h) # HE_E north

	# All 12 living T-junctions: BOTH reentrants coved full-height to ceiling, far face FLAT
	_csg_t_into_x(BERTH_DIV_Z, wx0, y0, wall_h, false) # T:SHELL_W|B1_B2_DIV
	_csg_t_into_x(0.3, wx0, y0, wall_h, false) # T:SHELL_W|B2_N (/B2 + /COMMON)
	_csg_t_into_x(BERTH_DIV_Z, -4.6, y0, wall_h, true) # T:CORR_W|B1_B2_DIV
	_csg_t_into_z(-4.6, wz0, y0, wall_h, false) # T:SHELL_S|CORR_W (/B1 + /HALL_W)
	_csg_t_into_z(-2.15, wz0, y0, wall_h, false) # T:SHELL_S|HW_W (/HALL_W + /HW)
	_csg_t_into_z(0.0, wz0, y0, wall_h, false) # T:SHELL_S|WET (/HW + /HE)
	_csg_t_into_z(0.0, 0.3, y0, wall_h, true) # T:HYG_N|WET (/HW + /HE; /COMMON flat)
	_csg_t_into_z(2.15, wz0, y0, wall_h, false) # T:SHELL_S|HE_E (/HE + /HALL_E)
	_csg_t_into_z(4.6, wz0, y0, wall_h, false) # T:SHELL_S|CORR_E (/HALL_E + /B3)
	_csg_t_into_x(BERTH_DIV_Z, 4.6, y0, wall_h, false) # T:CORR_E|B3_B4_DIV
	_csg_t_into_x(BERTH_DIV_Z, wx1, y0, wall_h, true) # T:SHELL_E|B3_B4_DIV
	_csg_t_into_x(0.3, wx1, y0, wall_h, true) # T:SHELL_E|B4_N (/B4 + /COMMON)

	# Hallway mouth L_OUT corners (walls end at exact centerlines → flush full-height bullnose)
	_csg_outer_l(-4.6, 0.3, y0, wall_h) # HALL_W.NW
	_csg_outer_l(-2.15, 0.3, y0, wall_h) # HALL_W.NE
	_csg_outer_l(2.15, 0.3, y0, wall_h) # HALL_E.NW
	_csg_outer_l(4.6, 0.3, y0, wall_h) # HALL_E.NE

	# Room interiors (floors, doors, inner coves, furnishings)
	_add_berth(root, -11.0, -4.6, -5.1, BERTH_DIV_Z, true, B1_DOOR_Z, "BERTH 1", y0, h)
	_add_berth(root, -11.0, -4.6, BERTH_DIV_Z, 0.3, true, B2_DOOR_Z, "BERTH 2", y0, h)
	_add_berth(root, 4.6, 11.0, -5.1, BERTH_DIV_Z, false, B1_DOOR_Z, "BERTH 3", y0, h)
	_add_berth(root, 4.6, 11.0, BERTH_DIV_Z, 0.3, false, B2_DOOR_Z, "BERTH 4", y0, h)
	_add_hygiene_pod(root, -2.15, 0.0, -5.1, 0.3, false, HYG_DOOR_Z, "HYGIENE W", y0, h)
	_add_hygiene_pod(root, 0.0, 2.15, -5.1, 0.3, true, HYG_DOOR_Z, "HYGIENE E", y0, h)
	_label("shared\nwet wall", Vector3(0, y0 + h - 0.15, -2.4), root, 22)
	_floor(root, -4.6, -2.15, -5.1, 0.3, y0, Color(0.53, 0.49, 0.45), 3)
	_floor(root, 2.15, 4.6, -5.1, 0.3, y0, Color(0.53, 0.49, 0.45), 3)

	# Common inter-floor structural deck (1.20 x 0.60 m basalt-fiber composite sandwich panels)
	var deck_col := Color(0.57, 0.53, 0.48)
	_floor(root, -11.0, 11.0, 0.3, well_z0, y0, deck_col, 3)
	_floor(root, -11.0, 11.0, well_z1, 4.8, y0, deck_col, 3)
	_floor(root, -11.0, -2.25, 4.8, H2_Z1, y0, deck_col, 3)
	_floor(root, 2.25, 11.0, 4.8, H2_Z1, y0, deck_col, 3)
	_floor(root, -11.0, well_x0, well_z0, well_z1, y0, deck_col, 3)
	_floor(root, well_x1, 11.0, well_z0, well_z1, y0, deck_col, 3)

	# Continuous double-sided internal subfloor light-seal embedded inside the 0.34 m slab
	# thickness (multi-voxel opaque core for VoxelGI + shadows; only stairwell open)
	var living_slab_yc := LIVING_Y + FLOOR_T * 0.5 - LIVING_FLOOR_T * 0.5
	var seal_x0 := H2_X0 - WALL_T * 0.6
	var seal_x1 := H2_X1 + WALL_T * 0.6
	var seal_z0 := H2_Z0 - WALL_T * 0.6
	var seal_z1 := H2_Z1 + WALL_T * 0.6
	var seal_mat := StandardMaterial3D.new()
	seal_mat.albedo_color = Color(0.12, 0.12, 0.12)
	seal_mat.roughness = 1.0
	seal_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for rect: Array in [
		[seal_x0, seal_x1, seal_z0, well_z0 + 0.02],
		[seal_x0, seal_x1, well_z1 - 0.02, seal_z1],
		[seal_x0, well_x0 + 0.02, well_z0 - 0.04, well_z1 + 0.04],
		[well_x1 - 0.02, seal_x1, well_z0 - 0.04, well_z1 + 0.04],
	]:
		var s_mi := MeshInstance3D.new()
		var s_bm := BoxMesh.new()
		s_bm.size = Vector3(float(rect[1]) - float(rect[0]), 0.24, float(rect[3]) - float(rect[2]))
		s_mi.mesh = s_bm
		s_mi.material_override = seal_mat
		s_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		s_mi.position = Vector3((float(rect[0]) + float(rect[1])) * 0.5, living_slab_yc, (float(rect[2]) + float(rect[3])) * 0.5)
		root.add_child(s_mi)

	# Engineered inter-floor structural support (cheap ISRU + scavenged descent-stage steel):
	# painted rolled-steel stairwell edge collar + scavenged lander-steel ceiling girders
	var beam_col := Color(0.36, 0.37, 0.38)
	var rim_t := 0.05
	_box(Vector3(well_x1 - well_x0 + rim_t * 2.0, LIVING_FLOOR_T + 0.01, rim_t), beam_col, Vector3((well_x0 + well_x1) * 0.5, living_slab_yc, well_z0 + rim_t * 0.5), root, 1.0, false)
	_box(Vector3(well_x1 - well_x0 + rim_t * 2.0, LIVING_FLOOR_T + 0.01, rim_t), beam_col, Vector3((well_x0 + well_x1) * 0.5, living_slab_yc, well_z1 - rim_t * 0.5), root, 1.0, false)
	_box(Vector3(rim_t, LIVING_FLOOR_T + 0.01, well_z1 - well_z0), beam_col, Vector3(well_x0 + rim_t * 0.5, living_slab_yc, (well_z0 + well_z1) * 0.5), root, 1.0, false)
	_box(Vector3(rim_t, LIVING_FLOOR_T + 0.01, well_z1 - well_z0), beam_col, Vector3(well_x1 - rim_t * 0.5, living_slab_yc, (well_z0 + well_z1) * 0.5), root, 1.0, false)
	# Scavenged steel girders spanning across basement ceiling (under BASEMENT_CEIL_Y = -0.15)
	var girder_y := BASEMENT_CEIL_Y - 0.045
	for gx: float in [-5.575, 0.0, 5.575]:
		if absf(gx) < 0.1:
			_box(Vector3(0.14, 0.09, well_z0 - H2_Z0), beam_col, Vector3(gx, girder_y, (H2_Z0 + well_z0) * 0.5), root, 1.0, false)
			_box(Vector3(0.14, 0.09, H2_Z1 - well_z1), beam_col, Vector3(gx, girder_y, (well_z1 + H2_Z1) * 0.5), root, 1.0, false)
		else:
			_box(Vector3(0.14, 0.09, H2_Z1 - H2_Z0), beam_col, Vector3(gx, girder_y, (H2_Z0 + H2_Z1) * 0.5), root, 1.0, false)
	# Continuous E-W steel header beam along z=2.35 carrying open Storage bay onto 2 printed columns
	_box(Vector3(H2_X1 - (-2.4), 0.11, 0.15), beam_col, Vector3((H2_X1 - 2.4) * 0.5, girder_y - 0.01, 2.35), root, 1.0, false)
	_box(Vector3(11.15, 0.09, 0.12), beam_col, Vector3(0.0, girder_y, well_z1 + 0.06), root, 1.0, false)

	var ftop := y0 + FLOOR_T * 0.5
	_build_lounge_props(root, ftop)
	_build_teleops_props(root, ftop)
	_build_kitchen_props(root, ftop)
	_build_dining_props(root, ftop)
	_label("STAIR ↓", Vector3((sd.start_x + sd.end_x) * 0.5, y0 + 0.55, STAIR_Z), root, 22)

	# Airlock entryway dark floor pad (trimmed to match beefy prefab cassette)
	_floor(root, -2.25, 2.25, 4.8, H2_Z1, y0, Color(0.32, 0.33, 0.35), 3)
	_build_airlock_interior(root, ftop)
	return root

func _build_lounge_props(root: Node3D, ftop: float) -> void:
	## Crew Lounge / Rec: woven rug, modular L-sectional sofa, coffee table, north wall telemetry/media display
	var frame_col := Color(0.24, 0.25, 0.28)
	var sofa_fabric := Color(0.38, 0.35, 0.32)
	var sofa_cushion := Color(0.45, 0.41, 0.37)
	var pillow_a := Color(0.66, 0.38, 0.26)
	var pillow_b := Color(0.34, 0.44, 0.48)
	var wood_comp := Color(0.50, 0.41, 0.33)

	# Woven area rug with recessed border
	_prop_box(Vector3(3.90, 0.014, 2.35), Color(0.30, 0.27, 0.25), Vector3(-7.45, ftop + 0.007, 3.85), root, 0.96, false, false)
	_prop_box(Vector3(3.60, 0.017, 2.05), Color(0.37, 0.33, 0.30), Vector3(-7.45, ftop + 0.009, 3.85), root, 0.96, false, false)

	# North-facing modular sofa section (z = 4.60, x = -8.75..-5.85, facing south toward coffee table)
	var ns_x := -7.30
	var ns_z := 4.65
	_prop_box(Vector3(2.85, 0.14, 0.84), frame_col, Vector3(ns_x, ftop + 0.18, ns_z), root, 0.45, true, true)
	for lx: float in [-8.60, -6.00]:
		for lz: float in [4.30, 5.00]:
			_prop_box(Vector3(0.05, 0.12, 0.05), frame_col, Vector3(lx, ftop + 0.06, lz), root, 0.42, false, false)
	# 3 segmented seat cushions + 3 angled back cushions + outer armrests
	for ci in range(3):
		var cx := -8.22 + float(ci) * 0.92
		_prop_box(Vector3(0.88, 0.16, 0.74), sofa_cushion, Vector3(cx, ftop + 0.33, ns_z - 0.03), root, 0.92, false, true)
		_prop_box(Vector3(0.86, 0.42, 0.18), sofa_fabric, Vector3(cx, ftop + 0.58, ns_z + 0.30), root, 0.94, false, true)
	_prop_box(Vector3(2.85, 0.46, 0.10), frame_col.lightened(0.06), Vector3(ns_x, ftop + 0.50, ns_z + 0.40), root, 0.55, true, true)
	_prop_box(Vector3(0.14, 0.40, 0.84), sofa_fabric, Vector3(-5.88, ftop + 0.42, ns_z), root, 0.90, true, true)

	# West return chaise section (x = -9.15, z = 3.15..4.95, facing east)
	var ws_x := -9.15
	var ws_z := 4.00
	_prop_box(Vector3(0.86, 0.14, 2.10), frame_col, Vector3(ws_x, ftop + 0.18, ws_z), root, 0.45, true, true)
	for lz: float in [3.05, 4.95]:
		for lx: float in [-9.50, -8.80]:
			_prop_box(Vector3(0.05, 0.12, 0.05), frame_col, Vector3(lx, ftop + 0.06, lz), root, 0.42, false, false)
	for ci in range(2):
		var cz := 3.48 + float(ci) * 1.02
		_prop_box(Vector3(0.76, 0.16, 0.98), sofa_cushion, Vector3(ws_x + 0.03, ftop + 0.33, cz), root, 0.92, false, true)
		_prop_box(Vector3(0.18, 0.42, 0.96), sofa_fabric, Vector3(ws_x - 0.30, ftop + 0.58, cz), root, 0.94, false, true)
	_prop_box(Vector3(0.10, 0.46, 2.10), frame_col.lightened(0.06), Vector3(ws_x - 0.40, ftop + 0.50, ws_z), root, 0.55, true, true)
	_prop_box(Vector3(0.86, 0.40, 0.14), sofa_fabric, Vector3(ws_x, ftop + 0.42, 2.96), root, 0.90, true, true)
	# Accent throw pillows
	_prop_box(Vector3(0.32, 0.28, 0.11), pillow_a, Vector3(-6.18, ftop + 0.50, 4.76), root, 0.94, false, false, 0.25)
	_prop_box(Vector3(0.11, 0.28, 0.32), pillow_b, Vector3(-9.26, ftop + 0.50, 3.25), root, 0.94, false, false, -0.22)

	# Modern metal-and-composite coffee table (1.50 x 0.78 m, height 0.42 m)
	var ct_x := -7.25
	var ct_z := 3.45
	_prop_box(Vector3(1.50, 0.045, 0.78), wood_comp, Vector3(ct_x, ftop + 0.40, ct_z), root, 0.58, true, true)
	_prop_box(Vector3(1.34, 0.028, 0.62), frame_col.lightened(0.08), Vector3(ct_x, ftop + 0.18, ct_z), root, 0.48, false, true)
	for lx: float in [ct_x - 0.68, ct_x + 0.68]:
		for lz: float in [ct_z - 0.33, ct_z + 0.33]:
			_prop_box(Vector3(0.04, 0.38, 0.04), frame_col, Vector3(lx, ftop + 0.19, lz), root, 0.40, false, false)
	# Small crew datapad & mug on coffee table
	_prop_box(Vector3(0.24, 0.014, 0.17), Color(0.18, 0.20, 0.23), Vector3(ct_x - 0.32, ftop + 0.43, ct_z + 0.08), root, 0.30, false, false, 0.18)
	_emissive_box(Vector3(0.20, 0.004, 0.13), Color(0.14, 0.30, 0.40), Color(0.16, 0.42, 0.56), 0.7, Vector3(ct_x - 0.32, ftop + 0.439, ct_z + 0.08), root, 0.18)
	_prop_box(Vector3(0.075, 0.095, 0.075), Color(0.76, 0.74, 0.70), Vector3(ct_x + 0.35, ftop + 0.47, ct_z - 0.10), root, 0.40, false, false)

	# Crew media & habitat telemetry display mounted on the north face of the teleops partition (facing north toward the sofa!)
	var tv_x := -7.35
	var tv_z := 2.46
	_prop_box(Vector3(1.68, 0.94, 0.045), Color(0.14, 0.15, 0.17), Vector3(tv_x, ftop + 1.48, tv_z), root, 0.38, false, true)
	_emissive_box(Vector3(1.58, 0.84, 0.012), Color(0.12, 0.22, 0.28), Color(0.14, 0.32, 0.42), 0.65, Vector3(tv_x, ftop + 1.48, tv_z + 0.025), root)
	for brx: float in [tv_x - 0.50, tv_x + 0.50]:
		_prop_box(Vector3(0.05, 0.34, 0.05), frame_col, Vector3(brx, ftop + 1.24, 2.41), root, 0.40, false, false)
	_label("LOUNGE / REC", Vector3(-7.3, ftop + 2.25, 3.6), root, 28)

func _build_teleops_props(root: Node3D, ftop: float) -> void:
	## Teleops corner: framed acoustic privacy screen, dual-bay rover console desk, triple monitors, flight sticks, swivel chair
	var frame_col := Color(0.25, 0.27, 0.30)
	var panel_col := Color(0.36, 0.38, 0.41)
	var desk_top_col := Color(0.32, 0.34, 0.37)

	# Framed acoustic half-partition bounding teleops corner (north edge z=2.38, east edge x=-6.25)
	var ph := 1.24
	# North run (x = -10.95..-6.25)
	_prop_box(Vector3(4.65, ph - 0.08, 0.065), panel_col, Vector3(-8.60, ftop + ph * 0.5, 2.38), root, 0.88, true, true)
	_prop_box(Vector3(4.72, 0.05, 0.095), frame_col, Vector3(-8.60, ftop + ph, 2.38), root, 0.45, false, false)
	_prop_box(Vector3(4.72, 0.06, 0.085), frame_col, Vector3(-8.60, ftop + 0.03, 2.38), root, 0.45, false, false)
	for px: float in [-10.90, -8.60, -6.25]:
		_prop_box(Vector3(0.06, ph + 0.02, 0.095), frame_col, Vector3(px, ftop + ph * 0.5, 2.38), root, 0.42, false, false)
	# East short return (z = 1.15..2.38 at x = -6.25, leaving entry gap at south z = 0.45..1.15)
	_prop_box(Vector3(0.065, ph - 0.08, 1.22), panel_col, Vector3(-6.25, ftop + ph * 0.5, 1.77), root, 0.88, true, true)
	_prop_box(Vector3(0.095, 0.05, 1.26), frame_col, Vector3(-6.25, ftop + ph, 1.77), root, 0.45, false, false)
	_prop_box(Vector3(0.095, ph + 0.02, 0.06), frame_col, Vector3(-6.25, ftop + ph * 0.5, 1.16), root, 0.42, false, false)

	# Rover Teleops Workstation Desk (x = -10.55..-8.05, z = 1.62..2.32, facing north into monitors)
	var dx := -9.30
	var dz := 1.94
	var dh := 0.76
	_prop_box(Vector3(2.45, 0.045, 0.74), desk_top_col, Vector3(dx, ftop + dh, dz), root, 0.52, true, true)
	# Steel C-frame desk legs + modesty/cable tray
	for lx: float in [dx - 1.12, dx + 1.12]:
		_prop_box(Vector3(0.055, dh, 0.06), frame_col, Vector3(lx, ftop + dh * 0.5, dz + 0.24), root, 0.42, false, true)
		_prop_box(Vector3(0.055, 0.05, 0.66), frame_col, Vector3(lx, ftop + 0.025, dz), root, 0.42, false, false)
		_prop_box(Vector3(0.055, 0.05, 0.66), frame_col, Vector3(lx, ftop + dh - 0.04, dz), root, 0.42, false, false)
	_prop_box(Vector3(2.20, 0.24, 0.04), frame_col.lightened(0.05), Vector3(dx, ftop + dh - 0.16, dz + 0.26), root, 0.50, false, false)
	# Under-desk equipment pedestal (rover comms tower)
	_prop_box(Vector3(0.38, 0.54, 0.56), Color(0.20, 0.22, 0.25), Vector3(dx - 0.90, ftop + 0.30, dz + 0.04), root, 0.45, false, true)
	_emissive_box(Vector3(0.08, 0.012, 0.01), Color(0.25, 0.90, 0.55), Color(0.20, 0.85, 0.48), 1.4, Vector3(dx - 0.90, ftop + 0.48, dz - 0.245), root)

	# Triple-monitor curved teleops telemetry array (center + angled left/right wings)
	var mon_y := ftop + dh + 0.36
	var mon_defs := [
		[Vector3(dx, mon_y, dz + 0.22), 0.0, Color(0.14, 0.45, 0.58)],
		[Vector3(dx - 0.72, mon_y, dz + 0.14), 0.26, Color(0.55, 0.32, 0.18)],
		[Vector3(dx + 0.72, mon_y, dz + 0.14), -0.26, Color(0.18, 0.48, 0.38)],
	]
	for md: Array in mon_defs:
		var mp: Vector3 = md[0]
		var myaw: float = float(md[1])
		var mcol: Color = md[2]
		_prop_box(Vector3(0.66, 0.40, 0.032), Color(0.15, 0.16, 0.18), mp, root, 0.36, false, true, myaw)
		var fwd := Vector3(-sin(myaw), 0.0, -cos(myaw))
		_emissive_box(Vector3(0.61, 0.35, 0.008), mcol.darkened(0.35), mcol, 0.85, mp + fwd * 0.018, root, myaw)
		# Stand column
		_prop_box(Vector3(0.045, 0.26, 0.045), frame_col, Vector3(mp.x, ftop + dh + 0.13, mp.z + 0.04), root, 0.40, false, false)

	# Keyboard + dual rover flight-stick / HOTAS controllers
	_prop_box(Vector3(0.42, 0.022, 0.15), Color(0.18, 0.19, 0.21), Vector3(dx, ftop + dh + 0.032, dz - 0.14), root, 0.50, false, false)
	for sx: float in [dx - 0.42, dx + 0.42]:
		_prop_box(Vector3(0.14, 0.04, 0.16), Color(0.20, 0.21, 0.24), Vector3(sx, ftop + dh + 0.04, dz - 0.12), root, 0.48, false, false)
		_prop_box(Vector3(0.035, 0.16, 0.035), Color(0.15, 0.16, 0.18), Vector3(sx, ftop + dh + 0.13, dz - 0.12), root, 0.40, false, false)

	# Operator swivel task chair (at dx, z = 1.25 facing north toward monitors)
	_build_task_chair(root, Vector3(dx, ftop, 1.22), 0.0)
	_label("TELEOPS", Vector3(-8.8, ftop + 1.85, 1.85), root, 26)

func _build_task_chair(root: Node3D, base_pos: Vector3, yaw: float) -> void:
	## Realistic compact aerospace swivel task chair with casters, chrome piston, lumbar & headrest pads
	var metal := Color(0.24, 0.26, 0.29)
	var chrome := Color(0.66, 0.69, 0.72)
	var mesh_col := Color(0.30, 0.32, 0.36)
	var x := base_pos.x
	var y := base_pos.y
	var z := base_pos.z
	# 5-star base spokes with caster wheels + chrome-sleeved pneumatic cylinder
	for i in range(5):
		var a := yaw + float(i) * TAU / 5.0
		_prop_box(Vector3(0.034, 0.032, 0.27), metal, Vector3(x + sin(a) * 0.13, y + 0.062, z + cos(a) * 0.13), root, 0.40, false, false, a)
		_prop_box(Vector3(0.036, 0.044, 0.044), Color(0.14, 0.15, 0.16), Vector3(x + sin(a) * 0.25, y + 0.024, z + cos(a) * 0.25), root, 0.55, false, false, a)
	_prop_box(Vector3(0.056, 0.24, 0.056), metal, Vector3(x, y + 0.18, z), root, 0.38, false, false)
	_prop_box(Vector3(0.034, 0.18, 0.034), chrome, Vector3(x, y + 0.35, z), root, 0.24, false, false)
	# Seat mechanism pan + contoured cushion + spine support + backrest + lumbar + headrest + armrests
	var back_dir := Vector3(sin(yaw), 0.0, cos(yaw))
	var right_dir := Vector3(cos(yaw), 0.0, -sin(yaw))
	_prop_box(Vector3(0.34, 0.04, 0.34), metal.darkened(0.10), Vector3(x, y + 0.42, z), root, 0.42, false, false, yaw)
	_prop_box(Vector3(0.46, 0.065, 0.45), mesh_col, Vector3(x, y + 0.47, z), root, 0.85, true, true, yaw)
	_prop_box(Vector3(0.055, 0.36, 0.035), metal, Vector3(x, y + 0.64, z) - back_dir * 0.235, root, 0.38, false, false, yaw)
	_prop_box(Vector3(0.44, 0.46, 0.048), mesh_col.darkened(0.06), Vector3(x, y + 0.76, z) - back_dir * 0.21, root, 0.86, false, true, yaw)
	_prop_box(Vector3(0.38, 0.12, 0.032), mesh_col.lightened(0.06), Vector3(x, y + 0.64, z) - back_dir * 0.182, root, 0.88, false, false, yaw)
	_prop_box(Vector3(0.28, 0.11, 0.042), mesh_col.lightened(0.04), Vector3(x, y + 1.04, z) - back_dir * 0.20, root, 0.86, false, false, yaw)
	for s: float in [-1.0, 1.0]:
		var arm_p := Vector3(x, y + 0.64, z) + right_dir * (s * 0.24)
		_prop_box(Vector3(0.036, 0.18, 0.036), metal, Vector3(arm_p.x, y + 0.55, arm_p.z), root, 0.40, false, false, yaw)
		_prop_box(Vector3(0.054, 0.028, 0.28), metal.darkened(0.14), arm_p, root, 0.62, false, false, yaw)

func _build_kitchen_props(root: Node3D, ftop: float) -> void:
	## Crew Galley: segmented base cabinets, composite countertop, recessed sink + gooseneck faucet,
	## flush induction cooktop, overhead latched lockers, range hood, and tall Mars fridge/rehydrator
	var cab_body := Color(0.34, 0.36, 0.39)
	var cab_door := Color(0.42, 0.44, 0.47)
	var counter_col := Color(0.60, 0.58, 0.55)
	var handle_col := Color(0.70, 0.72, 0.75)
	var steel_ap := Color(0.48, 0.51, 0.54)

	# Base cabinetry along east wall (x = 10.32..10.98, z = 1.95..4.35)
	var cx := 10.65
	var cz := 3.15
	var clen := 2.40
	var ch := 0.90
	_prop_box(Vector3(0.58, 0.10, clen - 0.04), Color(0.18, 0.19, 0.21), Vector3(cx + 0.04, ftop + 0.05, cz), root, 0.60, false, false) # toe kick
	_prop_box(Vector3(0.64, ch - 0.14, clen), cab_body, Vector3(cx, ftop + 0.10 + (ch - 0.14) * 0.5, cz), root, 0.55, true, true)
	# Countertop + backsplash
	_prop_box(Vector3(0.68, 0.045, clen + 0.04), counter_col, Vector3(cx - 0.02, ftop + ch - 0.022, cz), root, 0.45, true, true)
	_prop_box(Vector3(0.025, 0.14, clen + 0.04), steel_ap, Vector3(10.97, ftop + ch + 0.07, cz), root, 0.38, false, false)
	# 4 lower cabinet doors / drawer stacks facing west (-X)
	for i in range(4):
		var dz := 2.25 + float(i) * 0.60
		_prop_box(Vector3(0.022, 0.18, 0.56), cab_door, Vector3(10.32, ftop + 0.74, dz), root, 0.52, false, false)
		_prop_box(Vector3(0.022, 0.50, 0.56), cab_door, Vector3(10.32, ftop + 0.37, dz), root, 0.52, false, false)
		_prop_box(Vector3(0.025, 0.02, 0.18), handle_col, Vector3(10.30, ftop + 0.76, dz), root, 0.30, false, false)
		_prop_box(Vector3(0.025, 0.02, 0.18), handle_col, Vector3(10.30, ftop + 0.56, dz), root, 0.30, false, false)

	# Recessed stainless galley sink + gooseneck faucet (z = 3.70)
	_prop_box(Vector3(0.42, 0.015, 0.54), Color(0.24, 0.26, 0.29), Vector3(10.62, ftop + ch + 0.004, 3.70), root, 0.32, false, false)
	_prop_box(Vector3(0.032, 0.28, 0.032), handle_col, Vector3(10.88, ftop + ch + 0.14, 3.70), root, 0.25, false, false)
	_prop_box(Vector3(0.18, 0.028, 0.028), handle_col, Vector3(10.80, ftop + ch + 0.27, 3.70), root, 0.25, false, false)
	_prop_box(Vector3(0.028, 0.06, 0.028), handle_col, Vector3(10.72, ftop + ch + 0.24, 3.70), root, 0.25, false, false)

	# Flush dual-zone black glass induction cooktop (z = 2.65)
	_prop_box(Vector3(0.50, 0.016, 0.62), Color(0.10, 0.11, 0.13), Vector3(10.60, ftop + ch + 0.006, 2.65), root, 0.18, false, false)
	_emissive_box(Vector3(0.14, 0.005, 0.14), Color(0.35, 0.14, 0.12), Color(0.65, 0.20, 0.14), 0.7, Vector3(10.60, ftop + ch + 0.015, 2.50), root)
	_emissive_box(Vector3(0.14, 0.005, 0.14), Color(0.35, 0.14, 0.12), Color(0.65, 0.20, 0.14), 0.7, Vector3(10.60, ftop + ch + 0.015, 2.80), root)

	# Upper latched overhead galley lockers + integrated stainless microwave/hood
	_prop_box(Vector3(0.38, 0.62, 1.56), cab_body, Vector3(10.79, ftop + 1.88, 3.55), root, 0.55, false, true)
	for i in range(3):
		var uz := 3.03 + float(i) * 0.52
		_prop_box(Vector3(0.022, 0.56, 0.48), cab_door, Vector3(10.59, ftop + 1.88, uz), root, 0.50, false, false)
		_prop_box(Vector3(0.022, 0.09, 0.022), handle_col, Vector3(10.57, ftop + 1.68, uz - 0.17), root, 0.30, false, false)
	# Compact overhead extractor / convection microwave over cooktop (z = 2.40)
	_prop_box(Vector3(0.42, 0.36, 0.68), steel_ap.darkened(0.08), Vector3(10.77, ftop + 1.75, 2.40), root, 0.40, false, true)
	_prop_box(Vector3(0.02, 0.22, 0.42), Color(0.12, 0.14, 0.17), Vector3(10.55, ftop + 1.76, 2.46), root, 0.20, false, false)
	_emissive_box(Vector3(0.01, 0.04, 0.10), Color(0.2, 0.7, 0.5), Color(0.2, 0.8, 0.55), 1.1, Vector3(10.548, ftop + 1.82, 2.16), root)

	# Tall stainless Mars Cold-Storage / Rehydrator Fridge-Freezer (z = 4.78)
	var fx := 10.60
	var fz := 4.78
	_prop_box(Vector3(0.72, 2.02, 0.74), steel_ap, Vector3(fx, ftop + 1.01, fz), root, 0.40, true, true)
	# Split upper fridge door + lower freezer drawer + recessed handles + hydration dispenser alcove
	_prop_box(Vector3(0.03, 1.24, 0.70), steel_ap.lightened(0.06), Vector3(fx - 0.37, ftop + 1.36, fz), root, 0.36, false, false)
	_prop_box(Vector3(0.03, 0.66, 0.70), steel_ap.lightened(0.04), Vector3(fx - 0.37, ftop + 0.36, fz), root, 0.36, false, false)
	_prop_box(Vector3(0.03, 0.55, 0.028), handle_col, Vector3(fx - 0.40, ftop + 1.18, fz - 0.28), root, 0.28, false, false)
	_prop_box(Vector3(0.03, 0.028, 0.48), handle_col, Vector3(fx - 0.40, ftop + 0.62, fz), root, 0.28, false, false)
	_prop_box(Vector3(0.04, 0.28, 0.18), Color(0.14, 0.16, 0.18), Vector3(fx - 0.37, ftop + 1.26, fz + 0.14), root, 0.35, false, false)
	_emissive_box(Vector3(0.01, 0.025, 0.12), Color(0.25, 0.72, 0.90), Color(0.22, 0.72, 0.95), 1.1, Vector3(fx - 0.39, ftop + 1.37, fz + 0.14), root)
	_label("GALLEY / KITCHEN", Vector3(9.8, ftop + 2.15, 3.4), root, 26)

func _build_dining_props(root: Node3D, ftop: float) -> void:
	## 4-to-6 seat crew dining table + 4 sleek steel-and-composite dining chairs
	var tx := 5.55
	var tz := 3.55
	var th := 0.76
	var top_col := Color(0.56, 0.48, 0.40)
	var leg_col := Color(0.22, 0.24, 0.27)
	var chair_seat := Color(0.40, 0.38, 0.36)

	# Beveled dining tabletop (2.20 x 0.96 m, realistic 4.5 cm thick) + dark steel trestle legs
	_prop_box(Vector3(2.20, 0.045, 0.96), top_col, Vector3(tx, ftop + th, tz), root, 0.56, true, true)
	_prop_box(Vector3(1.88, 0.055, 0.72), leg_col, Vector3(tx, ftop + th - 0.045, tz), root, 0.44, false, false) # apron
	for lx: float in [tx - 0.86, tx + 0.86]:
		for lz: float in [tz - 0.34, tz + 0.34]:
			_prop_box(Vector3(0.05, th - 0.04, 0.05), leg_col, Vector3(lx, ftop + (th - 0.04) * 0.5, lz), root, 0.40, false, true)
		_prop_box(Vector3(0.045, 0.045, 0.68), leg_col, Vector3(lx, ftop + 0.18, tz), root, 0.40, false, false)
	_prop_box(Vector3(1.72, 0.04, 0.045), leg_col, Vector3(tx, ftop + 0.18, tz), root, 0.40, false, false) # center stretcher
	# Small table centerpiece tray
	_prop_box(Vector3(0.46, 0.025, 0.24), Color(0.32, 0.34, 0.37), Vector3(tx, ftop + th + 0.035, tz), root, 0.45, false, false)

	# 4 realistic dining chairs (2 south facing north, 2 north facing south)
	var chairs := [
		[Vector3(tx - 0.55, ftop, tz - 0.62), 0.08],
		[Vector3(tx + 0.55, ftop, tz - 0.62), -0.06],
		[Vector3(tx - 0.55, ftop, tz + 0.62), PI - 0.07],
		[Vector3(tx + 0.55, ftop, tz + 0.62), PI + 0.09],
	]
	for ch_def: Array in chairs:
		var cp: Vector3 = ch_def[0]
		var yaw: float = float(ch_def[1])
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		_prop_box(Vector3(0.43, 0.045, 0.42), chair_seat, Vector3(cp.x, cp.y + 0.45, cp.z), root, 0.80, true, true, yaw)
		_prop_box(Vector3(0.42, 0.34, 0.038), chair_seat.darkened(0.05), Vector3(cp.x, cp.y + 0.72, cp.z) - fwd * 0.19, root, 0.82, false, true, yaw)
		for sx: float in [-0.18, 0.18]:
			for sz: float in [-0.17, 0.17]:
				var lp := Vector3(cp.x, cp.y + 0.22, cp.z) + right * sx + fwd * sz
				_prop_box(Vector3(0.03, 0.44, 0.03), leg_col, lp, root, 0.38, false, false, yaw)
			# Rear backrest uprights
			var up_p := Vector3(cp.x, cp.y + 0.64, cp.z) + right * sx - fwd * 0.19
			_prop_box(Vector3(0.03, 0.40, 0.03), leg_col, up_p, root, 0.38, false, false, yaw)
	_label("DINING", Vector3(tx, ftop + 1.45, tz), root, 26)

func _build_airlock_interior(root: Node3D, ftop: float) -> void:
	## Beefy bolted-in prefab EVA airlock pressure cassette inserted into the continuous printed
	## north wall (just like the interior prefab doors, scaled up into a heavy structural bulkhead)
	var frame_col := Color(0.24, 0.26, 0.29)
	var jamb_col := Color(0.18, 0.20, 0.23)
	var door_col := Color(0.43, 0.46, 0.50)
	var bolt_col := Color(0.58, 0.61, 0.65)
	var open_w := 1.64
	var open_h := 2.26
	var collar_w := 0.16 # beefy bolted perimeter flange on both wall faces
	var flange_d := 0.048
	var wall_in_z := H2_Z1
	var wall_out_z := H2_Z1 + WALL_T
	var wall_mid_z := H2_Z1 + WALL_T * 0.5

	# Deep full-depth through-wall titanium bulkhead jamb liner (left, right, header, heavy sill)
	var liner_d := WALL_T + flange_d * 2.0
	var liner_t := 0.12
	_prop_box(Vector3(liner_t, open_h, liner_d), jamb_col, Vector3(-open_w * 0.5 + liner_t * 0.5, ftop + open_h * 0.5, wall_mid_z), root, 0.42, true, true)
	_prop_box(Vector3(liner_t, open_h, liner_d), jamb_col, Vector3(open_w * 0.5 - liner_t * 0.5, ftop + open_h * 0.5, wall_mid_z), root, 0.42, true, true)
	_prop_box(Vector3(open_w, liner_t, liner_d), jamb_col, Vector3(0.0, ftop + open_h - liner_t * 0.5, wall_mid_z), root, 0.42, true, true)
	_prop_box(Vector3(open_w + collar_w * 2.0, 0.032, liner_d + 0.08), Color(0.36, 0.38, 0.41), Vector3(0.0, ftop + 0.016, wall_mid_z), root, 0.40, false, false)

	# Heavy bolted steel mounting flanges wrapping BOTH faces of the printed wall (prefab cassette!)
	for face_z: float in [wall_in_z - flange_d * 0.5, wall_out_z + flange_d * 0.5]:
		_prop_box(Vector3(collar_w, open_h + collar_w, flange_d), frame_col, Vector3(-open_w * 0.5 - collar_w * 0.5 + 0.02, ftop + (open_h + collar_w) * 0.5, face_z), root, 0.42, false, true)
		_prop_box(Vector3(collar_w, open_h + collar_w, flange_d), frame_col, Vector3(open_w * 0.5 + collar_w * 0.5 - 0.02, ftop + (open_h + collar_w) * 0.5, face_z), root, 0.42, false, true)
		_prop_box(Vector3(open_w + collar_w * 2.0, collar_w, flange_d), frame_col, Vector3(0.0, ftop + open_h + collar_w * 0.5 - 0.02, face_z), root, 0.42, false, true)

	# Anchor bolt heads along the interior mounting flange (visibly bolted into the printed wall)
	var bolt_z := wall_in_z - flange_d - 0.008
	for side: float in [-1.0, 1.0]:
		var bx := side * (open_w * 0.5 + collar_w * 0.5 - 0.02)
		for by_off: float in [0.24, 0.72, 1.20, 1.68, 2.16]:
			_prop_box(Vector3(0.032, 0.032, 0.018), bolt_col, Vector3(bx, ftop + by_off, bolt_z), root, 0.30, false, false)
	for bx_top: float in [-0.60, -0.20, 0.20, 0.60]:
		_prop_box(Vector3(0.032, 0.032, 0.018), bolt_col, Vector3(bx_top, ftop + open_h + collar_w * 0.5 - 0.02, bolt_z), root, 0.30, false, false)

	# Heavy utility pressure-hatch door leaf (keeps full 1.36 m utility width x 2.10 m height)
	var door_w := 1.36
	var door_h := 2.10
	var door_z := wall_mid_z - 0.04
	var door_leaf := _prop_box(Vector3(door_w, door_h, 0.14), door_col, Vector3(0.0, ftop + 0.032 + door_h * 0.5, door_z), root, 0.40, true, true)
	door_leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	# Pressure-door stiffener surround frame + lower hazard kickplate
	var leaf_in_z := door_z - 0.075
	_prop_box(Vector3(door_w - 0.12, 0.06, 0.022), frame_col, Vector3(0.0, ftop + 1.08, leaf_in_z), root, 0.42, false, false)
	_prop_box(Vector3(door_w - 0.08, 0.075, 0.018), Color(0.82, 0.65, 0.22), Vector3(0.0, ftop + 0.28, leaf_in_z), root, 0.52, false, false)
	# Armored double-pane viewport porthole window (recessed dark glass + brushed bezel)
	_prop_box(Vector3(0.50, 0.38, 0.028), frame_col.lightened(0.08), Vector3(0.0, ftop + 1.54, leaf_in_z), root, 0.35, false, false)
	_prop_box(Vector3(0.40, 0.28, 0.016), Color(0.09, 0.13, 0.18), Vector3(0.0, ftop + 1.54, leaf_in_z - 0.010), root, 0.12, false, false)
	# Heavy stainless cam-lock dogging handle + dual vertical latch rods
	_prop_box(Vector3(0.11, 0.26, 0.045), jamb_col, Vector3(0.48, ftop + 1.06, leaf_in_z - 0.018), root, 0.35, false, false)
	_prop_box(Vector3(0.032, 0.46, 0.032), bolt_col, Vector3(0.48, ftop + 1.06, leaf_in_z - 0.055), root, 0.25, false, false)
	_prop_box(Vector3(0.024, 1.72, 0.024), bolt_col.darkened(0.15), Vector3(0.56, ftop + 1.08, leaf_in_z - 0.016), root, 0.30, false, false)

	# Integrated green PRESSURIZED status indicator strip in the top steel flange header
	_emissive_box(Vector3(0.46, 0.038, 0.022), Color(0.35, 0.95, 0.55), Color(0.25, 0.92, 0.48), 1.6, Vector3(0.0, ftop + open_h + collar_w * 0.5 - 0.02, bolt_z - 0.004), root)

	# Trimmed, sleek wall-mounted airlock control console right beside the east flange
	var con_x := 1.16
	_prop_box(Vector3(0.28, 0.42, 0.055), jamb_col, Vector3(con_x, ftop + 1.38, wall_in_z - 0.028), root, 0.40, false, true)
	_emissive_box(Vector3(0.22, 0.16, 0.010), Color(0.16, 0.42, 0.30), Color(0.22, 0.80, 0.52), 1.1, Vector3(con_x, ftop + 1.46, wall_in_z - 0.058), root)
	_prop_box(Vector3(0.06, 0.05, 0.022), Color(0.24, 0.65, 0.36), Vector3(con_x - 0.06, ftop + 1.28, wall_in_z - 0.062), root, 0.45, false, false)
	_prop_box(Vector3(0.06, 0.05, 0.022), Color(0.75, 0.22, 0.18), Vector3(con_x + 0.06, ftop + 1.28, wall_in_z - 0.062), root, 0.45, false, false)

	# Low-profile recessed dust-trap grate boot mat directly in front of the airlock threshold
	_prop_box(Vector3(1.76, 0.018, 0.70), jamb_col, Vector3(0.0, ftop + 0.009, 5.06), root, 0.55, false, false)
	for gi in range(6):
		var gz := 4.78 + float(gi) * 0.11
		_prop_box(Vector3(1.64, 0.022, 0.045), Color(0.32, 0.34, 0.37), Vector3(0.0, ftop + 0.012, gz), root, 0.45, false, false)

	# Compact EVA boot bench (west of airlock) & slim wall-mounted suit-scrubber locker (east)
	_prop_box(Vector3(0.86, 0.045, 0.36), Color(0.46, 0.42, 0.38), Vector3(-1.55, ftop + 0.44, 5.26), root, 0.65, true, true)
	for bx: float in [-1.92, -1.18]:
		_prop_box(Vector3(0.04, 0.42, 0.32), frame_col, Vector3(bx, ftop + 0.21, 5.26), root, 0.42, false, false)
	_prop_box(Vector3(0.78, 0.025, 0.28), frame_col.lightened(0.08), Vector3(-1.55, ftop + 0.14, 5.26), root, 0.48, false, false) # boot rack shelf
	_prop_box(Vector3(0.52, 1.55, 0.32), frame_col.lightened(0.06), Vector3(1.72, ftop + 0.78, 5.32), root, 0.46, true, true)
	_prop_box(Vector3(0.46, 1.44, 0.02), door_col.darkened(0.06), Vector3(1.72, ftop + 0.78, 5.15), root, 0.44, false, false)
	_prop_box(Vector3(0.025, 0.22, 0.025), bolt_col, Vector3(1.54, ftop + 0.92, 5.13), root, 0.30, false, false)
	_label("AIRLOCK", Vector3(0.0, ftop + open_h + 0.30, 5.38), root, 22)

func _add_hygiene_pod(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	door_z: float,
	title: String,
	y0: float,
	h: float
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.45, 0.48, 0.51), 1)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var floor_top := y0 + FLOOR_T * 0.5
	var t2 := WALL_T * 0.5
	var door_x := x1 if door_on_plus_x else x0
	_add_prefab_door(parent, Vector2(door_x, door_z), floor_top, 1.0, 2.10, "SLIDE", "x", 1.0)
	_fillet_room_corners(x0, x1, z0, z1, y0, h + ROOF_WALL_EXTRA_H, true, true, part_z0, true)

	# 3-zone hygiene split: South = Shower (-5.1..-3.35), Center = Sink/Mirror (-3.35..-1.25), North = Toilet (-1.25..+0.15)
	const SHOWER_Z := -3.35
	const TOILET_Z := -1.25
	var wet_wall_x := (x0 + t2) if door_on_plus_x else (x1 - t2)
	var corr_wall_x := (x1 - t2) if door_on_plus_x else (x0 + t2)
	var to_corr := 1.0 if door_on_plus_x else -1.0
	var mid_x := (wet_wall_x + corr_wall_x) * 0.5

	_add_hygiene_stall_divider(parent, wet_wall_x, corr_wall_x, to_corr, SHOWER_Z, 1.0, floor_top, true)
	_add_hygiene_stall_divider(parent, wet_wall_x, corr_wall_x, to_corr, TOILET_Z, -1.0, floor_top, false)

	_label(title, Vector3(mid_x, y0 + h - 0.22, door_z), parent, 24)
	_label("SHOWER", Vector3(mid_x, y0 + h - 0.28, (z0 + SHOWER_Z) * 0.5), parent, 20)
	_label("TOILET", Vector3(mid_x, y0 + h - 0.28, (TOILET_Z + (z1 - t2)) * 0.5), parent, 20)

	# Center vanity along shared wet wall (x≈0): floating cabinet, basin, gooseneck faucet, framed mirror
	var chrome := Color(0.72, 0.75, 0.78)
	var van_cab := Color(0.34, 0.36, 0.39)
	var van_top := Color(0.62, 0.61, 0.58)
	var fix_x := wet_wall_x + to_corr * 0.25
	_prop_box(Vector3(0.46, 0.46, 1.12), van_cab, Vector3(fix_x, floor_top + 0.60, door_z), parent, 0.55, true, true)
	_prop_box(Vector3(0.50, 0.045, 1.18), van_top, Vector3(fix_x, floor_top + 0.85, door_z), parent, 0.42, true, true)
	_prop_box(Vector3(0.32, 0.018, 0.46), Color(0.22, 0.24, 0.27), Vector3(fix_x + to_corr * 0.02, floor_top + 0.875, door_z), parent, 0.30, false, false) # recessed basin
	# Gooseneck chrome faucet + mixer lever
	_prop_box(Vector3(0.03, 0.22, 0.03), chrome, Vector3(wet_wall_x + to_corr * 0.07, floor_top + 0.98, door_z), parent, 0.22, false, false)
	_prop_box(Vector3(0.15, 0.026, 0.026), chrome, Vector3(wet_wall_x + to_corr * 0.14, floor_top + 1.08, door_z), parent, 0.22, false, false)
	_prop_box(Vector3(0.025, 0.05, 0.025), chrome, Vector3(wet_wall_x + to_corr * 0.20, floor_top + 1.05, door_z), parent, 0.22, false, false)
	# Framed polished metal mirror + side towel bar
	_prop_box(Vector3(0.032, 0.78, 0.98), Color(0.22, 0.24, 0.27), Vector3(wet_wall_x + to_corr * 0.018, floor_top + 1.52, door_z), parent, 0.42, false, false)
	_prop_box(Vector3(0.018, 0.72, 0.92), Color(0.72, 0.77, 0.81), Vector3(wet_wall_x + to_corr * 0.034, floor_top + 1.52, door_z), parent, 0.14, false, false)
	_prop_box(Vector3(0.045, 0.025, 0.44), chrome, Vector3(wet_wall_x + to_corr * 0.06, floor_top + 0.96, door_z - 0.74), parent, 0.25, false, false)

	# South enclosed shower fixtures (plumbed off shared wet wall): stainless shower column, rain arm, caddy, slotted drain
	_prop_box(Vector3(0.065, 1.72, 0.16), Color(0.55, 0.58, 0.62), Vector3(wet_wall_x + to_corr * 0.038, floor_top + 1.12, -4.25), parent, 0.34, false, false)
	_prop_box(Vector3(0.055, 0.055, 0.055), chrome, Vector3(wet_wall_x + to_corr * 0.09, floor_top + 1.10, -4.25), parent, 0.22, false, false) # mixer dial
	_prop_box(Vector3(0.34, 0.028, 0.028), chrome, Vector3(wet_wall_x + to_corr * 0.20, floor_top + 1.98, -4.25), parent, 0.22, false, false) # overhead arm
	_prop_box(Vector3(0.18, 0.024, 0.18), chrome, Vector3(wet_wall_x + to_corr * 0.34, floor_top + 1.95, -4.25), parent, 0.24, false, false) # rain mist head
	_prop_box(Vector3(0.14, 0.025, 0.34), van_cab.lightened(0.08), Vector3(wet_wall_x + to_corr * 0.08, floor_top + 1.18, -3.72), parent, 0.48, false, false) # soap caddy
	_prop_box(Vector3(0.46, 0.012, 0.46), Color(0.28, 0.30, 0.34), Vector3(mid_x, floor_top + 0.006, -4.25), parent, 0.42, false, false)
	for di in range(4):
		_prop_box(Vector3(0.38, 0.015, 0.03), chrome.darkened(0.2), Vector3(mid_x, floor_top + 0.009, -4.40 + float(di) * 0.10), parent, 0.34, false, false)

	# North enclosed toilet cubicle fixtures: aerospace vacuum toilet, rear tank/flush console, L-grab bar, dispenser
	var toi_base := Color(0.68, 0.69, 0.70)
	_prop_box(Vector3(0.22, 0.82, 0.42), van_cab, Vector3(wet_wall_x + to_corr * 0.12, floor_top + 0.41, -0.55), parent, 0.48, true, true) # vacuum housing
	_prop_box(Vector3(0.03, 0.08, 0.14), chrome, Vector3(wet_wall_x + to_corr * 0.23, floor_top + 0.74, -0.55), parent, 0.25, false, false) # flush switch
	_prop_box(Vector3(0.36, 0.34, 0.34), toi_base.darkened(0.06), Vector3(wet_wall_x + to_corr * 0.38, floor_top + 0.17, -0.55), parent, 0.40, true, true) # pedestal
	_prop_box(Vector3(0.44, 0.075, 0.40), toi_base, Vector3(wet_wall_x + to_corr * 0.40, floor_top + 0.38, -0.55), parent, 0.35, false, true) # rim
	_prop_box(Vector3(0.40, 0.035, 0.36), toi_base.lightened(0.05), Vector3(wet_wall_x + to_corr * 0.39, floor_top + 0.435, -0.55), parent, 0.38, false, false) # closed lid
	_prop_box(Vector3(0.038, 0.038, 0.68), chrome, Vector3(wet_wall_x + to_corr * 0.06, floor_top + 0.84, -0.55), parent, 0.24, false, false) # grab bar
	_prop_box(Vector3(0.11, 0.14, 0.14), van_cab.lightened(0.10), Vector3(wet_wall_x + to_corr * 0.06, floor_top + 0.66, -0.14), parent, 0.50, false, false) # dispenser

func _add_hygiene_stall_divider(
	parent: Node3D,
	wet_wall_x: float,
	corr_wall_x: float,
	to_corr: float,
	div_z: float,
	vest_dir: float,
	floor_top: float,
	has_curb: bool
) -> void:
	## Thin, zero-shader-cost Mars interior stall divider:
	## recycled lander-aluminum fixed bulkhead rigidly embedded into the wet wall +
	## exposed overhead steel rail with a face-mounted opaque ribbed-HDPE sliding door.
	var span_x := absf(corr_wall_x - wet_wall_x) # 1.85 m
	var div_h := 2.26 # stops shy of ceiling for shared HVAC airflow
	var wing_w := 0.94
	var panel_t := 0.044
	var alu_col := Color(0.62, 0.65, 0.68) # brushed recycled lander aluminum
	var rail_col := Color(0.24, 0.26, 0.29) # raw steel channel/track
	var hdpe_col := Color(0.76, 0.77, 0.74) # opaque matte recycled HDPE polymer

	# Rigid recycled-aluminum fixed panel embedded 3 cm into wet wall
	var embed := 0.03
	var wing_cx := wet_wall_x + to_corr * (wing_w - embed) * 0.5
	_box(Vector3(wing_w + embed, div_h, panel_t), alu_col, Vector3(wing_cx, floor_top + div_h * 0.5, div_z), parent, 1.0, true)
	# Heavy wall-anchor cleat clamping panel into lavacrete wet wall
	_box(Vector3(0.055, div_h + 0.02, panel_t + 0.04), rail_col, Vector3(wet_wall_x + to_corr * 0.025, floor_top + div_h * 0.5, div_z), parent, 1.0, false)
	# Vertical aluminum stiffener edge at stall doorway jamb
	var jamb_x := wet_wall_x + to_corr * wing_w
	_box(Vector3(0.04, div_h, panel_t + 0.02), rail_col, Vector3(jamb_x, floor_top + div_h * 0.5, div_z), parent, 1.0, false)
	# Horizontal lander-panel stiffener ribs across both faces
	for ry: float in [0.68, 1.48]:
		_box(Vector3(wing_w - 0.08, 0.045, panel_t + 0.024), alu_col.darkened(0.14), Vector3(wet_wall_x + to_corr * wing_w * 0.5, floor_top + ry, div_z), parent, 1.0, false)

	# Corridor-wall strike receiver U-channel bolted into lavacrete
	var strike_w := 0.042
	_box(Vector3(strike_w, div_h, panel_t + 0.035), rail_col, Vector3(corr_wall_x - to_corr * strike_w * 0.5, floor_top + div_h * 0.5, div_z), parent, 1.0, true)

	# Exposed overhead barn-door steel rail across full room width on the vestibule face
	var track_z := div_z + vest_dir * (panel_t * 0.5 + 0.044)
	var track_y := floor_top + 2.10
	_box(Vector3(span_x, 0.048, 0.036), rail_col, Vector3((wet_wall_x + corr_wall_x) * 0.5, track_y, track_z), parent, 1.0, false)

	# Clear doorway opening between fixed aluminum wing and corridor strike channel (~0.87 m)
	var clear_x0 := jamb_x
	var clear_x1 := corr_wall_x - to_corr * strike_w
	var door_cx := (clear_x0 + clear_x1) * 0.5
	var clear_w := absf(clear_x1 - clear_x0)

	if has_curb:
		_box(Vector3(clear_w, 0.055, 0.075), alu_col.darkened(0.18), Vector3(door_cx, floor_top + 0.028, div_z), parent, 1.0, false)

	# Face-mounted janky opaque ribbed-HDPE sliding door hung from exposed top rollers
	var leaf_w := clear_w + 0.07
	var leaf_h := 2.00
	var leaf_t := 0.034
	var door_node: Node3D = SlideDoorScript.new()
	door_node.name = "StallSlideDoor"
	door_node.open_seconds = 0.45
	door_node.position = Vector3(door_cx, floor_top + 0.05 + leaf_h * 0.5, track_z)
	parent.add_child(door_node)
	var leaf := _box(Vector3(leaf_w, leaf_h, leaf_t), hdpe_col, Vector3.ZERO, door_node, 1.0, true)
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	leaf.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	# Ribbed polymer stiffening battens + bolted utility grab handle
	for by: float in [-0.58, 0.0, 0.58]:
		_box(Vector3(leaf_w - 0.05, 0.035, leaf_t + 0.012), hdpe_col.darkened(0.14), Vector3(0.0, by, 0.0), leaf, 1.0, false)
	var handle_x := to_corr * (clear_w * 0.5 - 0.10)
	for face: float in [-1.0, 1.0]:
		_box(Vector3(0.026, 0.28, 0.026), rail_col, Vector3(handle_x, -0.04, face * (leaf_t * 0.5 + 0.013)), leaf, 1.0, false)
	# Two visible bolted hanger straps + roller wheels hooking onto overhead steel rail
	for hx: float in [-leaf_w * 0.34, leaf_w * 0.34]:
		_box(Vector3(0.04, 0.14, leaf_t + 0.018), rail_col, Vector3(hx, leaf_h * 0.5 + 0.02, 0.0), leaf, 1.0, false)
		_box(Vector3(0.055, 0.055, 0.052), alu_col.darkened(0.1), Vector3(hx, leaf_h * 0.5 + 0.07, 0.0), leaf, 1.0, false)
	# Slide toward the wet wall (-to_corr), parking directly in front of the rigid aluminum wing
	door_node.call("setup", leaf, Vector3(-to_corr, 0.0, 0.0), clear_w + 0.02, Vector3(clear_w + 0.35, 2.2, 1.15))

func _book_title_label(
	text: String,
	pos: Vector3,
	rot: Vector3,
	col: Color,
	parent: Node3D,
	px_size: float = 0.00105,
	f_size: int = 16
) -> void:
	## Crisp, distance-culled book title (zero draw calls when outside the berth)
	var lbl := Label3D.new()
	lbl.text = text
	lbl.font_size = f_size
	lbl.pixel_size = px_size
	lbl.modulate = col
	lbl.outline_size = 0
	lbl.shaded = true
	lbl.double_sided = false
	lbl.position = pos
	lbl.rotation = rot
	lbl.visibility_range_end = 6.5
	lbl.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	parent.add_child(lbl)

func _add_classic_book_z(
	parent: Node3D,
	x_center: float,
	shelf_top_y: float,
	z_center: float,
	bw: float,
	bh: float,
	bd: float,
	cover_col: Color,
	band_col: Color,
	title: String
) -> void:
	## Distinct public-domain hardcover standing on a South-wall shelf (spine facing +Z)
	var page_c := Color(0.84, 0.80, 0.72)
	var yc := shelf_top_y + bh * 0.5
	# Cloth spine + twin board covers + recessed cream page block
	_prop_box(Vector3(bw, bh, 0.008), cover_col, Vector3(x_center, yc, z_center + bd * 0.5 - 0.004), parent, 0.78, false, false)
	for sx: float in [-1.0, 1.0]:
		_prop_box(Vector3(0.004, bh, bd), cover_col.darkened(0.04), Vector3(x_center + sx * (bw * 0.5 - 0.002), yc, z_center), parent, 0.80, false, false)
	_prop_box(Vector3(bw - 0.009, bh - 0.010, bd - 0.010), page_c, Vector3(x_center, yc, z_center - 0.003), parent, 0.92, false, false)
	# Twin gold/brass decorative spine bands near head & tail
	for by: float in [-bh * 0.38, bh * 0.38]:
		_prop_box(Vector3(bw + 0.001, 0.006, 0.004), band_col, Vector3(x_center, yc + by, z_center + bd * 0.5 + 0.001), parent, 0.34, false, false)
	_book_title_label(title, Vector3(x_center, yc, z_center + bd * 0.5 + 0.0025), Vector3(0.0, 0.0, -PI * 0.5), band_col.lightened(0.18), parent, 0.00095, 14)

func _add_classic_book_x(
	parent: Node3D,
	x_center: float,
	shelf_top_y: float,
	z_center: float,
	bw: float,
	bh: float,
	bd: float,
	in_dir: float,
	cover_col: Color,
	band_col: Color,
	title: String
) -> void:
	## Distinct public-domain hardcover standing on the corner bookcase (spine facing in_dir along X)
	var page_c := Color(0.84, 0.80, 0.72)
	var yc := shelf_top_y + bh * 0.5
	var x_spine := x_center + in_dir * (bd * 0.5)
	_prop_box(Vector3(0.008, bh, bw), cover_col, Vector3(x_spine - in_dir * 0.004, yc, z_center), parent, 0.78, false, false)
	for sz: float in [-1.0, 1.0]:
		_prop_box(Vector3(bd, bh, 0.004), cover_col.darkened(0.04), Vector3(x_center, yc, z_center + sz * (bw * 0.5 - 0.002)), parent, 0.80, false, false)
	_prop_box(Vector3(bd - 0.010, bh - 0.010, bw - 0.009), page_c, Vector3(x_center - in_dir * 0.003, yc, z_center), parent, 0.92, false, false)
	for by: float in [-bh * 0.38, bh * 0.38]:
		_prop_box(Vector3(0.004, 0.006, bw + 0.001), band_col, Vector3(x_spine + in_dir * 0.001, yc + by, z_center), parent, 0.34, false, false)
	var yaw := PI * 0.5 if in_dir > 0.0 else -PI * 0.5
	_book_title_label(title, Vector3(x_spine + in_dir * 0.0025, yc, z_center), Vector3(0.0, yaw, -PI * 0.5), band_col.lightened(0.18), parent, 0.00095, 14)

func _add_flat_classic_book(
	parent: Node3D,
	pos: Vector3,
	size_xz: Vector2,
	thick: float,
	rot_y: float,
	cover_col: Color,
	ink_col: Color,
	title: String,
	author: String
) -> void:
	## Hardcover classic lying flat on a nightstand or desk with cream page block and readable cover
	var page_c := Color(0.85, 0.81, 0.73)
	var holder := Node3D.new()
	holder.position = pos
	holder.rotation.y = rot_y
	parent.add_child(holder)
	# Bottom board + inset cream page block + top cover board + spine
	_prop_box(Vector3(size_xz.x, 0.004, size_xz.y), cover_col.darkened(0.06), Vector3(0.0, 0.002, 0.0), holder, 0.80, false, false)
	_prop_box(Vector3(size_xz.x - 0.010, thick - 0.008, size_xz.y - 0.010), page_c, Vector3(0.003, thick * 0.5, 0.0), holder, 0.92, false, false)
	_prop_box(Vector3(size_xz.x, 0.004, size_xz.y), cover_col, Vector3(0.0, thick - 0.002, 0.0), holder, 0.76, false, false)
	_prop_box(Vector3(0.007, thick, size_xz.y), cover_col.darkened(0.10), Vector3(-size_xz.x * 0.5 + 0.0035, thick * 0.5, 0.0), holder, 0.78, false, false)
	# Subtle gold cover rule border + readable title/author on top cover
	_prop_box(Vector3(size_xz.x - 0.026, 0.001, 0.003), ink_col, Vector3(0.002, thick + 0.0008, -size_xz.y * 0.38), holder, 0.36, false, false)
	_prop_box(Vector3(size_xz.x - 0.026, 0.001, 0.003), ink_col, Vector3(0.002, thick + 0.0008, size_xz.y * 0.38), holder, 0.36, false, false)
	_book_title_label(title + "\n" + author, Vector3(0.004, thick + 0.0018, 0.0), Vector3(-PI * 0.5, 0.0, 0.0), ink_col.lightened(0.15), holder, 0.00085, 14)

func _add_potted_succulent(parent: Node3D, base_pos: Vector3) -> void:
	## Compact hydroponic terracotta succulent pot (hydroponic crew morale touch)
	var pot_c := Color(0.62, 0.36, 0.25)
	var soil_c := Color(0.22, 0.18, 0.15)
	var leaf_c := Color(0.28, 0.48, 0.34)
	_prop_box(Vector3(0.095, 0.095, 0.095), pot_c, base_pos + Vector3(0.0, 0.048, 0.0), parent, 0.84, false, false)
	_prop_box(Vector3(0.108, 0.022, 0.108), pot_c.lightened(0.05), base_pos + Vector3(0.0, 0.096, 0.0), parent, 0.82, false, false)
	_prop_box(Vector3(0.088, 0.010, 0.088), soil_c, base_pos + Vector3(0.0, 0.105, 0.0), parent, 0.96, false, false)
	for i in range(6):
		var a := float(i) * TAU / 6.0
		var r := 0.028
		_prop_box(Vector3(0.022, 0.052, 0.036), leaf_c.lightened(0.04 if i % 2 == 0 else -0.04), base_pos + Vector3(cos(a) * r, 0.128, sin(a) * r), parent, 0.66, false, false, a)
	_prop_box(Vector3(0.030, 0.068, 0.030), leaf_c.lightened(0.08), base_pos + Vector3(0.0, 0.140, 0.0), parent, 0.64, false, false, 0.4)

func _fill_bookshelf_row_x(
	parent: Node3D,
	x_center: float,
	span_x: float,
	shelf_top_y: float,
	z_center: float,
	book_depth: float,
	seed_idx: int,
	classics: Array = []
) -> void:
	## Populate one horizontal shelf bay (running along X, spines facing +Z) with real classics + filler books
	var palette: Array[Color] = [
		Color(0.46, 0.24, 0.20),
		Color(0.24, 0.34, 0.44),
		Color(0.32, 0.42, 0.34),
		Color(0.56, 0.46, 0.30),
		Color(0.34, 0.33, 0.36),
		Color(0.62, 0.58, 0.50),
		Color(0.42, 0.30, 0.38),
	]
	var page_c := Color(0.84, 0.80, 0.72)
	var x_cur := x_center - span_x * 0.5 + 0.02
	var x_end := x_center + span_x * 0.5 - 0.02
	var idx := seed_idx
	var c_i := 0
	var placed := 0
	while x_cur < x_end - 0.045:
		# Inject featured public-domain classics naturally across the shelf
		if c_i < classics.size() and (placed == 2 or placed == 6 or x_cur > x_center - 0.06 * float(classics.size() - c_i)):
			var cd: Dictionary = classics[c_i]
			var cw: float = cd["w"]
			var ch: float = cd["h"]
			var cbd: float = book_depth * 0.90
			if x_cur + cw <= x_end:
				_add_classic_book_z(parent, x_cur + cw * 0.5, shelf_top_y, z_center - (book_depth - cbd) * 0.45, cw, ch, cbd, cd["col"], cd["band"], cd["title"])
				x_cur += cw + 0.004
				c_i += 1
				placed += 1
				continue
		# Occasional natural breathing gap between book clusters
		if idx % 7 == 5 and x_cur < x_end - 0.14:
			x_cur += 0.068
			idx += 1
			continue
		var bw := 0.026 + float((idx * 13) % 5) * 0.007 # 2.6 - 5.4 cm thick
		if x_cur + bw > x_end:
			break
		var bh := 0.175 + float((idx * 17) % 6) * 0.017 # 17.5 - 26 cm tall
		var bd := book_depth * (0.76 + float((idx * 7) % 3) * 0.08)
		var col: Color = palette[(idx * 3 + seed_idx) % palette.size()]
		var z_off := (book_depth - bd) * 0.45
		var bx := x_cur + bw * 0.5
		var by := shelf_top_y + bh * 0.5
		var bz := z_center - z_off
		_prop_box(Vector3(bw - 0.003, bh, bd), col, Vector3(bx, by, bz), parent, 0.84, false, false)
		# Crisp cream top page-edge strip so every book reads as pages inside covers
		_prop_box(Vector3(bw - 0.009, 0.004, bd - 0.010), page_c, Vector3(bx, shelf_top_y + bh - 0.001, bz - 0.003), parent, 0.94, false, false)
		x_cur += bw + 0.003
		idx += 1
		placed += 1

func _fill_bookshelf_row_z(
	parent: Node3D,
	x_center: float,
	book_depth: float,
	shelf_top_y: float,
	z_center: float,
	span_z: float,
	in_dir: float,
	seed_idx: int,
	classics: Array = []
) -> void:
	## Populate one shelf bay running along Z (spines facing in_dir along X)
	var palette: Array[Color] = [
		Color(0.46, 0.24, 0.20),
		Color(0.24, 0.34, 0.44),
		Color(0.32, 0.42, 0.34),
		Color(0.56, 0.46, 0.30),
		Color(0.34, 0.33, 0.36),
		Color(0.62, 0.58, 0.50),
	]
	var page_c := Color(0.84, 0.80, 0.72)
	var z_cur := z_center - span_z * 0.5 + 0.015
	var z_end := z_center + span_z * 0.5 - 0.015
	var idx := seed_idx
	var c_i := 0
	var placed := 0
	while z_cur < z_end - 0.04:
		if c_i < classics.size() and (placed == 1 or placed == 4):
			var cd: Dictionary = classics[c_i]
			var cw: float = cd["w"]
			var ch: float = cd["h"]
			var cbd: float = book_depth * 0.88
			if z_cur + cw <= z_end:
				_add_classic_book_x(parent, x_center - in_dir * (book_depth - cbd) * 0.42, shelf_top_y, z_cur + cw * 0.5, cw, ch, cbd, in_dir, cd["col"], cd["band"], cd["title"])
				z_cur += cw + 0.004
				c_i += 1
				placed += 1
				continue
		if idx % 6 == 4 and z_cur < z_end - 0.10:
			z_cur += 0.048
			idx += 1
			continue
		var bw := 0.025 + float((idx * 11) % 4) * 0.007
		if z_cur + bw > z_end:
			break
		var bh := 0.17 + float((idx * 13) % 5) * 0.015
		var bd := book_depth * (0.78 + float((idx * 5) % 3) * 0.07)
		var col: Color = palette[(idx * 5 + seed_idx) % palette.size()]
		var x_off := -in_dir * (book_depth - bd) * 0.42
		_prop_box(Vector3(bd, bh, bw - 0.003), col, Vector3(x_center + x_off, shelf_top_y + bh * 0.5, z_cur + bw * 0.5), parent, 0.84, false, false)
		_prop_box(Vector3(bd - 0.010, 0.004, bw - 0.009), page_c, Vector3(x_center + x_off - in_dir * 0.003, shelf_top_y + bh - 0.001, z_cur + bw * 0.5), parent, 0.94, false, false)
		z_cur += bw + 0.003
		idx += 1
		placed += 1

func _build_berth_bookcase(
	parent: Node3D,
	x_center: float,
	width_x: float,
	depth_z: float,
	height_y: float,
	ftop: float,
	z_back: float,
	frame_c: Color,
	wood_c: Color,
	seed_idx: int,
	is_outer: bool
) -> void:
	## Tall residential-grade crew bookcase flush against the South wall (facing +Z)
	var zc := z_back + depth_z * 0.5
	var side_t := 0.032
	var shelf_t := 0.026
	var gold := Color(0.76, 0.64, 0.36)
	var silver := Color(0.74, 0.76, 0.78)
	# Solid back panel + side cheeks + recessed toe-kick base + wood-composite top crown
	_prop_box(Vector3(width_x, height_y, 0.024), frame_c.darkened(0.08), Vector3(x_center, ftop + height_y * 0.5, z_back + 0.012), parent, 0.62, true, true)
	for sx: float in [-1.0, 1.0]:
		_prop_box(Vector3(side_t, height_y, depth_z), frame_c, Vector3(x_center + sx * (width_x * 0.5 - side_t * 0.5), ftop + height_y * 0.5, zc), parent, 0.54, true, true)
	_prop_box(Vector3(width_x - side_t * 2.0, 0.075, depth_z - 0.055), frame_c.darkened(0.14), Vector3(x_center, ftop + 0.038, zc - 0.018), parent, 0.58, false, false)
	_prop_box(Vector3(width_x, 0.036, depth_z + 0.012), wood_c, Vector3(x_center, ftop + height_y - 0.018, zc + 0.006), parent, 0.56, false, true)
	# 5 shelf tiers (bottom base + 4 interior shelves)
	var inner_w := width_x - side_t * 2.0 - 0.008
	var shelf_ys: Array[float] = [0.085, 0.43, 0.77, 1.12, 1.48]
	var classics_tier3: Array = (
		[
			{"title": "ROBINSON CRUSOE", "w": 0.044, "h": 0.245, "col": Color(0.54, 0.34, 0.20), "band": gold},
			{"title": "WAR OF THE WORLDS", "w": 0.040, "h": 0.238, "col": Color(0.50, 0.18, 0.16), "band": gold},
		] if is_outer else [
			{"title": "FRANKENSTEIN", "w": 0.040, "h": 0.240, "col": Color(0.18, 0.34, 0.24), "band": gold},
			{"title": "THE TIME MACHINE", "w": 0.036, "h": 0.228, "col": Color(0.32, 0.24, 0.19), "band": gold},
		]
	)
	var classics_tier4: Array = (
		[
			{"title": "A PRINCESS OF MARS", "w": 0.042, "h": 0.242, "col": Color(0.58, 0.28, 0.18), "band": gold},
			{"title": "20,000 LEAGUES", "w": 0.046, "h": 0.250, "col": Color(0.18, 0.28, 0.42), "band": silver},
		] if is_outer else [
			{"title": "TREASURE ISLAND", "w": 0.042, "h": 0.236, "col": Color(0.18, 0.36, 0.38), "band": gold},
			{"title": "DON QUIXOTE", "w": 0.052, "h": 0.258, "col": Color(0.46, 0.20, 0.22), "band": gold},
		]
	)
	for si in range(shelf_ys.size()):
		var sy: float = shelf_ys[si]
		_prop_box(Vector3(inner_w, shelf_t, depth_z - 0.026), wood_c.darkened(0.04), Vector3(x_center, ftop + sy, zc + 0.012), parent, 0.58, false, false)
		var top_y := ftop + sy + shelf_t * 0.5
		if si == 0:
			# Bottom shelf: twin woven cloth stowage bins with stitched rim & brushed metal label-pull
			for bx: float in [-inner_w * 0.24, inner_w * 0.24]:
				_prop_box(Vector3(inner_w * 0.42, 0.24, depth_z - 0.07), Color(0.36, 0.35, 0.33), Vector3(x_center + bx, top_y + 0.12, zc + 0.01), parent, 0.88, false, false)
				_prop_box(Vector3(inner_w * 0.43, 0.018, depth_z - 0.065), Color(0.42, 0.40, 0.37), Vector3(x_center + bx, top_y + 0.236, zc + 0.01), parent, 0.86, false, false)
				_prop_box(Vector3(0.11, 0.028, 0.014), Color(0.66, 0.68, 0.70), Vector3(x_center + bx, top_y + 0.15, z_back + depth_z - 0.020), parent, 0.32, false, false)
		elif si == 2 and not is_outer:
			# Inner bookcase mid-shelf: half books + small potted hydroponic succulent & horizontal stack
			_fill_bookshelf_row_x(parent, x_center - inner_w * 0.22, inner_w * 0.50, top_y, zc + 0.02, depth_z - 0.11, seed_idx + 11)
			_prop_box(Vector3(0.18, 0.028, 0.22), Color(0.28, 0.34, 0.42), Vector3(x_center + inner_w * 0.16, top_y + 0.014, zc + 0.01), parent, 0.84, false, false, 0.06)
			_prop_box(Vector3(0.16, 0.024, 0.20), Color(0.56, 0.44, 0.30), Vector3(x_center + inner_w * 0.16, top_y + 0.040, zc + 0.01), parent, 0.84, false, false, -0.05)
			_add_potted_succulent(parent, Vector3(x_center + inner_w * 0.34, top_y, zc + 0.02))
		elif si == 3:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5, classics_tier3)
		elif si == 4:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5, classics_tier4)
		else:
			_fill_bookshelf_row_x(parent, x_center, inner_w - 0.02, top_y, zc + 0.02, depth_z - 0.11, seed_idx + si * 5)

func _add_berth(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	door_z: float,
	title: String,
	y0: float,
	h: float
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.52, 0.46, 0.40), 4)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	var door_x := x1 if door_on_plus_x else x0
	_add_prefab_door(parent, Vector2(door_x, door_z), y0 + FLOOR_T * 0.5, 1.0, 2.10, "SLIDE", "x", -1.0)
	_fillet_room_corners(x0, x1, z0, z1, y0, h + ROOF_WALL_EXTRA_H, part_x0, part_x1, part_z0, true)
	_label(title, Vector3((x0 + x1) * 0.5, y0 + h - 0.2, (z0 + z1) * 0.5), parent, 28)

	# Clear interior coordinate frame (equalized 6.25 m E-W x 2.475 m N-S in all 4 berths):
	#   d  = distance inward from far outer wall (SHELL_W in B1/B2, SHELL_E in B3/B4)
	#   dz = distance north from inner South wall (in_z0 -> in_z1 = 2.475 m)
	# North wall (door side) stays completely clean for a straight shot from doorway to bed;
	# Bed sits at far outer + South wall (head North), corner nightstand/bookshelf in North-outer corner,
	# and full-height Wardrobe-Chest + Bookshelf · Desk (with overhead bookshelf) · Bookshelf run along South wall.
	var ftop := y0 + FLOOR_T * 0.5
	var out_x := x0 if door_on_plus_x else x1
	var in_dir := 1.0 if door_on_plus_x else -1.0
	var in_z0 := z0 + (WALL_T * 0.5 if part_z0 else 0.0)
	var in_z1 := z1 - WALL_T * 0.5

	var frame_c := Color(0.24, 0.26, 0.29)
	var wood_c := Color(0.50, 0.42, 0.34)
	var sheet_c := Color(0.76, 0.74, 0.70)
	var duvet_c := Color(0.29, 0.37, 0.44)
	var throw_c := Color(0.56, 0.34, 0.26) # knit terracotta blanket draped across foot
	var handle_c := Color(0.68, 0.70, 0.73)
	var gold_c := Color(0.78, 0.66, 0.38)
	var lamp_warm := Color(1.0, 0.86, 0.64)

	# --- 1. PLATFORM BED against far outer wall & South wall, head at North ---
	# d in [0.07, 1.25] (1.18 m wide), dz in [0.07, 2.01] (1.94 m long) — clear of 0.15 m corner coves
	var bed_w := 1.18
	var bed_l := 1.94
	var bed_cx := out_x + in_dir * 0.66
	var bed_cz := in_z0 + 1.04
	# Recessed toe-kick plinth + platform carcass + warm wood side rail trim
	_prop_box(Vector3(bed_w - 0.08, 0.06, bed_l - 0.08), frame_c.darkened(0.14), Vector3(bed_cx, ftop + 0.03, bed_cz), parent, 0.56, false, false)
	_prop_box(Vector3(bed_w, 0.28, bed_l), frame_c, Vector3(bed_cx, ftop + 0.20, bed_cz), parent, 0.50, true, true)
	_prop_box(Vector3(0.035, 0.036, bed_l + 0.01), wood_c, Vector3(out_x + in_dir * (0.66 + bed_w * 0.5 - 0.012), ftop + 0.34, bed_cz), parent, 0.56, false, false)
	# Single unblocked under-bed storage drawer on the NORTH half (dz in [0.76, 1.84]), clear of the Wardrobe-Chest
	var drawer_x := out_x + in_dir * (0.66 + bed_w * 0.5 + 0.012)
	var drw_cz := in_z0 + 1.30
	_prop_box(Vector3(0.024, 0.22, 1.06), frame_c.lightened(0.10), Vector3(drawer_x, ftop + 0.19, drw_cz), parent, 0.48, false, false)
	for hz: float in [-0.26, 0.26]:
		_prop_box(Vector3(0.022, 0.020, 0.15), handle_c, Vector3(drawer_x + in_dir * 0.016, ftop + 0.23, drw_cz + hz), parent, 0.28, false, false)
	# Layered plush mattress (core + slightly inset pillow-top) + duvet + folded cuff + knit throw blanket
	_prop_box(Vector3(bed_w - 0.06, 0.135, bed_l - 0.06), sheet_c.darkened(0.04), Vector3(bed_cx, ftop + 0.408, bed_cz), parent, 0.92, false, true)
	_prop_box(Vector3(bed_w - 0.09, 0.042, bed_l - 0.09), sheet_c, Vector3(bed_cx, ftop + 0.492, bed_cz), parent, 0.94, false, false)
	var duvet_l := bed_l * 0.65
	var duvet_cz := in_z0 + 0.09 + duvet_l * 0.5
	_prop_box(Vector3(bed_w - 0.01, 0.185, duvet_l), duvet_c, Vector3(bed_cx, ftop + 0.435, duvet_cz), parent, 0.94, false, true)
	_prop_box(Vector3(bed_w + 0.01, 0.044, 0.21), sheet_c.lightened(0.04), Vector3(bed_cx, ftop + 0.530, duvet_cz + duvet_l * 0.5 - 0.08), parent, 0.95, false, false)
	# Folded knit throw blanket draped casually across the South foot of the bed
	_prop_box(Vector3(bed_w + 0.02, 0.036, 0.34), throw_c, Vector3(bed_cx, ftop + 0.538, in_z0 + 0.28), parent, 0.96, false, false)
	_prop_box(Vector3(0.028, 0.20, 0.34), throw_c.darkened(0.04), Vector3(out_x + in_dir * (0.66 + bed_w * 0.5 + 0.012), ftop + 0.445, in_z0 + 0.28), parent, 0.96, false, false)
	# Twin slightly angled plush pillows + central lumbar reading cushion
	_prop_box(Vector3(0.46, 0.115, 0.34), Color(0.84, 0.82, 0.78), Vector3(bed_cx - 0.26, ftop + 0.555, in_z0 + 1.74), parent, 0.94, false, false, 0.05)
	_prop_box(Vector3(0.46, 0.115, 0.34), Color(0.84, 0.82, 0.78), Vector3(bed_cx + 0.26, ftop + 0.555, in_z0 + 1.74), parent, 0.94, false, false, -0.04)
	_prop_box(Vector3(0.42, 0.14, 0.13), throw_c.darkened(0.08), Vector3(bed_cx, ftop + 0.585, in_z0 + 1.54), parent, 0.95, false, false, 0.06)
	# Wood-framed headboard with inset upholstered reading cushion pad at North end
	_prop_box(Vector3(bed_w, 0.62, 0.052), wood_c.darkened(0.06), Vector3(bed_cx, ftop + 0.65, in_z0 + 1.985), parent, 0.60, true, true)
	_prop_box(Vector3(bed_w - 0.12, 0.42, 0.038), Color(0.36, 0.35, 0.34), Vector3(bed_cx, ftop + 0.70, in_z0 + 1.946), parent, 0.92, false, false)
	_prop_box(Vector3(bed_w - 0.14, 0.010, 0.042), Color(0.28, 0.27, 0.26), Vector3(bed_cx, ftop + 0.70, in_z0 + 1.944), parent, 0.94, false, false)

	# --- 2. NORTH-OUTER CORNER NIGHTSTAND / BOOKSHELF (dz in [2.04, 2.43], d in [0.10, 1.24]) ---
	var corner_z0 := in_z0 + 2.04
	var corner_z1 := in_z1 - 0.045
	var corner_dz := corner_z1 - corner_z0 # ~0.39 m
	var corner_zc := (corner_z0 + corner_z1) * 0.5
	# Corner bedside bookcase tower in far North-outer corner (d in [0.10, 0.56], facing inboard toward door)
	var cb_w := 0.46
	var cb_h := 1.48
	var cb_cx := out_x + in_dir * (0.10 + cb_w * 0.5)
	_prop_box(Vector3(0.024, cb_h, corner_dz), frame_c.darkened(0.08), Vector3(out_x + in_dir * 0.112, ftop + cb_h * 0.5, corner_zc), parent, 0.60, true, true)
	for cz_s: float in [corner_z0 + 0.014, corner_z1 - 0.014]:
		_prop_box(Vector3(cb_w, cb_h, 0.028), frame_c, Vector3(cb_cx, ftop + cb_h * 0.5, cz_s), parent, 0.54, true, true)
	_prop_box(Vector3(cb_w, 0.03, corner_dz + 0.01), wood_c, Vector3(cb_cx, ftop + cb_h - 0.015, corner_zc), parent, 0.56, false, true)
	_prop_box(Vector3(cb_w - 0.03, 0.58, corner_dz - 0.04), frame_c.lightened(0.06), Vector3(cb_cx + in_dir * 0.01, ftop + 0.30, corner_zc), parent, 0.52, false, false)
	var cb_shelves: Array[float] = [0.60, 0.89, 1.18]
	var cb_classics: Array = [
		[{"title": "THE ODYSSEY", "w": 0.044, "h": 0.235, "col": Color(0.56, 0.46, 0.30), "band": gold_c}],
		[{"title": "MOBY-DICK", "w": 0.048, "h": 0.242, "col": Color(0.22, 0.32, 0.42), "band": gold_c}],
		[{"title": "MONTE CRISTO", "w": 0.052, "h": 0.248, "col": Color(0.46, 0.18, 0.22), "band": gold_c}],
	]
	for ci in range(cb_shelves.size()):
		var csy: float = cb_shelves[ci]
		_prop_box(Vector3(cb_w - 0.03, 0.024, corner_dz - 0.056), wood_c.darkened(0.04), Vector3(cb_cx + in_dir * 0.01, ftop + csy, corner_zc), parent, 0.58, false, false)
		_fill_bookshelf_row_z(parent, cb_cx + in_dir * 0.04, cb_w - 0.14, ftop + csy + 0.012, corner_zc, corner_dz - 0.08, in_dir, 3 + ci * 7, cb_classics[ci])
	# Connected bedside nightstand right beside headboard (d in [0.56, 1.24], height 0.62 m)
	var ns_w := 0.68
	var ns_h := 0.62
	var ns_cx := out_x + in_dir * (0.56 + ns_w * 0.5)
	_prop_box(Vector3(ns_w - 0.04, 0.05, corner_dz - 0.06), frame_c.darkened(0.14), Vector3(ns_cx, ftop + 0.025, corner_zc), parent, 0.56, false, false)
	_prop_box(Vector3(ns_w, ns_h - 0.08, corner_dz - 0.02), frame_c, Vector3(ns_cx, ftop + 0.05 + (ns_h - 0.08) * 0.5, corner_zc), parent, 0.52, true, true)
	_prop_box(Vector3(ns_w + 0.02, 0.034, corner_dz), wood_c, Vector3(ns_cx, ftop + ns_h - 0.017, corner_zc), parent, 0.56, false, true)
	# Twin drawer fronts + brushed pulls facing inboard
	var ns_face_x := out_x + in_dir * (0.56 + ns_w + 0.01)
	for ndi in range(2):
		var ndy := ftop + 0.19 + float(ndi) * 0.24
		_prop_box(Vector3(0.022, 0.205, corner_dz - 0.08), frame_c.lightened(0.10), Vector3(ns_face_x, ndy, corner_zc), parent, 0.48, false, false)
		_prop_box(Vector3(0.02, 0.018, 0.12), handle_c, Vector3(ns_face_x + in_dir * 0.016, ndy + 0.015, corner_zc), parent, 0.28, false, false)
	# Detailed bedside reading lamp + Mars Sol alarm clock + featured MEDITATIONS hardcover + mug
	var lamp_x := out_x + in_dir * 0.78
	_prop_box(Vector3(0.11, 0.018, 0.11), frame_c.darkened(0.10), Vector3(lamp_x, ftop + ns_h + 0.009, corner_zc + 0.04), parent, 0.34, false, false)
	_prop_box(Vector3(0.020, 0.20, 0.020), gold_c.darkened(0.10), Vector3(lamp_x, ftop + ns_h + 0.11, corner_zc + 0.04), parent, 0.28, false, false)
	_emissive_box(Vector3(0.145, 0.135, 0.145), Color(0.94, 0.87, 0.74), lamp_warm, 1.05, Vector3(lamp_x, ftop + ns_h + 0.24, corner_zc + 0.04), parent)
	_prop_box(Vector3(0.152, 0.008, 0.152), frame_c.darkened(0.08), Vector3(lamp_x, ftop + ns_h + 0.310, corner_zc + 0.04), parent, 0.40, false, false)
	# Digital Mars Sol alarm clock facing South toward pillow
	var clk_x := out_x + in_dir * 0.96
	_prop_box(Vector3(0.11, 0.052, 0.042), Color(0.14, 0.15, 0.17), Vector3(clk_x, ftop + ns_h + 0.026, corner_zc + 0.09), parent, 0.42, false, false)
	_emissive_box(Vector3(0.082, 0.024, 0.004), Color(0.14, 0.34, 0.22), Color(0.28, 0.86, 0.48), 1.20, Vector3(clk_x, ftop + ns_h + 0.028, corner_zc + 0.068), parent)
	# Public-domain classic lying flat on nightstand: MEDITATIONS (Marcus Aurelius)
	var ns_book_yaw := PI * 0.5 if in_dir > 0.0 else -PI * 0.5
	_add_flat_classic_book(parent, Vector3(out_x + in_dir * 1.11, ftop + ns_h, corner_zc - 0.03), Vector2(0.155, 0.215), 0.028, ns_book_yaw - in_dir * 0.12, Color(0.30, 0.38, 0.30), gold_c, "MEDITATIONS", "M. AURELIUS")
	# Ceramic water mug with handle
	var nm_x := out_x + in_dir * 0.96
	_prop_box(Vector3(0.068, 0.088, 0.068), Color(0.76, 0.74, 0.70), Vector3(nm_x, ftop + ns_h + 0.044, corner_zc - 0.08), parent, 0.42, false, false)
	_prop_box(Vector3(0.022, 0.046, 0.012), Color(0.76, 0.74, 0.70), Vector3(nm_x + in_dir * 0.042, ftop + ns_h + 0.044, corner_zc - 0.08), parent, 0.42, false, false)

	# --- 3. SOUTH WALL BUILT-IN STORAGE & STUDY RUN (d in [1.34, 5.44], unified 1.90 m crown height) ---
	var unit_h := 1.90

	# 3a. Full-Height 2-Year Crew Wardrobe-Chest beside bed (d in [1.34, 2.32], 0.98 m W x 0.54 m D x 1.90 m H)
	# Lower half: 4 deep folded-clothing drawers; Upper half: twin hinged hanging-clothes wardrobe doors
	var wd_w := 0.98
	var wd_d := 0.54
	var wd_cx := out_x + in_dir * 1.83
	var wd_cz := in_z0 + 0.02 + wd_d * 0.5
	var wd_front_z := in_z0 + 0.02 + wd_d
	# Recessed toe-kick plinth + main cabinet carcass + flush wood-composite crown at 1.90 m
	_prop_box(Vector3(wd_w - 0.06, 0.075, wd_d - 0.06), frame_c.darkened(0.14), Vector3(wd_cx, ftop + 0.038, wd_cz - 0.02), parent, 0.58, false, false)
	_prop_box(Vector3(wd_w, unit_h - 0.11, wd_d), frame_c, Vector3(wd_cx, ftop + 0.075 + (unit_h - 0.11) * 0.5, wd_cz), parent, 0.52, true, true)
	_prop_box(Vector3(wd_w + 0.012, 0.036, wd_d + 0.014), wood_c, Vector3(wd_cx, ftop + unit_h - 0.018, wd_cz + 0.007), parent, 0.56, false, true)
	# Wood divider rail separating lower 4 drawers from upper hanging wardrobe
	_prop_box(Vector3(wd_w - 0.02, 0.028, 0.032), wood_c.darkened(0.05), Vector3(wd_cx, ftop + 0.95, wd_front_z + 0.008), parent, 0.56, false, false)
	# 4 deep folded-clothing drawers (y = 0.09..0.93)
	for di in range(4):
		var dy := ftop + 0.185 + float(di) * 0.210
		_prop_box(Vector3(wd_w - 0.06, 0.184, 0.024), frame_c.lightened(0.10), Vector3(wd_cx, dy, wd_front_z + 0.012), parent, 0.48, false, false)
		for hx: float in [-0.22, 0.22]:
			_prop_box(Vector3(0.15, 0.018, 0.022), handle_c, Vector3(wd_cx + hx, dy + 0.02, wd_front_z + 0.032), parent, 0.26, false, false)
	# Twin hinged upper wardrobe doors (y = 0.98..1.85) with bar pulls, airflow louvers & ID plate
	var door_panel_w := wd_w * 0.5 - 0.036
	var door_panel_h := 0.86
	var door_cy := ftop + 1.415
	for side_s: float in [-1.0, 1.0]:
		var dpx := wd_cx + side_s * (door_panel_w * 0.5 + 0.009)
		_prop_box(Vector3(door_panel_w, door_panel_h, 0.024), frame_c.lightened(0.09), Vector3(dpx, door_cy, wd_front_z + 0.012), parent, 0.48, false, false)
		# Recessed subtle inner door panel frame
		_prop_box(Vector3(door_panel_w - 0.08, door_panel_h - 0.16, 0.008), frame_c.lightened(0.04), Vector3(dpx, door_cy - 0.02, wd_front_z + 0.025), parent, 0.52, false, false)
		# Vertical brushed-steel handle on meeting stile
		_prop_box(Vector3(0.018, 0.26, 0.026), handle_c, Vector3(wd_cx + side_s * 0.046, ftop + 1.24, wd_front_z + 0.034), parent, 0.26, false, false)
		# 3 horizontal wardrobe airflow louver slats near top of each door
		for li in range(3):
			_prop_box(Vector3(door_panel_w - 0.12, 0.012, 0.010), frame_c.darkened(0.14), Vector3(dpx, ftop + 1.75 + float(li) * 0.026, wd_front_z + 0.026), parent, 0.60, false, false)
	# Small metallic crew locker ID plate on outer upper door
	_prop_box(Vector3(0.12, 0.038, 0.006), handle_c.darkened(0.10), Vector3(wd_cx - in_dir * 0.23, ftop + 1.64, wd_front_z + 0.027), parent, 0.30, false, false)

	# 3b. Unified Bookshelf · Desk (with Overhead Bookshelf) · Bookshelf wall unit (d in [2.36, 5.44])
	var shelf_w := 0.82
	var shelf_d := 0.36
	var b1_cx := out_x + in_dir * (2.36 + shelf_w * 0.5) # d = 2.77
	var desk_cx := out_x + in_dir * 3.90 # d in [3.18, 4.62], 1.44 m wide
	var b2_cx := out_x + in_dir * (4.62 + shelf_w * 0.5) # d = 5.03
	_build_berth_bookcase(parent, b1_cx, shelf_w, shelf_d, unit_h, ftop, in_z0 + 0.02, frame_c, wood_c, 11, true)
	_build_berth_bookcase(parent, b2_cx, shelf_w, shelf_d, unit_h, ftop, in_z0 + 0.02, frame_c, wood_c, 29, false)

	# Workstation Desk bridged cleanly between the two tall bookcases
	var desk_w := 1.44
	var desk_d := 0.62
	var desk_h := 0.75
	var desk_cz := in_z0 + 0.02 + desk_d * 0.5
	var desk_top_y := ftop + desk_h + 0.021
	_prop_box(Vector3(desk_w, 0.042, desk_d), wood_c, Vector3(desk_cx, ftop + desk_h, desk_cz), parent, 0.56, true, true)
	# Back modesty panel + cable channel + steel end frames + 3-drawer under-desk pedestal
	_prop_box(Vector3(desk_w - 0.06, 0.34, 0.025), frame_c.darkened(0.05), Vector3(desk_cx, ftop + desk_h - 0.19, in_z0 + 0.045), parent, 0.55, false, false)
	for lx: float in [-desk_w * 0.5 + 0.04, desk_w * 0.5 - 0.04]:
		_prop_box(Vector3(0.04, desk_h, 0.04), frame_c, Vector3(desk_cx + lx, ftop + desk_h * 0.5, in_z0 + desk_d - 0.04), parent, 0.40, false, false)
		_prop_box(Vector3(0.04, 0.04, desk_d - 0.06), frame_c, Vector3(desk_cx + lx, ftop + 0.04, desk_cz), parent, 0.40, false, false)
	var ped_cx := out_x + in_dir * 3.39
	_prop_box(Vector3(0.38, desk_h - 0.06, desk_d - 0.08), frame_c, Vector3(ped_cx, ftop + (desk_h - 0.06) * 0.5, desk_cz - 0.02), parent, 0.50, true, false)
	for pi in range(3):
		var py := ftop + 0.14 + float(pi) * 0.205
		_prop_box(Vector3(0.34, 0.175, 0.02), frame_c.lightened(0.11), Vector3(ped_cx, py, in_z0 + desk_d - 0.04), parent, 0.46, false, false)
		_prop_box(Vector3(0.10, 0.018, 0.02), handle_c, Vector3(ped_cx, py + 0.02, in_z0 + desk_d - 0.022), parent, 0.26, false, false)
	# Dark stitched desk mat under keyboard & mouse
	var mon_cx := desk_cx + in_dir * 0.12
	_prop_box(Vector3(0.84, 0.005, 0.34), Color(0.19, 0.20, 0.22), Vector3(mon_cx + in_dir * 0.04, desk_top_y + 0.0025, in_z0 + 0.42), parent, 0.88, false, false)
	# Detailed widescreen workstation monitor (dark-mode UI strips + power LED instead of flat blue)
	var mon_z := in_z0 + 0.17
	var mon_cy := desk_top_y + 0.27
	_prop_box(Vector3(0.62, 0.36, 0.026), Color(0.13, 0.14, 0.16), Vector3(mon_cx, mon_cy, mon_z), parent, 0.34, false, true)
	# Dark screen backdrop + subtle workstation UI chrome (header bar, sidebar, chart & text blocks)
	_emissive_box(Vector3(0.576, 0.314, 0.006), Color(0.08, 0.11, 0.15), Color(0.08, 0.14, 0.21), 0.72, Vector3(mon_cx, mon_cy + 0.004, mon_z + 0.014), parent)
	_emissive_box(Vector3(0.562, 0.028, 0.004), Color(0.14, 0.22, 0.30), Color(0.18, 0.36, 0.52), 0.95, Vector3(mon_cx, mon_cy + 0.140, mon_z + 0.017), parent)
	_emissive_box(Vector3(0.145, 0.256, 0.004), Color(0.10, 0.16, 0.22), Color(0.12, 0.24, 0.36), 0.85, Vector3(mon_cx - 0.206, mon_cy - 0.012, mon_z + 0.017), parent)
	_emissive_box(Vector3(0.390, 0.128, 0.004), Color(0.11, 0.19, 0.25), Color(0.16, 0.34, 0.46), 0.90, Vector3(mon_cx + 0.080, mon_cy + 0.048, mon_z + 0.017), parent)
	_emissive_box(Vector3(0.390, 0.108, 0.004), Color(0.10, 0.15, 0.20), Color(0.14, 0.26, 0.36), 0.80, Vector3(mon_cx + 0.080, mon_cy - 0.082, mon_z + 0.017), parent)
	_emissive_box(Vector3(0.075, 0.012, 0.004), Color(0.75, 0.48, 0.22), Color(0.92, 0.58, 0.22), 1.35, Vector3(mon_cx + 0.220, mon_cy + 0.140, mon_z + 0.019), parent)
	_emissive_box(Vector3(0.010, 0.006, 0.004), Color(0.20, 0.85, 0.40), Color(0.24, 0.95, 0.46), 1.60, Vector3(mon_cx + 0.275, mon_cy - 0.168, mon_z + 0.014), parent)
	# Monitor neck + weighted desk base
	_prop_box(Vector3(0.048, 0.17, 0.036), frame_c, Vector3(mon_cx, desk_top_y + 0.085, mon_z - 0.014), parent, 0.38, false, false)
	_prop_box(Vector3(0.23, 0.014, 0.16), frame_c.darkened(0.06), Vector3(mon_cx, desk_top_y + 0.007, mon_z), parent, 0.38, false, false)
	# Mechanical keyboard + wrist rest + mouse
	_prop_box(Vector3(0.37, 0.016, 0.135), Color(0.17, 0.18, 0.20), Vector3(mon_cx, desk_top_y + 0.011, in_z0 + 0.43), parent, 0.48, false, false)
	_prop_box(Vector3(0.34, 0.009, 0.110), Color(0.27, 0.28, 0.31), Vector3(mon_cx, desk_top_y + 0.022, in_z0 + 0.425), parent, 0.54, false, false)
	_prop_box(Vector3(0.37, 0.011, 0.060), Color(0.24, 0.23, 0.22), Vector3(mon_cx, desk_top_y + 0.009, in_z0 + 0.535), parent, 0.82, false, false)
	_prop_box(Vector3(0.062, 0.024, 0.105), Color(0.21, 0.22, 0.24), Vector3(mon_cx + in_dir * 0.275, desk_top_y + 0.015, in_z0 + 0.45), parent, 0.44, false, false)
	# Articulated desk task lamp on outer rear corner of desk
	var dl_x := desk_cx - in_dir * 0.58
	var dl_z := in_z0 + 0.15
	_prop_box(Vector3(0.11, 0.016, 0.11), frame_c.darkened(0.10), Vector3(dl_x, desk_top_y + 0.008, dl_z), parent, 0.36, false, false)
	_prop_box(Vector3(0.018, 0.24, 0.018), frame_c, Vector3(dl_x, desk_top_y + 0.125, dl_z), parent, 0.34, false, false)
	_prop_box(Vector3(0.18, 0.018, 0.018), frame_c, Vector3(dl_x + in_dir * 0.08, desk_top_y + 0.25, dl_z + 0.04), parent, 0.34, false, false, -in_dir * 0.35)
	_prop_box(Vector3(0.12, 0.032, 0.068), frame_c.darkened(0.06), Vector3(dl_x + in_dir * 0.15, desk_top_y + 0.24, dl_z + 0.07), parent, 0.36, false, false, -in_dir * 0.35)
	_emissive_box(Vector3(0.10, 0.008, 0.052), Color(0.96, 0.90, 0.78), lamp_warm, 1.35, Vector3(dl_x + in_dir * 0.15, desk_top_y + 0.222, dl_z + 0.07), parent, -in_dir * 0.35)
	# Pen cup with colored pens + coffee mug with handle + open notebook + WALDEN lying on desk
	var cup_x := desk_cx - in_dir * 0.38
	_prop_box(Vector3(0.068, 0.095, 0.068), frame_c.lightened(0.06), Vector3(cup_x, desk_top_y + 0.048, in_z0 + 0.16), parent, 0.42, false, false)
	_prop_box(Vector3(0.010, 0.135, 0.010), Color(0.76, 0.26, 0.22), Vector3(cup_x - 0.012, desk_top_y + 0.072, in_z0 + 0.155), parent, 0.50, false, false, 0.20)
	_prop_box(Vector3(0.010, 0.140, 0.010), Color(0.24, 0.44, 0.68), Vector3(cup_x + 0.014, desk_top_y + 0.075, in_z0 + 0.168), parent, 0.50, false, false, -0.15)
	_prop_box(Vector3(0.009, 0.128, 0.009), Color(0.84, 0.68, 0.26), Vector3(cup_x + 0.002, desk_top_y + 0.068, in_z0 + 0.148), parent, 0.55, false, false, 0.10)
	var mug_x := desk_cx + in_dir * 0.54
	_prop_box(Vector3(0.072, 0.094, 0.072), Color(0.68, 0.34, 0.22), Vector3(mug_x, desk_top_y + 0.047, in_z0 + 0.25), parent, 0.42, false, false)
	_prop_box(Vector3(0.022, 0.048, 0.012), Color(0.68, 0.34, 0.22), Vector3(mug_x + in_dir * 0.044, desk_top_y + 0.047, in_z0 + 0.25), parent, 0.42, false, false)
	# Public-domain classic lying flat on outer side of desk: WALDEN (Thoreau)
	_add_flat_classic_book(parent, Vector3(desk_cx - in_dir * 0.48, desk_top_y, in_z0 + 0.44), Vector2(0.16, 0.22), 0.026, in_dir * 0.16, Color(0.24, 0.36, 0.26), gold_c, "WALDEN", "H. D. THOREAU")
	# Overhead Desk Bookshelf bridging both flanking bookcases flush at height 1.90 m
	var oh_d := 0.32
	var oh_z := in_z0 + 0.02 + oh_d * 0.5
	_prop_box(Vector3(desk_w, 0.44, 0.024), frame_c.darkened(0.08), Vector3(desk_cx, ftop + 1.68, in_z0 + 0.032), parent, 0.62, false, false)
	_prop_box(Vector3(desk_w, 0.028, oh_d), wood_c.darkened(0.04), Vector3(desk_cx, ftop + 1.48, oh_z), parent, 0.58, false, true)
	_prop_box(Vector3(desk_w, 0.036, oh_d + 0.012), wood_c, Vector3(desk_cx, ftop + unit_h - 0.018, oh_z + 0.006), parent, 0.56, false, true)
	_prop_box(Vector3(0.028, 0.40, oh_d - 0.02), frame_c, Vector3(desk_cx, ftop + 1.68, oh_z), parent, 0.54, false, false)
	# Slim aluminum under-shelf LED diffuser channel over desktop
	_prop_box(Vector3(1.16, 0.014, 0.044), frame_c.darkened(0.06), Vector3(desk_cx, ftop + 1.462, in_z0 + 0.24), parent, 0.38, false, false)
	_emissive_box(Vector3(1.10, 0.008, 0.028), Color(0.96, 0.91, 0.80), lamp_warm, 1.30, Vector3(desk_cx, ftop + 1.454, in_z0 + 0.24), parent)
	var oh_classics_l: Array = [{"title": "THE ILIAD", "w": 0.044, "h": 0.236, "col": Color(0.52, 0.36, 0.24), "band": gold_c}]
	var oh_classics_r: Array = [{"title": "JANE EYRE", "w": 0.042, "h": 0.232, "col": Color(0.38, 0.24, 0.32), "band": gold_c}]
	_fill_bookshelf_row_x(parent, desk_cx - 0.35, 0.64, ftop + 1.494, oh_z + 0.015, oh_d - 0.10, 41, oh_classics_l)
	_fill_bookshelf_row_x(parent, desk_cx + 0.35, 0.64, ftop + 1.494, oh_z + 0.015, oh_d - 0.10, 53, oh_classics_r)
	# Swivel task chair tucked neatly at desk facing South (-Z)
	_build_task_chair(parent, Vector3(mon_cx, ftop, in_z0 + 0.90), PI + in_dir * 0.12)

	# --- 4. WOVEN AREA RUG grounding the open floor while keeping North walkway clean ---
	var rug_cx := out_x + in_dir * 3.45
	var rug_cz := in_z0 + 1.60
	_prop_box(Vector3(3.24, 0.011, 1.14), Color(0.28, 0.26, 0.24), Vector3(rug_cx, ftop + 0.0055, rug_cz), parent, 0.96, false, false)
	_prop_box(Vector3(3.06, 0.013, 0.98), Color(0.39, 0.35, 0.32), Vector3(rug_cx, ftop + 0.0065, rug_cz), parent, 0.96, false, false)
	for rx: float in [-1.42, 1.42]:
		_prop_box(Vector3(0.055, 0.014, 0.98), Color(0.52, 0.38, 0.30), Vector3(rug_cx + rx, ftop + 0.007, rug_cz), parent, 0.96, false, false)

func _build_h2_basement(hab_root: Node3D, has_west_tunnel: bool, has_east_tunnel: bool) -> Node3D:
	var root := Node3D.new()
	root.name = "H2_Basement"
	root.add_to_group("review_basement")
	hab_root.add_child(root)
	var y0 := BASEMENT_Y
	var h := LIVING_Y - y0 # floor-to-ceiling: meets underside of living floor slab seamlessly
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	const BASEMENT_DOOR_H := 2.10
	var door_top_y := basement_top + BASEMENT_DOOR_H
	var header_h := (y0 + h) - door_top_y
	var sd: Dictionary = _stair_dims()
	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	var wz1 := H2_Z1 + t2

	const LAB_Z := -0.8
	const NORTH_Z := 0.8
	var hall_w := (NORTH_Z - t2) - (LAB_Z + t2) # 1.30 m clear basement hallway diameter
	_floor(root, H2_X0, H2_X1, LAB_Z + t2, NORTH_Z - t2, y0, SPINE_FLOOR_COL, 2)
	if has_west_tunnel:
		_add_prefab_door(root, Vector2(wx0, 0.0), basement_top, TUNNEL_DOOR_W, TUNNEL_DOOR_H, "HATCH", "x", 1.0)
	else:
		_draw_tunnel_rect(root, H2_X0, 1.0, basement_top, hall_w, BASEMENT_DOOR_H, "TUNNEL W")
	if has_east_tunnel:
		_add_prefab_door(root, Vector2(wx1, 0.0), basement_top, TUNNEL_DOOR_W, TUNNEL_DOOR_H, "HATCH", "x", 1.0)
	else:
		_draw_tunnel_rect(root, H2_X1, -1.0, basement_top, hall_w, BASEMENT_DOOR_H, "TUNNEL E")

	# South labs: 4 equal bays (5.275 m clear interior width each); middle B|C divider aligned at x = 0.0
	const LAB_DIVS := [-5.575, 0.0, 5.575]
	const LAB_DOOR_HALF := 0.525
	var lab_doors := [
		(H2_X0 + (LAB_DIVS[0] - t2)) * 0.5,
		((LAB_DIVS[0] + t2) + (LAB_DIVS[1] - t2)) * 0.5,
		((LAB_DIVS[1] + t2) + (LAB_DIVS[2] - t2)) * 0.5,
		((LAB_DIVS[2] + t2) + H2_X1) * 0.5,
	]
	var lab_jamb := LAB_DOOR_HALF
	var seg_start := wx0
	for dx: float in lab_doors:
		_wall_z(root, LAB_Z, seg_start, dx - lab_jamb, y0, h)
		_wall_z(root, LAB_Z, dx - lab_jamb, dx + lab_jamb, door_top_y, header_h)
		_add_prefab_door(root, Vector2(dx, LAB_Z), basement_top, LAB_DOOR_HALF * 2.0, BASEMENT_DOOR_H, "SLIDE", "z", 1.0)
		seg_start = dx + lab_jamb
	_wall_z(root, LAB_Z, seg_start, wx1, y0, h)

	# Lab dividers (floor-to-ceiling; embed into SHELL_S and LAB_N centerlines)
	for div_x: float in LAB_DIVS:
		_wall_x(root, div_x, wz0, LAB_Z, y0, h)
		_csg_t_into_z(div_x, LAB_Z, y0, h, true) # T:LAB_N|LAB_DIV (/SPINE flat)
		_csg_t_into_z(div_x, wz0, y0, h, false) # T:SHELL_S|LAB_DIV
	_csg_t_into_x(LAB_Z, wx0, y0, h, false) # T:SHELL_W|LAB_N (/LAB_A + /SPINE)
	_csg_t_into_x(LAB_Z, wx1, y0, h, true) # T:SHELL_E|LAB_N (/PLAYER_LAB + /SPINE)

	# Player lab closest to stair (east) — sealed cleanroom concrete/resin floors
	_lab_bay(root, -11.0, LAB_DIVS[0], -5.1, LAB_Z, y0, h, Color(0.41, 0.44, 0.47), "CREW LAB A\n(TBD · S2)")
	_lab_bay(root, LAB_DIVS[0], LAB_DIVS[1], -5.1, LAB_Z, y0, h, Color(0.43, 0.42, 0.46), "CREW LAB B\n(TBD · S2)")
	_lab_bay(root, LAB_DIVS[1], LAB_DIVS[2], -5.1, LAB_Z, y0, h, Color(0.46, 0.42, 0.40), "CREW LAB C\n(TBD · S2)")
	_lab_bay(root, LAB_DIVS[2], 11.0, -5.1, LAB_Z, y0, h, Color(0.38, 0.45, 0.41), "PLAYER LAB\n(agronomy)")

	_label("STAIR ↑", Vector3(sd.end_x + 0.4, y0 + 0.55, STAIR_Z), root, 24)

	# North-west rooms merge directly with SHELL_N (wz1) and share a continuous south wall (NORTH_Z)
	# NW corner: Storm Haven (−11.0..−6.7); East of it: Medical Room (−6.7..−2.4)
	const NORTH_DIV_X := -6.7
	const MED_EAST_X := -2.4
	var storm_door_x := (H2_X0 + NORTH_DIV_X) * 0.5
	var med_door_x := (NORTH_DIV_X + MED_EAST_X) * 0.5
	var storm_jamb := 0.5
	var med_jamb := LAB_DOOR_HALF

	# Continuous NORTH_Z crossbar from SHELL_W to MED_EAST_X, closing above both doors
	_wall_z(root, NORTH_Z, wx0, storm_door_x - storm_jamb, y0, h)
	_wall_z(root, NORTH_Z, storm_door_x - storm_jamb, storm_door_x + storm_jamb, door_top_y, header_h)
	_add_prefab_door(root, Vector2(storm_door_x, NORTH_Z), basement_top, 1.0, BASEMENT_DOOR_H, "HATCH", "z", 1.0)

	_wall_z(root, NORTH_Z, storm_door_x + storm_jamb, med_door_x - med_jamb, y0, h)
	_wall_z(root, NORTH_Z, med_door_x - med_jamb, med_door_x + med_jamb, door_top_y, header_h)
	_add_prefab_door(root, Vector2(med_door_x, NORTH_Z), basement_top, LAB_DOOR_HALF * 2.0, BASEMENT_DOOR_H, "SLIDE", "z", 1.0)

	_wall_z(root, NORTH_Z, med_door_x + med_jamb, MED_EAST_X, y0, h)

	# North-room vertical partitions (embed into NORTH_Z and SHELL_N)
	_wall_x(root, NORTH_DIV_X, NORTH_Z, wz1, y0, h)
	_wall_x(root, MED_EAST_X, NORTH_Z, wz1, y0, h)

	# T-junctions & outer L corner for north rooms
	_csg_t_into_x(NORTH_Z, wx0, y0, h, false) # T:SHELL_W|NORTH_Z (/SPINE + /STORM_HAVEN)
	_csg_t_into_z(NORTH_DIV_X, NORTH_Z, y0, h, false) # T:NORTH_Z|DIV (/STORM_HAVEN + /MEDICAL; /SPINE flat)
	_csg_t_into_z(NORTH_DIV_X, wz1, y0, h, true) # T:SHELL_N|DIV (/STORM_HAVEN + /MEDICAL)
	_csg_t_into_z(MED_EAST_X, wz1, y0, h, true) # T:SHELL_N|MED_E (/MEDICAL + /STORAGE)
	_csg_outer_l(MED_EAST_X, NORTH_Z, y0, h) # Medical SE outer L corner facing hallway/storage

	# Storm Haven (NW corner)
	_floor(root, H2_X0, NORTH_DIV_X, NORTH_Z, H2_Z1, y0, Color(0.31, 0.33, 0.36), 2)
	_fillet_room_corners(H2_X0, NORTH_DIV_X, NORTH_Z, H2_Z1, y0, h, false, true, true, false)
	_label("STORM HAVEN", Vector3((H2_X0 + NORTH_DIV_X) * 0.5, BASEMENT_CEIL_Y - 0.30, (NORTH_Z + H2_Z1) * 0.5), root, 28)

	# Medical Room (east of Storm Haven)
	_floor(root, NORTH_DIV_X, MED_EAST_X, NORTH_Z, H2_Z1, y0, Color(0.51, 0.55, 0.56), 2)
	_fillet_room_corners(NORTH_DIV_X, MED_EAST_X, NORTH_Z, H2_Z1, y0, h, true, true, true, false)
	_label("MEDICAL ROOM", Vector3((NORTH_DIV_X + MED_EAST_X) * 0.5, BASEMENT_CEIL_Y - 0.30, (NORTH_Z + H2_Z1) * 0.5), root, 28)

	# Open storage — spans east of Medical Room and meets spine floor flush at NORTH_Z - t2 (no E-W gap)
	_floor(root, MED_EAST_X, H2_X1, NORTH_Z - t2, H2_Z1, y0, SPINE_FLOOR_COL, 2)
	# Two cheap 3D-printed lavacrete support columns halfway between LAB_Z (-0.80) and SHELL_N (+5.50) -> z = 2.35
	for col_x: float in [2.35, 6.70]:
		var col_h := BASEMENT_CEIL_Y - y0
		var col_mi := MeshInstance3D.new()
		var col_m := CylinderMesh.new()
		col_m.top_radius = 0.20
		col_m.bottom_radius = 0.22
		col_m.height = col_h
		col_m.radial_segments = 24
		col_mi.mesh = col_m
		col_mi.material_override = _ensure_print_mat()
		col_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		col_mi.position = Vector3(col_x, y0 + col_h * 0.5, 2.35)
		var col_body := StaticBody3D.new()
		col_body.collision_layer = 1
		col_body.collision_mask = 0
		var col_cs := CollisionShape3D.new()
		var col_shape := CylinderShape3D.new()
		col_shape.radius = 0.21
		col_shape.height = col_h
		col_cs.shape = col_shape
		col_body.add_child(col_cs)
		col_mi.add_child(col_body)
		root.add_child(col_mi)
		# Flared bearing capital pad directly under steel girder
		_box(Vector3(0.56, 0.10, 0.56), Color(0.38, 0.36, 0.34), Vector3(col_x, BASEMENT_CEIL_Y - 0.14, 2.35), root, 1.0, false)
	_label("SHARED STORAGE / LIGHT WORKSHOP\n(open to spine — no door)", Vector3(4.2, y0 + 1.5, 3.1), root, 28)
	_label("BASEMENT", Vector3(0, y0 + h + 0.3, -5.7), root, 32)
	return root

func _lab_bay(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	y0: float,
	h: float,
	color: Color,
	title: String
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, color, 2)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	_fillet_room_corners(x0, x1, z0, z1, y0, h, part_x0, part_x1, part_z0, true)
	_label(title, Vector3((x0 + x1) * 0.5, BASEMENT_CEIL_Y - 0.30, (z0 + z1) * 0.5), parent, 26)

func _build_stair_stack(hab_root: Node3D) -> Node3D:
	## Steep W–E ship's stair: open steel treads, sloped stringers/handrails + ramp collider
	var root := Node3D.new()
	root.name = "StairStack"
	hab_root.add_child(root)
	var sd: Dictionary = _stair_dims()
	var steps: int = sd.steps
	var rise: float = sd.rise
	var run: float = sd.run
	var width: float = sd.width
	var living_top: float = sd.living_top
	var start_x: float = sd.start_x
	var end_x: float = sd.end_x
	var basement_top: float = sd.basement_top
	var z: float = sd.z

	var run_len: float = float(steps) * run
	var ramp_angle := atan(sd.drop / run_len)
	var ramp_len := sqrt(sd.drop * sd.drop + run_len * run_len)
	var mid_y := (living_top + basement_top) * 0.5
	var mid_x := (start_x + end_x) * 0.5
	# Offset ramp center along its exact surface normal so top-west corner meets (start_x, living_top) flush
	var ramp_t := 0.08
	var ramp_pos := Vector3(
		mid_x - sin(ramp_angle) * ramp_t * 0.5,
		mid_y - cos(ramp_angle) * ramp_t * 0.5 + 0.004,
		z
	)
	var ramp := _box(
		Vector3(ramp_len, ramp_t, width * 0.94),
		STEEL.darkened(0.32),
		ramp_pos,
		root,
		1.0,
		true
	)
	# −X end higher (west top); descending eastward (+X); invisible collider for open-riser treads
	ramp.rotation.z = -ramp_angle
	ramp.mesh = null

	var tread_d := run * 1.15
	var tread_t := 0.045
	for i in range(steps):
		var step_top := living_top - (float(i) + 0.5) * rise
		var x := start_x + (float(i) + 0.5) * run
		_box(
			Vector3(tread_d, tread_t, width),
			STEEL.lightened(0.14),
			Vector3(x, step_top - tread_t * 0.5, z),
			root,
			1.0,
			false
		)
		_box(
			Vector3(0.035, 0.015, width * 0.96),
			Color(0.85, 0.7, 0.25),
			Vector3(x + tread_d * 0.42, step_top + 0.005, z),
			root,
			1.0,
			false
		)

	# Sloped ship's-stair stringers, handrails, and stanchions on both sides.
	# Visual sloped rails/stringers have collide=false so the player capsule never floor-snaps or
	# wedges on the 56.2deg tilted ends; strictly vertical guard colliders handle side containment.
	for side: float in [-1.0, 1.0]:
		var sz: float = z + side * (width * 0.5 + 0.04)
		var stringer := _box(
			Vector3(ramp_len, 0.22, 0.07),
			STEEL.darkened(0.18),
			Vector3(mid_x, mid_y - 0.04, sz),
			root,
			1.0,
			false
		)
		stringer.rotation.z = -ramp_angle
		var rail := _box(
			Vector3(ramp_len, 0.05, 0.05),
			Color(0.82, 0.68, 0.28),
			Vector3(mid_x, mid_y + 0.88, sz),
			root,
			1.0,
			false
		)
		rail.rotation.z = -ramp_angle
		for frac: float in [0.06, 0.5, 0.94]:
			var px := lerpf(start_x, end_x, frac)
			var py := lerpf(living_top, basement_top, frac)
			_box(Vector3(0.04, 0.92, 0.04), STEEL, Vector3(px, py + 0.44, sz), root, 1.0, false)
		# Clean vertical side-guide collider inset 8 cm from top/bottom landings (zero end snag)
		var guide_len := maxf(0.4, run_len - 0.16)
		var guide_h: float = float(sd.drop) + 0.65
		var guide := _box(
			Vector3(guide_len, guide_h, 0.06),
			STEEL,
			Vector3(mid_x, basement_top + guide_h * 0.5, sz + side * 0.02),
			root,
			1.0,
			true
		)
		guide.mesh = null

	# Ground-floor stairwell safety guardrail along the NORTH and EAST edges of the floor opening
	# (West side remains open for stair entry; South side backs onto the private/common wall)
	var well_x0: float = start_x
	var well_x1: float = end_x + 0.15
	var well_z0: float = z - width * 0.5 - 0.10
	var well_z1: float = z + width * 0.5 + 0.10
	var guard_h := 1.02
	var guard_z_n := well_z1 + 0.025
	var guard_x_e := well_x1 + 0.025
	var rail_col := Color(0.82, 0.68, 0.28)
	var post_col := STEEL.darkened(0.08)

	# North safety rail (x from well_x0 to guard_x_e along z = guard_z_n)
	var n_len := guard_x_e - well_x0 + 0.045
	var n_cx := (well_x0 + guard_x_e) * 0.5
	_box(Vector3(n_len, 0.05, 0.05), rail_col, Vector3(n_cx, living_top + guard_h, guard_z_n), root, 1.0, false)
	_box(Vector3(n_len, 0.032, 0.032), post_col, Vector3(n_cx, living_top + guard_h * 0.52, guard_z_n), root, 1.0, false)
	_box(Vector3(n_len, 0.10, 0.035), STEEL.darkened(0.22), Vector3(n_cx, living_top + 0.05, guard_z_n), root, 1.0, false)
	for px: float in [well_x0, (well_x0 + guard_x_e) * 0.5, guard_x_e]:
		_box(Vector3(0.045, guard_h, 0.045), post_col, Vector3(px, living_top + guard_h * 0.5, guard_z_n), root, 1.0, false)
	var n_col := _box(Vector3(n_len, guard_h + 0.08, 0.08), post_col, Vector3(n_cx, living_top + (guard_h + 0.08) * 0.5, guard_z_n), root, 1.0, true)
	n_col.mesh = null

	# East safety rail (z from well_z0 - 0.025 to guard_z_n along x = guard_x_e)
	var e_z0 := well_z0 - 0.025
	var e_len := guard_z_n - e_z0 + 0.045
	var e_cz := (e_z0 + guard_z_n) * 0.5
	_box(Vector3(0.05, 0.05, e_len), rail_col, Vector3(guard_x_e, living_top + guard_h, e_cz), root, 1.0, false)
	_box(Vector3(0.032, 0.032, e_len), post_col, Vector3(guard_x_e, living_top + guard_h * 0.52, e_cz), root, 1.0, false)
	_box(Vector3(0.035, 0.10, e_len), STEEL.darkened(0.22), Vector3(guard_x_e, living_top + 0.05, e_cz), root, 1.0, false)
	for pz: float in [e_z0, (e_z0 + guard_z_n) * 0.5]:
		_box(Vector3(0.045, guard_h, 0.045), post_col, Vector3(guard_x_e, living_top + guard_h * 0.5, pz), root, 1.0, false)
	var e_col := _box(Vector3(0.08, guard_h + 0.08, e_len), post_col, Vector3(guard_x_e, living_top + (guard_h + 0.08) * 0.5, e_cz), root, 1.0, true)
	e_col.mesh = null

	_label("STAIR", Vector3(start_x - 0.2, living_top + 1.2, z), root, 22)
	print(
		"Stair W–E ship: steps=", steps,
		" rise=", snappedf(rise, 0.001),
		" run=", run,
		" angle=", snappedf(rad_to_deg(ramp_angle), 0.1), "deg",
		" drop=", snappedf(sd.drop, 0.01),
		" x ", snappedf(start_x, 0.01), "→", snappedf(end_x, 0.01),
		" z=", z
	)
	return root

const ROOF_PANEL_COUNT := 24

func _roof_panel_rise(px_mid: float) -> float:
	## Authentic CHAPEA stepped north-south span heights differentiating architectural zones
	var ax := absf(px_mid)
	if ax < 2.85:
		return 1.34
	elif ax < 5.65:
		return 1.12
	elif ax < 8.50:
		return 0.90
	return 0.68

func _roof_arch_profile(z: float) -> float:
	## North-south barrel arch profile (0 at south/north outer shell eaves, north-biased crown)
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var z_mid := (oz0 + oz1) * 0.5
	var z_half := (oz1 - oz0) * 0.5
	var nz := clampf((z - z_mid) / z_half, -1.0, 1.0)
	return pow(maxf(0.0, 1.0 - nz * nz), 0.78) * (1.0 + 0.16 * nz)

func _roof_panel_y(rise: float, z: float, u: float) -> float:
	var y_eave := LIVING_Y + LIVING_WALL_H
	var az := _roof_arch_profile(z)
	var belly := 0.032 * maxf(0.0, 1.0 - u * u) * az
	return y_eave + rise * az + belly

func _roof_inner_y(x: float, z: float) -> float:
	## Exact underside height of the narrow north-south 3D-printed lavacrete panel at (x, z)
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)
	var idx := clampi(int(floorf((x - ox0) / pitch)), 0, ROOF_PANEL_COUNT - 1)
	var px0 := ox0 + float(idx) * pitch
	var px_mid := px0 + pitch * 0.5
	var u := clampf((x - px_mid) / (pitch * 0.5), -1.0, 1.0)
	return _roof_panel_y(_roof_panel_rise(px_mid), z, u)

func _st_flat_quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
	st.set_normal(n)
	st.add_vertex(a)
	st.set_normal(n)
	st.add_vertex(b)
	st.set_normal(n)
	st.add_vertex(c)
	st.set_normal(n)
	st.add_vertex(a)
	st.set_normal(n)
	st.add_vertex(c)
	st.set_normal(n)
	st.add_vertex(d)

func _st_smooth_quad(
	st: SurfaceTool,
	a: Vector3, na: Vector3,
	b: Vector3, nb: Vector3,
	c: Vector3, nc: Vector3,
	d: Vector3, nd: Vector3
) -> void:
	st.set_normal(na)
	st.add_vertex(a)
	st.set_normal(nb)
	st.add_vertex(b)
	st.set_normal(nc)
	st.add_vertex(c)
	st.set_normal(na)
	st.add_vertex(a)
	st.set_normal(nc)
	st.add_vertex(c)
	st.set_normal(nd)
	st.add_vertex(d)

func _panel_normal(rise: float, z: float, u: float, half_w: float, is_top: bool) -> Vector3:
	var eps_z := 0.04
	var dz := (_roof_panel_y(rise, z + eps_z, u) - _roof_panel_y(rise, z - eps_z, u)) / (2.0 * eps_z)
	var eps_u := 0.04
	var dx := (_roof_panel_y(rise, z, u + eps_u) - _roof_panel_y(rise, z, u - eps_u)) / (2.0 * eps_u * half_w)
	if is_top:
		return Vector3(-dx, 1.0, -dz).normalized()
	return Vector3(dx, -1.0, dz).normalized()

func _build_h2_roof(hab_root: Node3D) -> void:
	## Authentic CHAPEA roof: 24 narrow (~0.94 m / 3 ft) 3D-printed lavacrete arched panels
	## spanning north-south side-by-side with stepped bay heights, continuous recessed dark
	## joint seals, hidden double-sided photon-tight barrier liner, and seamless spandrels.
	var root := Node3D.new()
	root.name = "H2_Roof"
	root.add_to_group("review_living")
	root.add_to_group("review_roof")
	hab_root.add_child(root)

	var t2 := WALL_T * 0.5
	var wx0 := H2_X0 - t2
	var wx1 := H2_X1 + t2
	var wz0 := H2_Z0 - t2
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var y_eave := LIVING_Y + LIVING_WALL_H

	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)
	var gap := 0.015 # 3.0 cm crisp architectural reveal groove between adjacent N-S spans
	var overhang := 0.02 # 2.0 cm exterior drip-edge overhang so roof fascia never coplanar-overlaps outer walls
	var roof_z0 := oz0 - overhang
	var roof_z1 := oz1 + overhang
	var panel_t := 0.24
	var z_segs := 24
	var u_segs := 4

	var st_panels := SurfaceTool.new()
	st_panels.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_seals := SurfaceTool.new()
	st_seals.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_barrier := SurfaceTool.new()
	st_barrier.begin(Mesh.PRIMITIVE_TRIANGLES)

	for i in range(ROOF_PANEL_COUNT):
		var slot_x0 := ox0 + float(i) * pitch
		var slot_x1 := slot_x0 + pitch
		var px0 := (slot_x0 - overhang) if i == 0 else (slot_x0 + gap)
		var px1 := (slot_x1 + overhang) if i == ROOF_PANEL_COUNT - 1 else (slot_x1 - gap)
		var px_mid := (slot_x0 + slot_x1) * 0.5
		var half_w := maxf(0.1, (px1 - px0) * 0.5)
		var rise := _roof_panel_rise(px_mid)

		for iz in range(z_segs):
			var za := lerpf(roof_z0, roof_z1, float(iz) / float(z_segs))
			var zb := lerpf(roof_z0, roof_z1, float(iz + 1) / float(z_segs))

			# Curved underside soffit + outer armored top (4 cross-strips per narrow panel for concave belly)
			for iu in range(u_segs):
				var ua := lerpf(-1.0, 1.0, float(iu) / float(u_segs))
				var ub := lerpf(-1.0, 1.0, float(iu + 1) / float(u_segs))
				var xa := lerpf(px0, px1, float(iu) / float(u_segs))
				var xb := lerpf(px0, px1, float(iu + 1) / float(u_segs))

				var y00 := _roof_panel_y(rise, za, ua)
				var y10 := _roof_panel_y(rise, za, ub)
				var y01 := _roof_panel_y(rise, zb, ua)
				var y11 := _roof_panel_y(rise, zb, ub)

				var n00_b := _panel_normal(rise, za, ua, half_w, false)
				var n10_b := _panel_normal(rise, za, ub, half_w, false)
				var n01_b := _panel_normal(rise, zb, ua, half_w, false)
				var n11_b := _panel_normal(rise, zb, ub, half_w, false)
				# Underside soffit (-Y)
				_st_smooth_quad(
					st_panels,
					Vector3(xa, y00, za), n00_b,
					Vector3(xa, y01, zb), n01_b,
					Vector3(xb, y11, zb), n11_b,
					Vector3(xb, y10, za), n10_b
				)

				var n00_t := _panel_normal(rise, za, ua, half_w, true)
				var n10_t := _panel_normal(rise, za, ub, half_w, true)
				var n01_t := _panel_normal(rise, zb, ua, half_w, true)
				var n11_t := _panel_normal(rise, zb, ub, half_w, true)
				# Top exterior shell (+Y)
				_st_smooth_quad(
					st_panels,
					Vector3(xa, y00 + panel_t, za), n00_t,
					Vector3(xb, y10 + panel_t, za), n10_t,
					Vector3(xb, y11 + panel_t, zb), n11_t,
					Vector3(xa, y01 + panel_t, zb), n01_t
				)

			# Continuous internal photon-tight shadow barrier embedded mid-thickness inside each span
			var yb0 := _roof_panel_y(rise, za, 0.0) + 0.11
			var yb1 := _roof_panel_y(rise, zb, 0.0) + 0.11
			_st_flat_quad(
				st_barrier,
				Vector3(slot_x0 - 0.02, yb0, za),
				Vector3(slot_x1 + 0.02, yb0, za),
				Vector3(slot_x1 + 0.02, yb1, zb),
				Vector3(slot_x0 - 0.02, yb1, zb),
				Vector3(0.0, 1.0, 0.0)
			)

			# Crisp vertical side cheeks (-X and +X) exposing panel edges & CHAPEA height steps
			var ya_edge := _roof_panel_y(rise, za, -1.0)
			var yb_edge := _roof_panel_y(rise, zb, -1.0)
			_st_flat_quad(
				st_panels,
				Vector3(px0, ya_edge, za),
				Vector3(px0, ya_edge + panel_t, za),
				Vector3(px0, yb_edge + panel_t, zb),
				Vector3(px0, yb_edge, zb),
				Vector3(-1.0, 0.0, 0.0)
			)
			_st_flat_quad(
				st_panels,
				Vector3(px1, yb_edge, zb),
				Vector3(px1, yb_edge + panel_t, zb),
				Vector3(px1, ya_edge + panel_t, za),
				Vector3(px1, ya_edge, za),
				Vector3(1.0, 0.0, 0.0)
			)

		# South & north panel end caps at eaves
		var ye_s := _roof_panel_y(rise, roof_z0, 0.0)
		var ye_n := _roof_panel_y(rise, roof_z1, 0.0)
		_st_flat_quad(
			st_panels,
			Vector3(px1, ye_s, roof_z0),
			Vector3(px1, ye_s + panel_t, roof_z0),
			Vector3(px0, ye_s + panel_t, roof_z0),
			Vector3(px0, ye_s, roof_z0),
			Vector3(0.0, 0.0, -1.0)
		)
		_st_flat_quad(
			st_panels,
			Vector3(px0, ye_n, roof_z1),
			Vector3(px0, ye_n + panel_t, roof_z1),
			Vector3(px1, ye_n + panel_t, roof_z1),
			Vector3(px1, ye_n, roof_z1),
			Vector3(0.0, 0.0, 1.0)
		)

		# Continuous dark recessed joint seal between panel i and panel i+1 (100% solid, zero gaps)
		if i < ROOF_PANEL_COUNT - 1:
			var seam_x := slot_x1
			var rise_next := _roof_panel_rise(slot_x1 + pitch * 0.5)
			var s_x0 := seam_x - gap - 0.025
			var s_x1 := seam_x + gap + 0.025
			for iz in range(z_segs):
				var za := lerpf(roof_z0, roof_z1, float(iz) / float(z_segs))
				var zb := lerpf(roof_z0, roof_z1, float(iz + 1) / float(z_segs))
				var ya_lo := minf(_roof_panel_y(rise, za, 1.0), _roof_panel_y(rise_next, za, -1.0)) + 0.055
				var yb_lo := minf(_roof_panel_y(rise, zb, 1.0), _roof_panel_y(rise_next, zb, -1.0)) + 0.055
				var ya_hi := maxf(_roof_panel_y(rise, za, 1.0), _roof_panel_y(rise_next, za, -1.0)) + panel_t - 0.015
				var yb_hi := maxf(_roof_panel_y(rise, zb, 1.0), _roof_panel_y(rise_next, zb, -1.0)) + panel_t - 0.015
				# Recessed dark seal underside (shadow groove)
				_st_flat_quad(
					st_seals,
					Vector3(s_x0, ya_lo, za),
					Vector3(s_x0, yb_lo, zb),
					Vector3(s_x1, yb_lo, zb),
					Vector3(s_x1, ya_lo, za),
					Vector3(0.0, -1.0, 0.0)
				)
				# Top weather seal
				_st_flat_quad(
					st_seals,
					Vector3(s_x0, ya_hi, za),
					Vector3(s_x1, ya_hi, za),
					Vector3(s_x1, yb_hi, zb),
					Vector3(s_x0, yb_hi, zb),
					Vector3(0.0, 1.0, 0.0)
				)
				# Continuous vertical closure wall along every step & seam (zero threshold holes!)
				var face_n := Vector3(-1.0, 0.0, 0.0) if rise_next >= rise else Vector3(1.0, 0.0, 0.0)
				if rise_next >= rise:
					_st_flat_quad(
						st_seals,
						Vector3(seam_x, ya_lo - 0.02, za),
						Vector3(seam_x, ya_hi + 0.01, za),
						Vector3(seam_x, yb_hi + 0.01, zb),
						Vector3(seam_x, yb_lo - 0.02, zb),
						face_n
					)
				else:
					_st_flat_quad(
						st_seals,
						Vector3(seam_x, yb_lo - 0.02, zb),
						Vector3(seam_x, yb_hi + 0.01, zb),
						Vector3(seam_x, ya_hi + 0.01, za),
						Vector3(seam_x, ya_lo - 0.02, za),
						face_n
					)
				# Also bridge the vertical step inside the hidden photon barrier
				_st_flat_quad(
					st_barrier,
					Vector3(seam_x, ya_lo - 0.02, za),
					Vector3(seam_x, ya_hi + 0.01, za),
					Vector3(seam_x, yb_hi + 0.01, zb),
					Vector3(seam_x, yb_lo - 0.02, zb),
					Vector3(-1.0, 0.0, 0.0)
				)
			# South & north end caps sealing every panel seam right at the eaves
			var ye_lo_s := y_eave - 0.04
			var ye_hi_s := y_eave + panel_t - 0.01
			_st_flat_quad(st_seals, Vector3(s_x1, ye_lo_s, roof_z0), Vector3(s_x1, ye_hi_s, roof_z0), Vector3(s_x0, ye_hi_s, roof_z0), Vector3(s_x0, ye_lo_s, roof_z0), Vector3(0.0, 0.0, -1.0))
			_st_flat_quad(st_seals, Vector3(s_x0, ye_lo_s, roof_z1), Vector3(s_x0, ye_hi_s, roof_z1), Vector3(s_x1, ye_hi_s, roof_z1), Vector3(s_x1, ye_lo_s, roof_z1), Vector3(0.0, 0.0, 1.0))

	# Hidden perimeter eave drop-skirt centered inside SHELL_S/N/W/E wall thickness (blocks 100% of low sun/corner leaks)
	var sk_bot := y_eave - 0.14
	var sk_top := y_eave + 0.14
	_st_flat_quad(st_barrier, Vector3(wx0, sk_bot, wz0), Vector3(wx0, sk_top, wz0), Vector3(wx1, sk_top, wz0), Vector3(wx1, sk_bot, wz0), Vector3(0.0, 0.0, -1.0))
	_st_flat_quad(st_barrier, Vector3(wx1, sk_bot, H2_Z1 + t2), Vector3(wx1, sk_top, H2_Z1 + t2), Vector3(wx0, sk_top, H2_Z1 + t2), Vector3(wx0, sk_bot, H2_Z1 + t2), Vector3(0.0, 0.0, 1.0))
	_st_flat_quad(st_barrier, Vector3(wx0, sk_bot, wz0), Vector3(wx0, sk_top, wz0), Vector3(wx0, sk_top, H2_Z1 + t2), Vector3(wx0, sk_bot, H2_Z1 + t2), Vector3(-1.0, 0.0, 0.0))
	_st_flat_quad(st_barrier, Vector3(wx1, sk_bot, H2_Z1 + t2), Vector3(wx1, sk_top, H2_Z1 + t2), Vector3(wx1, sk_top, wz0), Vector3(wx1, sk_bot, wz0), Vector3(1.0, 0.0, 0.0))

	var mi_panels := MeshInstance3D.new()
	mi_panels.name = "RoofLavacretePanels"
	mi_panels.mesh = st_panels.commit()
	mi_panels.material_override = _ensure_roof_print_mat()
	mi_panels.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_panels)
	mi_panels.create_trimesh_collision()

	var mi_seals := MeshInstance3D.new()
	mi_seals.name = "RoofJointSeals"
	mi_seals.mesh = st_seals.commit()
	mi_seals.material_override = _mat(Color(0.20, 0.19, 0.19), 0.90)
	mi_seals.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_seals)

	var barrier_mat := StandardMaterial3D.new()
	barrier_mat.albedo_color = Color(0.14, 0.13, 0.13)
	barrier_mat.roughness = 1.0
	barrier_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var mi_barrier := MeshInstance3D.new()
	mi_barrier.name = "RoofLightBarrier"
	mi_barrier.mesh = st_barrier.commit()
	mi_barrier.material_override = barrier_mat
	mi_barrier.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_barrier)

func _trim_csg_to_roof() -> void:
	## Subtract the vaulted exterior roof volume from _print_csg so every shell wall, interior
	## partition, rounded cove, and bullnose extends seamlessly from floor to ceiling with zero seam.
	if _print_csg == null:
		return
	var ox0 := H2_X0 - WALL_T
	var ox1 := H2_X1 + WALL_T
	var oz0 := H2_Z0 - WALL_T
	var oz1 := H2_Z1 + WALL_T
	var y_eave := LIVING_Y + LIVING_WALL_H
	var pitch := (ox1 - ox0) / float(ROOF_PANEL_COUNT)

	# Group contiguous roof panels that share the same arch rise into X zones
	var zones: Array = []
	for i in range(ROOF_PANEL_COUNT):
		var sx0 := ox0 + float(i) * pitch
		var sx1 := sx0 + pitch
		var rise := _roof_panel_rise((sx0 + sx1) * 0.5)
		if zones.size() > 0 and is_equal_approx(float(zones[-1]["rise"]), rise):
			zones[-1]["x1"] = sx1
		else:
			zones.append({"x0": sx0, "x1": sx1, "rise": rise})

	var z_segs := 24
	var y_embed := 0.06 # tuck wall tops 6 cm into the 24 cm thick roof slab (zero gaps, zero poke-through)
	var y_top := y_eave + ROOF_WALL_EXTRA_H + 0.50
	var mat := _ensure_print_mat()

	for zi in range(zones.size()):
		var z0_x: float = float(zones[zi]["x0"])
		var z1_x: float = float(zones[zi]["x1"])
		var rise: float = float(zones[zi]["rise"])
		# Extend outer zones past shell corners; overlap higher zone 5 mm into lower neighbor to avoid CSG slivers
		if zi == 0:
			z0_x = ox0 - 0.50
		elif rise > float(zones[zi - 1]["rise"]):
			z0_x -= 0.005
		if zi == zones.size() - 1:
			z1_x = ox1 + 0.50
		elif rise > float(zones[zi + 1]["rise"]):
			z1_x += 0.005

		var pts := PackedVector2Array()
		pts.append(Vector2(oz0 - 0.50, y_eave + y_embed))
		for iz in range(z_segs + 1):
			var zz := lerpf(oz0, oz1, float(iz) / float(z_segs))
			var yy := _roof_panel_y(rise, zz, 0.0) + y_embed
			pts.append(Vector2(zz, yy))
		pts.append(Vector2(oz1 + 0.50, y_eave + y_embed))
		pts.append(Vector2(oz1 + 0.50, y_top))
		pts.append(Vector2(oz0 - 0.50, y_top))

		var cutter := CSGPolygon3D.new()
		cutter.operation = CSGShape3D.OPERATION_SUBTRACTION
		cutter.mode = CSGPolygon3D.MODE_DEPTH
		cutter.polygon = pts
		cutter.depth = z1_x - z0_x
		cutter.rotation.y = -PI * 0.5 # local +X -> world +Z, local +Y -> world +Y, local -Z -> world +X
		cutter.position = Vector3(z0_x, 0.0, 0.0)
		cutter.material = mat
		_print_csg.add_child(cutter)

func _cut_csg_tunnel_portals(has_west_tunnel: bool, has_east_tunnel: bool) -> void:
	## Subtract basement tunnel portal openings through SHELL_W and/or SHELL_E
	if _print_csg == null:
		return
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	var t2 := WALL_T * 0.5
	var mat := _ensure_print_mat()
	if has_west_tunnel:
		var cut_w := CSGBox3D.new()
		cut_w.operation = CSGShape3D.OPERATION_SUBTRACTION
		cut_w.size = Vector3(WALL_T + 0.16, TUNNEL_DOOR_H, TUNNEL_DOOR_W)
		cut_w.position = Vector3(H2_X0 - t2, basement_top + TUNNEL_DOOR_H * 0.5, 0.0)
		cut_w.material = mat
		_print_csg.add_child(cut_w)
	if has_east_tunnel:
		var cut_e := CSGBox3D.new()
		cut_e.operation = CSGShape3D.OPERATION_SUBTRACTION
		cut_e.size = Vector3(WALL_T + 0.16, TUNNEL_DOOR_H, TUNNEL_DOOR_W)
		cut_e.position = Vector3(H2_X1 + t2, basement_top + TUNNEL_DOOR_H * 0.5, 0.0)
		cut_e.material = mat
		_print_csg.add_child(cut_e)

func _build_tunnel(x0: float, x1: float, tunnel_name: String, label_text: String) -> void:
	## Subterranean circular tunnel with a flat concrete floor and prefabbed Martian concrete brick walls
	var root := Node3D.new()
	root.name = tunnel_name
	root.add_to_group("review_basement")
	add_child(root)

	var yc := TUNNEL_Y_C
	var r_in := TUNNEL_R_IN
	var r_out := TUNNEL_R_OUT
	var y_floor := BASEMENT_Y + FLOOR_T * 0.5 # -2.68 m, flush with basement spinal hallway
	var dy_floor := y_floor - yc
	var half_chord := sqrt(maxf(0.01, r_in * r_in - dy_floor * dy_floor))
	var a_start := atan2(dy_floor, half_chord)
	var a_end := PI - a_start

	var x_segs := 16
	var a_segs := 32
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Circular brick barrel (inner vault + solid outer shell); embed 2 cm into each hab's
	# 3D-printed exterior wall so the printed shell itself forms the tunnel end caps with zero seam.
	var bx0 := x0 - 0.02
	var bx1 := x1 + 0.02
	for ix in range(x_segs):
		var xa := lerpf(bx0, bx1, float(ix) / float(x_segs))
		var xb := lerpf(bx0, bx1, float(ix + 1) / float(x_segs))
		for ia in range(a_segs):
			var aa := lerpf(a_start, a_end, float(ia) / float(a_segs))
			var ab := lerpf(a_start, a_end, float(ia + 1) / float(a_segs))
			var ca := cos(aa)
			var sa := sin(aa)
			var cb := cos(ab)
			var sb := sin(ab)

			var na := Vector3(0.0, -sa, -ca)
			var nb := Vector3(0.0, -sb, -cb)
			# Inner circular brick lining (normals point inward)
			_st_smooth_quad(
				st,
				Vector3(xa, yc + r_in * sa, r_in * ca), na,
				Vector3(xb, yc + r_in * sa, r_in * ca), na,
				Vector3(xb, yc + r_in * sb, r_in * cb), nb,
				Vector3(xa, yc + r_in * sb, r_in * cb), nb
			)
			# Outer photon-tight shell (normals point outward)
			_st_smooth_quad(
				st,
				Vector3(xa, yc + r_out * sa, r_out * ca), -na,
				Vector3(xa, yc + r_out * sb, r_out * cb), -nb,
				Vector3(xb, yc + r_out * sb, r_out * cb), -nb,
				Vector3(xb, yc + r_out * sa, r_out * ca), -na
			)

	var mi_barrel := MeshInstance3D.new()
	mi_barrel.name = "TunnelBrickBarrel"
	mi_barrel.mesh = st.commit()
	mi_barrel.material_override = _ensure_tunnel_brick_mat()
	mi_barrel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	root.add_child(mi_barrel)
	mi_barrel.create_trimesh_collision()

	# Flat poured concrete floor extending flush into both hab shell door thresholds
	_floor(root, x0 - WALL_T * 0.5, x1 + WALL_T * 0.5, -half_chord - 0.14, half_chord + 0.14, BASEMENT_Y, SPINE_FLOOR_COL, 2)

	# Concrete curb / utility toe-kick rails along both floor-to-arch junctions
	var t_len := x1 - x0
	var t_mid := (x0 + x1) * 0.5
	var curb_col := Color(0.32, 0.31, 0.30)
	var pipe_col := Color(0.42, 0.45, 0.48)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(t_len, 0.12, 0.10), curb_col, Vector3(t_mid, y_floor + 0.06, side * (half_chord - 0.03)), root, 1.0, true)
		_box(Vector3(t_len, 0.045, 0.045), pipe_col, Vector3(t_mid, y_floor + 0.15, side * (half_chord - 0.01)), root, 1.0, false)

	# Overhead crown industrial LED strip fixtures + light switch panel
	var crown_y := yc + r_in - 0.045
	var tunnel_warm := Color(1.0, 0.92, 0.80)
	var fx_tw := _ceiling_panel_fixture(root, Vector3(lerpf(x0, x1, 0.30), crown_y, 0.0), Vector2(1.05, 0.24), 1.05, 7.5, tunnel_warm)
	var fx_te := _ceiling_panel_fixture(root, Vector3(lerpf(x0, x1, 0.70), crown_y, 0.0), Vector2(1.05, 0.24), 1.05, 7.5, tunnel_warm)
	_add_switch_panel(root, Vector3(x0 + 0.008, -1.33, 0.68), PI * 0.5, "TUNNEL", [
		{"label": "WEST", "fx": fx_tw},
		{"label": "EAST", "fx": fx_te},
	])
	_label(label_text, Vector3(t_mid, crown_y - 0.28, 0.0), root, 22)
	_batch_static_boxes(root)

func _batch_static_boxes(container: Node3D) -> void:
	## Merge static BoxMesh children under container by (material, cast_shadow, gi_mode) into
	## single batched ArrayMeshes while preserving all StaticBody3D collision shapes in place.
	if container == null:
		return
	var groups: Dictionary = {}
	_collect_batchable_boxes(container, Transform3D.IDENTITY, groups)
	for key: String in groups.keys():
		var entries: Array = groups[key]
		if entries.size() < 2:
			continue
		var first_mi: MeshInstance3D = entries[0]["mi"]
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for entry: Dictionary in entries:
			var mi: MeshInstance3D = entry["mi"]
			var xf: Transform3D = entry["xf"]
			var bm := mi.mesh as BoxMesh
			var arrays := bm.get_mesh_arrays()
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var idxs: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var normal_basis := xf.basis.inverse().transposed()
			for idx: int in idxs:
				st.set_normal((normal_basis * norms[idx]).normalized())
				st.add_vertex(xf * verts[idx])
			mi.mesh = null
		var merged := MeshInstance3D.new()
		merged.name = "BatchedBoxes_" + key
		merged.mesh = st.commit()
		merged.material_override = first_mi.material_override
		merged.cast_shadow = first_mi.cast_shadow
		merged.gi_mode = first_mi.gi_mode
		container.add_child(merged)

func _collect_batchable_boxes(node: Node, parent_xf: Transform3D, groups: Dictionary) -> void:
	for child: Node in node.get_children():
		if not (child is Node3D):
			continue
		if child.get_script() != null:
			continue # skip animated/interactive subtrees (SlideDoor, LightSwitch)
		var c3d := child as Node3D
		var cur_xf := parent_xf * c3d.transform
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if mi.visible and mi.mesh is BoxMesh and mi.material_override is StandardMaterial3D:
				var sm := mi.material_override as StandardMaterial3D
				if not sm.emission_enabled:
					var key := "%d_%d_%d" % [sm.get_instance_id(), mi.cast_shadow, mi.gi_mode]
					if not groups.has(key):
						groups[key] = []
					(groups[key] as Array).append({"mi": mi, "xf": cur_xf})
		_collect_batchable_boxes(child, cur_xf, groups)

func _build_interior_lights(hab_root: Node3D) -> void:
	## 1:1 fixture-matched warm ~5500K lighting across every room and common zone,
	## wired 1:1 to interactive physical wall switch panels (1 panel per small room,
	## 1 switch per upstairs hallway, East + West panels for Common, plus Basement Spine & Storage).
	var up_root := Node3D.new()
	up_root.name = "InteriorLightsUpstairs"
	up_root.add_to_group("review_living")
	hab_root.add_child(up_root)

	var down_root := Node3D.new()
	down_root.name = "InteriorLightsBasement"
	down_root.add_to_group("review_basement")
	hab_root.add_child(down_root)

	var warm_5500k := Color(1.0, 0.955, 0.89) # warm-alive ~5500K sunlit white
	var berth_warm := Color(1.0, 0.92, 0.82) # cozy warm residential white
	var clean_5500k := Color(1.0, 0.97, 0.93) # crisp 5500K hygiene / medical white
	var par_warm := Color(1.0, 0.94, 0.92) # bright 5500K agronomy work light + subtle warmth
	var storm_warm := Color(1.0, 0.90, 0.76) # calm sheltered warm white

	# --- UPSTAIRS COMMON (6 suspended linear pendants; single N-S center fixture) ---
	var fx_teleops := _pendant_fixture(up_root, Vector3(-8.3, 2.74, 1.85), 1.45, 1.45, 9.5, warm_5500k)
	var fx_lounge := _pendant_fixture(up_root, Vector3(-7.2, 2.74, 4.15), 1.55, 1.55, 9.5, warm_5500k)
	var fx_w_common := _pendant_fixture(up_root, Vector3(-3.2, 2.92, 2.75), 1.45, 1.45, 9.5, warm_5500k)
	var fx_center := _pendant_fixture(up_root, Vector3(0.0, 3.04, 3.00), 2.20, 1.85, 10.5, warm_5500k, true)
	var fx_dining := _pendant_fixture(up_root, Vector3(4.8, 2.88, 3.30), 1.55, 1.55, 9.5, warm_5500k)
	var fx_kitchen := _pendant_fixture(up_root, Vector3(8.6, 2.74, 2.80), 1.55, 1.60, 9.5, warm_5500k)

	# Common West Panel (3 switches) & Common East Panel (3 switches) beside hallway mouths
	_add_switch_panel(up_root, Vector3(-5.25, 1.42, 0.455), 0.0, "COMMON WEST", [
		{"label": "TELEOPS", "fx": fx_teleops},
		{"label": "LOUNGE", "fx": fx_lounge},
		{"label": "W COMMON", "fx": fx_w_common},
	])
	_add_switch_panel(up_root, Vector3(5.25, 1.42, 0.455), 0.0, "COMMON EAST", [
		{"label": "CENTER", "fx": fx_center},
		{"label": "DINING", "fx": fx_dining},
		{"label": "KITCHEN", "fx": fx_kitchen},
	])

	# --- UPSTAIRS HALLWAYS (1 light & 1 switch per hallway) ---
	var fx_whall := _pendant_fixture(up_root, Vector3(-3.38, 2.72, -2.25), 1.05, 1.15, 6.8, warm_5500k)
	var fx_ehall := _pendant_fixture(up_root, Vector3(3.38, 2.72, -2.25), 1.05, 1.15, 6.8, warm_5500k)
	_add_switch_panel(up_root, Vector3(-2.305, 1.42, -0.25), -PI * 0.5, "W HALL", [{"label": "W HALL", "fx": fx_whall}])
	_add_switch_panel(up_root, Vector3(2.305, 1.42, -0.25), PI * 0.5, "E HALL", [{"label": "E HALL", "fx": fx_ehall}])

	# --- UPSTAIRS SMALL ROOMS (1 panel per berth & hygiene pod right inside door) ---
	var fx_b1 := _pendant_fixture(up_root, Vector3(-7.8, 2.66, -3.8625), 1.15, 1.25, 6.5, berth_warm)
	var fx_b2 := _pendant_fixture(up_root, Vector3(-7.8, 2.68, -1.0875), 1.15, 1.25, 6.5, berth_warm)
	var fx_b3 := _pendant_fixture(up_root, Vector3(7.8, 2.66, -3.8625), 1.15, 1.25, 6.5, berth_warm)
	var fx_b4 := _pendant_fixture(up_root, Vector3(7.8, 2.68, -1.0875), 1.15, 1.25, 6.5, berth_warm)
	_add_switch_panel(up_root, Vector3(-4.755, 1.42, -4.175), -PI * 0.5, "BERTH 1", [{"label": "BERTH 1", "fx": fx_b1}])
	_add_switch_panel(up_root, Vector3(-4.755, 1.42, -1.40), -PI * 0.5, "BERTH 2", [{"label": "BERTH 2", "fx": fx_b2}])
	_add_switch_panel(up_root, Vector3(4.755, 1.42, -4.175), PI * 0.5, "BERTH 3", [{"label": "BERTH 3", "fx": fx_b3}])
	_add_switch_panel(up_root, Vector3(4.755, 1.42, -1.40), PI * 0.5, "BERTH 4", [{"label": "BERTH 4", "fx": fx_b4}])

	var stall_soft := Color(1.0, 0.95, 0.88)
	var fx_hyg_w := _pendant_fixture(up_root, Vector3(-1.08, 2.74, -2.25), 0.90, 1.25, 6.0, clean_5500k)
	var mir_w := _fixture_bar(up_root, Vector3(-0.20, 2.06, -2.30), Vector3(0.07, 0.04, 0.68), clean_5500k, 1.9)
	(fx_hyg_w["diffusers"] as Array).append(mir_w)
	var fx_shw_w := _wall_sconce_fixture(up_root, Vector3(-WALL_T * 0.5, 2.36, -4.25), -1.0, 0.32, 0.42, 3.6, stall_soft)
	var fx_toi_w := _wall_sconce_fixture(up_root, Vector3(-WALL_T * 0.5, 2.36, -0.55), -1.0, 0.32, 0.42, 3.6, stall_soft)
	_add_switch_panel(up_root, Vector3(-1.995, 1.42, -1.52), PI * 0.5, "HYGIENE W", [
		{"label": "VANITY", "fx": fx_hyg_w},
		{"label": "SHOWER", "fx": fx_shw_w},
		{"label": "TOILET", "fx": fx_toi_w},
	])

	var fx_hyg_e := _pendant_fixture(up_root, Vector3(1.08, 2.74, -2.25), 0.90, 1.25, 6.0, clean_5500k)
	var mir_e := _fixture_bar(up_root, Vector3(0.20, 2.06, -2.30), Vector3(0.07, 0.04, 0.68), clean_5500k, 1.9)
	(fx_hyg_e["diffusers"] as Array).append(mir_e)
	var fx_shw_e := _wall_sconce_fixture(up_root, Vector3(WALL_T * 0.5, 2.36, -4.25), 1.0, 0.32, 0.42, 3.6, stall_soft)
	var fx_toi_e := _wall_sconce_fixture(up_root, Vector3(WALL_T * 0.5, 2.36, -0.55), 1.0, 0.32, 0.42, 3.6, stall_soft)
	_add_switch_panel(up_root, Vector3(1.995, 1.42, -1.52), -PI * 0.5, "HYGIENE E", [
		{"label": "VANITY", "fx": fx_hyg_e},
		{"label": "SHOWER", "fx": fx_shw_e},
		{"label": "TOILET", "fx": fx_toi_e},
	])

	# --- BASEMENT FLUSH CEILING PANELS (flush under BASEMENT_CEIL_Y = -0.15 m) ---
	var b_fix_y := BASEMENT_CEIL_Y - 0.02
	var fx_sp1 := _ceiling_panel_fixture(down_root, Vector3(-8.2, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp2 := _ceiling_panel_fixture(down_root, Vector3(-2.7, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp3 := _ceiling_panel_fixture(down_root, Vector3(2.7, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	var fx_sp4 := _ceiling_panel_fixture(down_root, Vector3(8.2, b_fix_y, 0.0), Vector2(1.05, 0.30), 1.05, 7.2, warm_5500k)
	_add_switch_panel(down_root, Vector3(-2.90, -1.33, 0.645), PI, "SPINE LIGHTS", [
		{"label": "SPINE W1", "fx": fx_sp1},
		{"label": "SPINE W2", "fx": fx_sp2},
		{"label": "SPINE E1", "fx": fx_sp3},
		{"label": "SPINE E2", "fx": fx_sp4},
	])

	var fx_lab_a := _ceiling_panel_fixture(down_root, Vector3(-8.36, b_fix_y, -2.95), Vector2(1.40, 0.44), 1.40, 7.2, warm_5500k)
	var fx_lab_b := _ceiling_panel_fixture(down_root, Vector3(-2.79, b_fix_y, -2.95), Vector2(1.40, 0.44), 1.40, 7.2, warm_5500k)
	var fx_lab_c := _ceiling_panel_fixture(down_root, Vector3(2.79, b_fix_y, -2.95), Vector2(1.40, 0.44), 1.40, 7.2, warm_5500k)
	var fx_lab_p := _ceiling_panel_fixture(down_root, Vector3(8.36, b_fix_y, -2.95), Vector2(1.50, 0.46), 1.55, 7.5, par_warm)
	_add_switch_panel(down_root, Vector3(-7.50, -1.33, -0.955), PI, "LAB A", [{"label": "LAB A", "fx": fx_lab_a}])
	_add_switch_panel(down_root, Vector3(-1.95, -1.33, -0.955), PI, "LAB B", [{"label": "LAB B", "fx": fx_lab_b}])
	_add_switch_panel(down_root, Vector3(3.63, -1.33, -0.955), PI, "LAB C", [{"label": "LAB C", "fx": fx_lab_c}])
	_add_switch_panel(down_root, Vector3(9.20, -1.33, -0.955), PI, "PLAYER LAB", [{"label": "PLAYER LAB", "fx": fx_lab_p}])

	var fx_storm := _ceiling_panel_fixture(down_root, Vector3(-8.85, b_fix_y, 2.95), Vector2(0.95, 0.36), 1.15, 6.5, storm_warm)
	var fx_med := _ceiling_panel_fixture(down_root, Vector3(-4.55, b_fix_y, 2.95), Vector2(1.25, 0.44), 1.50, 6.8, clean_5500k)
	var fx_st_w := _ceiling_panel_fixture(down_root, Vector3(1.80, b_fix_y, 3.15), Vector2(1.35, 0.42), 1.45, 8.0, warm_5500k)
	var fx_st_e := _ceiling_panel_fixture(down_root, Vector3(8.00, b_fix_y, 3.15), Vector2(1.35, 0.42), 1.45, 8.0, warm_5500k)
	_add_switch_panel(down_root, Vector3(-8.05, -1.33, 0.955), 0.0, "STORM HAVEN", [{"label": "STORM HAVEN", "fx": fx_storm}])
	_add_switch_panel(down_root, Vector3(-3.70, -1.33, 0.955), 0.0, "MEDICAL", [{"label": "MEDICAL", "fx": fx_med}])
	_add_switch_panel(down_root, Vector3(-2.245, -1.33, 2.60), PI * 0.5, "STORAGE", [
		{"label": "STORAGE W", "fx": fx_st_w},
		{"label": "STORAGE E", "fx": fx_st_e},
	])

	# --- DYNAMIC SHADOW-CASTING STAIRWELL PORTAL BOUNCE (ZERO WALL/FLOOR LEAKAGE!) ---
	# Driven in real time by actual lit lights on the opposite floor: softly pours warm
	# terracotta-bounced indirect light up/down the open staircase while respecting every solid wall & closed door.
	var stair_from_basement := [
		[fx_sp2["light"], 1.0],
		[fx_sp3["light"], 1.0],
		[fx_st_w["light"], 0.9],
		[fx_sp1["light"], 0.25],
		[fx_sp4["light"], 0.25],
		[fx_st_e["light"], 0.35],
	]
	var stair_from_living := [
		[fx_center["light"], 1.2],
		[fx_w_common["light"], 0.65],
		[fx_dining["light"], 0.50],
		[fx_lounge["light"], 0.25],
		[fx_teleops["light"], 0.20],
		[fx_kitchen["light"], 0.20],
	]
	var bounce_tint := Color(1.0, 0.87, 0.74) # warm reflected lavacrete bounce color
	var bounce_up := _omni_fixture_light(up_root, Vector3(0.35, 1.32, STAIR_Z), 14.5, 0.0, bounce_tint)
	bounce_up.omni_attenuation = 1.15
	bounce_up.shadow_blur = 1.6
	var bounce_down := _omni_fixture_light(down_root, Vector3(0.45, -0.78, STAIR_Z), 11.5, 0.0, bounce_tint)
	bounce_down.omni_attenuation = 1.15
	bounce_down.shadow_blur = 1.6
	_stair_bounces.append({
		"up": bounce_up,
		"down": bounce_down,
		"from_basement": stair_from_basement,
		"from_living": stair_from_living,
	})
	_update_stair_bounce()
	_batch_static_boxes(up_root)
	_batch_static_boxes(down_root)

func _update_stair_bounce() -> void:
	for entry: Dictionary in _stair_bounces:
		var b_up: OmniLight3D = entry["up"]
		var b_down: OmniLight3D = entry["down"]
		if b_up != null:
			var sum_b := 0.0
			var max_b := 0.0
			for pair: Array in entry["from_basement"]:
				var l: Light3D = pair[0]
				var w: float = float(pair[1])
				max_b += w
				if l != null and l.visible:
					sum_b += w
			var frac_b := clampf(sum_b / maxf(0.01, max_b), 0.0, 1.0)
			b_up.light_energy = 0.56 * frac_b
			b_up.visible = frac_b > 0.001
		if b_down != null:
			var sum_u := 0.0
			var max_u := 0.0
			for pair: Array in entry["from_living"]:
				var l: Light3D = pair[0]
				var w: float = float(pair[1])
				max_u += w
				if l != null and l.visible:
					sum_u += w
			var frac_u := clampf(sum_u / maxf(0.01, max_u), 0.0, 1.0)
			b_down.light_energy = 0.48 * frac_u
			b_down.visible = frac_u > 0.001

func _pendant_fixture(parent: Node3D, pos: Vector3, bar_len: float, energy: float, range_m: float, col: Color, along_z: bool = false) -> Dictionary:
	## Suspended horizontal brushed-aluminum architectural LED bar (E-W or N-S) + 1:1 shadow-casting bulb
	var soffit_y := _roof_inner_y(pos.x, pos.z)
	var py := minf(pos.y, soffit_y - 0.18)
	var bar_pos := Vector3(pos.x, py, pos.z)
	var rod_mat := _mat(Color(0.32, 0.34, 0.37), 0.45)
	for off: float in [-bar_len * 0.36, bar_len * 0.36]:
		var rx := pos.x + (0.0 if along_z else off)
		var rz := pos.z + (off if along_z else 0.0)
		var top_y := _roof_inner_y(rx, rz) + 0.03
		var rod_h := maxf(0.06, top_y - py)
		var rod := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.008
		cm.bottom_radius = 0.008
		cm.height = rod_h
		cm.radial_segments = 8
		rod.mesh = cm
		rod.material_override = rod_mat
		rod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rod.position = Vector3(rx, py + rod_h * 0.5, rz)
		parent.add_child(rod)
	var bar_sz := Vector3(0.14, 0.045, bar_len) if along_z else Vector3(bar_len, 0.045, 0.14)
	var diff := _fixture_bar(parent, bar_pos, bar_sz, col, 2.0)
	var l := _omni_fixture_light(parent, bar_pos - Vector3(0.0, 0.10, 0.0), range_m, energy, col)
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _wall_sconce_fixture(parent: Node3D, wall_pos: Vector3, inward_x: float, len_z: float, energy: float, range_m: float, col: Color) -> Dictionary:
	## Compact wet-rated wall bulkhead sconce mounted on an E/W wall face (inward_x = -1 or +1)
	var bezel := MeshInstance3D.new()
	var bbm := BoxMesh.new()
	bbm.size = Vector3(0.042, 0.088, len_z + 0.045)
	bezel.mesh = bbm
	bezel.material_override = _mat(Color(0.24, 0.25, 0.28), 0.50)
	bezel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bezel.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	bezel.position = wall_pos + Vector3(inward_x * 0.021, 0.0, 0.0)
	parent.add_child(bezel)

	var diff := MeshInstance3D.new()
	var dbm := BoxMesh.new()
	dbm.size = Vector3(0.036, 0.056, len_z)
	diff.mesh = dbm
	var m := StandardMaterial3D.new()
	m.albedo_color = col.lerp(Color.WHITE, 0.50)
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = 1.45
	m.roughness = 0.30
	diff.material_override = m
	diff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	diff.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	diff.position = wall_pos + Vector3(inward_x * 0.042, 0.0, 0.0)
	parent.add_child(diff)

	var l := _omni_fixture_light(parent, wall_pos + Vector3(inward_x * 0.22, -0.04, 0.0), range_m, energy, col)
	l.distance_fade_begin = 14.0
	l.distance_fade_shadow = 10.0
	l.distance_fade_length = 4.0
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _ceiling_panel_fixture(parent: Node3D, pos: Vector3, size_xz: Vector2, energy: float, range_m: float, col: Color) -> Dictionary:
	## Flush-mounted rectangular LED ceiling panel for basement bays + 1:1 SHADOW_CUBE light
	var diff := _fixture_bar(parent, pos, Vector3(size_xz.x, 0.035, size_xz.y), col, 1.9)
	var l := _omni_fixture_light(parent, pos - Vector3(0.0, 0.14, 0.0), range_m, energy, col)
	var diffs: Array[MeshInstance3D] = [diff]
	return {"light": l, "diffusers": diffs}

func _fixture_bar(parent: Node3D, pos: Vector3, size: Vector3, col: Color, emission_mult: float = 1.9) -> MeshInstance3D:
	## Anodized aluminum fixture housing + glowing frosted diffuser (shadow & static GI OFF so
	## toggling a switch off drops VoxelGI to pure 0 with zero baked-in glow!)
	var bezel := MeshInstance3D.new()
	var bbm := BoxMesh.new()
	bbm.size = Vector3(size.x + 0.05, size.y * 0.72, size.z + 0.05)
	bezel.mesh = bbm
	bezel.material_override = _mat(Color(0.24, 0.25, 0.28), 0.50)
	bezel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bezel.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	bezel.position = pos + Vector3(0.0, size.y * 0.18, 0.0)
	parent.add_child(bezel)

	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.albedo_color = col.lerp(Color.WHITE, 0.55)
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = emission_mult
	m.roughness = 0.28
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mi.position = pos - Vector3(0.0, size.y * 0.12, 0.0)
	parent.add_child(mi)
	return mi

func _omni_fixture_light(parent: Node3D, pos: Vector3, range_m: float, energy: float, col: Color) -> OmniLight3D:
	## Exact linear SHADOW_CUBE + BAKE_DYNAMIC for real-time VoxelGI multi-bounce reflection!
	var l := OmniLight3D.new()
	l.position = pos
	l.omni_range = range_m
	l.omni_attenuation = 1.12
	l.light_energy = energy * 1.12
	l.light_color = col
	l.light_indirect_energy = 1.15
	l.light_bake_mode = Light3D.BAKE_DYNAMIC
	l.shadow_enabled = true
	l.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	l.shadow_bias = 0.04
	l.shadow_normal_bias = 1.6
	l.shadow_blur = 1.0
	l.distance_fade_enabled = true
	l.distance_fade_begin = 24.0
	l.distance_fade_shadow = 15.0
	l.distance_fade_length = 5.0
	parent.add_child(l)
	return l

func _add_switch_panel(parent: Node3D, pos: Vector3, facing_yaw: float, title: String, entries: Array) -> void:
	## Wall-mounted switch plate (local +Z faces into room) with individual clickable rockers
	var panel_root := Node3D.new()
	panel_root.name = "SwitchPanel_" + title.replace(" ", "_")
	panel_root.position = pos
	panel_root.rotation.y = facing_yaw
	parent.add_child(panel_root)

	var count := entries.size()
	var pitch_x := 0.074
	var plate_w := maxf(0.115, float(count) * pitch_x + 0.044)
	var plate_h := 0.175
	var plate_d := 0.016

	# Wall plate bezel
	var plate := MeshInstance3D.new()
	var pm := BoxMesh.new()
	pm.size = Vector3(plate_w, plate_h, plate_d)
	plate.mesh = pm
	plate.material_override = _mat(Color(0.22, 0.23, 0.25), 0.55)
	plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plate.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	plate.position = Vector3(0.0, 0.0, plate_d * 0.5)
	panel_root.add_child(plate)

	# Crisp flush header label on plate top
	var hdr := Label3D.new()
	hdr.text = title
	hdr.font_size = 18
	hdr.pixel_size = 0.0009
	hdr.modulate = Color(0.88, 0.87, 0.84)
	hdr.outline_size = 4
	hdr.outline_modulate = Color(0.08, 0.08, 0.09)
	hdr.position = Vector3(0.0, plate_h * 0.5 - 0.022, plate_d + 0.002)
	panel_root.add_child(hdr)

	var rocker_mat := _mat(Color(0.82, 0.80, 0.76), 0.42)
	var recess_mat := _mat(Color(0.12, 0.13, 0.14), 0.75)

	for i in range(count):
		var entry: Dictionary = entries[i]
		var sw_label: String = entry["label"]
		var fx: Dictionary = entry["fx"]
		var sx := (float(i) - float(count - 1) * 0.5) * pitch_x

		# Individual interactive collider on collision layer 2
		var sw := StaticBody3D.new()
		sw.set_script(LightSwitchScript)
		sw.position = Vector3(sx, -0.006, plate_d)
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(0.064, 0.115, 0.045)
		cs.shape = box
		cs.position = Vector3(0.0, 0.0, 0.014)
		sw.add_child(cs)
		panel_root.add_child(sw)

		# Switch recess frame
		var rec := MeshInstance3D.new()
		var rm := BoxMesh.new()
		rm.size = Vector3(0.036, 0.064, 0.008)
		rec.mesh = rm
		rec.material_override = recess_mat
		rec.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rec.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		rec.position = Vector3(0.0, 0.0, 0.003)
		sw.add_child(rec)

		# Physical tilting rocker paddle
		var pivot := Node3D.new()
		pivot.position = Vector3(0.0, 0.0, 0.007)
		sw.add_child(pivot)
		var paddle := MeshInstance3D.new()
		var pad_m := BoxMesh.new()
		pad_m.size = Vector3(0.028, 0.052, 0.012)
		paddle.mesh = pad_m
		paddle.material_override = rocker_mat
		paddle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		paddle.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		paddle.position = Vector3(0.0, 0.0, 0.004)
		pivot.add_child(paddle)

		# Tiny glowing status LED right above rocker (green=ON, dim red=OFF)
		var led := MeshInstance3D.new()
		var lm := BoxMesh.new()
		lm.size = Vector3(0.016, 0.006, 0.006)
		led.mesh = lm
		var lmat := StandardMaterial3D.new()
		lmat.emission_enabled = true
		lmat.roughness = 0.25
		led.material_override = lmat
		led.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		led.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		led.position = Vector3(0.0, 0.041, 0.004)
		sw.add_child(led)

		# Mini tag beneath each rocker on multi-switch panels
		if count > 1:
			var tag := Label3D.new()
			tag.text = sw_label
			tag.font_size = 13
			tag.pixel_size = 0.00072
			tag.modulate = Color(0.82, 0.81, 0.78)
			tag.outline_size = 3
			tag.outline_modulate = Color(0.05, 0.05, 0.06)
			tag.position = Vector3(0.0, -0.054, 0.003)
			sw.add_child(tag)

		var diffs: Array[MeshInstance3D] = []
		for d in fx["diffusers"]:
			diffs.append(d)
		sw.setup(sw_label, fx["light"], diffs, pivot, lmat, true)
		sw.toggled.connect(func(_on: bool) -> void: _update_stair_bounce())

func _bake_static_shell() -> void:
	## Convert each hab's PrintShellCSG into a pure static MeshInstance3D for fast rendering and crisp occlusion
	await get_tree().process_frame
	for csg: CSGCombiner3D in _print_csgs:
		if csg != null and is_instance_valid(csg):
			var csg_parent := csg.get_parent()
			var baked_mesh: Mesh = csg.bake_static_mesh()
			var baked_shape: Shape3D = csg.bake_collision_shape()
			if baked_mesh != null and csg_parent != null:
				var mi := MeshInstance3D.new()
				mi.name = "PrintShellBaked"
				mi.mesh = baked_mesh
				mi.material_override = _ensure_print_mat()
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
				mi.transform = csg.transform
				if baked_shape != null:
					var body := StaticBody3D.new()
					body.collision_layer = 1
					body.collision_mask = 0
					var cs := CollisionShape3D.new()
					cs.shape = baked_shape
					body.add_child(cs)
					mi.add_child(body)
				csg_parent.add_child(mi)
				csg.visible = false
				csg.use_collision = false
				csg.queue_free()
	_print_csgs.clear()
	_print_csg = null

func _sanity_log() -> void:
	print("Sanity: 3 aligned H2-class habs (H1=-30, H2=0, H3=+30) + 2 circular brick basement tunnels")
	print("Sanity: ISRU precast basalt-concrete floor planks + lavacrete walls & 24-span CHAPEA vaulted roofs")
	print("Sanity: Static box batching + distance-faded SHADOW_CUBE lights + 1440p fullscreen adaptive VSync")
	print("Sanity: F1 living · F2 basement cutaway · F3 stair top · F4 roof toggle · F11 fullscreen")

func _build_hud_hint() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.0
	panel.anchor_top = 1.0
	panel.anchor_right = 0.0
	panel.anchor_bottom = 1.0
	panel.offset_left = 16
	panel.offset_top = -120
	panel.offset_right = 620
	panel.offset_bottom = -16
	layer.add_child(panel)
	var label := Label.new()
	label.text = "WALK  ·  WASD  ·  mouse or Q/E/←/→ turn  ·  Click / F light switch  ·  Shift  ·  C crouch  ·  Esc\nF1 living  ·  F2 basement  ·  F3 stair top  ·  F4 roof  ·  F5 cutaway  ·  F6 watch NPC  ·  F7 restart test  ·  F11 fullscreen"
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(label)

func _mount_npc_morning_test() -> void:
	var test_script := load("res://scripts/npc/npc_morning_test.gd") as Script
	if test_script == null:
		return
	var test_node := Node3D.new()
	test_node.set_script(test_script)
	add_child(test_node)
