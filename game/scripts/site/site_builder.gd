extends Node3D
## H2 program mockup — vault shells, walkable floors, program from docs/art/HAB_PROGRAM.md

const SlideDoorScript := preload("res://scripts/site/slide_door.gd")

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
const BASEMENT_Y := -2.75
const FLOOR_T := 0.14
const STAIR_WIDTH := 1.5
const STAIR_RISE := 0.18
const STAIR_RUN := 0.28
## H2 clear interior (inner faces of the continuous printed shell)
const H2_X0 := -11.0
const H2_X1 := 11.0
const H2_Z0 := -5.1
const H2_Z1 := 5.5
const WALL_T := 0.30
const CORNER_R := WALL_T * 0.5 ## exterior + interior fillet radius = half wall width
const PART_R := WALL_T * 0.5
const PRINT := Color(0.58, 0.42, 0.32) # lavacrete — shell + partitions same print

## All H2 print walls union into one CSG so the player sees no seams
var _print_csg: CSGCombiner3D = null
var _print_mat: StandardMaterial3D = null

func _ready() -> void:
	print("SiteBuilder: building blockout…")
	_build_ground()
	_build_hab_shell("H1", Vector3(-26, 0, 2), Vector3(20, 3.4, 10), false)
	_build_hab_shell("H2 PLAYER", Vector3(0, 0, 0), Vector3(24, 3.5, 11.5), true)
	_build_hab_shell("H3", Vector3(26, 0, 2), Vector3(20, 3.4, 10), false)
	_build_tube("T12", Vector3(-26, 0, 2), Vector3(0, 0, 0))
	_build_tube("T23", Vector3(0, 0, 0), Vector3(26, 0, 2))
	_build_h2_living()
	_build_h2_basement()
	_build_stair_stack() # always visible — connects decks for walking
	_build_interior_lights()
	_build_hud_hint()
	_sanity_log()
	print("SiteBuilder: done. children=", get_child_count())

func _mat(color: Color, rough: float = 0.9) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	return m

func _ensure_print_mat() -> StandardMaterial3D:
	if _print_mat == null:
		_print_mat = _mat(PRINT, 0.92)
	return _print_mat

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
	## Flat faces sit on the walls; concave arc faces the room (cove molding).
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var mat := _ensure_print_mat()
	var nest := CSGCombiner3D.new()
	nest.operation = CSGShape3D.OPERATION_UNION
	var box := CSGBox3D.new()
	box.size = Vector3(r, h, r)
	box.position = Vector3(ix + dir_x * r * 0.5, y0 + h * 0.5, iz + dir_z * r * 0.5)
	box.material = mat
	nest.add_child(box)
	var cyl := CSGCylinder3D.new()
	cyl.operation = CSGShape3D.OPERATION_SUBTRACTION
	cyl.radius = r
	cyl.height = h + 0.04
	cyl.sides = 16
	cyl.position = Vector3(ix + dir_x * r, y0 + h * 0.5, iz + dir_z * r)
	cyl.material = mat
	nest.add_child(cyl)
	_print_csg.add_child(nest)

func _csg_bullnose(cx: float, cz: float, y0: float, h: float, r: float = PART_R) -> void:
	## Convex free end / outer L — semicircle flush with wall faces when r = WALL_T/2
	if _print_csg == null or h < 0.05 or r < 0.05:
		return
	var c := CSGCylinder3D.new()
	c.radius = r
	c.height = h
	c.sides = 12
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
	var mat := _mat(c)
	if alpha < 0.99:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mi.material_override = mat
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
	_box(Vector3(100, 0.4, 60), MARS, Vector3(0, -0.2, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, 20, 0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.72, 0.48, 0.28)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.4, 0.3)
	e.ambient_light_energy = 0.6
	env.environment = e
	add_child(env)

