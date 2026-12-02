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
const STAIR_X := 9.5
const STAIR_Z := 3.5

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
	_chapea_vault_shell(root, living_size.x, living_size.y, living_size.z, col, col.darkened(0.08))
	_regolith_berm(root, living_size.x, living_size.z)
	_airlock_node(root, living_size.z * 0.5)
	_box(Vector3(living_size.x + 2.5, 0.22, living_size.z + 2.5), CONCRETE_DARK, Vector3(0, -2.8, 0), root)
	_label(name, Vector3(0, living_size.y + 1.6, 0), root, 48)

func _chapea_vault_shell(
	parent: Node3D, w: float, h: float, d: float, color: Color, rib_color: Color
) -> void:
	## Mars Dune Alpha (ICON/BIG CHAPEA) — see docs/art/SHELL_ROOF.md + video ref DqCpt5tnKUg @1:04.
	## Walls print in place (beaded). Roof reads as ONE sealed opaque skin (airproof, no light leaks);
	## smooth gray crossbars under the vault are the separately poured/lifted members.
	var t := 0.28
	var wall_h := h * 0.78
	var skin := rib_color # continuous roof/wall shell color
	var crossbar := Color(0.48, 0.46, 0.44) # smooth poured beam — not beaded
	# Long side walls (±X)
	_box(Vector3(t, wall_h, d * 0.96), color, Vector3(-w * 0.5, wall_h * 0.5, 0), parent)
	_box(Vector3(t, wall_h, d * 0.96), color, Vector3(w * 0.5, wall_h * 0.5, 0), parent)
	# Rear (−Z) / front (+Z) with airlock gap
	_box(Vector3(w * 0.96, wall_h, t), color, Vector3(0, wall_h * 0.5, -d * 0.5), parent)
	var gap := 3.6
	var side := (w * 0.96 - gap) * 0.5
	_box(Vector3(side, wall_h, t), color, Vector3(-gap * 0.5 - side * 0.5, wall_h * 0.5, d * 0.5), parent)
	_box(Vector3(side, wall_h, t), color, Vector3(gap * 0.5 + side * 0.5, wall_h * 0.5, d * 0.5), parent)

	# Continuous sealed vault skin — strips span FULL length (X); only segmented along Z for curvature.
	# Overlap chords so no sky shows through (opaque enclosure).
	var rise := h * 0.42
	var half_d := d * 0.48
	var arch_segs := 16
	var skin_x := w * 0.94
	var skin_thick := 0.28
	for s in range(arch_segs):
		var u0 := (float(s) / float(arch_segs)) * 2.0 - 1.0
		var u1 := (float(s + 1) / float(arch_segs)) * 2.0 - 1.0
		var um := (u0 + u1) * 0.5
		var z := um * half_d
		# Wall curves into vault (cos^2 ridge) — continuous from eaves
		var wave := cos(um * PI * 0.5)
		wave *= wave
		var y := wall_h + rise * wave
		var y0 := wall_h + rise * pow(cos(u0 * PI * 0.5), 2.0)
		var y1 := wall_h + rise * pow(cos(u1 * PI * 0.5), 2.0)
		var chord := absf(u1 - u0) * half_d * 1.12 # overlap → no gaps
		var slope := (y1 - y0) / maxf(absf(u1 - u0) * half_d, 0.01)
		var leaf := _box(Vector3(skin_x, skin_thick, chord), skin, Vector3(0, y, z), parent, 1.0, false)
		leaf.rotation.x = atan(slope)
		# Interior bead ridges follow the print layers around the curve (opaque, no alpha)
		var bead := _box(
			Vector3(skin_x * 0.98, 0.055, chord * 0.85),
			skin.lightened(0.06),
			Vector3(0, y - skin_thick * 0.55, z),
			parent,
			1.0,
			false
		)
		bead.rotation.x = atan(slope)
		# Exterior bead (soft-serve layers read from outside too)
		var bead_out := _box(
			Vector3(skin_x * 0.98, 0.05, chord * 0.85),
			skin.lightened(0.04),
			Vector3(0, y + skin_thick * 0.55, z),
			parent,
			1.0,
			false
		)
		bead_out.rotation.x = atan(slope)

	# Smooth crossbars — separately poured/lifted members under the skin (~3 ft bays)
	var bay := 0.9
	var n_bars := int(floor(w * 0.9 / bay))
	var bar_span := float(n_bars) * bay
	var bar_x0 := -bar_span * 0.5
	for p in range(n_bars + 1):
		var x := bar_x0 + float(p) * bay
		# Follow vault underside as a few chord segments so the bar sits under the curve
		var bar_segs := 8
		for s in range(bar_segs):
			var u0 := (float(s) / float(bar_segs)) * 2.0 - 1.0
			var u1 := (float(s + 1) / float(bar_segs)) * 2.0 - 1.0
			var um := (u0 + u1) * 0.5
			var z := um * half_d
			var wave := pow(cos(um * PI * 0.5), 2.0)
			var y := wall_h + rise * wave - 0.22 # under skin
			var y0 := wall_h + rise * pow(cos(u0 * PI * 0.5), 2.0) - 0.22
			var y1 := wall_h + rise * pow(cos(u1 * PI * 0.5), 2.0) - 0.22
			var chord := absf(u1 - u0) * half_d * 1.05
			var slope := (y1 - y0) / maxf(absf(u1 - u0) * half_d, 0.01)
			var bar := _box(Vector3(0.18, 0.14, chord), crossbar, Vector3(x, y, z), parent, 1.0, false)
			bar.rotation.x = atan(slope)

	# Eave bond where vault meets long walls (bearing ledge)
	_box(Vector3(skin_x, 0.2, 0.35), crossbar.darkened(0.05), Vector3(0, wall_h + 0.05, -half_d), parent, 1.0, false)
	_box(Vector3(skin_x, 0.2, 0.35), crossbar.darkened(0.05), Vector3(0, wall_h + 0.05, half_d), parent, 1.0, false)

	# Dense horizontal print beads on long walls
	var bead_h := 0.085
	var n_beads := int(wall_h / bead_h)
	for bi in range(n_beads):
		var ly := bead_h * (float(bi) + 0.5)
		var stripe := color.lightened(0.05 if (bi % 2) == 0 else 0.0)
		_box(Vector3(0.07, bead_h * 0.72, d * 0.92), stripe, Vector3(-w * 0.5 - 0.03, ly, 0), parent, 1.0, false)
		_box(Vector3(0.07, bead_h * 0.72, d * 0.92), stripe, Vector3(w * 0.5 + 0.03, ly, 0), parent, 1.0, false)
	# Side windows punched in walls only (roof stays light-tight)
	var glass := Color(0.45, 0.62, 0.75)
	for wz in [-d * 0.28, 0.0, d * 0.28]:
		_box(Vector3(0.06, 0.85, 1.5), glass, Vector3(-w * 0.5 - 0.04, 1.45, wz), parent, 0.55, false)
		_box(Vector3(0.06, 0.85, 1.5), glass, Vector3(w * 0.5 + 0.04, 1.45, wz), parent, 0.55, false)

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
	var zc := (z0 + z1) * 0.5
	_box(Vector3(0.18, h, absf(z1 - z0)), CONCRETE_DARK, Vector3(x, y0 + h * 0.5, zc), parent)

