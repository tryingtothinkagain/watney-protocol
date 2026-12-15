class_name BerthH2B2Keiko
extends RefCounted
## H2 B2 — Dr. Keiko Takahashi (Bioregenerative Ecology & Microbial Bio-ECLSS, Pioneer Mars Bio).
## Thin modular loader placing the bespoke Blender 5.3.1 hero prop pack into Hab 2 Berth 2
## (in_dir = +1.0, West Berth — Serene Indigo Sashiko & Living Moss; 0 extra shadow lights).

const GLB_PATH := "res://assets/props/berths/berth_h2_b2_keiko_props.glb"


static func populate(berth_root: Node3D, ctx: Dictionary) -> void:
	if berth_root == null or not ctx.has("load_glb"):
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

	var load_glb: Callable = ctx["load_glb"] as Callable
	var pack: Node3D = load_glb.call(GLB_PATH) as Node3D
	if pack == null:
		push_warning("BerthH2B2Keiko: failed to load hero prop pack at %s" % GLB_PATH)
		return

	# Clear the generic built-in desk coffee mug at (desk_cx + in_dir * 0.55, in_z0 + 0.25)
	# so it never clips into the Bryum moss terrarium (Keiko uses her bespoke yunomi teacup).
	_clear_colliding_generic_desk_mug(berth_root, desk_cx + in_dir * 0.55, desk_top_y, in_z0 + 0.25)

	var container := Node3D.new()
	container.name = "H2_B2_Keiko_HeroProps"
	berth_root.add_child(container)

	var placements: Array[Dictionary] = [
		{
			"name": "WallArt_South_ShodoScroll",
			"pos": Vector3(desk_cx, ftop + 1.54, wall_s_z),
			"yaw": 0.0,
		},
		{
			"name": "WallArt_North_BotanicalSketches",
			"pos": Vector3(out_x + in_dir * 3.00, ftop + 1.52, wall_n_z),
			"yaw": PI,
		},
		{
			"name": "DeskProp_BryumMossTerrarium",
			"pos": Vector3(desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.28),
			"yaw": 0.0,
		},
		{
			"name": "DeskProp_CalligraphyAndTea",
			"pos": Vector3(desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.42),
			"yaw": 0.0,
		},
		{
			"name": "Caddy_IndoorSlippersAndBasket",
			"pos": Vector3(caddy_cx, caddy_top_y, in_z0 + 0.19),
			"yaw": 0.0,
		},
		{
			"name": "ShelfTop_SoilCoreVials",
			"pos": Vector3(shelf_cx, ftop + 1.90, in_z0 + 0.19),
			"yaw": 0.0,
		},
	]

	for spec: Dictionary in placements:
		var node_name: String = str(spec["name"])
		var prop: Node3D = pack.find_child(node_name, true, false) as Node3D
		if prop == null:
			push_warning("BerthH2B2Keiko: missing node '%s' in %s" % [node_name, GLB_PATH])
			continue
		if prop.get_parent() != null:
			prop.get_parent().remove_child(prop)
		_clear_owners(prop)
		prop.position = spec["pos"] as Vector3
		prop.rotation = Vector3(0.0, float(spec["yaw"]), 0.0)
		container.add_child(prop)
		_tune_prop_subtree(prop)

	pack.queue_free()


static func _clear_owners(root: Node) -> void:
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		cur.owner = null
		for ch: Node in cur.get_children():
			stack.append(ch)


static func _tune_prop_subtree(root: Node) -> void:
	## Keeps borosilicate glass shells crystal-clear (no opaque shadows cast onto living moss or soil cores)
	## and preserves no_batch metadata across the entire imported subtree.
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			mi.set_meta("no_batch", true)
			var is_glass := mi.name.contains("Glass")
			if not is_glass and mi.mesh != null:
				for si in range(mi.mesh.get_surface_count()):
					var m := mi.mesh.surface_get_material(si)
					if m is BaseMaterial3D and (m as BaseMaterial3D).transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:
						is_glass = true
						break
			if is_glass:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				if mi.mesh != null:
					for si in range(mi.mesh.get_surface_count()):
						var mat := mi.mesh.surface_get_material(si)
						if mat is StandardMaterial3D:
							var sm := mat as StandardMaterial3D
							sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
							sm.cull_mode = BaseMaterial3D.CULL_BACK
							sm.roughness = 0.055
							sm.metallic_specular = 0.85
							sm.clearcoat_enabled = true
							sm.clearcoat = 0.65
							sm.clearcoat_roughness = 0.06
							sm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		for ch: Node in cur.get_children():
			stack.append(ch)


static func _clear_colliding_generic_desk_mug(berth_root: Node3D, mug_x: float, desk_top_y: float, mug_z: float) -> void:
	var to_remove: Array[Node] = []
	for ch: Node in berth_root.get_children():
		if not (ch is MeshInstance3D):
			continue
		var mi := ch as MeshInstance3D
		if mi.has_meta("no_batch"):
			continue
		var p := mi.position
		if (
			absf(p.x - mug_x) < 0.070
			and absf(p.z - mug_z) < 0.055
			and p.y >= desk_top_y - 0.005
			and p.y <= desk_top_y + 0.110
		):
			to_remove.append(mi)
	for n: Node in to_remove:
		berth_root.remove_child(n)
		n.queue_free()
