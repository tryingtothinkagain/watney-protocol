class_name BerthH2B3Kwame
extends RefCounted
## H2 B3 — Dr. Kwame Mensah (Planetary Field Geologist & Igneous Petrologist, Tharsis Resources)
## Thin modular hero prop loader for Hab 2 Berth 3 (East Berth, in_dir = -1.0).
## Loads museum-grade Blender 5.3.1 packed GLB props (<= 12,000 tris, 6 PBR mats, 0 extra lights).

const GLB_PATH := "res://assets/props/berths/berth_h2_b3_kwame_props.glb"

static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	var loader: Callable = ctx.get("load_glb", Callable())
	if not loader.is_valid():
		push_warning("BerthH2B3Kwame.populate: missing ctx['load_glb'] callable")
		return

	var pack := loader.call(GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH2B3Kwame.populate: failed to load %s" % GLB_PATH)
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

	var placements := {
		"WallArt_South_ArcadiaHiRISE": [
			Vector3(desk_cx, ftop + 1.52, wall_s_z),
			0.0,
		],
		"WallArt_North_StratigraphyChart": [
			Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			PI,
		],
		"DeskProp_MagneticTravelChess": [
			Vector3(desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.40),
			0.0,
		],
		"DeskProp_LoupeAndBasaltSamples": [
			Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.30),
			0.0,
		],
		"Caddy_FieldHammerAndBoots": [
			Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			0.0,
		],
		"ShelfTop_CoreSpecimenBox": [
			Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			0.0,
		],
	}

	for node_name: String in placements.keys():
		var prop := pack.find_child(node_name, true, false) as Node3D
		if prop == null:
			push_warning("BerthH2B3Kwame.populate: missing prop node '%s' in %s" % [node_name, GLB_PATH])
			continue
		var p: Node = prop.get_parent()
		if p != null:
			p.remove_child(prop)
		_clear_owners(prop)
		var spec: Array = placements[node_name]
		prop.position = spec[0] as Vector3
		prop.rotation = Vector3(0.0, float(spec[1]), 0.0)
		berth_root.add_child(prop)

	pack.free()

static func _clear_owners(node: Node) -> void:
	node.owner = null
	for ch in node.get_children():
		_clear_owners(ch)