func _wall_z(parent: Node3D, z: float, x0: float, x1: float, y0: float, h: float) -> void:
	var xc := (x0 + x1) * 0.5
	_box(Vector3(absf(x1 - x0), h, 0.18), CONCRETE_DARK, Vector3(xc, y0 + h * 0.5, z), parent)

func _wall_z_with_slide(
	parent: Node3D, z: float, x0: float, x1: float, y0: float, h: float, door_x: float, door_w: float = 1.05
) -> void:
	var left_end := door_x - door_w * 0.5
	var right_start := door_x + door_w * 0.5
	if left_end > x0 + 0.05:
		_wall_z(parent, z, x0, left_end, y0, h)
	if x1 > right_start + 0.05:
		_wall_z(parent, z, right_start, x1, y0, h)
	_door_marker(parent, Vector3(door_x, y0 + h * 0.42, z), door_w * 0.9, h * 0.82, "SLIDE", "z")

func _floor(parent: Node3D, x0: float, x1: float, z0: float, z1: float, y: float, color: Color) -> void:
	_box(
		Vector3(absf(x1 - x0), 0.1, absf(z1 - z0)),
		color,
		Vector3((x0 + x1) * 0.5, y, (z0 + z1) * 0.5),
		parent
	)

func _build_h2_living() -> void:
	var root := Node3D.new()
	root.name = "H2_Living"
	root.add_to_group("review_living")
	add_child(root)
	var y0 := 0.12
	var h := 2.55

	_add_berth(root, -11.0, -4.6, -5.1, -2.4, true, "BERTH 1", y0, h)
	_add_berth(root, -11.0, -4.6, -2.3, 0.3, true, "BERTH 2", y0, h)
	_add_berth(root, 4.6, 11.0, -5.1, -2.4, false, "BERTH 3", y0, h)
	_add_berth(root, 4.6, 11.0, -2.3, 0.3, false, "BERTH 4", y0, h)
	_add_hygiene_pod(root, -2.15, -0.08, -5.1, 0.3, false, "HYGIENE W", y0, h)
	_add_hygiene_pod(root, 0.08, 2.15, -5.1, 0.3, true, "HYGIENE E", y0, h)
	_label("shared\nwet wall", Vector3(0, y0 + h - 0.15, -2.4), root, 22)
	_floor(root, -4.6, -2.15, -5.1, 0.3, y0, Color(0.48, 0.46, 0.44))
	_floor(root, 2.15, 4.6, -5.1, 0.3, y0, Color(0.48, 0.46, 0.44))

	_floor(root, -11.0, 11.0, 0.6, 4.8, y0, OPEN_FLOOR)
	# Half-wall only behind hygiene — leave clear mouths into berth corridors (±x)
	_box(Vector3(2.4, 0.9, 0.12), CONCRETE_DARK, Vector3(0, y0 + 0.45, 0.6), root)

	_floor(root, -11.0, -0.3, 0.6, 4.8, y0, Color(0.55, 0.5, 0.4))
	_box(Vector3(3.2, 0.4, 2.0), CONCRETE, Vector3(-7.5, y0 + 0.25, 3.2), root) # low table
	_box(Vector3(2.4, 0.55, 0.7), Color(0.4, 0.35, 0.32), Vector3(-6.0, y0 + 0.35, 4.0), root) # sofa
	_box(Vector3(0.7, 0.55, 1.6), Color(0.4, 0.35, 0.32), Vector3(-9.4, y0 + 0.35, 3.4), root)
	_label("LOUNGE / REC", Vector3(-6.5, y0 + 1.5, 3.0), root, 34)
	_floor(root, -11.0, -6.2, 0.6, 2.4, y0, Color(0.42, 0.46, 0.5))
	_box(Vector3(4.6, 1.25, 0.12), CONCRETE_DARK, Vector3(-8.6, y0 + 0.62, 2.4), root)
	_box(Vector3(0.12, 1.25, 1.7), CONCRETE_DARK, Vector3(-6.2, y0 + 0.62, 1.5), root)
	_box(Vector3(2.4, 0.85, 0.7), STEEL, Vector3(-9.3, y0 + 0.45, 1.3), root) # consoles
	_box(Vector3(0.9, 0.7, 0.08), Color(0.2, 0.55, 0.75), Vector3(-10.2, y0 + 1.15, 1.3), root, 0.85, false)
	_box(Vector3(0.9, 0.7, 0.08), Color(0.2, 0.55, 0.75), Vector3(-8.4, y0 + 1.15, 1.3), root, 0.85, false)
	_label("TELEOPS\n(corner)", Vector3(-8.6, y0 + 2.0, 1.4), root, 30)

	# Kitchen / dining — galley on +X wall; clear aisle at z≈0.9 into east berths
	_floor(root, 0.3, 8.3, 0.6, 4.8, y0, Color(0.58, 0.52, 0.4))
	_floor(root, 8.3, 11.0, 0.6, 2.15, y0, Color(0.58, 0.52, 0.4))
	_floor(root, 8.3, 11.0, 4.85, 5.2, y0, Color(0.5, 0.48, 0.45))
	# Galley on far +X wall — clear of stair (stair x≈8.8–10.2) and berth aisle
	_box(Vector3(0.55, 0.95, 3.2), STEEL, Vector3(10.85, y0 + 0.48, 2.4), root)
	_box(Vector3(0.4, 0.55, 3.0), STEEL.darkened(0.12), Vector3(10.9, y0 + 2.05, 2.4), root) # uppers
	_box(Vector3(0.45, 0.12, 0.45), Color(0.55, 0.58, 0.6), Vector3(10.8, y0 + 1.05, 1.2), root) # sink
	_box(Vector3(0.6, 1.5, 0.6), STEEL, Vector3(10.85, y0 + 0.75, 4.2), root) # fridge
	_label("KITCHEN", Vector3(9.5, y0 + 1.7, 2.2), root, 30)
	# Dining south of aisle, west of galley — not across corridor threshold
	_box(Vector3(2.4, 0.35, 1.1), CONCRETE, Vector3(6.2, y0 + 0.25, 3.4), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(5.3, y0 + 0.5, 2.95), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(7.1, y0 + 0.5, 2.95), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(5.3, y0 + 0.5, 3.85), root)
	_box(Vector3(0.4, 0.85, 0.4), CONCRETE_DARK, Vector3(7.1, y0 + 0.5, 3.85), root)
	_label("DINING", Vector3(6.2, y0 + 1.15, 3.4), root, 28)
	_label("STAIR WELL ↓", Vector3(STAIR_X, y0 + 0.4, STAIR_Z), root, 24)
	_label("AISLE → berths", Vector3(3.5, y0 + 0.35, 0.95), root, 20)

	_box(Vector3(0.08, 0.7, 3.8), Color(0.7, 0.65, 0.55), Vector3(0, y0 + 0.35, 2.7), root, 1.0, false)
	# Overhead service duct along social spine (visual — don’t block standing height)
	_box(Vector3(16.0, 0.22, 0.4), STEEL.lightened(0.15), Vector3(0, y0 + h - 0.2, 2.4), root, 1.0, false)
	_box(Vector3(0.35, 0.18, 3.2), STEEL.lightened(0.1), Vector3(-4.0, y0 + h - 0.22, 2.4), root, 1.0, false)

	_floor(root, -3.5, 3.5, 4.85, 5.4, y0, Color(0.4, 0.42, 0.45))
	_label("→ AIRLOCK", Vector3(0, y0 + 1.15, 5.1), root, 26)
	# Mudroom strip — dust / suit staging before social core
	_box(Vector3(2.8, 0.04, 0.55), Color(0.35, 0.32, 0.3), Vector3(0, y0 + 0.08, 4.95), root, 1.0, false)
	_box(Vector3(0.15, 1.6, 0.15), STEEL, Vector3(-1.5, y0 + 0.9, 5.15), root, 1.0, false)
	_box(Vector3(0.15, 1.6, 0.15), STEEL, Vector3(1.5, y0 + 0.9, 5.15), root, 1.0, false)
	_box(Vector3(0.5, 0.7, 0.35), STEEL.darkened(0.2), Vector3(-2.4, y0 + 0.4, 5.05), root) # suit locker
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
	_wall_z(parent, z0, x0, x1, y0, h)
	_wall_z(parent, z1, x0, x1, y0, h)
	if door_on_plus_x:
		_wall_x(parent, x0, z0, z1, y0, h)
		var door_z := (z0 + z1) * 0.5
		_wall_x(parent, x1, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x1, door_z + 0.5, z1, y0, h)
		_door_marker(parent, Vector3(x1, y0 + h * 0.42, door_z), 0.9, h * 0.82, "SLIDE", "x")
	else:
		_wall_x(parent, x1, z0, z1, y0, h)
		var door_z2 := (z0 + z1) * 0.5
		_wall_x(parent, x0, z0, door_z2 - 0.5, y0, h)
		_wall_x(parent, x0, door_z2 + 0.5, z1, y0, h)
		_door_marker(parent, Vector3(x0, y0 + h * 0.42, door_z2), 0.9, h * 0.82, "SLIDE", "x")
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
	_wall_z(parent, z0, x0, x1, y0, h)
	_wall_z(parent, z1, x0, x1, y0, h)
	var door_z := (z0 + z1) * 0.5
	if door_on_plus_x:
		_wall_x(parent, x0, z0, z1, y0, h)
		_wall_x(parent, x1, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x1, door_z + 0.5, z1, y0, h)
		_door_marker(parent, Vector3(x1, y0 + h * 0.42, door_z), 0.95, h * 0.82, "SLIDE", "x")
	else:
		_wall_x(parent, x1, z0, z1, y0, h)
		_wall_x(parent, x0, z0, door_z - 0.5, y0, h)
		_wall_x(parent, x0, door_z + 0.5, z1, y0, h)
		_door_marker(parent, Vector3(x0, y0 + h * 0.42, door_z), 0.95, h * 0.82, "SLIDE", "x")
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
	var y0 := -2.75
	var h := 2.35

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

	_label("STAIR ↑", Vector3(STAIR_X, y0 + 0.5, STAIR_Z + 1.2), root, 24)

	_floor(root, -11.0, -8.6, 0.8, 2.6, y0, Color(0.38, 0.36, 0.4))
	_wall_z(root, 2.6, -11.0, -8.6, y0, h)
	_wall_x(root, -11.0, 0.8, 2.6, y0, h)
	_wall_x(root, -8.6, 0.8, 2.6, y0, h)
	_wall_z_with_slide(root, 0.8, -11.0, -8.6, y0, h, -9.8)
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
	_door_marker(root, Vector3(-5.5, y0 + h * 0.42, 0.8), 1.0, h * 0.85, "HATCH")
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

	# Stair well landing pad (geometry from _build_stair_stack)
	_floor(root, 8.4, 11.0, 2.2, 4.8, y0, Color(0.45, 0.43, 0.4))
	_label("H2 BASEMENT", Vector3(0, -0.2, -5.7), root, 32)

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
	_wall_z(parent, z0, x0, x1, y0, h)
	_wall_x(parent, x0, z0, z1, y0, h)
	_wall_x(parent, x1, z0, z1, y0, h)
	_wall_z_with_slide(parent, z1, x0, x1, y0, h, (x0 + x1) * 0.5)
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
	## Ship-style stair: ~0.20 m rise, connects living y≈0.12 to basement y≈-2.75
	var root := Node3D.new()
	root.name = "StairStack"
	add_child(root)
	var steps := 14
	var rise := 0.205
	var run := 0.27
	var width := 1.45
	var top_y := 0.12
	var start_z := 4.55
	for i in range(steps):
		var y := top_y - float(i) * rise - rise * 0.5
		var z := start_z - float(i) * run - run * 0.5
		_box(Vector3(width, rise, run), STEEL.lightened(0.1), Vector3(STAIR_X, y, z), root)
		# High-vis nosing strip (visual only)
		_box(
			Vector3(width * 0.96, 0.02, 0.04),
			Color(0.85, 0.7, 0.25),
			Vector3(STAIR_X, y + rise * 0.5 + 0.01, z - run * 0.45),
			root,
			1.0,
			false
		)
	# Handrail (visual)
	_box(Vector3(0.06, 2.6, steps * run), CONCRETE_DARK, Vector3(STAIR_X - width * 0.55, -1.0, start_z - steps * run * 0.5), root, 1.0, false)
	_box(Vector3(0.06, 2.6, steps * run), CONCRETE_DARK, Vector3(STAIR_X + width * 0.55, -1.0, start_z - steps * run * 0.5), root, 1.0, false)
	_label("STAIR", Vector3(STAIR_X, 1.4, 4.7), root, 22)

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
	_omni(root, Vector3(STAIR_X, 0.2, STAIR_Z), 4.0, 0.45)

func _omni(parent: Node3D, pos: Vector3, range_m: float, energy: float) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.omni_range = range_m
	l.light_energy = energy
	l.light_color = Color(1.0, 0.95, 0.88)
	l.shadow_enabled = false
	parent.add_child(l)

func _sanity_log() -> void:
	## Livability / realism checklist (console + design notes)
	print("Sanity: MDA roof — sealed continuous vault skin + smooth lifted crossbars")
	print("Sanity: walls print-beaded; berms exterior-only; kitchen on +X; berth aisle clear")
	print("Sanity: slide doors proximity-open; half-wall only behind hygiene")
	print("Sanity: stair ~2.87m; player lab by stair; util/storage/storm haven stocked")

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
	label.text = "WALK  ·  WASD  ·  mouse  ·  Shift  ·  C crouch  ·  Esc\nF1 living  ·  F2 basement  ·  doors auto-slide near you"
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(label)