func _build_hab_shell(name: String, origin: Vector3, living_size: Vector3, is_player: bool) -> void:
	var root := Node3D.new()
	root.name = name.replace(" ", "_")
	root.position = origin
	add_child(root)
	var col := PLAYER_TINT if is_player else CONCRETE
	# Continuous printed shell: rounded corners, no segment gaps. Spans basement→living for H2.
	var x0 := -living_size.x * 0.5 + WALL_T
	var x1 := living_size.x * 0.5 - WALL_T
	var z0 := -living_size.z * 0.5 + WALL_T
	var z1 := living_size.z * 0.5 - WALL_T
	var wall_y0 := BASEMENT_Y if is_player else 0.0
	var wall_h := (living_size.y - wall_y0) if is_player else living_size.y
	if is_player:
		x0 = H2_X0
		x1 = H2_X1
		z0 = H2_Z0
		z1 = H2_Z1
		col = PRINT
		_print_csg = CSGCombiner3D.new()
		_print_csg.name = "PrintShellCSG"
		_print_csg.use_collision = true
		root.add_child(_print_csg)
	_printed_shell(root, x0, x1, z0, z1, wall_y0, wall_h, col, 3.6, is_player)
	_regolith_berm(root, living_size.x, living_size.z)
	_airlock_node(root, living_size.z * 0.5)
	_box(Vector3(living_size.x + 2.5, 0.22, living_size.z + 2.5), CONCRETE_DARK, Vector3(0, -2.8, 0), root)
	_label(name, Vector3(0, living_size.y + 0.6, 0), root, 48)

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
	## Continuous print loop. H2 uses CSG union so seams disappear for the player.
	var t := WALL_T
	var r := minf(CORNER_R, minf(x1 - x0, z1 - z0) * 0.2)
	var wx0 := x0 - t * 0.5
	var wx1 := x1 + t * 0.5
	var wz0 := z0 - t * 0.5
	var wz1 := z1 + t * 0.5
	var yc := y0 + h * 0.5
	var overlap := 0.08
	# Extend walls past clear corners into bullnose centers (wx/wz) so they union flush
	var ext := r + 0.02
	if use_csg and _print_csg != null:
		_csg_box(Vector3(t, h, (z1 - z0) + 2.0 * ext + overlap), Vector3(wx0, yc, (z0 + z1) * 0.5))
		_csg_box(Vector3(t, h, (z1 - z0) + 2.0 * ext + overlap), Vector3(wx1, yc, (z0 + z1) * 0.5))
		_csg_box(Vector3((x1 - x0) + 2.0 * ext + overlap, h, t), Vector3((x0 + x1) * 0.5, yc, wz0))
		var gap_half := airlock_gap * 0.5
		# North segments: extend past outer corners into bullnose, stop at airlock gap
		if -gap_half > x0 - ext:
			_csg_box(
				Vector3((-gap_half) - (x0 - ext) + overlap * 0.5, h, t),
				Vector3(((x0 - ext) + (-gap_half)) * 0.5, yc, wz1)
			)
		if x1 + ext > gap_half:
			_csg_box(
				Vector3((x1 + ext) - gap_half + overlap * 0.5, h, t),
				Vector3((gap_half + x1 + ext) * 0.5, yc, wz1)
			)
		# Exterior corners: convex bullnose at outer centerlines
		_csg_bullnose(wx0, wz0, y0, h, r)
		_csg_bullnose(wx1, wz0, y0, h, r)
		_csg_bullnose(wx1, wz1, y0, h, r)
		_csg_bullnose(wx0, wz1, y0, h, r)
		# Inner shell corners: ADD cove
		_csg_cove(x0, z0, y0, h, 1.0, 1.0, r)
		_csg_cove(x1, z0, y0, h, -1.0, 1.0, r)
		_csg_cove(x0, z1, y0, h, 1.0, -1.0, r)
		_csg_cove(x1, z1, y0, h, -1.0, -1.0, r)
	else:
		_box(Vector3(t, h, (z1 - z0) + 2.0 * ext + overlap), color, Vector3(wx0, yc, (z0 + z1) * 0.5), parent)
		_box(Vector3(t, h, (z1 - z0) + 2.0 * ext + overlap), color, Vector3(wx1, yc, (z0 + z1) * 0.5), parent)
		_box(Vector3((x1 - x0) + 2.0 * ext + overlap, h, t), color, Vector3((x0 + x1) * 0.5, yc, wz0), parent)
		var gap_half2 := airlock_gap * 0.5
		if -gap_half2 > x0 - ext:
			_box(
				Vector3((-gap_half2) - (x0 - ext) + overlap * 0.5, h, t),
				color,
				Vector3(((x0 - ext) + (-gap_half2)) * 0.5, yc, wz1),
				parent
			)
		if x1 + ext > gap_half2:
			_box(
				Vector3((x1 + ext) - gap_half2 + overlap * 0.5, h, t),
				color,
				Vector3((gap_half2 + x1 + ext) * 0.5, yc, wz1),
				parent
			)
	# Beads / windows stay visual-only (do not break the union)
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
			_box(Vector3(0.05, 0.85, 1.4), glass, Vector3(wx0 - t * 0.5 - 0.02, y0 + 1.45, wz), parent, 0.55, false)
			_box(Vector3(0.05, 0.85, 1.4), glass, Vector3(wx1 + t * 0.5 + 0.02, y0 + 1.45, wz), parent, 0.55, false)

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
	var z := half_depth + 0.15
	_box(Vector3(4.2, 2.6, 1.2), CONCRETE_DARK, Vector3(0, 1.3, z + 0.4), parent)
	var r := 1.55
	for i in range(6):
		var ang := float(i) * TAU / 6.0
		var px := cos(ang) * r * 0.85
		var pz := z + 1.55 + sin(ang) * r * 0.35
		var panel := _box(Vector3(1.15, 2.45, 0.22), STEEL, Vector3(px, 1.25, pz), parent)
		panel.rotation.y = -ang
	_box(Vector3(2.2, 0.2, 2.2), STEEL, Vector3(0, 2.55, z + 1.55), parent, 1.0, false)
	_door_marker(parent, Vector3(0, 1.15, z + 0.05), 1.2, 2.15, "HATCH")
	_label("AIRLOCK", Vector3(0, 3.35, z + 1.4), parent, 34)

