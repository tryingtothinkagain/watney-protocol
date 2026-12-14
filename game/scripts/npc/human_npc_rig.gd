class_name HumanNpcRig
extends Node3D
## Reusable Realistic Human NPC Character Rig Controller (Godot 4.7 Forward+).
##
## Coordinate convention:
##   - Feet rest flush at local y = 0.0
##   - Character faces local -Z (Up = +Y, Right = +X)
##
## Features:
##   - Clean animation state API (idle_standing, explain_gesture, nod_approve, walk)
##   - Randomized natural human blinking + occasional double-blink (eyes_closed blendshape)
##   - Warm facial expression overlay (smile_warm blendshape)
##   - Smooth post-animation player Camera3D look-at tracking via SkeletonModifier3D
##     (clamped +/-45 deg yaw, +/-20 deg pitch across spine_03, neck_01, and head)
##   - Subtle organic micro-saccades / breathing overlay
##   - Forward+ PBR rendering hygiene (skin SSS, cornea clearcoat, matte cotton/twill, alpha-scissor hair)
##   - Optional signature hand-held prop attachment (e.g. Harlan's chipped ceramic TIST mug)

const SHARED_ANIM_GLB_PATH := "res://assets/npc/animations/crew_shared_anims.glb"
const SHARED_ANIM_MANIFEST_PATH := "res://assets/npc/animations/crew_shared_anims.manifest.json"

const SUPPORTED_STATES := [
	"idle_standing",
	"explain_gesture",
	"nod_approve",
	"walk",
	"walk_start",
]

const STATE_ALIASES := {
	"idle": "idle_standing",
}

const LOOPING_STATES := {
	"idle_standing": true,
	"explain_gesture": true,
	"nod_approve": false,
	"walk": true,
	"walk_start": false,
}

@export var character_id: String = "harlan_reeves"
@export var display_name: String = "Dr. Harlan Reeves"
@export var character_height_m: float = 1.81
@export var eye_height_m: float = 1.695
@export var initial_state: String = "idle_standing"
@export var load_shared_animation_library: bool = true

@export_group("Living Behavior")
@export var enable_look_at: bool = true
@export var look_at_max_distance_m: float = 8.0
@export var look_at_max_yaw_deg: float = 45.0
@export var look_at_max_pitch_deg: float = 20.0
@export var look_at_damping: float = 4.2
@export var enable_blinking: bool = true
@export var show_tist_coffee_mug: bool = true

var _model_root: Node3D = null
var _skeleton: Skeleton3D = null
var _anim_player: AnimationPlayer = null
var _body_mesh: MeshInstance3D = null
var _lashes_mesh: MeshInstance3D = null
var _mug_root: Node3D = null
var _look_modifier: SkeletonModifier3D = null
var _shared_loop_map: Dictionary = {}
var _shared_clip_count: int = 0
var _playback_speed: float = 1.0
var _is_paused: bool = false

var _current_state: String = "idle_standing"
var _return_state_after_oneshot: String = "idle_standing"
var _is_speaking: bool = false
var _explicit_look_target: Node3D = null

# Blendshape indices
var _bs_eyes_body: int = -1
var _bs_smile_body: int = -1
var _bs_eyes_lashes: int = -1

# Living procedural overlays
var _time: float = 0.0
var _blink_timer: float = 2.6
var _blink_phase: float = -1.0
var _blink_dur: float = 0.16
var _pending_double_blink: bool = false
var _smile_current: float = 0.12
var _smile_boost_timer: float = 0.0
var _rng := RandomNumberGenerator.new()


