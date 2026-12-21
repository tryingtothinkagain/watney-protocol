class_name HabBedController
extends Node3D
## Hero Platform Bed & 4-State Performance-Friendly Interactive Bedding Controller.
##
## Loads `res://assets/props/furniture/hab_bed_hero.glb` via `GlbAssetCache` (100% shared
## GPU meshes & compressed 2K PBR textures across all 12+ berths, ZERO negative scaling).
## Supports O(1) visibility toggling across 4 seamless sculpted bedding states:
##   - "made"            : Hotel-made duvet + white top sheet cuff + ribbed-knit foot throw
##   - "folded_back"     : Diagonal turn-down fold revealing crisp white fitted sheet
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

## Shared per-color shallow-duplicated StandardMaterial3D cache (preserves 100% shared GPU textures!)
static var _tinted_mat_cache: Dictionary = {}

@export var bed_key: String = ""
@export var current_state: String = STATE_MADE
@export var aisle_sign: float = 1.0
@export var allow_player_interact: bool = false

var _glb_root: Node3D = null
var _drawer_plus_x: Node3D = null
var _drawer_minus_x: Node3D = null
var _pillows_made: Node3D = null
var _pillows_occupied: Node3D = null
var _bedding_made: Node3D = null
var _bedding_folded: Node3D = null
var _bedding_tucked: Node3D = null
var _bedding_messy: Node3D = null
var _solid_body: StaticBody3D = null
var _interact_body: BedSheetInteractable = null
var _nodes_by_name: Dictionary = {}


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

	_clear_existing_children()
	_nodes_by_name.clear()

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

	# 2. Cache exact named nodes
	_drawer_plus_x = _nodes_by_name.get("Drawer_PlusX", null) as Node3D
	_drawer_minus_x = _nodes_by_name.get("Drawer_MinusX", null) as Node3D
	_pillows_made = _nodes_by_name.get("Pillows_Made", null) as Node3D
	_pillows_occupied = _nodes_by_name.get("Pillows_Occupied", null) as Node3D
	_bedding_made = _nodes_by_name.get("Bedding_Made", null) as Node3D
	_bedding_folded = _nodes_by_name.get("Bedding_FoldedBack", null) as Node3D
	_bedding_tucked = _nodes_by_name.get("Bedding_TuckedOccupied", null) as Node3D
	_bedding_messy = _nodes_by_name.get("Bedding_MessyUnmade", null) as Node3D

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

	# 6. Apply initial state cleanly
	_apply_visibility_state()


func set_bedding_state(state_id: String) -> void:
	var norm := state_id.strip_edges().to_lower()
	if not VALID_STATES.has(norm):
		push_warning("HabBedController(%s): invalid bedding state '%s'" % [bed_key, state_id])
		return
	var changed := (current_state != norm)
	current_state = norm
	_apply_visibility_state()
	if changed:
		bedding_state_changed.emit(bed_key, current_state)


func get_bedding_state() -> String:
	return current_state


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
			set_bedding_state(STATE_FOLDED_BACK)
			_notify_player_feedback("Pulled back sheets.")
		STATE_FOLDED_BACK, STATE_MESSY:
			set_bedding_state(STATE_MADE)
			_notify_player_feedback("Bed made.")
		_:
			pass


func get_bed_node(node_name: String) -> Node3D:
	return _nodes_by_name.get(node_name, null) as Node3D


func get_interactable_body() -> StaticBody3D:
	return _interact_body


func _apply_visibility_state() -> void:
	var is_occ := (current_state == STATE_TUCKED_OCCUPIED)
	if _bedding_made != null:
		_bedding_made.visible = (current_state == STATE_MADE)
	if _bedding_folded != null:
		_bedding_folded.visible = (current_state == STATE_FOLDED_BACK)
	if _bedding_tucked != null:
		_bedding_tucked.visible = is_occ
	if _bedding_messy != null:
		_bedding_messy.visible = (current_state == STATE_MESSY)
	if _pillows_made != null:
		_pillows_made.visible = not is_occ
	if _pillows_occupied != null:
		_pillows_occupied.visible = is_occ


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
	_solid_body = null
	_interact_body = null