func _door_marker(
	parent: Node3D,
	pos: Vector3,
	width: float,
	height: float,
	kind: String,
	face_axis: String = "z"
) -> void:
	## face_axis: thin axis of the leaf ("x" or "z"). SLIDE doors proximity-open.
	var col := DOOR if kind == "SLIDE" else STEEL
	var leaf_size := Vector3(width, height, 0.08) if face_axis == "z" else Vector3(0.08, height, width)
	var leaf := _box(leaf_size, col, pos, parent)
	if kind == "SLIDE":
		var pocket_size := Vector3(0.12, height, 0.32) if face_axis == "z" else Vector3(0.32, height, 0.12)
		var pocket_off := Vector3(width * 0.55, 0, 0.1) if face_axis == "z" else Vector3(0.1, 0, width * 0.55)
		_box(pocket_size, CONCRETE_DARK, pos + pocket_off, parent)
		var door: Node3D = SlideDoorScript.new()
		door.name = "SlideDoor"
		parent.add_child(door)
		door.global_position = leaf.global_position
		# Reparent leaf under door root for local slide motion
		leaf.reparent(door)
		leaf.position = Vector3.ZERO
		var open_dir := Vector3(1, 0, 0) if face_axis == "z" else Vector3(0, 0, 1)
		door.call("setup", leaf, open_dir, width * 0.92)
	else:
		_label(kind, pos + Vector3(0, height * 0.52, 0.2), parent, 26)

func _build_tube(id: String, a: Vector3, b: Vector3) -> void:
	var mid := (a + b) * 0.5
	var delta := b - a
	var length := maxf(Vector2(delta.x, delta.z).length() - 20.0, 3.5)
	var root := Node3D.new()
	root.position = Vector3(mid.x, -2.0, mid.z)
	root.rotation.y = atan2(delta.x, delta.z)
	add_child(root)
	_box(Vector3(2.2, 2.0, length), STEEL, Vector3.ZERO, root)
	_box(Vector3(3.4, 0.35, length + 1.5), MARS.darkened(0.15), Vector3(0, 1.25, 0), root)
	_label(id, Vector3(0, 1.9, 0), root, 36)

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

func _wall_z_with_slide(
	parent: Node3D, z: float, x0: float, x1: float, y0: float, h: float, door_x: float, door_w: float = 1.05
) -> void:
	var left_end := door_x - door_w * 0.5
	var right_start := door_x + door_w * 0.5
	if left_end > x0 + 0.05:
		_wall_z(parent, z, x0, left_end, y0, h)
	if x1 > right_start + 0.05:
		_wall_z(parent, z, right_start, x1, y0, h)
	_csg_bullnose(left_end, z, y0, h)
	_csg_bullnose(right_start, z, y0, h)
	_door_marker(parent, Vector3(door_x, y0 + h * 0.42, z), door_w * 0.9, h * 0.82, "SLIDE", "z")

func _floor(parent: Node3D, x0: float, x1: float, z0: float, z1: float, y: float, color: Color) -> void:
	_box(
		Vector3(absf(x1 - x0), FLOOR_T, absf(z1 - z0)),
		color,
		Vector3((x0 + x1) * 0.5, y, (z0 + z1) * 0.5),
		parent
	)

func _stair_dims() -> Dictionary:
	## East–West stair: centered in common near private/common line; run westward (−X)
	var living_top := LIVING_Y + FLOOR_T * 0.5
	var basement_top := BASEMENT_Y + FLOOR_T * 0.5
	var drop := living_top - basement_top
	var steps := int(ceili(drop / STAIR_RISE))
	var rise := drop / float(steps)
	var run := STAIR_RUN
	var run_len := float(steps) * run
	var start_x := run_len * 0.5 ## top just east of center; spans ≈ −2.2…+2.2
	var end_x := start_x - run_len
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