## Internal SkeletonModifier3D that runs GUARANTEED after AnimationPlayer every frame,
## layering damped head/neck/upper-chest player look-at + subtle micro-saccade life.
class _HeadLookAtModifier extends SkeletonModifier3D:
	var owner_rig: HumanNpcRig = null
	var idx_spine3: int = -1
	var idx_neck: int = -1
	var idx_head: int = -1
	var cur_yaw: float = 0.0
	var cur_pitch: float = 0.0
	var cur_roll: float = 0.0

	func bind_bones(skel: Skeleton3D) -> void:
		if skel == null:
			return
		idx_spine3 = skel.find_bone("spine_03")
		idx_neck = skel.find_bone("neck_01")
		idx_head = skel.find_bone("head")

	func _process_modification() -> void:
		if owner_rig == null or not is_instance_valid(owner_rig):
			return
		var skel := get_skeleton()
		if skel == null:
			return

		var dt := clampf(owner_rig.get_process_delta_time(), 0.001, 0.05)
		var target_yaw := 0.0
		var target_pitch := 0.0
		var target_roll := 0.0

		if owner_rig.enable_look_at:
			var cam_pos := owner_rig._resolve_look_target_world_pos()
			if cam_pos != Vector3.INF:
				var local_p := owner_rig.to_local(cam_pos)
				var head_origin := Vector3(0.0, owner_rig.eye_height_m, 0.0)
				var to_cam := local_p - head_origin
				var dist := to_cam.length()
				if dist >= 0.25 and dist <= owner_rig.look_at_max_distance_m:
					var dir := to_cam / dist
					# Engage smoothly when player is in forward hemisphere (character faces -Z)
					if dir.z < -0.15:
						var raw_yaw := atan2(-dir.x, -dir.z)
						var horiz := maxf(Vector2(dir.x, dir.z).length(), 0.001)
						var raw_pitch := atan2(dir.y, horiz)
						var max_y := deg_to_rad(owner_rig.look_at_max_yaw_deg)
						var max_p := deg_to_rad(owner_rig.look_at_max_pitch_deg)
						# Gentle falloff near edges of forward hemisphere
						var hemi_w := clampf((-dir.z - 0.15) / 0.28, 0.0, 1.0)
						target_yaw = clampf(raw_yaw, -max_y, max_y) * hemi_w
						target_pitch = clampf(raw_pitch, -max_p, max_p) * hemi_w
						target_roll = clampf(-target_yaw * 0.08, -0.06, 0.06)

		# Subtle organic micro-saccade / attentive life so he never freezes like a mannequin
		var t := owner_rig._time
		var micro_yaw := deg_to_rad(0.85 * sin(t * 0.53) + 0.45 * sin(t * 1.27 + 1.1))
		var micro_pitch := deg_to_rad(0.45 * sin(t * 0.71 + 0.6))

		var alpha := 1.0 - exp(-owner_rig.look_at_damping * dt)
		cur_yaw = lerpf(cur_yaw, target_yaw + micro_yaw, alpha)
		cur_pitch = lerpf(cur_pitch, target_pitch + micro_pitch, alpha)
		cur_roll = lerpf(cur_roll, target_roll, alpha)

		if idx_spine3 >= 0:
			var q_s := Quaternion.from_euler(Vector3(cur_pitch * 0.12, cur_yaw * 0.18, 0.0))
			skel.set_bone_pose_rotation(idx_spine3, q_s * skel.get_bone_pose_rotation(idx_spine3))
		if idx_neck >= 0:
			var q_n := Quaternion.from_euler(Vector3(cur_pitch * 0.34, cur_yaw * 0.34, cur_roll * 0.35))
			skel.set_bone_pose_rotation(idx_neck, q_n * skel.get_bone_pose_rotation(idx_neck))
		if idx_head >= 0:
			var q_h := Quaternion.from_euler(Vector3(cur_pitch * 0.54, cur_yaw * 0.48, cur_roll * 0.65))
			skel.set_bone_pose_rotation(idx_head, q_h * skel.get_bone_pose_rotation(idx_head))


