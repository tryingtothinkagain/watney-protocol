class_name BerthH1B2Cal
extends RefCounted

## H1 B2 — Callum "Cal" MacLeod (500 V DC Power Microgrid, Heavy Teleops & SCADA/Comms Lead)
## Thin modular loader for bespoke Blender 5.3.1 hero prop pack (berth_h1_b2_cal_props.glb).
## Zero extra shadow-casting lights; 100% pure PBR GLB geometry placed at exact berth ctx anchors.

const GLB_PATH := "res://assets/props/berths/berth_h1_b2_cal_props.glb"


static func _extract_and_place(
	glb_root: Node3D,
	prop_name: String,
	berth_root: Node3D,
	pos: Vector3,
	yaw: float
) -> Node3D:
	var node := glb_root.find_child(prop_name, true, false) as Node3D
	if node == null:
		push_warning("BerthH1B2Cal: missing prop node '%s' in %s" % [prop_name, GLB_PATH])
		return null
	var parent := node.get_parent()
	if parent != null:
		parent.remove_child(node)
	node.owner = null
	node.transform = Transform3D(Basis(Vector3.UP, yaw), pos)
	berth_root.add_child(node)
	return node


static func _load_glb(ctx: Dictionary) -> Node3D:
	var loader: Variant = ctx.get("load_glb", null)
	if loader is Callable and (loader as Callable).is_valid():
		return (loader as Callable).call(GLB_PATH) as Node3D
	# Safe standalone fallback if called outside SiteBuilder
	var abs_path := ProjectSettings.globalize_path(GLB_PATH)
	if not FileAccess.file_exists(abs_path):
		push_warning("BerthH1B2Cal: GLB not found at %s" % GLB_PATH)
		return null
	var gltf := GLTFDocument.new()
	var state := GLTFState.new()
	if gltf.append_from_file(abs_path, state) != OK:
		return null
	return gltf.generate_scene(state) as Node3D


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	if berth_root == null:
		return
	var glb := _load_glb(ctx)
	if glb == null:
		return

	var out_x: float = float(ctx.get("out_x", -11.0))
	var in_dir: float = float(ctx.get("in_dir", 1.0))
	var in_z0: float = float(ctx.get("in_z0", -2.325))
	var in_z1: float = float(ctx.get("in_z1", 0.150))
	var ftop: float = float(ctx.get("ftop", 0.19))
	var desk_cx: float = float(ctx.get("desk_cx", out_x + in_dir * 3.92))
	var desk_top_y: float = float(ctx.get("desk_top_y", ftop + 0.771))
	var wall_s_z: float = float(ctx.get("wall_s_z", in_z0 + 0.022))
	var wall_n_z: float = float(ctx.get("wall_n_z", in_z1 - 0.022))
	var caddy_cx: float = float(ctx.get("caddy_cx", out_x + in_dir * 5.09))
	var caddy_top_y: float = float(ctx.get("caddy_top_y", ftop + 0.472))
	var shelf_cx: float = float(ctx.get("shelf_cx", out_x + in_dir * 2.76))

	# 1. South wall above desk: Stormy twilight North Sea offshore platform + Velcro Scottish Saltire patch
	_extract_and_place(
		glb,
		"WallArt_South_NorthSeaRig",
		berth_root,
		Vector3(desk_cx, ftop + 1.52, wall_s_z),
		0.0
	)

	# 2. North wall: 500 V DC Paschen-Safe LOTO Board + hanging 3D red aluminum padlock & danger tag
	_extract_and_place(
		glb,
		"WallArt_North_LOTOCard",
		berth_root,
		Vector3(out_x + in_dir * 3.10, ftop + 1.52, wall_n_z),
		PI
	)

	# 3. Desk right (clear of monitor, desk mat & mug): Scuffed green/stainless vacuum thermos + Fluke 87V & coiled leads
	_extract_and_place(
		glb,
		"DeskProp_ThermosAndFluke",
		berth_root,
		Vector3(desk_cx + in_dir * 0.50, desk_top_y, in_z0 + 0.28),
		0.0
	)

	# 4. Desk left: Arcadia vesicular basalt cobble paperweight + open wiring printout + two FSP-40kWe PMAD ring manuals
	_extract_and_place(
		glb,
		"DeskProp_BasaltAndManuals",
		berth_root,
		Vector3(desk_cx - in_dir * 0.46, desk_top_y, in_z0 + 0.42),
		0.0
	)

	# 5. Entry Caddy low bench (South wall, zero items under door-wall coat rack): Folded MacLeod tartan blanket + surveyor cap
	_extract_and_place(
		glb,
		"BedProp_TartanThrowFolded",
		berth_root,
		Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
		0.0
	)

	# 6. Desk-left bookcase top crown: UHF/VHF radio in charging cradle + braided orange HV cable spool + VDE tool roll
	_extract_and_place(
		glb,
		"ShelfTop_RadioAndSpool",
		berth_root,
		Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
		0.0
	)

	# Free temporary GLB wrapper cleanly (already unparented)
	glb.free()
