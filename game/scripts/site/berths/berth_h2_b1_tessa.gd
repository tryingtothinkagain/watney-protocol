class_name BerthH2B1Tessa
extends RefCounted

## H2 B1 — Dr. Tessa Lindholm (Analytical Geochemist, Nordic Geochem, Hab 2)
## Pure-Gemini-Neon bespoke museum-grade bedroom hero prop pack loader.
## Places 6 sculpted Blender 5.3.1 hero prop assemblies with ZERO extra shadow lights.

const GLB_PATH := "res://assets/props/berths/berth_h2_b1_tessa_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	if berth_root == null or not ctx.has("load_glb"):
		return
	var load_fn: Callable = ctx["load_glb"]
	var pack: Node3D = load_fn.call(GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH2B1Tessa: failed to load %s" % GLB_PATH)
		return

	pack.name = "H2_B1_Tessa_HeroProps"
	pack.position = Vector3.ZERO
	berth_root.add_child(pack)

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

	var placements: Dictionary = {
		"WallArt_South_SwedishBirch": [
			Vector3(desk_cx, ftop + 1.52, wall_s_z),
			0.0,
		],
		"WallArt_North_EvaporiteChart": [
			Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			PI,
		],
		"DeskProp_PourOverCoffeeSet": [
			Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.28),
			0.0,
		],
		"DeskProp_SourdoughJarAndNotebooks": [
			Vector3(desk_cx - in_dir * 0.46, desk_top_y, in_z0 + 0.42),
			0.0,
		],
		"Caddy_NordicSlippersAndTote": [
			Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			0.0,
		],
		"ShelfTop_VialRackAndTimer": [
			Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			0.0,
		],
	}

	for prop_name: String in placements.keys():
		var node := pack.find_child(prop_name, true, false) as Node3D
		if node == null:
			push_warning("BerthH2B1Tessa: missing node '%s' in %s" % [prop_name, GLB_PATH])
			continue
		var spec: Array = placements[prop_name]
		node.position = spec[0] as Vector3
		node.rotation = Vector3(0.0, float(spec[1]), 0.0)

	# Keep transparent borosilicate glass vessels crisp without casting solid opaque shadows
	_configure_glass_nodes(pack)


static func _configure_glass_nodes(root: Node) -> void:
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D and cur.name.ends_with("Glass"):
			(cur as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for ch in cur.get_children():
			stack.append(ch)