func _build_h2_living() -> void:
	var root := Node3D.new()
	root.name = "H2_Living"
	root.add_to_group("review_living")
	add_child(root)
	var y0 := LIVING_Y
	var h := 2.55
	var sd: Dictionary = _stair_dims()
	var well_x0: float = sd.end_x - 0.15
	var well_x1: float = sd.start_x + 0.2
	var well_z0: float = STAIR_Z - sd.width * 0.5 - 0.1
	var well_z1: float = STAIR_Z + sd.width * 0.5 + 0.1

	# Abut on shared edges so corridor / hygiene-north crossbars are continuous (no divot)
	const BERTH_DIV_Z := -2.35
	_add_berth(root, -11.0, -4.6, -5.1, BERTH_DIV_Z, true, "BERTH 1", y0, h)
	_add_berth(root, -11.0, -4.6, BERTH_DIV_Z, 0.3, true, "BERTH 2", y0, h)
	_add_berth(root, 4.6, 11.0, -5.1, BERTH_DIV_Z, false, "BERTH 3", y0, h)
	_add_berth(root, 4.6, 11.0, BERTH_DIV_Z, 0.3, false, "BERTH 4", y0, h)
	_add_hygiene_pod(root, -2.15, 0.0, -5.1, 0.3, false, "HYGIENE W", y0, h)
	_add_hygiene_pod(root, 0.0, 2.15, -5.1, 0.3, true, "HYGIENE E", y0, h)
	_label("shared\nwet wall", Vector3(0, y0 + h - 0.15, -2.4), root, 22)
	_floor(root, -4.6, -2.15, -5.1, 0.3, y0, Color(0.48, 0.46, 0.44))
	_floor(root, 2.15, 4.6, -5.1, 0.3, y0, Color(0.48, 0.46, 0.44))
	# T-junctions: BOTH reentrants on stem side; far face of crossbar stays flat
	_csg_t_into_z(0.0, 0.3, y0, h, true) # wet wall → hygiene north
	_csg_t_into_x(BERTH_DIV_Z, -4.6, y0, h, true) # west berth divider → corridor
	_csg_t_into_x(BERTH_DIV_Z, 4.6, y0, h, false) # east berth divider → corridor

	# Hallway mouths (berth ↔ hygiene): outer L → bullnose; extend walls into column only
	# (do not bridge the mouth shut)
	_csg_outer_l(-4.6, 0.3, y0, h)
	_csg_outer_l(-2.15, 0.3, y0, h)
	_csg_outer_l(2.15, 0.3, y0, h)
	_csg_outer_l(4.6, 0.3, y0, h)
	var hext := PART_R + 0.02
	# Corridor walls: nudge north into bullnose (into common a hair)
	_wall_x(root, -4.6, 0.3 - hext, 0.3 + hext, y0, h)
	_wall_x(root, -2.15, 0.3 - hext, 0.3 + hext, y0, h)
	_wall_x(root, 2.15, 0.3 - hext, 0.3 + hext, y0, h)
	_wall_x(root, 4.6, 0.3 - hext, 0.3 + hext, y0, h)
	# North walls: nudge past mouth corner into the room mass (not across the hall)
	_wall_z(root, 0.3, -4.6 - hext, -4.6, y0, h)
	_wall_z(root, 0.3, -2.15, -2.15 + hext, y0, h)
	_wall_z(root, 0.3, 2.15 - hext, 2.15, y0, h)
	_wall_z(root, 0.3, 4.6, 4.6 + hext, y0, h)

	# Common deck + E–W stair well (open living/dining)
	_floor(root, -11.0, 11.0, 0.6, well_z0, y0, OPEN_FLOOR)
	_floor(root, -11.0, 11.0, well_z1, 4.8, y0, OPEN_FLOOR)
	_floor(root, -11.0, well_x0, well_z0, well_z1, y0, OPEN_FLOOR)
	_floor(root, well_x1, 11.0, well_z0, well_z1, y0, OPEN_FLOOR)

	_box(Vector3(3.2, 0.4, 2.0), CONCRETE, Vector3(-7.5, y0 + 0.25, 3.2), root)
	_box(Vector3(2.4, 0.55, 0.7), Color(0.4, 0.35, 0.32), Vector3(-6.0, y0 + 0.35, 4.0), root)
	_box(Vector3(0.7, 0.55, 1.6), Color(0.4, 0.35, 0.32), Vector3(-9.4, y0 + 0.35, 3.4), root)
	_label("LOUNGE / REC", Vector3(-6.5, y0 + 1.5, 3.0), root, 34)
	_box(Vector3(4.6, 1.25, 0.12), CONCRETE_DARK, Vector3(-8.6, y0 + 0.62, 2.4), root)
	_box(Vector3(0.12, 1.25, 1.7), CONCRETE_DARK, Vector3(-6.2, y0 + 0.62, 1.5), root)
	_box(Vector3(2.4, 0.85, 0.7), STEEL, Vector3(-9.3, y0 + 0.45, 1.3), root)
	_box(Vector3(0.9, 0.7, 0.08), Color(0.2, 0.55, 0.75), Vector3(-10.2, y0 + 1.15, 1.3), root, 0.85, false)
	_box(Vector3(0.9, 0.7, 0.08), Color(0.2, 0.55, 0.75), Vector3(-8.4, y0 + 1.15, 1.3), root, 0.85, false)
	_label("TELEOPS\n(corner)", Vector3(-8.6, y0 + 2.0, 1.4), root, 30)

	_box(Vector3(0.55, 0.95, 2.4), STEEL, Vector3(10.9, y0 + 0.48, 3.6), root)
	_box(Vector3(0.4, 0.55, 2.2), STEEL.darkened(0.12), Vector3(10.95, y0 + 2.05, 3.6), root)
	_box(Vector3(0.45, 0.12, 0.45), Color(0.55, 0.58, 0.6), Vector3(10.85, y0 + 1.05, 2.9), root)
	_box(Vector3(0.6, 1.5, 0.6), STEEL, Vector3(10.9, y0 + 0.75, 4.6), root)
	_label("KITCHEN", Vector3(10.0, y0 + 1.7, 3.5), root, 30)
	_box(Vector3(2.2, 0.35, 1.0), CONCRETE, Vector3(5.5, y0 + 0.25, 3.6), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(4.7, y0 + 0.5, 3.2), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(6.3, y0 + 0.5, 3.2), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(4.7, y0 + 0.5, 4.0), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(6.3, y0 + 0.5, 4.0), root)
	_label("DINING", Vector3(5.5, y0 + 1.15, 3.6), root, 28)
	_label("STAIR ↓", Vector3((sd.start_x + sd.end_x) * 0.5, y0 + 0.55, STAIR_Z), root, 22)

	_floor(root, -3.5, 3.5, 4.85, 5.4, y0, Color(0.4, 0.42, 0.45))
	_label("→ AIRLOCK", Vector3(0, y0 + 1.15, 5.1), root, 26)
	_box(Vector3(2.8, 0.04, 0.55), Color(0.35, 0.32, 0.3), Vector3(0, y0 + FLOOR_T * 0.5 + 0.02, 4.95), root, 1.0, false)
	_box(Vector3(0.15, 1.6, 0.15), STEEL, Vector3(-1.5, y0 + 0.9, 5.15), root, 1.0, false)
	_box(Vector3(0.15, 1.6, 0.15), STEEL, Vector3(1.5, y0 + 0.9, 5.15), root, 1.0, false)
	_box(Vector3(0.5, 0.7, 0.35), STEEL.darkened(0.2), Vector3(-2.4, y0 + 0.4, 5.05), root)
	_box(Vector3(0.5, 0.7, 0.35), STEEL.darkened(0.2), Vector3(2.4, y0 + 0.4, 5.05), root)

