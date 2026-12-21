class_name HabBedController
extends Node3D
## Hero Platform Bed & Continuous Shape-Key Morphing Interactive Bedding Controller.
##
## Loads `res://assets/props/furniture/hab_bed_hero.glb` via `GlbAssetCache` (100% shared
## GPU meshes & compressed 2K PBR textures across all 12+ berths, ZERO negative scaling).
## Drives real-time continuous blend-shape morphing on unified-topology `Bedding_Dynamic`
## and `Pillows_Dynamic` meshes:
##   - "made"            : Hotel-made duvet + white top sheet cuff + ribbed-knit foot throw
##   - "folded_back"     : Smooth aisle-side diagonal peel revealing crisp white fitted sheet
##                         (automatically selects `folded_back_plus_x` or `folded_back_minus_x`
##                         plus corrective parabolic `peel_lift_*` arc for zero mid-morph clipping)
##   - "tucked_occupied" : Sculpted supine-body-draped duvet + cradled occupied pillows
##   - "messy"           : Rumpled, tossed-back morning duvet & exposed bunched top sheet

signal bedding_state_changed(bed_key: String, new_state: String)

const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")
const BED_HERO_GLB_PATH := "res://assets/props/furniture/hab_bed_hero.glb"

const STATE_MADE := "made"
const STATE_FOLDED_BACK := "folded_back"
const STATE_TUCKED_OCCUPIED := "tucked_occupied"
const STATE_MESSY := "messy"

const VALID_STATES: Array[String] = [
	STATE_MADE,
	STATE_FOLDED_BACK,
	STATE_TUCKED_OCCUPIED,
	STATE_MESSY,
]

const PLAYER_INTERACT_DURATION_S: float = 0.75

## Shared per-color shallow-duplicated StandardMaterial3D cache (preserves 100% shared GPU textures!)
static var _tinted_mat_cache: Dictionary = {}

@export var bed_key: String = ""
@export var current_state: String = STATE_MADE
@export var aisle_sign: float = 1.0
@export var allow_player_interact: bool = false

var _glb_root: Node3D = null
var _drawer_plus_x: Node3D = null
var _drawer_minus_x: Node3D = null
var _bedding_dynamic: MeshInstance3D = null
var _pillows_dynamic: MeshInstance3D = null
var _solid_body: StaticBody3D = null
var _interact_body: BedSheetInteractable = null
var _nodes_by_name: Dictionary = {}

# Cached blend-shape indices on Bedding_Dynamic and Pillows_Dynamic
var _bs_folded_plus_x: int = -1
var _bs_folded_minus_x: int = -1
var _bs_peel_lift_plus_x: int = -1
var _bs_peel_lift_minus_x: int = -1
var _bs_tucked_occupied: int = -1
var _bs_messy: int = -1
var _bs_pillow_occupied: int = -1

# Live continuous morph weights
var _w_folded: float = 0.0
var _w_tucked: float = 0.0
var _w_messy: float = 0.0
var _w_pillow_occ: float = 0.0
var _active_tween: Tween = null


class BedSheetInteractable extends StaticBody3D:
	## Layer-2 raycast-only interactable collider for player bed sheet interaction.
	var controller: HabBedController = null

	func get_prompt_text() -> String:
		if controller != null:
			return controller.get_prompt_text()
		return ""

	func get_prompt() -> String:
		return get_prompt_text()

	func interact() -> void:
		if controller != null:
			controller.interact()


func _ready() -> void:
	if not is_in_group("hab_beds"):
		add_to_group("hab_beds")


