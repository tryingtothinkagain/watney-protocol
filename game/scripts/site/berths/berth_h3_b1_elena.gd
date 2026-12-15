class_name BerthH3B1Elena
extends RefCounted
## Bespoke hero prop loader for Hab 3, Berth 1 — Dr. Elena Reyes
## (Aerospace Human Factors & Behavioral Scientist, Aegis Space Risk).
## Zero extra shadow lights; loads 6 pre-baked Blender 5.3.1 hero props cleanly.

const GLB_PATH := "res://assets/props/berths/berth_h3_b1_elena_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable()) as Callable
	if not load_glb.is_valid():
		push_warning("BerthH3B1Elena: missing load_glb callable in ctx")
		return

	var glb_root := load_glb.call(GLB_PATH) as Node3D
	if glb_root == null:
		push_warning("BerthH3B1Elena: failed to load %s" % GLB_PATH)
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

	var placements: Array[Dictionary] = [
		{
			"name": "WallArt_South_PolaroidBoard",
			"pos": Vector3(desk_cx, ftop + 1.52, wall_s_z),
			"yaw": 0.0,
		},
		{
			"name": "WallArt_North_CircadianPoster",
			"pos": Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			"yaw": PI,
		},
		{
			"name": "DeskProp_EuroBoardGames",
			"pos": Vector3(desk_cx - in_dir * 0.46, desk_top_y, in_z0 + 0.40),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_TeaAndJournal",
			"pos": Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.30),
			"yaw": 0.0,
		},
		{
			"name": "Caddy_ThrowBlanketAndTote",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		{
			"name": "ShelfTop_SleepMaskAndAudio",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	]

	for spec: Dictionary in placements:
		var node_name: String = str(spec["name"])
		var prop := glb_root.find_child(node_name, true, false) as Node3D
		if prop == null:
			push_warning("BerthH3B1Elena: missing node '%s' in %s" % [node_name, GLB_PATH])
			continue
		var old_parent := prop.get_parent()
		if old_parent != null:
			old_parent.remove_child(prop)
		prop.owner = null
		prop.transform = Transform3D.IDENTITY
		prop.position = spec["pos"] as Vector3
		prop.rotation = Vector3(0.0, float(spec["yaw"]), 0.0)
		berth_root.add_child(prop)

	glb_root.free()
