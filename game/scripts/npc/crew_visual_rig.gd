extends Node3D
## CrewVisualRig — Realistic, lean PBR skeletal character rig for Watney Protocol crew NPCs.
##
## Coordinate convention (strictly per internal/npc-craft-contract.md):
##   - Feet rest at local y = 0.0
##   - Character faces local -Z (up = +Y, right = +X)
##   - First character: Dr. Tessa Lindholm (34, F, athletic astronaut build, 1.68 m tall, eye height ~1.568 m)
##
## Public Contract API:
##   play_state(state_name: String, blend_time: float = 0.25) -> void
##   set_move_speed(speed_mps: float) -> void
##   set_outfit(outfit_id: String) -> void
##   get_eye_height() -> float
##   get_bed_pose_offset() -> Transform3D

const SUPPORTED_STATES := [
	"sleep",
	"wake_groggy",
	"walk_groggy",
	"walk",
	"idle",
	"door_open",
	"door_close",
	"undress",
	"shower_valve_on",
	"shower_valve_off",
	"shower",
	"redress_wrap",
	"redress_clothes",
	"brush_teeth",
]

const LOOPING_STATES := {
	"sleep": true,
	"wake_groggy": false,
	"walk_groggy": true,
	"walk": true,
	"idle": true,
	"door_open": false,
	"door_close": false,
	"undress": false,
	"shower_valve_on": false,
	"shower_valve_off": false,
	"shower": true,
	"redress_wrap": false,
	"redress_clothes": false,
	"brush_teeth": true,
}

const VALID_OUTFITS := ["sleepwear", "duty_jumpsuit", "shower_wrap", "shower"]
const OUTFIT_ALIASES := {
	"none": "shower",
}

const WALK_REF_SPEED_MPS := 1.070
const WALK_GROGGY_REF_SPEED_MPS := 0.722
const EYE_HEIGHT_M := 1.568
const WALK_IDLE_STOP_THRESHOLD_MPS := 0.08
const WALK_IDLE_RESUME_THRESHOLD_MPS := 0.12

@export_enum("sleepwear", "duty_jumpsuit", "shower_wrap", "shower")
var initial_outfit: String = "sleepwear"

@export_enum(
	"idle",
	"sleep",
	"wake_groggy",
	"walk_groggy",
	"walk",
	"door_open",
	"door_close",
	"undress",
	"shower_valve_on",
	"shower_valve_off",
	"shower",
	"redress_wrap",
	"redress_clothes",
	"brush_teeth",
)
var initial_state: String = "idle"

var _rig_root: Node3D = null
var _skeleton: Skeleton3D = null
var _anim_player: AnimationPlayer = null
var _body_mesh: MeshInstance3D = null
var _lashes_mesh: MeshInstance3D = null
var _outfit_nodes: Dictionary = {}
var _toothbrush_root: Node3D = null

var _current_state: String = ""
var _current_outfit: String = "sleepwear"
var _move_speed_mps: float = WALK_REF_SPEED_MPS
var _locomotion_paused_to_idle: bool = false
var _eyes_closed_idx_body: int = -1
var _eyes_closed_idx_lashes: int = -1

# Subtle natural blink overlay when character is awake
var _blink_timer: float = 2.8
var _blink_phase: float = -1.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = hash(name) ^ 0x54657373
	_bind_rig_nodes()
	_configure_animations()
	_configure_rendering_hygiene()
	_attach_toothbrush_prop()
	set_outfit(initial_outfit)
	play_state(initial_state, 0.0)


func _process(delta: float) -> void:
	_update_natural_blink(delta)