func _ready() -> void:
	_rng.seed = hash(character_id + "_" + name) ^ 0x4861726C
	_bind_rig_nodes()
	if load_shared_animation_library:
		_mount_shared_animation_library()
	_configure_animations()
	_configure_rendering_hygiene()
	_install_look_at_modifier()
	if show_tist_coffee_mug:
		_attach_tist_coffee_mug()
	play_state(initial_state, 0.0)


func _process(delta: float) -> void:
	_time += delta
	if enable_blinking:
		_update_natural_blink(delta)
	_update_smile_overlay(delta)
	_keep_mug_upright()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
func play_state(state_name: String, blend_time: float = 0.28) -> void:
	var canonical: String = STATE_ALIASES.get(state_name, state_name)
	var anim_key := _resolve_animation_name(canonical)
	if anim_key.is_empty():
		if canonical not in SUPPORTED_STATES:
			push_warning("HumanNpcRig(%s): unsupported state '%s', falling back to 'idle_standing'" % [character_id, state_name])
			canonical = "idle_standing"
			anim_key = _resolve_animation_name(canonical)

	var is_looping := _is_clip_looping(canonical)
	if is_looping:
		_return_state_after_oneshot = canonical
	_current_state = canonical

	if _mug_root != null:
		var hide_mug := canonical.find("walk") >= 0 or canonical.find("run") >= 0 or canonical.find("sleep") >= 0
		_mug_root.visible = show_tist_coffee_mug and not hide_mug

	if _anim_player == null:
		return
	if anim_key.is_empty():
		push_warning("HumanNpcRig(%s): animation '%s' missing in AnimationPlayer" % [character_id, canonical])
		return

	var eff_blend := maxf(0.0, blend_time)
	if is_looping and _anim_player.current_animation == anim_key and _anim_player.is_playing() and not _is_paused:
		return
	_anim_player.speed_scale = 0.0 if _is_paused else _playback_speed
	_anim_player.play(anim_key, eff_blend)
	if not is_looping:
		_anim_player.seek(0.0, true)


func get_available_states() -> PackedStringArray:
	var seen: Dictionary = {}
	var out := PackedStringArray()
	if _anim_player != null:
		for raw_name in _anim_player.get_animation_list():
			var short_name := String(raw_name).get_slice("/", 1) if String(raw_name).find("/") >= 0 else String(raw_name)
			if not seen.has(short_name):
				seen[short_name] = true
				out.append(short_name)
	out.sort()
	return out


func get_shared_clip_count() -> int:
	return _shared_clip_count


func set_playback_speed(speed: float) -> void:
	_playback_speed = clampf(speed, 0.05, 3.0)
	if _anim_player != null and not _is_paused:
		_anim_player.speed_scale = _playback_speed


func set_paused(paused: bool) -> void:
	_is_paused = paused
	if _anim_player != null:
		_anim_player.speed_scale = 0.0 if _is_paused else _playback_speed


func seek_normalized(frac: float) -> void:
	if _anim_player == null:
		return
	var anim_name := _anim_player.current_animation
	if anim_name.is_empty():
		return
	var anim := _anim_player.get_animation(anim_name)
	if anim == null or anim.length <= 0.0:
		return
	_anim_player.seek(clampf(frac, 0.0, 1.0) * anim.length, true)


func set_speaking(speaking: bool) -> void:
	_is_speaking = speaking
	if speaking:
		play_state("explain_gesture", 0.30)
	elif _current_state == "explain_gesture":
		play_state("idle_standing", 0.35)


func trigger_nod_approve() -> void:
	_smile_boost_timer = 2.6
	play_state("nod_approve", 0.20)


func set_look_at_target(target_node: Node3D) -> void:
	_explicit_look_target = target_node


func get_current_state() -> String:
	return _current_state


func get_skeleton() -> Skeleton3D:
	return _skeleton


func get_animation_player() -> AnimationPlayer:
	return _anim_player


func get_character_height() -> float:
	return character_height_m


func get_eye_height() -> float:
	return eye_height_m


