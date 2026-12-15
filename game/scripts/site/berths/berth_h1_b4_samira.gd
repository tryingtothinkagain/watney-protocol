class_name BerthH1B4Samira
extends RefCounted
## H1 Berth 4 — Dr. Samira Al-Mansoor (Flight Surgeon, ER Physician & Site Safety Compliance).
## Loads the bespoke Blender 5.3.1 hero prop pack and mounts every clinical-calm personal prop
## at exact berth_ctx coordinates (East berth, in_dir = -1.0, zero extra shadow-casting lights).

const GLB_PATH := "res://assets/props/berths/berth_h1_b4_samira_props.glb"

static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable())
	if not load_glb.is_valid():
		push_warning("BerthH1B4Samira: ctx['load_glb'] is missing or invalid.")
		return

	var glb_root := load_glb.call(GLB_PATH) as Node3D
	if glb_root == null:
		push_warning("BerthH1B4Samira: failed to load %s" % GLB_PATH)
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

	var placements: Array[Dictionary] = [
		{
			"name": "WallArt_South_McMurdoAndSchedule",
			"pos": Vector3(desk_cx, ftop + 1.52, wall_s_z),
			"yaw": 0.0,
		},
		{
			"name": "WallArt_North_StethoscopeHook",
			"pos": Vector3(out_x + in_dir * 3.10, ftop + 1.48, wall_n_z - 0.025),
			"yaw": PI,
		},
		{
			"name": "DeskProp_MintTeaAndOrganizer",
			"pos": Vector3(desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.40),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_TabletStandAndBinders",
			"pos": Vector3(desk_cx + in_dir * 0.46, desk_top_y, in_z0 + 0.32),
			"yaw": 0.0,
		},
		{
			"name": "Caddy_MedBagAndRunningShoes",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		{
			"name": "ShelfTop_MedManualsAndLamp",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	]

	for entry: Dictionary in placements:
		var prop_name: String = str(entry["name"])
		var node := glb_root.find_child(prop_name, true, false) as Node3D
		if node == null:
			push_warning("BerthH1B4Samira: missing node '%s' in %s" % [prop_name, GLB_PATH])
			continue
		var old_parent := node.get_parent()
		if old_parent != null:
			old_parent.remove_child(node)
		_clear_owner_recursive(node)
		node.position = entry["pos"] as Vector3
		node.rotation = Vector3(0.0, float(entry["yaw"]), 0.0)
		node.scale = Vector3.ONE
		berth_root.add_child(node)

	glb_root.free()

static func _clear_owner_recursive(n: Node) -> void:
	n.owner = null
	for ch in n.get_children():
		_clear_owner_recursive(ch)