func setup_bed(
	key: String,
	p_aisle_sign: float,
	duvet_col: Color,
	throw_col: Color,
	p_allow_player_interact: bool = false
) -> void:
	bed_key = key
	aisle_sign = 1.0 if p_aisle_sign >= 0.0 else -1.0
	allow_player_interact = p_allow_player_interact
	if not is_in_group("hab_beds"):
		add_to_group("hab_beds")

	_kill_active_tween()
	_clear_existing_children()
	_nodes_by_name.clear()
	_reset_blend_shape_indices()

	# 1. Instantiate Hero Bed GLB via shared GlbAssetCache (0 duplicate GPU buffers!)
	var inst: Node3D = GlbAssetCacheScript.instantiate_glb(
		BED_HERO_GLB_PATH,
		GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM
	)
	if inst != null:
		inst.name = "HabBedHeroGLB"
		add_child(inst)
		_glb_root = inst
		_index_and_configure_subtree(inst, duvet_col, throw_col)
	else:
		push_warning("HabBedController: failed to instantiate %s for %s" % [BED_HERO_GLB_PATH, bed_key])

	# 2. Cache exact named nodes & bind blend shapes
	_drawer_plus_x = _nodes_by_name.get("Drawer_PlusX", null) as Node3D
	_drawer_minus_x = _nodes_by_name.get("Drawer_MinusX", null) as Node3D
	_bedding_dynamic = _nodes_by_name.get("Bedding_Dynamic", null) as MeshInstance3D
	_pillows_dynamic = _nodes_by_name.get("Pillows_Dynamic", null) as MeshInstance3D
	_bind_blend_shapes()

	# 3. Enable ONLY the drawer facing the berth aisle (ZERO negative scale!)
	if _drawer_plus_x != null:
		_drawer_plus_x.visible = (aisle_sign > 0.0)
	if _drawer_minus_x != null:
		_drawer_minus_x.visible = (aisle_sign < 0.0)

	# 4. Layer-1 Solid Physics Collision matching exact bed footprint (1.18 x 0.48 x 1.94 + headboard)
	_build_solid_collision()

	# 5. Layer-2 Player Bedding Interactable (when enabled)
	if allow_player_interact:
		_build_player_interactable()

	# 6. Apply initial discrete state cleanly
	_apply_state_weights_immediate(current_state)


func set_bedding_state(state_id: String) -> void:
	## Instantly snaps bedding & pillows to one of the 4 canonical states
	## ("made", "folded_back", "tucked_occupied", "messy").
	var norm := state_id.strip_edges().to_lower()
	if not VALID_STATES.has(norm):
		push_warning("HabBedController(%s): invalid bedding state '%s'" % [bed_key, state_id])
		return
	_kill_active_tween()
	var changed := (current_state != norm)
	current_state = norm
	_apply_state_weights_immediate(norm)
	if changed:
		bedding_state_changed.emit(bed_key, current_state)


func get_bedding_state() -> String:
	return current_state


func set_sheet_morph_weights(
	folded_w: float,
	tucked_w: float,
	messy_w: float,
	pillow_occ_w: float = -1.0
) -> void:
	## Continuous real-time morph API for choreographed bed/sleep sequences.
	## Automatically selects `folded_back_plus_x` when `aisle_sign > 0` else
	## `folded_back_minus_x`, and drives the matching corrective parabolic `peel_lift_*`
	## arc (`sin(pi * folded_w)`) so peeling open/shut never clips the mattress corner.
	## When `pillow_occ_w < 0.0`, pillow compression follows `tucked_w`.
	_kill_active_tween()
	_apply_sheet_morph_weights(folded_w, tucked_w, messy_w, pillow_occ_w)


func get_sheet_morph_weights() -> Dictionary:
	return {
		"folded": _w_folded,
		"tucked": _w_tucked,
		"messy": _w_messy,
		"pillow_occ": _w_pillow_occ,
	}


func animate_to_state(state_id: String, duration_s: float = 0.8) -> void:
	## Smoothly tweens live bedding & pillow blend-shape weights from their current
	## values to the target canonical state over `duration_s` seconds (sine ease in/out).
	var norm := state_id.strip_edges().to_lower()
	if not VALID_STATES.has(norm):
		push_warning("HabBedController(%s): invalid animate_to_state target '%s'" % [bed_key, state_id])
		return
	_kill_active_tween()
	var changed := (current_state != norm)
	current_state = norm
	if changed:
		bedding_state_changed.emit(bed_key, current_state)

	var target := _weights_for_state(norm)
	var tf: float = target[0]
	var tt: float = target[1]
	var tm: float = target[2]
	var tp: float = target[3]

	if duration_s <= 0.001 or not is_inside_tree():
		_apply_sheet_morph_weights(tf, tt, tm, tp)
		return

	var sf := _w_folded
	var st := _w_tucked
	var sm := _w_messy
	var sp := _w_pillow_occ

	_active_tween = create_tween()
	_active_tween.set_trans(Tween.TRANS_SINE)
	_active_tween.set_ease(Tween.EASE_IN_OUT)
	_active_tween.tween_method(
		func(u: float) -> void:
			_apply_sheet_morph_weights(
				lerpf(sf, tf, u),
				lerpf(st, tt, u),
				lerpf(sm, tm, u),
				lerpf(sp, tp, u)
			),
		0.0,
		1.0,
		duration_s
	)


func is_animating_sheets() -> bool:
	return _active_tween != null and _active_tween.is_valid() and _active_tween.is_running()


func get_prompt_text() -> String:
	if not allow_player_interact:
		return ""
	match current_state:
		STATE_MADE:
			return "[F] / Click: Pull Back Sheets"
		STATE_FOLDED_BACK, STATE_MESSY:
			return "[F] / Click: Make Bed"
		_:
			return ""