func get_look_at_angles_deg() -> Vector2:
	if _look_modifier is _HeadLookAtModifier:
		var lm := _look_modifier as _HeadLookAtModifier
		return Vector2(rad_to_deg(lm.cur_yaw), rad_to_deg(lm.cur_pitch))
	return Vector2.ZERO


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
			var idx_v: Variant = arr[Mesh.ARRAY_INDEX]
			if idx_v is PackedInt32Array and (idx_v as PackedInt32Array).size() > 0:
				tris += (idx_v as PackedInt32Array).size() / 3
			else:
				var verts_v: Variant = arr[Mesh.ARRAY_VERTEX]
				if verts_v is PackedVector3Array:
					tris += (verts_v as PackedVector3Array).size() / 3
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
# Internal Setup & Living Procedural Layers
# ---------------------------------------------------------------------------
func _bind_rig_nodes() -> void:
	_model_root = get_node_or_null("ModelRoot") as Node3D
	if _model_root == null:
		_model_root = self

	_skeleton = _find_first_of_type(_model_root, "Skeleton3D") as Skeleton3D
	_anim_player = _find_first_of_type(_model_root, "AnimationPlayer") as AnimationPlayer

	for mi in _find_all_mesh_instances(_model_root):
		match mi.name:
			"Body":
				_body_mesh = mi
				_bs_eyes_body = mi.find_blend_shape_by_name("eyes_closed")
				_bs_smile_body = mi.find_blend_shape_by_name("smile_warm")
				if _bs_eyes_body < 0 and mi.get_blend_shape_count() > 0:
					_bs_eyes_body = 0
			"Eyelashes":
				_lashes_mesh = mi
				_bs_eyes_lashes = mi.find_blend_shape_by_name("eyes_closed")
				if _bs_eyes_lashes < 0 and mi.get_blend_shape_count() > 0:
					_bs_eyes_lashes = 0


func _mount_shared_animation_library() -> void:
	## Loads res://assets/npc/animations/crew_shared_anims.glb and merges its 53-bone clips
	## onto this character's AnimationPlayer (rewriting Skeleton3D track paths cleanly).
	if _anim_player == null or _skeleton == null:
		return
	if not ResourceLoader.exists(SHARED_ANIM_GLB_PATH):
		return
	# Optional manifest provides authoritative loop/one-shot metadata for auto-discovered clips
	if FileAccess.file_exists(SHARED_ANIM_MANIFEST_PATH):
		var raw := FileAccess.get_file_as_string(SHARED_ANIM_MANIFEST_PATH)
		var parsed: Variant = JSON.parse_string(raw)
		if parsed is Dictionary:
			var clips_dict: Variant = (parsed as Dictionary).get("clips", {})
			if clips_dict is Dictionary:
				for k in (clips_dict as Dictionary).keys():
					var info: Variant = (clips_dict as Dictionary)[k]
					if info is Dictionary:
						_shared_loop_map[String(k)] = bool((info as Dictionary).get("loop", true))

	var packed := ResourceLoader.load(SHARED_ANIM_GLB_PATH) as PackedScene
	if packed == null:
		return
	var tmp_root := packed.instantiate()
	if tmp_root == null:
		return
	var src_ap := _find_first_of_type(tmp_root, "AnimationPlayer") as AnimationPlayer
	var anim_root := _anim_player.get_node_or_null(_anim_player.root_node)
	if src_ap == null or anim_root == null:
		tmp_root.free()
		return

	var target_skel_path := String(anim_root.get_path_to(_skeleton))
	var lib := AnimationLibrary.new()
	var added := 0
	for raw_name in src_ap.get_animation_list():
		var src_anim := src_ap.get_animation(raw_name)
		if src_anim == null:
			continue
		var clip_name := String(raw_name).get_slice("/", 1) if String(raw_name).find("/") >= 0 else String(raw_name)
		var dup := src_anim.duplicate(true) as Animation
		for ti in range(dup.get_track_count()):
			var tp := dup.track_get_path(ti)
			var sub := tp.get_concatenated_subnames()
			if not sub.is_empty():
				dup.track_set_path(ti, NodePath(target_skel_path + ":" + String(sub)))
		dup.loop_mode = Animation.LOOP_LINEAR if _is_clip_looping(clip_name) else Animation.LOOP_NONE
		if lib.add_animation(StringName(clip_name), dup) == OK:
			added += 1

	tmp_root.free()
	if added > 0:
		if _anim_player.has_animation_library("shared"):
			_anim_player.remove_animation_library("shared")
		_anim_player.add_animation_library("shared", lib)
		_shared_clip_count = added


