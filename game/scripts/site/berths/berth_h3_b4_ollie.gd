class_name BerthH3B4Ollie
extends RefCounted
## H3 B4 — Owen "Ollie" Halvorsen (EVA Suits, Robotics & Embedded Controls Technician, Hab 3)
## Thin modular loader placing the bespoke Blender 5.3.1 hero prop pack into berth_root.
## Note: H3 B4 is an East berth (in_dir = -1.0). Zero extra lights; all meshes no_batch.

const GLB_PATH := "res://assets/props/berths/berth_h3_b4_ollie_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable())
	if not load_glb.is_valid():
		push_warning("BerthH3B4Ollie: missing load_glb callable in ctx")
		return

	var pack_root: Node3D = load_glb.call(GLB_PATH) as Node3D
	if pack_root == null:
		push_warning("BerthH3B4Ollie: failed to load %s" % GLB_PATH)
		return

	var out_x: float = float(ctx["out_x"])
	var in_dir: float = float(ctx["in_dir"])
	var in_z0: float = float(ctx["in_z0"])
	var ftop: float = float(ctx["ftop"])
	var wall_s_z: float = float(ctx["wall_s_z"])
	var wall_n_z: float = float(ctx["wall_n_z"])
	var desk_cx: float = float(ctx["desk_cx"])
	var desk_top_y: float = float(ctx["desk_top_y"])
	var mon_cx: float = float(ctx["mon_cx"])
	var shelf_cx: float = float(ctx["shelf_cx"])
	var caddy_cx: float = float(ctx["caddy_cx"])
	var caddy_top_y: float = float(ctx["caddy_top_y"])

	# Cleanly upgrade the default flat keyboard slab & slide the stock ceramic mug clear of the 8 TB NAS
	_clear_stock_keyboard_and_nudge_mug(berth_root, desk_cx, mon_cx, desk_top_y, in_z0, in_dir)

	var placements: Array[Dictionary] = [
		{
			"name": "WallArt_South_RetroSciFiPosters",
			"pos": Vector3(desk_cx, ftop + 1.54, wall_s_z),
			"yaw": 0.0,
		},
		{
			"name": "WallArt_North_PinoutPegboard",
			"pos": Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			"yaw": PI,
		},
		{
			"name": "DeskProp_Custom75MechKeyboard",
			"pos": Vector3(mon_cx, desk_top_y + 0.006, in_z0 + 0.43),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_8TBNVMeMediaServer",
			"pos": Vector3(desk_cx + in_dir * 0.50, desk_top_y, in_z0 + 0.24),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_DoserBreadboard",
			"pos": Vector3(desk_cx - in_dir * 0.48, desk_top_y, in_z0 + 0.40),
			"yaw": 0.0,
		},
		{
			"name": "Caddy_HoodieAndPartsCase",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		{
			"name": "ShelfTop_xEMUWristRingAndRadio",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	]

	for spec: Dictionary in placements:
		var node_name: String = str(spec["name"])
		var prop: Node3D = pack_root.find_child(node_name, true, false) as Node3D
		if prop == null:
			push_warning("BerthH3B4Ollie: node '%s' not found in %s" % [node_name, GLB_PATH])
			continue
		var old_parent := prop.get_parent()
		if old_parent != null:
			old_parent.remove_child(prop)
		_clear_owner_recursive(prop)
		prop.position = spec["pos"] as Vector3
		prop.rotation = Vector3(0.0, float(spec["yaw"]), 0.0)
		berth_root.add_child(prop)

	pack_root.queue_free()


static func _clear_owner_recursive(node: Node) -> void:
	node.owner = null
	if node is MeshInstance3D and node.name.ends_with("_ClearLid"):
		(node as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for ch in node.get_children():
		_clear_owner_recursive(ch)


static func _clear_stock_keyboard_and_nudge_mug(
	berth_root: Node3D,
	desk_cx: float,
	mon_cx: float,
	desk_top_y: float,
	in_z0: float,
	in_dir: float
) -> void:
	var kb_ref := Vector3(mon_cx, desk_top_y + 0.016, in_z0 + 0.428)
	var mug_ref := Vector2(desk_cx + in_dir * 0.55, in_z0 + 0.25)
	var mug_shift := Vector3(in_dir * 0.07, 0.0, 0.24)
	var to_remove: Array[Node] = []

	for ch in berth_root.get_children():
		if not (ch is MeshInstance3D):
			continue
		var mi := ch as MeshInstance3D
		# 1) Remove the 2 stock flat keyboard BoxMesh slabs replaced by Custom75MechKeyboard
		if mi.mesh is BoxMesh:
			var bm := mi.mesh as BoxMesh
			if mi.position.distance_to(kb_ref) < 0.03 and bm.size.x >= 0.32 and bm.size.x <= 0.39 and bm.size.y <= 0.025:
				to_remove.append(mi)
				continue
		# 2) Slide stock ceramic mug cylinders out of the 8 TB NVMe Media Server footprint
		if mi.mesh is CylinderMesh:
			var d_xz := Vector2(mi.position.x - mug_ref.x, mi.position.z - mug_ref.y).length()
			if d_xz < 0.075 and mi.position.y >= desk_top_y - 0.005 and mi.position.y <= desk_top_y + 0.115:
				mi.position += mug_shift

	for n in to_remove:
		berth_root.remove_child(n)
		n.queue_free()