# ---------------------------------------------------------------------------
# Public Contract API
# ---------------------------------------------------------------------------
func play_state(state_name: String, blend_time: float = 0.25) -> void:
	var target := state_name if state_name in SUPPORTED_STATES else "idle"
	if target != state_name:
		push_warning("CrewVisualRig: unsupported state '%s', falling back to 'idle'" % state_name)

	_current_state = target
	_locomotion_paused_to_idle = false

	if _toothbrush_root != null:
		_toothbrush_root.visible = (target == "brush_teeth")

	if _anim_player == null:
		return

	var anim_key := _resolve_animation_name(target)
	if anim_key.is_empty():
		push_warning("CrewVisualRig: animation '%s' missing in AnimationPlayer" % target)
		return

	if target == "walk" and _move_speed_mps < WALK_IDLE_STOP_THRESHOLD_MPS:
		_move_speed_mps = WALK_REF_SPEED_MPS
	elif target == "walk_groggy" and _move_speed_mps < WALK_IDLE_STOP_THRESHOLD_MPS:
		_move_speed_mps = WALK_GROGGY_REF_SPEED_MPS

	_update_playback_speed()
	var effective_blend := maxf(0.0, blend_time)
	var is_looping: bool = LOOPING_STATES.get(target, true)
	if is_looping and _anim_player.current_animation == anim_key and _anim_player.is_playing():
		return
	_anim_player.play(anim_key, effective_blend)
	if not is_looping:
		_anim_player.seek(0.0, true)


func play_state_backwards(state_name: String, blend_time: float = 0.25) -> void:
	var target := state_name if state_name in SUPPORTED_STATES else "idle"
	_current_state = target
	if _toothbrush_root != null:
		_toothbrush_root.visible = (target == "brush_teeth")
	if _anim_player == null:
		return
	var anim_key := _resolve_animation_name(target)
	if anim_key.is_empty():
		return
	_update_playback_speed()
	var effective_blend := maxf(0.0, blend_time)
	_anim_player.play_backwards(anim_key, effective_blend)
	var anim := _anim_player.get_animation(anim_key)
	if anim != null:
		_anim_player.seek(anim.length, true)


func set_move_speed(speed_mps: float) -> void:
	_move_speed_mps = maxf(0.0, speed_mps)
	_update_playback_speed()


func set_outfit(outfit_id: String) -> void:
	var normalized: String = OUTFIT_ALIASES.get(outfit_id, outfit_id)
	var chosen := normalized if normalized in VALID_OUTFITS else "sleepwear"
	if chosen != normalized:
		push_warning("CrewVisualRig: unsupported outfit '%s', falling back to 'sleepwear'" % outfit_id)
	_current_outfit = chosen

	_set_node_visible("Outfit_Sleepwear", chosen == "sleepwear")
	_set_node_visible("Outfit_DutyJumpsuit", chosen == "duty_jumpsuit")
	_set_node_visible("Outfit_DutyShoes", chosen == "duty_jumpsuit")
	_set_node_visible("Outfit_ShowerWrap", chosen == "shower_wrap")


func get_eye_height() -> float:
	return EYE_HEIGHT_M


func get_bed_pose_offset() -> Transform3D:
	## Offset so the "sleep" animation lies naturally on a mattress surface whose top
	## center is at the origin, with head extending toward local +Z (North pillow end),
	## feet toward -Z (South foot of bed), and face looking upward (+Y).
	## Back of torso/pelvis rests cleanly flush on y = 0.0.
	return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.015, 0.0))


func get_current_state() -> String:
	return _current_state


func get_current_outfit() -> String:
	return _current_outfit


func get_animation_length(state_name: String) -> float:
	if _anim_player == null:
		return 0.0
	var anim_key := _resolve_animation_name(state_name)
	if anim_key.is_empty():
		return 0.0
	var anim := _anim_player.get_animation(anim_key)
	return anim.length if anim != null else 0.0