func _is_clip_looping(clip_name: String) -> bool:
	if _shared_loop_map.has(clip_name):
		return bool(_shared_loop_map[clip_name])
	if LOOPING_STATES.has(clip_name):
		return bool(LOOPING_STATES[clip_name])
	var low := clip_name.to_lower()
	for k in ["start", "stop", "nod", "to_sit", "to_stand", "open", "close", "reach", "valve", "wave"]:
		if low.find(k) >= 0:
			return false
	return true


func _configure_animations() -> void:
	if _anim_player == null:
		return
	for raw_name in _anim_player.get_animation_list():
		var short_name := String(raw_name).get_slice("/", 1) if String(raw_name).find("/") >= 0 else String(raw_name)
		var anim := _anim_player.get_animation(raw_name)
		if anim != null:
			anim.loop_mode = Animation.LOOP_LINEAR if _is_clip_looping(short_name) else Animation.LOOP_NONE
	if not _anim_player.animation_finished.is_connected(_on_animation_finished):
		_anim_player.animation_finished.connect(_on_animation_finished)


func _on_animation_finished(anim_name: StringName) -> void:
	var nm := String(anim_name)
	var short_name := nm.get_slice("/", 1) if nm.find("/") >= 0 else nm
	if short_name == "nod_approve":
		var target := "explain_gesture" if _is_speaking else _return_state_after_oneshot
		play_state(target, 0.30)
	elif short_name == "walk_start":
		play_state("walk", 0.18)


func _install_look_at_modifier() -> void:
	if _skeleton == null:
		return
	var mod := _HeadLookAtModifier.new()
	mod.name = "HeadLookAtModifier"
	mod.owner_rig = self
	mod.bind_bones(_skeleton)
	_skeleton.add_child(mod)
	_look_modifier = mod