func _add_hygiene_pod(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	title: String,
	y0: float,
	h: float
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.48, 0.5, 0.54))
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	if part_z0:
		_wall_z(parent, z0, x0, x1, y0, h)
	_wall_z(parent, z1, x0, x1, y0, h)
	if door_on_plus_x:
		_wall_x(parent, x0, z0, z1, y0, h) # wet-wall side (shared)
		var door_z := (z0 + z1) * 0.5
		_wall_x(parent, x1, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x1, door_z + 0.5, z1, y0, h)
		_csg_bullnose(x1, door_z - 0.5, y0, h)
		_csg_bullnose(x1, door_z + 0.5, y0, h)
		_door_marker(parent, Vector3(x1, y0 + h * 0.42, door_z), 0.9, h * 0.82, "SLIDE", "x")
		_fillet_room_corners(x0, x1, z0, z1, y0, h, true, true, part_z0, true)
	else:
		_wall_x(parent, x1, z0, z1, y0, h) # wet-wall side (shared)
		var door_z2 := (z0 + z1) * 0.5
		_wall_x(parent, x0, z0, door_z2 - 0.5, y0, h)
		_wall_x(parent, x0, door_z2 + 0.5, z1, y0, h)
		_csg_bullnose(x0, door_z2 - 0.5, y0, h)
		_csg_bullnose(x0, door_z2 + 0.5, y0, h)
		_door_marker(parent, Vector3(x0, y0 + h * 0.42, door_z2), 0.9, h * 0.82, "SLIDE", "x")
		_fillet_room_corners(x0, x1, z0, z1, y0, h, true, true, part_z0, true)
	_label(title, Vector3((x0 + x1) * 0.5, y0 + h - 0.25, (z0 + z1) * 0.5), parent, 26)
	# Wet-wall fixtures — shared plumbing spine at x≈0 (opposite the door)
	var wet_x := (x0 + 0.35) if door_on_plus_x else (x1 - 0.35)
	var cz := (z0 + z1) * 0.5
	_box(Vector3(0.55, 0.12, 0.55), STEEL, Vector3(wet_x, y0 + 0.95, cz - 1.1), parent) # sink
	_box(Vector3(0.12, 0.55, 0.12), STEEL, Vector3(wet_x, y0 + 1.2, cz - 1.1), parent, 1.0, false)
	_box(Vector3(0.7, 0.45, 0.55), STEEL.darkened(0.15), Vector3(wet_x, y0 + 0.3, cz + 0.9), parent) # toilet
	_box(Vector3(0.85, 2.0, 0.08), Color(0.55, 0.58, 0.62), Vector3((x0 + x1) * 0.5, y0 + 1.1, z0 + 0.2), parent, 1.0, false) # shower panel

