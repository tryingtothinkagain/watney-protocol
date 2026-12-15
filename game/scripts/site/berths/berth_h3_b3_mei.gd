class_name BerthH3B3Mei
extends RefCounted

## H3 B3 — Lin Mei-Hua ("Mei") — Materials Scientist (Basalt Ceramics, Spun Rockwool & Glass)
## Bespoke museum-grade GLB hero prop loader (East Berth, in_dir = -1.0, 0 extra lights!).

const GLB_PATH := "res://assets/props/berths/berth_h3_b3_mei_props.glb"


static func _place_node(
	pack: Node3D,
	berth_root: Node3D,
	node_name: String,
	pos: Vector3,
	yaw: float = 0.0,
	cast_shadows: bool = true
) -> Node3D:
	var n: Node = pack.find_child(node_name, true, false)
	if n == null or not (n is Node3D):
		push_warning("BerthH3B3Mei: missing node '%s' in %s" % [node_name, GLB_PATH])
		return null
	var n3 := n as Node3D
	var old_parent := n3.get_parent()
	if old_parent != null:
		old_parent.remove_child(n3)
	# Clear imported scene owner recursively so Godot never logs owner-inconsistency warnings
	var clear_stack: Array[Node] = [n3]
	while not clear_stack.is_empty():
		var cur_o: Node = clear_stack.pop_back()
		cur_o.owner = null
		for ch_o in cur_o.get_children():
			clear_stack.append(ch_o)
	berth_root.add_child(n3)
	n3.position = pos
	n3.rotation = Vector3(0.0, yaw, 0.0)
	if not cast_shadows:
		var stack: Array[Node] = [n3]
		while not stack.is_empty():
			var cur: Node = stack.pop_back()
			if cur is MeshInstance3D:
				(cur as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for ch in cur.get_children():
				stack.append(ch)
	return n3


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx["load_glb"]
	var pack := load_glb.call(GLB_PATH) as Node3D
	if pack == null:
		return

	var out_x: float = float(ctx["out_x"])
	var in_dir: float = float(ctx["in_dir"])
	var in_z0: float = float(ctx["in_z0"])
	var ftop: float = float(ctx["ftop"])
	var wall_s_z: float = float(ctx["wall_s_z"])
	var wall_n_z: float = float(ctx["wall_n_z"])
	var desk_cx: float = float(ctx["desk_cx"])
	var desk_top_y: float = float(ctx["desk_top_y"])
	var shelf_cx: float = float(ctx["shelf_cx"])
	var caddy_cx: float = float(ctx["caddy_cx"])
	var caddy_top_y: float = float(ctx["caddy_top_y"])

	# 1. South wall 2x2 astrophotography gallery grid (0.90 x 0.64 m, facing +Z, yaw = 0.0)
	_place_node(
		pack, berth_root, "WallArt_South_BlueSunsetGrid",
		Vector3(desk_cx, ftop + 1.54, wall_s_z), 0.0, false
	)

	# 2. North wall SiO2-Al2O3-FeO Basalt Fiberization Phase Diagram (0.64 x 0.40 m, facing -Z, yaw = PI)
	_place_node(
		pack, berth_root, "WallArt_North_GlazePhaseChart",
		Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z), PI, false
	)

	# 3. Desk East corner: mirrorless astrophotography camera + 300mm telephoto lens on PEEK cradle
	_place_node(
		pack, berth_root, "DeskProp_AstroCameraRig",
		Vector3(desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.40), 0.0, true
	)

	# 4. Desk West corner: fluted ceramic dish + 5 basalt-glass marbles + 3 rockwool plugs + anodized caliper
	_place_node(
		pack, berth_root, "DeskProp_BasaltGlassMarbles",
		Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.34), 0.0, true
	)

	# 5. South-wall low bench: padded charcoal Pelican astro-lens case + twilight-blue indoor slippers
	_place_node(
		pack, berth_root, "Caddy_CameraCaseAndSlippers",
		Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19), 0.0, true
	)

	# 6. Desk-left bookcase top: sintered ceramic bud vase & test cup + 4 progressive glaze coupons on walnut rail
	_place_node(
		pack, berth_root, "ShelfTop_CeramicCouponsAndVase",
		Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19), 0.0, true
	)

	pack.free()
