class_name BerthH1B1Nadya
extends RefCounted
## Bespoke AAA prop loader for H1 B1 — Nadya Koroleva (Lead Structural Builder & Acting Superintendent).
## Loads berth_h1_b1_nadya_props.glb (<= 12k tris, 6 packed 2K PBR mats, 0 extra lights) and places
## all 7 hero props cleanly inside H1 B1 with zero furniture/walkway overlap.

const GLB_PATH := "res://assets/props/berths/berth_h1_b1_nadya_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	if berth_root == null or not ctx.has("load_glb"):
		return
	var load_fn: Callable = ctx["load_glb"] as Callable
	if not load_fn.is_valid():
		return
	var glb: Node3D = load_fn.call(GLB_PATH) as Node3D
	if glb == null:
		push_warning("BerthH1B1Nadya: failed to load %s" % GLB_PATH)
		return

	var out_x: float = float(ctx["out_x"])
	var in_dir: float = float(ctx["in_dir"])
	var in_z0: float = float(ctx["in_z0"])
	var in_z1: float = float(ctx["in_z1"])
	var ftop: float = float(ctx["ftop"])
	var desk_cx: float = float(ctx["desk_cx"])
	var desk_top_y: float = float(ctx["desk_top_y"])

	# Wall art backplanes are authored at local z=0.0 facing +Z; mount 5 mm proud of inner wall face
	var south_wall_z: float = minf(float(ctx.get("wall_s_z", in_z0 + 0.005)), in_z0 + 0.006)
	var north_wall_z: float = maxf(float(ctx.get("wall_n_z", in_z1 - 0.005)), in_z1 - 0.006)

	var shelf_cx: float = float(ctx.get("shelf_cx", out_x + in_dir * 2.76))
	var caddy_cx: float = float(ctx.get("caddy_cx", out_x + in_dir * 5.09))
	var caddy_top_y: float = float(ctx.get("caddy_top_y", ftop + 0.472))

	# Inner face of east/west berth door wall (6.25 m from outer wall; guards against centerline vs inner face)
	var inner_door_x: float = out_x + in_dir * 6.25
	if ctx.has("door_wall_x"):
		var dwx: float = float(ctx["door_wall_x"])
		inner_door_x = dwx - in_dir * 0.15 if absf(dwx - out_x) > 6.32 else dwx

	# Exact verified placement table (zero overlap with monitor, leather desk pad, mouse, mug, switches, or walkways!)
	var placements: Array[Dictionary] = [
		{
			"name": "WallArt_South_CyrillicBlueprint",
			"pos": Vector3(desk_cx - in_dir * 0.08, ftop + 1.53, south_wall_z),
			"yaw": 0.0,
			"cast_shadow": false,
		},
		{
			"name": "WallArt_North_SiberianBridge",
			"pos": Vector3(out_x + in_dir * 2.85, ftop + 1.54, north_wall_z),
			"yaw": PI,
			"cast_shadow": false,
		},
		{
			"name": "DeskProp_PlumbBobTray",
			"pos": Vector3(desk_cx - in_dir * 0.48, desk_top_y, in_z0 + 0.44),
			"yaw": 0.0,
			"cast_shadow": true,
		},
		{
			"name": "DeskProp_CalipersAndBinders",
			"pos": Vector3(desk_cx + in_dir * 0.56, desk_top_y + 0.005, in_z0 + 0.46),
			"yaw": 0.0,
			"cast_shadow": true,
		},
		{
			"name": "Caddy_WorkGlovesAndHardhat",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
			"cast_shadow": true,
		},
		{
			"name": "DoorWall_CoatRack_Jacket",
			"pos": Vector3(inner_door_x - in_dir * 0.004, ftop + 1.56, in_z0 + 0.50),
			"yaw": -PI * 0.5 * in_dir,
			"cast_shadow": true,
		},
		{
			"name": "ShelfTop_RolledPlans",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
			"cast_shadow": true,
		},
	]

	for spec: Dictionary in placements:
		var prop_name: String = String(spec["name"])
		var node: Node3D = glb.find_child(prop_name, true, false) as Node3D
		if node == null:
			push_warning("BerthH1B1Nadya: missing node '%s' in %s" % [prop_name, GLB_PATH])
			continue
		var old_parent: Node = node.get_parent()
		if old_parent != null:
			old_parent.remove_child(node)
		_clear_owners(node)
		node.transform = Transform3D.IDENTITY
		node.position = spec["pos"] as Vector3
		node.rotation = Vector3(0.0, float(spec["yaw"]), 0.0)
		_configure_subtree(node, bool(spec["cast_shadow"]))
		berth_root.add_child(node)

	glb.free()


static func _clear_owners(node: Node) -> void:
	node.owner = null
	for child: Node in node.get_children():
		_clear_owners(child)


static func _configure_subtree(node: Node, cast_shadow: bool) -> void:
	node.set_meta("no_batch", true)
	if node is GeometryInstance3D:
		var gi := node as GeometryInstance3D
		gi.cast_shadow = (
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			if cast_shadow
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		)
		gi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	for child: Node in node.get_children():
		_configure_subtree(child, cast_shadow)