func _add_berth(
	parent: Node3D,
	x0: float,
	x1: float,
	z0: float,
	z1: float,
	door_on_plus_x: bool,
	title: String,
	y0: float,
	h: float
) -> void:
	_floor(parent, x0, x1, z0, z1, y0, Color(0.52, 0.48, 0.4))
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	if part_z0:
		_wall_z(parent, z0, x0, x1, y0, h)
	_wall_z(parent, z1, x0, x1, y0, h) # shared berth/corridor or berth/berth
	var door_z := (z0 + z1) * 0.5
	if door_on_plus_x:
		# West berths: x0 is shell; door on +x corridor
		if part_x0:
			_wall_x(parent, x0, z0, z1, y0, h)
		_wall_x(parent, x1, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x1, door_z + 0.5, z1, y0, h)
		_csg_bullnose(x1, door_z - 0.5, y0, h)
		_csg_bullnose(x1, door_z + 0.5, y0, h)
		_door_marker(parent, Vector3(x1, y0 + h * 0.42, door_z), 0.95, h * 0.82, "SLIDE", "x")
		_fillet_room_corners(x0, x1, z0, z1, y0, h, part_x0, true, part_z0, true)
	else:
		# East berths: x1 is shell; door on -x corridor
		if part_x1:
			_wall_x(parent, x1, z0, z1, y0, h)
		_wall_x(parent, x0, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x0, door_z + 0.5, z1, y0, h)
		_csg_bullnose(x0, door_z - 0.5, y0, h)
		_csg_bullnose(x0, door_z + 0.5, y0, h)
		_door_marker(parent, Vector3(x0, y0 + h * 0.42, door_z), 0.95, h * 0.82, "SLIDE", "x")
		_fillet_room_corners(x0, x1, z0, z1, y0, h, true, part_x1, part_z0, true)
	_label(title, Vector3((x0 + x1) * 0.5, y0 + h - 0.2, (z0 + z1) * 0.5), parent, 28)
	# Bed + personal locker (livable cue)
	var cx := (x0 + x1) * 0.5
	var cz := (z0 + z1) * 0.5
	var bed_along_z := absf(z1 - z0) > absf(x1 - x0)
	if bed_along_z:
		_box(Vector3(0.95, 0.4, minf(2.05, absf(z1 - z0) - 0.5)), Color(0.35, 0.32, 0.4), Vector3(cx, y0 + 0.28, cz), parent)
	else:
		_box(Vector3(minf(2.05, absf(x1 - x0) - 0.5), 0.4, 0.95), Color(0.35, 0.32, 0.4), Vector3(cx, y0 + 0.28, cz), parent)
	_box(Vector3(0.45, 1.2, 0.45), STEEL, Vector3(x0 + 0.45, y0 + 0.7, z0 + 0.45), parent)
	# Personal shelf / desk strip along outer long wall
	var desk_x := x0 + 0.55 if door_on_plus_x else x1 - 0.55
	_box(Vector3(0.5, 0.08, minf(1.6, absf(z1 - z0) - 0.6)), CONCRETE, Vector3(desk_x, y0 + 0.85, cz), parent)
	_box(Vector3(0.08, 0.45, 0.55), Color(0.25, 0.35, 0.55), Vector3(desk_x, y0 + 1.15, cz), parent, 0.9, false) # tablet / screen