func get_mesh_stats() -> Dictionary:
	var total_tris := 0
	var active_tris := 0
	var active_draw_calls := 0
	for mi in _find_all_mesh_instances(self):
		if mi.mesh == null:
			continue
		var tris := 0
		for si in range(mi.mesh.get_surface_count()):
			var arr := mi.mesh.surface_get_arrays(si)
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
			if idx.size() > 0:
				tris += idx.size() / 3
			else:
				var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				tris += verts.size() / 3
		total_tris += tris
		if mi.is_visible_in_tree():
			active_tris += tris
			active_draw_calls += mi.mesh.get_surface_count()
	var bone_count := _skeleton.get_bone_count() if _skeleton != null else 0
	return {
		"total_tris": total_tris,
		"active_tris": active_tris,
		"active_draw_calls": active_draw_calls,
		"bone_count": bone_count,
	}


# ---------------------------------------------------------------------------
# Internal Setup
# ---------------------------------------------------------------------------
func _bind_rig_nodes() -> void:
	_rig_root = get_node_or_null("TessaModel") as Node3D
	if _rig_root == null:
		_rig_root = self

	_skeleton = _find_first_of_type(_rig_root, "Skeleton3D") as Skeleton3D
	_anim_player = _find_first_of_type(_rig_root, "AnimationPlayer") as AnimationPlayer

	for mi in _find_all_mesh_instances(_rig_root):
		match mi.name:
			"Body":
				_body_mesh = mi
				_eyes_closed_idx_body = mi.find_blend_shape_by_name("eyes_closed")
				if _eyes_closed_idx_body < 0 and mi.get_blend_shape_count() > 0:
					_eyes_closed_idx_body = 0
			"Eyelashes":
				_lashes_mesh = mi
				_eyes_closed_idx_lashes = mi.find_blend_shape_by_name("eyes_closed")
				if _eyes_closed_idx_lashes < 0 and mi.get_blend_shape_count() > 0:
					_eyes_closed_idx_lashes = 0
			"Outfit_Sleepwear", "Outfit_DutyJumpsuit", "Outfit_DutyShoes", "Outfit_ShowerWrap":
				_outfit_nodes[mi.name] = mi


func _configure_animations() -> void:
	if _anim_player == null:
		return
	for state_name in SUPPORTED_STATES:
		var anim_key := _resolve_animation_name(state_name)
		if anim_key.is_empty():
			continue
		var anim := _anim_player.get_animation(anim_key)
		if anim != null:
			var should_loop: bool = LOOPING_STATES.get(state_name, true)
			anim.loop_mode = Animation.LOOP_LINEAR if should_loop else Animation.LOOP_NONE


func _configure_rendering_hygiene() -> void:
	## Realistic yet GPU-lean Forward+ PBR setup for the Mars hab:
	## - Skin: 2048^2 albedo + dermal pore normal + anatomical ORM roughness + tasteful Godot 4 skin SSS
	## - Eyes: high-poly spherical cornea with wet clearcoat specular catchlights
	## - Hair/Brows/Lashes: alpha-hash (soft feathered silhouette with zero alpha-blend sorting bugs)
	## - Fabrics: ORM-driven high-roughness matte cotton/ripstop/twill/terry with reduced specular
	for mi in _find_all_mesh_instances(_rig_root):
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		if mi.name in ["Eyes", "Eyebrows", "Eyelashes"]:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if mi.mesh != null:
			for si in range(mi.mesh.get_surface_count()):
				var mat := mi.mesh.surface_get_material(si)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					if mi.name == "Body":
						smat.roughness = 1.0  # Driven by 2048^2 anatomical ORM (lips 0.28 .. limbs 0.60)
						smat.metallic = 0.0
						smat.metallic_specular = 0.36
						smat.normal_scale = 0.18
						smat.subsurf_scatter_enabled = true
						smat.subsurf_scatter_skin_mode = true
						smat.subsurf_scatter_strength = 0.22
						smat.ao_light_affect = 0.16
					elif mi.name == "Eyes":
						smat.roughness = 0.035
						smat.metallic = 0.0
						smat.metallic_specular = 0.85
						smat.clearcoat_enabled = true
						smat.clearcoat = 0.88
						smat.clearcoat_roughness = 0.03
					elif mi.name == "Hair":
						smat.roughness = 1.0  # Driven by 1024^2 strand ORM (0.36..0.56)
						smat.metallic = 0.0
						smat.metallic_specular = 0.48
						smat.normal_scale = 0.72
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
						smat.alpha_scissor_threshold = 0.42
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mi.name in ["Eyebrows", "Eyelashes"]:
						smat.roughness = 0.74 if mi.name == "Eyebrows" else 0.64
						smat.metallic = 0.0
						smat.metallic_specular = 0.22
						# Single-sheet facial hair: smooth anti-aliased alpha without hash stipple or self-sorting issues
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
						smat.render_priority = 1
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mi.name in ["Outfit_Sleepwear", "Outfit_DutyJumpsuit", "Outfit_DutyShoes", "Outfit_ShowerWrap"]:
						smat.roughness = 1.0  # Driven by fabric ORM (0.78..0.96)
						smat.metallic = 0.0
						smat.metallic_specular = 0.22 if mi.name != "Outfit_DutyShoes" else 0.34
						smat.ao_light_affect = 0.35


