class_name BerthH3B2Lukas
extends RefCounted
## H3 B2 — Dr. Lukas Weber (Planetary Geophysicist, Glaciologist & Space-Weather Forecaster, DLR / Arcadia Cryo)
## Thin modular loader placing the bespoke Blender 5.3.1 hero prop pack with zero extra lights.

const GLB_PATH := "res://assets/props/berths/berth_h3_b2_lukas_props.glb"

static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var load_glb: Callable = ctx.get("load_glb", Callable()) as Callable
	if not load_glb.is_valid():
		push_warning("BerthH3B2Lukas: missing load_glb callable in ctx")
		return

	var pack: Node3D = load_glb.call(GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH3B2Lukas: failed to load %s" % GLB_PATH)
		return

	pack.name = "H3_B2_Lukas_HeroProps"
	berth_root.add_child(pack)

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
			"name": "WallArt_South_SHARADRadar",
			"pos": Vector3(desk_cx, ftop + 1.52, wall_s_z),
			"yaw": 0.0,
		},
		{
			"name": "WallArt_North_AlpsAndSPE",
			"pos": Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			"yaw": PI,
		},
		{
			"name": "DeskProp_CarabinerAndIceAxePin",
			"pos": Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.40),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_CoreTubeAndNotebook",
			"pos": Vector3(desk_cx - in_dir * 0.46, desk_top_y, in_z0 + 0.36),
			"yaw": 0.0,
		},
		{
			"name": "Caddy_ThermalFleeceAndGaiters",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		{
			"name": "ShelfTop_DLRManualsAndThermos",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	]

	for entry: Dictionary in placements:
		var node_name: String = String(entry["name"])
		var prop: Node3D = pack.find_child(node_name, true, false) as Node3D
		if prop == null:
			push_warning("BerthH3B2Lukas: missing node '%s' in %s" % [node_name, GLB_PATH])
			continue
		prop.position = entry["pos"] as Vector3
		prop.rotation = Vector3(0.0, float(entry["yaw"]), 0.0)
