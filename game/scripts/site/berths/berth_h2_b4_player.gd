class_name BerthH2B4Player
extends RefCounted

## AAA Hero Prop Loader for H2 B4 — THE PLAYER'S QUARTERS (TIST Controlled-Environment Agronomist).
## Pure-Gemini-Neon Blender 5.3.1 GLB pack (<= 12,000 tris, 5 PBR materials, 0 extra shadow lights).
## NOTE: H2 B4 is an East berth -> in_dir = -1.0 (inward direction points West, -X).

const GLB_PATH := "res://assets/props/berths/berth_h2_b4_player_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable()) as Callable
	if not load_glb.is_valid():
		push_warning("BerthH2B4Player.populate: missing ctx['load_glb'] callable")
		return

	var pack: Node3D = load_glb.call(GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH2B4Player.populate: failed to load %s" % GLB_PATH)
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
	var shelf_cx: float = float(ctx["shelf_cx"])

	# Replace only the generic template terracotta desk mug at (desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25)
	# so the player's desk showcases the bespoke chipped TIST University ceramic mug with zero overlap.
	_remove_template_desk_mug(berth_root, desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25)

	var holder := Node3D.new()
	holder.name = "H2_B4_Player_HeroProps"
	holder.set_meta("no_batch", true)
	berth_root.add_child(holder)

	var placements := {
		"WallArt_South_HarlanSOPCard": {
			"pos": Vector3(desk_cx, ftop + 1.52, wall_s_z),
			"yaw": 0.0,
		},
		"WallArt_North_BotanicalPress": {
			"pos": Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			"yaw": PI,
		},
		"DeskProp_TISTMugAndLogbook": {
			"pos": Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.30),
			"yaw": 0.0,
		},
		"DeskProp_SeedTinAndMagnifier": {
			"pos": Vector3(desk_cx - in_dir * 0.46, desk_top_y, in_z0 + 0.42),
			"yaw": 0.0,
		},
		"Caddy_FlightKitAndSlippers": {
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		"ShelfTop_HydroManualsAndGlobe": {
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	}

	for prop_name: String in placements.keys():
		var node := pack.find_child(prop_name, true, false) as Node3D
		if node == null:
			push_warning("BerthH2B4Player.populate: missing node '%s' in %s" % [prop_name, GLB_PATH])
			continue
		if node.get_parent() != null:
			node.get_parent().remove_child(node)
		_clear_owners(node)
		var spec: Dictionary = placements[prop_name]
		node.transform = Transform3D.IDENTITY
		node.position = spec["pos"] as Vector3
		node.rotation = Vector3(0.0, float(spec["yaw"]), 0.0)
		node.set_meta("no_batch", true)
		holder.add_child(node)

	pack.free()


static func _clear_owners(n: Node) -> void:
	n.owner = null
	for ch: Node in n.get_children():
		_clear_owners(ch)


static func _remove_template_desk_mug(
	berth_root: Node3D,
	mug_x: float,
	desk_top_y: float,
	mug_z: float
) -> void:
	## Surgically strips the 5 template CylinderMesh parts of the generic desk mug before static batching.
	var to_remove: Array[Node] = []
	for ch: Node in berth_root.get_children():
		if not (ch is MeshInstance3D):
			continue
		var mi := ch as MeshInstance3D
		if not (mi.mesh is CylinderMesh):
			continue
		var p := mi.position
		if absf(p.x - mug_x) < 0.075 and absf(p.z - mug_z) < 0.055 and p.y >= desk_top_y - 0.005 and p.y <= desk_top_y + 0.11:
			to_remove.append(mi)
	for n: Node in to_remove:
		berth_root.remove_child(n)
		n.free()