func _configure_rendering_hygiene() -> void:
	if NpcUltraMaterials.is_ultra_rig(_model_root):
		NpcUltraMaterials.apply(_model_root)
		return
	for mi in _find_all_mesh_instances(_model_root):
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		if mi.name in ["Eyes", "Eyebrows", "Eyelashes", "Spectacles", "SpectaclesLenses", "LabAccessories", "FieldAccessories"]:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

		if mi.mesh == null:
			continue
		for si in range(mi.mesh.get_surface_count()):
			var mat := mi.mesh.surface_get_material(si)
			if not (mat is StandardMaterial3D):
				continue
			var smat := mat as StandardMaterial3D
			match mi.name:
				"Body":
					smat.roughness = 1.0  # Driven by Cycles-baked matte weathered skin ORM (0.52..0.64 skin)
					smat.metallic = 0.0
					smat.metallic_specular = 0.28
					smat.normal_scale = 0.78  # Crisp 2K sculpted 59yo wrinkles, crow's-feet, nasolabial folds & pores
					smat.subsurf_scatter_enabled = true
					smat.subsurf_scatter_skin_mode = true
					smat.subsurf_scatter_strength = 0.22
					smat.ao_light_affect = 0.42
				"Eyes":
					smat.roughness = 0.03
					smat.metallic = 0.0
					smat.metallic_specular = 0.88
					smat.clearcoat_enabled = true
					smat.clearcoat = 0.92
					smat.clearcoat_roughness = 0.025
				"Hair", "HairCards":
					smat.roughness = 1.0  # Driven by 2K multi-strand espresso/silver hair ORM
					smat.metallic = 0.0
					smat.metallic_specular = 0.30
					smat.normal_scale = 0.85
					smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_HASH
					smat.alpha_hash_scale = 0.90
					smat.cull_mode = BaseMaterial3D.CULL_DISABLED
				"Eyebrows", "Eyelashes":
					smat.roughness = 0.72 if mi.name == "Eyebrows" else 0.64
					smat.metallic = 0.0
					smat.metallic_specular = 0.20
					smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
					smat.render_priority = 1
					smat.cull_mode = BaseMaterial3D.CULL_DISABLED
				"Outfit_ShirtAndTee", "Outfit_Vest", "Outfit_Chinos", "Outfit_LabCoat":
					smat.roughness = 1.0  # Driven by AmbientCG + Cycles-baked matte twill/canvas/ripstop ORM
					smat.metallic_specular = 0.16
					smat.normal_scale = 0.90
					smat.ao_light_affect = 0.42
					smat.cull_mode = BaseMaterial3D.CULL_DISABLED
				"Outfit_Boots", "Outfit_Shoes":
					smat.roughness = 1.0  # Driven by AmbientCG Leather026 + lug rubber sole ORM
					smat.metallic = 0.0
					smat.metallic_specular = 0.34
					smat.normal_scale = 0.85
					smat.ao_light_affect = 0.38
				"FieldAccessories", "LabAccessories":
					smat.roughness = 1.0 if smat.roughness_texture != null else 0.38
					smat.metallic_specular = 0.45
					smat.ao_light_affect = 0.30
				"Spectacles":
					smat.roughness = 0.26
					smat.metallic = 0.78
					smat.metallic_specular = 0.72
				"SpectaclesLenses":
					smat.albedo_color = Color(0.06, 0.12, 0.12, 0.035)
					smat.roughness = 0.02
					smat.metallic = 0.04
					smat.metallic_specular = 0.95
					smat.clearcoat_enabled = true
					smat.clearcoat = 1.0
					smat.clearcoat_roughness = 0.02
					smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
					smat.render_priority = 2
					smat.cull_mode = BaseMaterial3D.CULL_DISABLED