func _attach_toothbrush_prop() -> void:
	if _skeleton == null:
		return
	var hand_idx := _skeleton.find_bone("hand_r")
	if hand_idx < 0:
		return

	var attach := BoneAttachment3D.new()
	attach.name = "RightHandPropAttach"
	attach.bone_name = "hand_r"
	_skeleton.add_child(attach)

	_toothbrush_root = Node3D.new()
	_toothbrush_root.name = "ToothbrushProp"
	# Exact cupped-palm grip & shaft axis calibrated via FK so bristles sit right at her lips (0.071 m)!
	_toothbrush_root.position = Vector3(0.020, -0.060, -0.065)
	var shaft_y := Vector3(0.5157, -0.4901, 0.7028).normalized()
	var ref_z := Vector3(0.0, 0.0, 1.0)
	var axis_x := shaft_y.cross(ref_z).normalized()
	var axis_z := axis_x.cross(shaft_y).normalized()
	_toothbrush_root.basis = Basis(axis_x, shaft_y, axis_z)
	_toothbrush_root.visible = false
	attach.add_child(_toothbrush_root)

	# Ergonomic Mars hab polymer handle (muted slate-teal)
	var handle_mat := StandardMaterial3D.new()
	handle_mat.albedo_color = Color(0.24, 0.48, 0.52)
	handle_mat.roughness = 0.38

	var handle_mesh := BoxMesh.new()
	handle_mesh.size = Vector3(0.011, 0.145, 0.008)
	var handle_mi := MeshInstance3D.new()
	handle_mi.name = "Handle"
	handle_mi.mesh = handle_mesh
	handle_mi.material_override = handle_mat
	handle_mi.position = Vector3(0.0, -0.018, 0.0)
	handle_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_toothbrush_root.add_child(handle_mi)

	# Grip rubber inlay
	var grip_mat := StandardMaterial3D.new()
	grip_mat.albedo_color = Color(0.76, 0.79, 0.81)
	grip_mat.roughness = 0.72
	var grip_mesh := BoxMesh.new()
	grip_mesh.size = Vector3(0.0125, 0.064, 0.0095)
	var grip_mi := MeshInstance3D.new()
	grip_mi.name = "Grip"
	grip_mi.mesh = grip_mesh
	grip_mi.material_override = grip_mat
	grip_mi.position = Vector3(0.0, 0.014, 0.0)
	grip_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_toothbrush_root.add_child(grip_mi)

	# Brush head + soft white bristles positioned right at her lips/teeth
	var bristle_mat := StandardMaterial3D.new()
	bristle_mat.albedo_color = Color(0.92, 0.94, 0.95)
	bristle_mat.roughness = 0.85
	var bristle_mesh := BoxMesh.new()
	bristle_mesh.size = Vector3(0.010, 0.026, 0.011)
	var bristle_mi := MeshInstance3D.new()
	bristle_mi.name = "Bristles"
	bristle_mi.mesh = bristle_mesh
	bristle_mi.material_override = bristle_mat
	bristle_mi.position = Vector3(0.0, -0.071, -0.008)
	bristle_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_toothbrush_root.add_child(bristle_mi)


