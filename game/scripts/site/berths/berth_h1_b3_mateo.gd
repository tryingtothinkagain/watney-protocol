class_name BerthH1B3Mateo
extends RefCounted
## H1 Berth 3 — Mateo Delgado (Central Water/UPA/OGA & Pad-Side Sabatier Cryo-ISRU Lead)
## Thin modular hero-prop loader for berth_h1_b3_mateo_props.glb.
##
## Routine Hook Guarantee:
##   - Travel acoustic guitar ("HeroProp_TravelGuitar") is mounted inside a Node3D named
##     "H1_Mateo_GuitarWallMount" in group "mateo_guitar_cradle" (with no_batch metadata),
##     so hab1_crew_routines.gd seamlessly hides it whenever Mateo carries it to H1 Lounge.
##   - The PEEK & walnut wall cradle ("HeroProp_GuitarWallBracket") is mounted separately on
##     berth_root so the empty wall hook remains authentically visible on the North wall!

const PROP_GLB_PATH := "res://assets/props/berths/berth_h1_b3_mateo_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable())
	if not load_glb.is_valid():
		push_warning("BerthH1B3Mateo: ctx['load_glb'] is missing or invalid")
		return

	var pack: Node3D = load_glb.call(PROP_GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH1B3Mateo: failed to load %s" % PROP_GLB_PATH)
		return

	var out_x: float = float(ctx["out_x"])
	var in_dir: float = float(ctx["in_dir"])
	var in_z0: float = float(ctx["in_z0"])
	var ftop: float = float(ctx["ftop"])
	var wall_s_z: float = float(ctx["wall_s_z"])
	var wall_n_z: float = float(ctx["wall_n_z"])
	var desk_cx: float = float(ctx["desk_cx"])
	var desk_top_y: float = float(ctx["desk_top_y"])
	var caddy_cx: float = float(ctx["caddy_cx"])
	var caddy_top_y: float = float(ctx["caddy_top_y"])

	# 1. North-wall detachable travel acoustic guitar inside routine-hooked H1_Mateo_GuitarWallMount
	#    + separate permanent PEEK/walnut wall cradle bracket directly on berth_root!
	var guitar_mount_pos := Vector3(out_x + in_dir * 3.15, ftop + 1.38, wall_n_z - 0.08)

	var g_cradle := Node3D.new()
	g_cradle.name = "H1_Mateo_GuitarWallMount"
	g_cradle.add_to_group("mateo_guitar_cradle")
	g_cradle.set_meta("no_batch", true)
	g_cradle.position = guitar_mount_pos
	g_cradle.rotation.y = PI
	berth_root.add_child(g_cradle)

	_place_part(pack, "HeroProp_TravelGuitar", g_cradle, Vector3.ZERO, 0.0)
	_mark_no_batch_recursive(g_cradle)

	_place_part(pack, "HeroProp_GuitarWallBracket", berth_root, guitar_mount_pos, PI)

	# 2. South-wall warm wood-framed Corpus Christi Bay postcard + pinned acoustic guitar chord sheet
	_place_part(
		pack,
		"WallArt_South_CorpusChristi",
		berth_root,
		Vector3(desk_cx - in_dir * 0.28, ftop + 1.52, wall_s_z),
		0.0
	)

	# 3. South-wall Sabatier Cryo-ISRU stoichiometry & water-loop schematic placard
	_place_part(
		pack,
		"WallArt_South_SabatierChart",
		berth_root,
		Vector3(desk_cx + in_dir * 0.28, ftop + 1.52, wall_s_z),
		0.0
	)

	# 4. Desk right-front (in_dir=-1 -> +X side): studio over-ear headphones on walnut/aluminum stand + open logbook + pen
	_place_part(
		pack,
		"DeskProp_HeadphonesAndLogbook",
		berth_root,
		Vector3(desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.42),
		0.0
	)

	# 5. Desk left-front (in_dir=-1 -> -X side): pair of raw sintered Martian-brick coasters + terracotta mug + brass capo & picks
	#    Offset +0.006 m sits cleanly flush atop the 6 mm leather desk mat covering this zone.
	_place_part(
		pack,
		"DeskProp_BrickCoastersAndMug",
		berth_root,
		Vector3(desk_cx + in_dir * 0.48, desk_top_y + 0.006, in_z0 + 0.34),
		0.0
	)

	# 6. South-wall entry caddy low bench (zero items under door-wall coat rack!):
	#    rolled waxed-canvas guitar-string/hex-key pouch + 1 L stainless bottle + desert-weave slippers
	_place_part(
		pack,
		"Caddy_ToolRollAndWaterBottle",
		berth_root,
		Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
		0.0
	)

	pack.queue_free()


static func _place_part(
	pack: Node3D,
	part_name: String,
	target_parent: Node3D,
	pos: Vector3,
	yaw: float
) -> Node3D:
	var node := pack.find_child(part_name, true, false) as Node3D
	if node == null:
		push_warning("BerthH1B3Mateo: missing node '%s' in %s" % [part_name, PROP_GLB_PATH])
		return null
	var old_parent := node.get_parent()
	if old_parent != null:
		old_parent.remove_child(node)
	_clear_owner_recursive(node)
	node.transform = Transform3D.IDENTITY
	node.position = pos
	node.rotation = Vector3(0.0, yaw, 0.0)
	target_parent.add_child(node)
	_mark_no_batch_recursive(node)
	return node


static func _clear_owner_recursive(root: Node) -> void:
	root.owner = null
	for child in root.get_children():
		_clear_owner_recursive(child)


static func _mark_no_batch_recursive(root: Node) -> void:
	root.set_meta("no_batch", true)
	for child in root.get_children():
		_mark_no_batch_recursive(child)