func _build_h2_basement() -> void:
	var root := Node3D.new()
	root.name = "H2_Basement"
	root.add_to_group("review_basement")
	add_child(root)
	var y0 := BASEMENT_Y
	var h := 2.35
	var sd: Dictionary = _stair_dims()

	_floor(root, -11.5, 11.5, -0.65, 0.65, y0, Color(0.4, 0.38, 0.36))
	_door_marker(root, Vector3(-11.3, y0 + h * 0.42, 0.0), 1.1, h * 0.85, "HATCH", "x")
	_label("TUBE W", Vector3(-9.8, y0 + h - 0.2, 0.0), root, 26)
	_door_marker(root, Vector3(11.3, y0 + h * 0.42, 0.0), 1.1, h * 0.85, "HATCH", "x")
	_label("TUBE E", Vector3(9.8, y0 + h - 0.2, 0.0), root, 26)

	# Player lab closest to stair (east)
	_lab_bay(root, -11.0, -4.2, -5.1, -0.8, y0, h, Color(0.4, 0.45, 0.52), "CREW LAB A\n(TBD · S2)")
	_lab_bay(root, -4.0, 0.8, -5.1, -0.8, y0, h, Color(0.45, 0.4, 0.5), "CREW LAB B\n(TBD · S2)")
	_lab_bay(root, 1.0, 5.5, -5.1, -0.8, y0, h, Color(0.5, 0.42, 0.4), "CREW LAB C\n(TBD · S2)")
	_lab_bay(root, 5.7, 11.0, -5.1, -0.8, y0, h, LAB_FLOOR, "PLAYER LAB\n(agronomy)")

	_label("STAIR ↑", Vector3(sd.end_x + 0.4, y0 + 0.55, STAIR_Z), root, 24)

	_floor(root, -11.0, -8.6, 0.8, 2.6, y0, Color(0.38, 0.36, 0.4))
	_wall_z(root, 2.6, -11.0, -8.6, y0, h)
	# x=-11 is shell — no double
	_wall_x(root, -8.6, 0.8, 2.6, y0, h)
	_wall_z_with_slide(root, 0.8, -11.0, -8.6, y0, h, -9.8)
	_fillet_room_corners(-11.0, -8.6, 0.8, 2.6, y0, h, false, true, true, true)
	_label("UTIL\nCLOSET", Vector3(-9.8, y0 + h - 0.3, 1.7), root, 24)
	# ECLSS rack cues — keep aisle clear through slide door
	_box(Vector3(0.85, 1.9, 0.55), STEEL, Vector3(-10.4, y0 + 1.0, 1.9), root)
	_box(Vector3(0.85, 1.9, 0.55), Color(0.45, 0.5, 0.48), Vector3(-9.2, y0 + 1.0, 1.9), root)
	_box(Vector3(0.35, 0.35, 0.35), Color(0.3, 0.55, 0.7), Vector3(-10.4, y0 + 2.05, 1.9), root, 1.0, false)

	_floor(root, -8.2, -3.2, 0.8, 4.8, y0, Color(0.32, 0.34, 0.38))
	_wall_z(root, 4.8, -8.2, -3.2, y0, h)
	_wall_x(root, -8.2, 0.8, 4.8, y0, h)
	_wall_x(root, -3.2, 0.8, 4.8, y0, h)
	_wall_z(root, 0.8, -8.2, -6.0, y0, h)
	_wall_z(root, 0.8, -5.0, -3.2, y0, h)
	_csg_bullnose(-6.0, 0.8, y0, h)
	_csg_bullnose(-5.0, 0.8, y0, h)
	_door_marker(root, Vector3(-5.5, y0 + h * 0.42, 0.8), 1.0, h * 0.85, "HATCH")
	_fillet_room_corners(-8.2, -3.2, 0.8, 4.8, y0, h, true, true, true, true)
	_label("STORM HAVEN", Vector3(-5.7, y0 + h - 0.25, 2.8), root, 28)
	_box(Vector3(3.6, 0.45, 0.55), Color(0.3, 0.32, 0.36), Vector3(-5.7, y0 + 0.3, 4.2), root) # bunk shelf
	_box(Vector3(0.9, 1.4, 0.5), STEEL, Vector3(-4.0, y0 + 0.8, 1.5), root) # emergency locker
	_box(Vector3(0.9, 1.4, 0.5), Color(0.55, 0.25, 0.2), Vector3(-7.4, y0 + 0.8, 1.5), root) # med kit rack

	# Open storage — exterior wall only, open to spine (no door)
	_floor(root, -2.8, 8.2, 0.8, 4.8, y0, UTIL_FLOOR)
	_wall_z(root, 4.8, -2.8, 8.2, y0, h)
	_label("SHARED STORAGE / LIGHT WORKSHOP\n(open to spine — no door)", Vector3(2.5, y0 + 1.5, 2.8), root, 28)
	# Shelving along south wall; leave center aisle
	for i in range(5):
		var sx := -1.6 + float(i) * 2.0
		_box(Vector3(1.6, 1.8, 0.45), STEEL.darkened(0.1), Vector3(sx, y0 + 0.95, 4.35), root)
		_box(Vector3(1.5, 0.05, 0.4), CONCRETE, Vector3(sx, y0 + 0.55, 4.35), root, 1.0, false)
		_box(Vector3(1.5, 0.05, 0.4), CONCRETE, Vector3(sx, y0 + 1.15, 4.35), root, 1.0, false)
	_box(Vector3(2.2, 0.85, 1.1), CONCRETE_DARK, Vector3(6.2, y0 + 0.5, 2.2), root) # workbench
	# Overhead cable tray along spine (visual, no collide)
	_box(Vector3(18.0, 0.08, 0.35), STEEL.lightened(0.2), Vector3(0, y0 + h - 0.25, 0.0), root, 1.0, false)

	# Stair landing — E–W footprint
	_floor(
		root,
		sd.end_x - 0.35,
		sd.start_x + 0.35,
		STAIR_Z - sd.width * 0.5 - 0.25,
		STAIR_Z + sd.width * 0.5 + 0.25,
		y0,
		Color(0.45, 0.43, 0.4)
	)
	_label("H2 BASEMENT", Vector3(0, y0 + h + 0.3, -5.7), root, 32)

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
	_floor(parent, x0, x1, z0, z1, y0, color)
	var part_z0 := absf(z0 - H2_Z0) > 0.05
	var part_x0 := absf(x0 - H2_X0) > 0.05
	var part_x1 := absf(x1 - H2_X1) > 0.05
	if part_z0:
		_wall_z(parent, z0, x0, x1, y0, h)
	if part_x0:
		_wall_x(parent, x0, z0, z1, y0, h)
	if part_x1:
		_wall_x(parent, x1, z0, z1, y0, h)
	_wall_z_with_slide(parent, z1, x0, x1, y0, h, (x0 + x1) * 0.5)
	_fillet_room_corners(x0, x1, z0, z1, y0, h, part_x0, part_x1, part_z0, true)
	_label(title, Vector3((x0 + x1) * 0.5, y0 + h - 0.35, (z0 + z1) * 0.5), parent, 26)
	# Bench + grow/work surface cues
	var cx := (x0 + x1) * 0.5
	var cz := (z0 + z1) * 0.5
	_box(Vector3(absf(x1 - x0) - 0.8, 0.75, 0.55), STEEL, Vector3(cx, y0 + 0.45, z0 + 0.7), parent)
	_box(Vector3(absf(x1 - x0) - 1.0, 0.35, 0.5), STEEL.darkened(0.2), Vector3(cx, y0 + 0.2, z0 + 0.7), parent) # under-bench
	_box(Vector3(0.4, 0.7, 0.4), CONCRETE_DARK, Vector3(cx + absf(x1 - x0) * 0.28, y0 + 0.4, cz), parent) # stool
	if title.contains("PLAYER"):
		for i in range(3):
			_box(
				Vector3(1.4, 0.08, 0.7),
				Color(0.2, 0.45, 0.28),
				Vector3(cx - 1.6 + float(i) * 1.6, y0 + 1.05, z0 + 1.6),
				parent
			)
		_box(Vector3(0.9, 1.6, 0.35), Color(0.4, 0.45, 0.42), Vector3(x1 - 0.45, y0 + 0.9, cz), parent) # nutrient / tool rack
		_omni(parent, Vector3(cx, y0 + 2.0, z0 + 1.6), 3.5, 0.35) # grow light wash