func get_prompt() -> String:
	return get_prompt_text()


func interact() -> void:
	if not allow_player_interact:
		return
	match current_state:
		STATE_MADE:
			animate_to_state(STATE_FOLDED_BACK, PLAYER_INTERACT_DURATION_S)
			_notify_player_feedback("Pulled back sheets.")
		STATE_FOLDED_BACK, STATE_MESSY:
			animate_to_state(STATE_MADE, PLAYER_INTERACT_DURATION_S)
			_notify_player_feedback("Bed made.")
		_:
			pass


func get_bed_node(node_name: String) -> Node3D:
	return _nodes_by_name.get(node_name, null) as Node3D


func get_bedding_mesh() -> MeshInstance3D:
	return _bedding_dynamic


func get_pillows_mesh() -> MeshInstance3D:
	return _pillows_dynamic


func get_interactable_body() -> StaticBody3D:
	return _interact_body


func _reset_blend_shape_indices() -> void:
	_bs_folded_plus_x = -1
	_bs_folded_minus_x = -1
	_bs_peel_lift_plus_x = -1
	_bs_peel_lift_minus_x = -1
	_bs_tucked_occupied = -1
	_bs_messy = -1
	_bs_pillow_occupied = -1


func _bind_blend_shapes() -> void:
	if _bedding_dynamic != null:
		_bs_folded_plus_x = _bedding_dynamic.find_blend_shape_by_name(&"folded_back_plus_x")
		_bs_folded_minus_x = _bedding_dynamic.find_blend_shape_by_name(&"folded_back_minus_x")
		_bs_peel_lift_plus_x = _bedding_dynamic.find_blend_shape_by_name(&"peel_lift_plus_x")
		_bs_peel_lift_minus_x = _bedding_dynamic.find_blend_shape_by_name(&"peel_lift_minus_x")
		_bs_tucked_occupied = _bedding_dynamic.find_blend_shape_by_name(&"tucked_occupied")
		_bs_messy = _bedding_dynamic.find_blend_shape_by_name(&"messy")
	if _pillows_dynamic != null:
		_bs_pillow_occupied = _pillows_dynamic.find_blend_shape_by_name(&"occupied")


func _weights_for_state(state_id: String) -> PackedFloat32Array:
	match state_id:
		STATE_FOLDED_BACK:
			return PackedFloat32Array([1.0, 0.0, 0.0, 0.0])
		STATE_TUCKED_OCCUPIED:
			return PackedFloat32Array([0.0, 1.0, 0.0, 1.0])
		STATE_MESSY:
			return PackedFloat32Array([0.0, 0.0, 1.0, 0.0])
		_:
			return PackedFloat32Array([0.0, 0.0, 0.0, 0.0])


func _apply_state_weights_immediate(state_id: String) -> void:
	var w := _weights_for_state(state_id)
	_apply_sheet_morph_weights(w[0], w[1], w[2], w[3])


func _apply_sheet_morph_weights(
	folded_w: float,
	tucked_w: float,
	messy_w: float,
	pillow_occ_w: float
) -> void:
	var f := clampf(folded_w, 0.0, 1.0)
	var t := clampf(tucked_w, 0.0, 1.0)
	var m := clampf(messy_w, 0.0, 1.0)
	var p := clampf(t, 0.0, 1.0) if pillow_occ_w < 0.0 else clampf(pillow_occ_w, 0.0, 1.0)

	_w_folded = f
	_w_tucked = t
	_w_messy = m
	_w_pillow_occ = p

	# Corrective parabolic peel-lift arc (`sin(pi * f)`) prevents hanging side-skirt vertices
	# from slicing through the mattress edge mid-peel, while gently damping when simultaneously
	# blended with tucked_occupied / messy so the corner glides smoothly across the sleeper.
	var lift_damp := clampf(1.0 - 0.55 * maxf(t, m), 0.35, 1.0)
	var lift_w := sin(f * PI) * lift_damp
	if lift_w < 0.0001:
		lift_w = 0.0

	var use_plus_x := (aisle_sign >= 0.0)
	if _bedding_dynamic != null:
		_set_bs(_bedding_dynamic, _bs_folded_plus_x, f if use_plus_x else 0.0)
		_set_bs(_bedding_dynamic, _bs_folded_minus_x, 0.0 if use_plus_x else f)
		_set_bs(_bedding_dynamic, _bs_peel_lift_plus_x, lift_w if use_plus_x else 0.0)
		_set_bs(_bedding_dynamic, _bs_peel_lift_minus_x, 0.0 if use_plus_x else lift_w)
		_set_bs(_bedding_dynamic, _bs_tucked_occupied, t)
		_set_bs(_bedding_dynamic, _bs_messy, m)
	if _pillows_dynamic != null:
		_set_bs(_pillows_dynamic, _bs_pillow_occupied, p)


