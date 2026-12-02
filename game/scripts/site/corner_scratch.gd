extends Node3D
## Scratch build: print-corner rules (r = T/2).
## WASD · mouse · Q/E · Esc · 1–5 jump
##
## L  → ADD cove INSIDE (square − quarter-cyl) + convex bullnose OUTSIDE
## T  → continuous crossbar + 2× ADD cove at reentrants
## Free end → convex bullnose
## Colinear → one flat face (overlap union, no mid-span cut)
## Cove piece = R×R square with quarter-cylinder subtracted (MSPaint sketch).

const T := 0.30
const R := T * 0.5
const H := 1.8
const PRINT := Color(0.72, 0.52, 0.40)
const FLOOR_C := Color(0.45, 0.28, 0.18)

var _csg: CSGCombiner3D
var _mat: StandardMaterial3D
var _cam: Camera3D
var _yaw := -0.4
var _pitch := -0.55
var _captured := true
var _anchors: Array[Vector3] = []

func _ready() -> void:
	_mat = StandardMaterial3D.new()
	_mat.albedo_color = PRINT
	_mat.roughness = 0.92
	_setup_world()
	_csg = CSGCombiner3D.new()
	_csg.name = "PrintCSG"
	_csg.use_collision = true
	add_child(_csg)

	_anchors.clear()
	_example_l(Vector3(0, 0, 0), "1  L-CORNER\ncove = □−¼cyl\n+ bullnose outside")
	_example_l(Vector3(5.5, 0, 0), "2  L (again)\nsame rule both sides")
	_example_t(Vector3(12.0, 0, 0), "3  T-JUNCTION\n2× □−¼cyl cove\ncrossbar continuous")
	_example_jamb(Vector3(18.5, 0, 0), "4  FREE END\nconvex bullnose")
	_example_colinear(Vector3(24.0, 0, 0), "5  COLINEAR\nflat face, no gap")

	_cam = Camera3D.new()
	_cam.current = true
	_cam.fov = 60.0
	add_child(_cam)
	_set_view(_anchors[0] + Vector3(1.2, 2.4, 3.2))
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_hud()
	print("CornerScratch rebuilt: r=", R, " — cove=square−¼cyl ADD, convex=bullnose")

func _setup_world() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 35, 0)
	sun.light_energy = 1.35
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.55, 0.38, 0.26)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.5, 0.38, 0.3)
	e.ambient_light_energy = 0.55
	env.environment = e
	add_child(env)
	_mesh_box(Vector3(40, 0.08, 16), FLOOR_C, Vector3(12, -0.04, 1.5))

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and _captured:
		_yaw -= event.relative.x * 0.0025
		_pitch -= event.relative.y * 0.0025
		_pitch = clampf(_pitch, -1.2, 0.2)
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				_captured = not _captured
				Input.mouse_mode = (
					Input.MOUSE_MODE_CAPTURED if _captured else Input.MOUSE_MODE_VISIBLE
				)
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5:
				var i: int = int(event.keycode) - int(KEY_1)
				if i >= 0 and i < _anchors.size():
					_set_view(_anchors[i] + Vector3(1.2, 2.4, 3.2))

func _process(delta: float) -> void:
	if _cam == null:
		return
	_cam.rotation = Vector3(_pitch, _yaw, 0.0)
	var basis := _cam.global_transform.basis
	var wish := Vector3.ZERO
	if Input.is_key_pressed(KEY_W):
		wish -= basis.z
	if Input.is_key_pressed(KEY_S):
		wish += basis.z
	if Input.is_key_pressed(KEY_A):
		wish -= basis.x
	if Input.is_key_pressed(KEY_D):
		wish += basis.x
	if Input.is_key_pressed(KEY_E):
		wish += Vector3.UP
	if Input.is_key_pressed(KEY_Q):
		wish -= Vector3.UP
	if wish.length_squared() > 0.0:
		_cam.global_position += wish.normalized() * 6.0 * delta

func _set_view(pos: Vector3) -> void:
	_cam.global_position = pos
	_yaw = -0.4
	_pitch = -0.55

# ── examples ───────────────────────────────────────────────────────────

func _example_l(origin: Vector3, title: String) -> void:
	## L: south wall along +X, west wall along +Z. Room in +X/+Z.
	## Inside tip (T/2, T/2) → concave. Outside tip (0,0) → convex.
	_anchors.append(origin)
	_label(title, origin + Vector3(1.0, H + 0.35, 1.0))
	_pad(origin, 3.2, 3.2)
	_add_box(Vector3(2.4, H, T), origin + Vector3(1.2, H * 0.5, 0.0))
	_add_box(Vector3(T, H, 2.4), origin + Vector3(0.0, H * 0.5, 1.2))
	# Inner tip; room in +X/+Z
	_cove_at(origin + Vector3(T * 0.5, 0.0, T * 0.5), 1.0, 1.0)
	_bullnose_at(origin + Vector3(0.0, 0.0, 0.0))