func _build_stair_stack() -> void:
	## E–W stair: visual treads + ramp collider (run along −X)
	var root := Node3D.new()
	root.name = "StairStack"
	add_child(root)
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
	var ramp := _box(
		Vector3(ramp_len, 0.08, width * 0.95),
		STEEL.darkened(0.25),
		Vector3((start_x + end_x) * 0.5, (living_top + basement_top) * 0.5 - 0.04, z),
		root,
		1.0,
		true
	)
	# +X end higher (east top); descending westward
	ramp.rotation.z = ramp_angle

	for i in range(steps):
		var y := living_top - float(i) * rise - rise * 0.5
		var x := start_x - float(i) * run - run * 0.5
		_box(Vector3(run * 0.92, rise * 0.92, width), STEEL.lightened(0.12), Vector3(x, y, z), root, 1.0, false)
		_box(
			Vector3(0.04, 0.02, width * 0.96),
			Color(0.85, 0.7, 0.25),
			Vector3(x - run * 0.42, y + rise * 0.5, z),
			root,
			1.0,
			false
		)

	var mid_y := (living_top + basement_top) * 0.5
	var mid_x := (start_x + end_x) * 0.5
	_box(Vector3(run_len + 0.2, sd.drop + 0.4, 0.08), CONCRETE_DARK, Vector3(mid_x, mid_y, z - width * 0.55), root)
	_box(Vector3(run_len + 0.2, sd.drop + 0.4, 0.08), CONCRETE_DARK, Vector3(mid_x, mid_y, z + width * 0.55), root)
	_label("STAIR", Vector3(start_x + 0.2, living_top + 1.2, z), root, 22)
	print(
		"Stair E–W: steps=", steps,
		" rise=", snappedf(rise, 0.001),
		" run=", run,
		" drop=", snappedf(sd.drop, 0.01),
		" x ", snappedf(start_x, 0.01), "→", snappedf(end_x, 0.01),
		" z=", z
	)

func _build_interior_lights() -> void:
	var root := Node3D.new()
	root.name = "InteriorLights"
	add_child(root)
	_omni(root, Vector3(0, 2.4, 2.5), 7.0, 0.55) # social
	_omni(root, Vector3(-8.5, 2.3, 1.4), 4.0, 0.4) # teleops
	_omni(root, Vector3(5.0, 2.4, 2.0), 5.0, 0.5) # kitchen
	_omni(root, Vector3(0, 2.3, -2.5), 5.0, 0.35) # berth corridor
	_omni(root, Vector3(8.2, -1.4, -2.5), 6.0, 0.65) # player lab
	_omni(root, Vector3(0, -1.3, 0), 8.0, 0.35) # basement spine
	_omni(root, Vector3(0.0, 0.2, STAIR_Z), 5.0, 0.55)

func _omni(parent: Node3D, pos: Vector3, range_m: float, energy: float) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.omni_range = range_m
	l.light_energy = energy
	l.light_color = Color(1.0, 0.95, 0.88)
	l.shadow_enabled = false
	parent.add_child(l)

func _sanity_log() -> void:
	print("Sanity: H2 CSG; cove=□−¼cyl; T both sides; shell bullnose union; no mid-face divots")
	print("Sanity: original berth/hygiene layout; open living/dining; no half-wall stub")
	print("Sanity: E–W stair centered in common near private line (top +X → down −X)")
	print("Sanity: roof still deferred; slide doors proximity-open")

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
	panel.offset_right = 520
	panel.offset_bottom = -16
	layer.add_child(panel)
	var label := Label.new()
	label.text = "WALK  ·  WASD  ·  mouse  ·  Shift  ·  C crouch  ·  Esc\nF1 living  ·  F2 basement  ·  F3 stair top  ·  doors slide"
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(label)