static func _set_bs(mi: MeshInstance3D, idx: int, val: float) -> void:
	if idx >= 0:
		mi.set_blend_shape_value(idx, val)


func _kill_active_tween() -> void:
	if _active_tween != null:
		if _active_tween.is_valid():
			_active_tween.kill()
		_active_tween = null


func _index_and_configure_subtree(root_node: Node, duvet_col: Color, throw_col: Color) -> void:
	var stack: Array[Node] = [root_node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Node3D:
			_nodes_by_name[String(cur.name)] = cur
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			mi.set_meta("no_batch", true)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			_apply_palette_overrides(mi, duvet_col, throw_col)
		for ch in cur.get_children():
			stack.append(ch)


func _apply_palette_overrides(mi: MeshInstance3D, duvet_col: Color, throw_col: Color) -> void:
	if mi.mesh == null:
		return
	var sc := mi.mesh.get_surface_count()
	for si in range(sc):
		var base_mat := mi.mesh.surface_get_material(si)
		if not (base_mat is StandardMaterial3D):
			continue
		var smat := base_mat as StandardMaterial3D
		var mname := String(smat.resource_name)
		if mname == "Mat_Bed_Duvet_Quilt" or mname.begins_with("Mat_Bed_Duvet_Quilt"):
			mi.set_surface_override_material(si, _get_cached_tinted_material(smat, duvet_col))
		elif mname == "Mat_Bed_Throw_Knit" or mname.begins_with("Mat_Bed_Throw_Knit"):
			mi.set_surface_override_material(si, _get_cached_tinted_material(smat, throw_col))


static func _get_cached_tinted_material(base_mat: StandardMaterial3D, tint_col: Color) -> StandardMaterial3D:
	var cache_key := "%d|%s" % [base_mat.get_instance_id(), tint_col.to_html(false)]
	if _tinted_mat_cache.has(cache_key):
		var cached: Variant = _tinted_mat_cache[cache_key]
		if cached is StandardMaterial3D and is_instance_valid(cached):
			return cached as StandardMaterial3D
	# Shallow duplicate(false): preserves 100% shared compressed GPU ImageTexture references!
	var dup := base_mat.duplicate(false) as StandardMaterial3D
	dup.albedo_color = tint_col
	_tinted_mat_cache[cache_key] = dup
	return dup


func _build_solid_collision() -> void:
	_solid_body = StaticBody3D.new()
	_solid_body.name = "BedSolidCollision"
	_solid_body.collision_layer = 1
	_solid_body.collision_mask = 0
	add_child(_solid_body)

	var base_cs := CollisionShape3D.new()
	var base_box := BoxShape3D.new()
	base_box.size = Vector3(1.18, 0.48, 1.94)
	base_cs.shape = base_box
	base_cs.position = Vector3(0.0, 0.24, 0.0)
	_solid_body.add_child(base_cs)

	var hb_cs := CollisionShape3D.new()
	var hb_box := BoxShape3D.new()
	hb_box.size = Vector3(1.18, 0.62, 0.056)
	hb_cs.shape = hb_box
	hb_cs.position = Vector3(0.0, 0.68, 0.945)
	_solid_body.add_child(hb_cs)


func _build_player_interactable() -> void:
	_interact_body = BedSheetInteractable.new()
	_interact_body.name = "BedSheetInteractable"
	_interact_body.controller = self
	_interact_body.collision_layer = 2
	_interact_body.collision_mask = 0
	_interact_body.position = Vector3(0.0, 0.56, -0.06)
	add_child(_interact_body)

	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.22, 0.34, 1.88)
	cs.shape = box
	_interact_body.add_child(cs)


func _notify_player_feedback(msg: String) -> void:
	if not is_inside_tree():
		return
	var tree := get_tree()
	if tree == null or tree.root == null:
		return
	var player := tree.root.find_child("WalkPlayer", true, false)
	if player != null and player.has_method("show_toast"):
		player.call("show_toast", msg)


func _clear_existing_children() -> void:
	for ch in get_children():
		remove_child(ch)
		ch.queue_free()
	_glb_root = null
	_drawer_plus_x = null
	_drawer_minus_x = null
	_bedding_dynamic = null
	_pillows_dynamic = null
	_solid_body = null
	_interact_body = null