func _attach_tist_coffee_mug() -> void:
	## Attaches Dr. Harlan Reeves' signature chipped ceramic TIST coffee mug cleanly to hand_l
	## as a single combined 1-draw-call vertex-colored SurfaceTool mesh (keeps draw calls lean!).
	if _skeleton == null:
		return
	if _skeleton.find_bone("hand_l") >= 0:
		var attach := BoneAttachment3D.new()
		attach.name = "LeftHandMugAttach"
		attach.bone_name = "hand_l"
		_skeleton.add_child(attach)

		_mug_root = Node3D.new()
		_mug_root.name = "TistCoffeeMugProp"
		# Position is updated cleanly in _keep_mug_upright() relative to hand_l wrist so the
		# handle seats directly inside his curled left fingers with zero hand or thigh clipping.
		_mug_root.position = Vector3(-0.085, 0.026, -0.052)
		attach.add_child(_mug_root)

		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)

		var append_part := func(prim: Mesh, xform: Transform3D, col: Color) -> void:
			var mdt := MeshDataTool.new()
			var arr_m := ArrayMesh.new()
			arr_m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, prim.get_mesh_arrays())
			mdt.create_from_surface(arr_m, 0)
			st.set_color(col)
			for fi in range(mdt.get_face_count()):
				for k in range(3):
					var vi := mdt.get_face_vertex(fi, k)
					st.set_normal((xform.basis * mdt.get_vertex_normal(vi)).normalized())
					st.add_vertex(xform * mdt.get_vertex(vi))

		var body_m := CylinderMesh.new()
		body_m.top_radius = 0.040
		body_m.bottom_radius = 0.038
		body_m.height = 0.096
		body_m.radial_segments = 18
		append_part.call(body_m, Transform3D.IDENTITY, Color(0.76, 0.72, 0.65))  # Warm matte stoneware cream (never blows out under ACES!)

		# Burnt-orange TIST accent band + rim trim matching approved Detail 01
		var band_m := CylinderMesh.new()
		band_m.top_radius = 0.041
		band_m.bottom_radius = 0.041
		band_m.height = 0.022
		band_m.radial_segments = 18
		append_part.call(band_m, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.002, 0.0)), Color(0.58, 0.21, 0.10))  # Rich terracotta burnt orange

		var rim_ring := CylinderMesh.new()
		rim_ring.top_radius = 0.0405
		rim_ring.bottom_radius = 0.0405
		rim_ring.height = 0.005
		rim_ring.radial_segments = 18
		append_part.call(rim_ring, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.045, 0.0)), Color(0.45, 0.16, 0.09))

		# Glossy opaque strong black coffee meniscus (#120A06) — zero cream!
		var coffee_m := CylinderMesh.new()
		coffee_m.top_radius = 0.0345
		coffee_m.bottom_radius = 0.0345
		coffee_m.height = 0.004
		coffee_m.radial_segments = 16
		append_part.call(coffee_m, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.041, 0.0)), Color(0.03, 0.015, 0.008))

		# Handle oriented backward (+Z in leveled mug frame) so Harlan's lowered left fingers
		# hook naturally through the handle with the ceramic barrel hanging cleanly forward & clear of thigh!
		var handle_m := TorusMesh.new()
		handle_m.inner_radius = 0.016
		handle_m.outer_radius = 0.023
		handle_m.rings = 12
		handle_m.ring_segments = 8
		append_part.call(handle_m, Transform3D(Basis.from_euler(Vector3(0.0, 0.0, PI * 0.5)), Vector3(0.0, 0.008, 0.042)), Color(0.76, 0.72, 0.65))

		# Exposed stoneware chip on the rim (#746B61)
		var chip_m := BoxMesh.new()
		chip_m.size = Vector3(0.011, 0.008, 0.007)
		append_part.call(chip_m, Transform3D(Basis.IDENTITY, Vector3(0.022, 0.046, -0.028)), Color(0.38, 0.34, 0.30))

		var mug_mat := StandardMaterial3D.new()
		mug_mat.vertex_color_use_as_albedo = true
		mug_mat.roughness = 0.24
		mug_mat.metallic = 0.02
		mug_mat.clearcoat_enabled = true
		mug_mat.clearcoat = 0.55
		mug_mat.clearcoat_roughness = 0.09

		var mug_mi := MeshInstance3D.new()
		mug_mi.name = "TistCoffeeMug"
		mug_mi.mesh = st.commit()
		mug_mi.material_override = mug_mat
		_mug_root.add_child(mug_mi)


func _keep_mug_upright() -> void:
	## Keeps Harlan's ceramic TIST coffee mug level with world gravity (no spilled coffee!)
	## and seated cleanly at his lowered left fingers with the handle hooked naturally in hand.
	if _mug_root == null or not _mug_root.visible or not _mug_root.is_inside_tree():
		return
	var attach := _mug_root.get_parent() as Node3D
	if attach == null:
		return
	var fwd := -global_transform.basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 0.001:
		fwd = Vector3(0.0, 0.0, -1.0)
	else:
		fwd = fwd.normalized()
	var right := fwd.cross(Vector3.UP).normalized()
	# Place mug cleanly below wrist (-0.098 Y), slightly outward (-0.022 right = character left),
	# and forward (+0.056 fwd) so the +Z handle loop rests squarely inside his left fingers
	# and the ceramic barrel clears his hand & chinos with zero clipping!
	var world_off := -right * 0.022 - Vector3.UP * 0.098 + fwd * 0.056
	_mug_root.global_position = attach.global_position + world_off
	# Slight natural 3-deg tilt while keeping strong black coffee level
	var mug_basis := Basis(right, Vector3.UP, -fwd).rotated(right, deg_to_rad(3.0))
	_mug_root.global_basis = mug_basis