func _update_playback_speed() -> void:
	if _anim_player == null:
		return
	match _current_state:
		"walk", "walk_groggy":
			var ref_spd := WALK_REF_SPEED_MPS if _current_state == "walk" else WALK_GROGGY_REF_SPEED_MPS
			if _move_speed_mps < WALK_IDLE_STOP_THRESHOLD_MPS:
				if not _locomotion_paused_to_idle:
					_locomotion_paused_to_idle = true
					var idle_key := _resolve_animation_name("idle")
					if not idle_key.is_empty():
						_anim_player.play(idle_key, 0.24)
				_anim_player.speed_scale = 1.0
			else:
				if _locomotion_paused_to_idle and _move_speed_mps >= WALK_IDLE_RESUME_THRESHOLD_MPS:
					_locomotion_paused_to_idle = false
					var walk_key := _resolve_animation_name(_current_state)
					if not walk_key.is_empty():
						_anim_player.play(walk_key, 0.22)
				if not _locomotion_paused_to_idle:
					var ratio := _move_speed_mps / ref_spd
					_anim_player.speed_scale = clampf(ratio, 0.40, 1.75)
		_:
			_locomotion_paused_to_idle = false
			_anim_player.speed_scale = 1.0


func _update_natural_blink(delta: float) -> void:
	# Only layer natural blinks when eyes are open (not sleeping/waking/showering)
	if _body_mesh == null or _eyes_closed_idx_body < 0:
		return
	if _current_state in ["sleep", "wake_groggy", "walk_groggy", "shower"]:
		_blink_phase = -1.0
		return

	if _blink_phase < 0.0:
		_blink_timer -= delta
		if _blink_timer <= 0.0:
			_blink_phase = 0.0
			_blink_timer = _rng.randf_range(3.2, 5.8)
	else:
		_blink_phase += delta / 0.16  # Crisp 160 ms human blink
		if _blink_phase >= 1.0:
			_blink_phase = -1.0
			_set_eyes_closed(0.0)
		else:
			var w := sin(_blink_phase * PI)
			_set_eyes_closed(w)


func _set_eyes_closed(weight: float) -> void:
	var w := clampf(weight, 0.0, 1.0)
	if _body_mesh != null and _eyes_closed_idx_body >= 0:
		_body_mesh.set_blend_shape_value(_eyes_closed_idx_body, w)
	if _lashes_mesh != null and _eyes_closed_idx_lashes >= 0:
		_lashes_mesh.set_blend_shape_value(_eyes_closed_idx_lashes, w)


func _resolve_animation_name(state_name: String) -> String:
	if _anim_player == null:
		return ""
	if _anim_player.has_animation(state_name):
		return state_name
	# Fallback check across libraries (e.g. default library prefix)
	for anim_name in _anim_player.get_animation_list():
		if anim_name == state_name or anim_name.ends_with("/" + state_name):
			return anim_name
	return ""


func _set_node_visible(node_name: String, vis: bool) -> void:
	var n: Node3D = _outfit_nodes.get(node_name, null)
	if n != null:
		n.visible = vis


func _find_first_of_type(root: Node, type_name: String) -> Node:
	if root.is_class(type_name):
		return root
	for child in root.get_children():
		var found := _find_first_of_type(child, type_name)
		if found != null:
			return found
	return null


func _find_all_mesh_instances(root: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if root is MeshInstance3D:
		out.append(root as MeshInstance3D)
	for child in root.get_children():
		out.append_array(_find_all_mesh_instances(child))
	return out