func _example_t(origin: Vector3, title: String) -> void:
	## Crossbar = one continuous box. Stem butts +Z face. Two cove inserts.
	_anchors.append(origin)
	_label(title, origin + Vector3(0.0, H + 0.45, 1.6))
	_pad(origin + Vector3(-0.2, 0, 0), 4.4, 3.6)
	_add_box(Vector3(4.0, H, T), origin + Vector3(0.0, H * 0.5, 0.0))
	var stem_len := 2.0
	_add_box(
		Vector3(T, H, stem_len),
		origin + Vector3(0.0, H * 0.5, T * 0.5 + stem_len * 0.5)
	)
	# Left reentrant: tip west of stem; room in −X/+Z
	_cove_at(origin + Vector3(-T * 0.5, 0.0, T * 0.5), -1.0, 1.0)
	# Right reentrant: tip east of stem; room in +X/+Z
	_cove_at(origin + Vector3(T * 0.5, 0.0, T * 0.5), 1.0, 1.0)
	_bullnose_at(origin + Vector3(0.0, 0.0, T * 0.5 + stem_len))

func _example_jamb(origin: Vector3, title: String) -> void:
	_anchors.append(origin)
	_label(title, origin + Vector3(0.8, H + 0.35, 0.3))
	_pad(origin, 2.6, 2.0)
	_add_box(Vector3(2.0, H, T), origin + Vector3(1.0, H * 0.5, 0.0))
	_bullnose_at(origin + Vector3(2.0, 0.0, 0.0))
	_bullnose_at(origin + Vector3(0.0, 0.0, 0.0))

func _example_colinear(origin: Vector3, title: String) -> void:
	_anchors.append(origin)
	_label(title, origin + Vector3(1.2, H + 0.35, 0.3))
	_pad(origin, 3.6, 2.0)
	_add_box(Vector3(1.7, H, T), origin + Vector3(0.85, H * 0.5, 0.0))
	_add_box(Vector3(1.7, H, T), origin + Vector3(2.35, H * 0.5, 0.0))
	# Ends only — no mid-span subtract
	_bullnose_at(origin + Vector3(0.0, 0.0, 0.0))
	_bullnose_at(origin + Vector3(3.2, 0.0, 0.0))

# ── CSG helpers ────────────────────────────────────────────────────────

func _add_box(size: Vector3, pos: Vector3) -> void:
	var b := CSGBox3D.new()
	b.size = size
	b.position = pos
	b.material = _mat
	_csg.add_child(b)

func _cove_at(inner_tip: Vector3, dir_x: float, dir_z: float) -> void:
	## ADD (square − quarter-cylinder) into the reentrant corner.
	## Square sits in the room against both walls; cyl subtracted from the
	## room-ward corner → concave arc faces the room (MSPaint sketch).
	var nest := CSGCombiner3D.new()
	nest.operation = CSGShape3D.OPERATION_UNION
	var box := CSGBox3D.new()
	box.size = Vector3(R, H, R)
	box.position = Vector3(
		inner_tip.x + dir_x * R * 0.5,
		H * 0.5,
		inner_tip.z + dir_z * R * 0.5
	)
	box.material = _mat
	nest.add_child(box)
	var cyl := CSGCylinder3D.new()
	cyl.operation = CSGShape3D.OPERATION_SUBTRACTION
	cyl.radius = R
	cyl.height = H + 0.04
	cyl.sides = 16
	cyl.position = Vector3(
		inner_tip.x + dir_x * R,
		H * 0.5,
		inner_tip.z + dir_z * R
	)
	cyl.material = _mat
	nest.add_child(cyl)
	_csg.add_child(nest)

func _bullnose_at(outer_tip: Vector3) -> void:
	## Convex free/outer corner; r = T/2 → flush with wall faces.
	var c := CSGCylinder3D.new()
	c.radius = R
	c.height = H
	c.sides = 12
	c.position = Vector3(outer_tip.x, H * 0.5, outer_tip.z)
	c.material = _mat
	_csg.add_child(c)

func _pad(origin: Vector3, w: float, d: float) -> void:
	_mesh_box(
		Vector3(w, 0.04, d),
		FLOOR_C.lightened(0.08),
		origin + Vector3(w * 0.4, 0.0, d * 0.35)
	)

func _mesh_box(size: Vector3, color: Color, pos: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.95
	mi.material_override = m
	mi.position = pos
	add_child(mi)

func _label(text: String, pos: Vector3) -> void:
	var l := Label3D.new()
	l.text = text
	l.font_size = 42
	l.modulate = Color(0.95, 0.92, 0.85)
	l.outline_size = 8
	l.outline_modulate = Color(0, 0, 0, 0.85)
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = pos
	add_child(l)

func _hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.0
	panel.anchor_top = 1.0
	panel.anchor_right = 0.0
	panel.anchor_bottom = 1.0
	panel.offset_left = 16
	panel.offset_top = -150
	panel.offset_right = 580
	panel.offset_bottom = -16
	layer.add_child(panel)
	var label := Label.new()
	label.text = (
		"CORNER SCRATCH  ·  WASD fly  ·  mouse  ·  Q/E  ·  Esc\n"
		+ "1–2 L (concave+convex)  ·  3 T  ·  4 jamb  ·  5 colinear\n"
		+ "r = T/2 = %.2f m   ·   cove = ADD(□ − ¼cyl)   ·   bullnose @ outer/free"
		% R
	)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(label)