func _resolve_look_target_world_pos() -> Vector3:
	if _explicit_look_target != null and is_instance_valid(_explicit_look_target):
		return _explicit_look_target.global_position
	var vp := get_viewport()
	if vp != null:
		var cam := vp.get_camera_3d()
		if cam != null and is_instance_valid(cam):
			return cam.global_position
	return Vector3.INF


func _update_natural_blink(delta: float) -> void:
	if _body_mesh == null or _bs_eyes_body < 0:
		return
	if _blink_phase < 0.0:
		_blink_timer -= delta
		if _blink_timer <= 0.0:
			_blink_phase = 0.0
			_blink_dur = _rng.randf_range(0.14, 0.18)
			if _pending_double_blink:
				_pending_double_blink = false
				_blink_timer = _rng.randf_range(3.0, 5.8)
			elif _rng.randf() < 0.18:
				_pending_double_blink = true
				_blink_timer = _rng.randf_range(0.20, 0.34)
			else:
				_blink_timer = _rng.randf_range(2.8, 5.6)
	else:
		_blink_phase += delta / maxf(_blink_dur, 0.08)
		if _blink_phase >= 1.0:
			_blink_phase = -1.0
			_set_eyes_closed(0.0)
		else:
			var w := sin(_blink_phase * PI)
			_set_eyes_closed(w)


func _set_eyes_closed(weight: float) -> void:
	var w := clampf(weight, 0.0, 1.0)
	if _body_mesh != null and _bs_eyes_body >= 0:
		_body_mesh.set_blend_shape_value(_bs_eyes_body, w)
	if _lashes_mesh != null and _bs_eyes_lashes >= 0:
		_lashes_mesh.set_blend_shape_value(_bs_eyes_lashes, w)


func _update_smile_overlay(delta: float) -> void:
	if _body_mesh == null or _bs_smile_body < 0:
		return
	if _smile_boost_timer > 0.0:
		_smile_boost_timer = maxf(0.0, _smile_boost_timer - delta)
	var target_smile := 0.14
	if _smile_boost_timer > 0.0 or _current_state == "nod_approve":
		target_smile = 0.54
	elif _is_speaking or _current_state == "explain_gesture":
		target_smile = 0.34
	else:
		# Warm friendly smile lift when player approaches within 3.8 m
		var cam_pos := _resolve_look_target_world_pos()
		if cam_pos != Vector3.INF:
			var dist := global_position.distance_to(cam_pos)
			if dist < 3.8:
				target_smile = lerpf(0.28, 0.14, clampf((dist - 1.4) / 2.4, 0.0, 1.0))
	_smile_current = lerpf(_smile_current, target_smile, clampf(delta * 4.0, 0.0, 1.0))
	_body_mesh.set_blend_shape_value(_bs_smile_body, _smile_current)


func _resolve_animation_name(state_name: String) -> String:
	if _anim_player == null:
		return ""
	var shared_key := "shared/" + state_name
	if _anim_player.has_animation(shared_key):
		return shared_key
	if _anim_player.has_animation(state_name):
		return state_name
	for anim_name in _anim_player.get_animation_list():
		if anim_name == state_name or anim_name.ends_with("/" + state_name):
			return anim_name
	return ""


func _find_first_of_type(root_node: Node, type_name: String) -> Node:
	if root_node.is_class(type_name):
		return root_node
	for child in root_node.get_children():
		var found := _find_first_of_type(child, type_name)
		if found != null:
			return found
	return null


func _find_all_mesh_instances(root_node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if root_node is MeshInstance3D:
		out.append(root_node as MeshInstance3D)
	for child in root_node.get_children():
		out.append_array(_find_all_mesh_instances(child))
	return out
