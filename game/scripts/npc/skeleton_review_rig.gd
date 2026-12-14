class_name SkeletonReviewRig
extends Node3D
## Pipeline B — Unskinned 53-Bone Articulated Skeleton Review Rig (Godot 4.8 Forward+).
##
## Renders the canonical `rig.game_engine` skeleton from `crew_shared_anims.glb` using
## ultra-lean GPU MultiMesh batches (4 draw calls total) with color-coded anatomy,
## a cyan forward-facing head visor arrow, bright-rimmed boot-sole contact pads,
## and toggleable 1.81m / 1.695m height ruler ticks.
##
## Implements the exact same public API as `HumanNpcRig` so animations and behaviors
## can be reviewed cleanly without waiting for character art or textures.

const SHARED_ANIM_GLB_PATH := "res://assets/npc/animations/crew_shared_anims.glb"
const SHARED_ANIM_MANIFEST_PATH := "res://assets/npc/animations/crew_shared_anims.manifest.json"

const COL_SPINE := Color(0.90, 0.89, 0.85)
const COL_LEFT := Color(0.22, 0.56, 0.98)
const COL_RIGHT := Color(0.98, 0.58, 0.16)
const COL_JOINT := Color(0.96, 0.96, 0.98)
const COL_VISOR := Color(0.14, 0.94, 1.0)
const COL_SOLE_BODY := Color(0.14, 0.15, 0.17)
const COL_SOLE_RIM := Color(0.18, 0.98, 0.44)

@export var character_height_m: float = 1.81
@export var eye_height_m: float = 1.695
@export var initial_state: String = "idle_standing"
@export var show_height_ruler: bool = true

@export_group("Living Behavior")
@export var enable_look_at: bool = true
@export var look_at_max_distance_m: float = 8.0
@export var look_at_max_yaw_deg: float = 45.0
@export var look_at_max_pitch_deg: float = 20.0
@export var look_at_damping: float = 4.2

var _model_root: Node3D = null
var _skeleton: Skeleton3D = null
var _anim_player: AnimationPlayer = null
var _look_modifier: SkeletonModifier3D = null

var _rod_mm: MultiMeshInstance3D = null
var _joint_mm: MultiMeshInstance3D = null
var _head_visor: Node3D = null
var _sole_pad_l: Node3D = null
var _sole_pad_r: Node3D = null
var _ruler_root: Node3D = null

var _bone_segments: Array[Dictionary] = []  # {parent_idx, child_idx, radius, color}
var _joint_indices: Array[Dictionary] = []  # {idx, radius, color}
var _idx_head: int = -1
var _idx_foot_l: int = -1
var _idx_foot_r: int = -1
var _foot_rest_y_l: float = 0.12
var _foot_rest_y_r: float = 0.12

var _loop_map: Dictionary = {}
var _current_state: String = "idle_standing"
var _return_state_after_oneshot: String = "idle_standing"
var _is_speaking: bool = false
var _explicit_look_target: Node3D = null
var _playback_speed: float = 1.0
var _is_paused: bool = false
var _time: float = 0.0


class _ReviewLookAtModifier extends SkeletonModifier3D:
	var owner_rig: SkeletonReviewRig = null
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
				var to_cam := local_p - Vector3(0.0, owner_rig.eye_height_m, 0.0)
				var dist := to_cam.length()
				if dist >= 0.25 and dist <= owner_rig.look_at_max_distance_m:
					var dir := to_cam / dist
					if dir.z < -0.15:
						var raw_yaw := atan2(-dir.x, -dir.z)
						var horiz := maxf(Vector2(dir.x, dir.z).length(), 0.001)
						var raw_pitch := atan2(dir.y, horiz)
						var max_y := deg_to_rad(owner_rig.look_at_max_yaw_deg)
						var max_p := deg_to_rad(owner_rig.look_at_max_pitch_deg)
						var hemi_w := clampf((-dir.z - 0.15) / 0.28, 0.0, 1.0)
						target_yaw = clampf(raw_yaw, -max_y, max_y) * hemi_w
						target_pitch = clampf(raw_pitch, -max_p, max_p) * hemi_w
						target_roll = clampf(-target_yaw * 0.08, -0.06, 0.06)

		var alpha := 1.0 - exp(-owner_rig.look_at_damping * dt)
		cur_yaw = lerpf(cur_yaw, target_yaw, alpha)
		cur_pitch = lerpf(cur_pitch, target_pitch, alpha)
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
	_load_manifest()
	_bind_skeleton_scene()
	_configure_animations()
	_install_look_at_modifier()
	_build_articulated_visuals()
	_build_height_ruler()
	play_state(initial_state, 0.0)
	_update_visual_poses()


func _process(delta: float) -> void:
	_time += delta
	_update_visual_poses()


# ---------------------------------------------------------------------------
# Public API (100% Parity with HumanNpcRig)
# ---------------------------------------------------------------------------
func play_state(state_name: String, blend_time: float = 0.25) -> void:
	var canonical := "idle_standing" if state_name == "idle" else state_name
	var anim_key := _resolve_animation_name(canonical)
	if anim_key.is_empty():
		var avail := get_available_states()
		if avail.size() > 0:
			canonical = avail[0]
			anim_key = _resolve_animation_name(canonical)
		else:
			return

	var is_looping := _is_clip_looping(canonical)
	if is_looping:
		_return_state_after_oneshot = canonical
	_current_state = canonical

	if _anim_player == null:
		return
	var eff_blend := maxf(0.0, blend_time)
	if is_looping and _anim_player.current_animation == anim_key and _anim_player.is_playing() and not _is_paused:
		return
	_anim_player.speed_scale = 0.0 if _is_paused else _playback_speed
	_anim_player.play(anim_key, eff_blend)
	if not is_looping:
		_anim_player.seek(0.0, true)


func set_speaking(speaking: bool) -> void:
	_is_speaking = speaking
	if speaking:
		play_state("explain_gesture", 0.28)
	elif _current_state == "explain_gesture":
		play_state("idle_standing", 0.30)


func trigger_nod_approve() -> void:
	play_state("nod_approve", 0.18)


func set_look_at_target(target_node: Node3D) -> void:
	_explicit_look_target = target_node


func get_available_states() -> PackedStringArray:
	var out := PackedStringArray()
	if _anim_player != null:
		var seen: Dictionary = {}
		for raw_name in _anim_player.get_animation_list():
			var short_name := String(raw_name).get_slice("/", 1) if String(raw_name).find("/") >= 0 else String(raw_name)
			if not seen.has(short_name):
				seen[short_name] = true
				out.append(short_name)
	out.sort()
	return out


func set_playback_speed(speed: float) -> void:
	_playback_speed = clampf(speed, 0.05, 3.0)
	if _anim_player != null and not _is_paused:
		_anim_player.speed_scale = _playback_speed


func set_paused(paused: bool) -> void:
	_is_paused = paused
	if _anim_player != null:
		_anim_player.speed_scale = 0.0 if _is_paused else _playback_speed


func is_paused() -> bool:
	return _is_paused


func get_playback_speed() -> float:
	return _playback_speed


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
	_update_visual_poses()


func get_current_time_normalized() -> float:
	if _anim_player == null or _anim_player.current_animation.is_empty():
		return 0.0
	var anim := _anim_player.get_animation(_anim_player.current_animation)
	if anim == null or anim.length <= 0.0:
		return 0.0
	return clampf(_anim_player.current_animation_position / anim.length, 0.0, 1.0)


func get_current_duration() -> float:
	if _anim_player == null or _anim_player.current_animation.is_empty():
		return 0.0
	var anim := _anim_player.get_animation(_anim_player.current_animation)
	return anim.length if anim != null else 0.0


func set_height_ruler_visible(vis: bool) -> void:
	show_height_ruler = vis
	if _ruler_root != null:
		_ruler_root.visible = vis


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
	if _look_modifier is _ReviewLookAtModifier:
		var lm := _look_modifier as _ReviewLookAtModifier
		return Vector2(rad_to_deg(lm.cur_yaw), rad_to_deg(lm.cur_pitch))
	return Vector2.ZERO


func get_mesh_stats() -> Dictionary:
	var active_draws := 0
	if _rod_mm != null and _rod_mm.visible:
		active_draws += 1
	if _joint_mm != null and _joint_mm.visible:
		active_draws += 1
	if _head_visor != null and _head_visor.visible:
		active_draws += 2
	if _sole_pad_l != null and _sole_pad_l.visible:
		active_draws += 2
	if _sole_pad_r != null and _sole_pad_r.visible:
		active_draws += 2
	return {
		"bone_count": _skeleton.get_bone_count() if _skeleton != null else 0,
		"rod_segments": _bone_segments.size(),
		"joint_spheres": _joint_indices.size(),
		"active_draw_calls": active_draws,
	}


# ---------------------------------------------------------------------------
# Internal Setup & Per-Frame GPU MultiMesh Pose Sync
# ---------------------------------------------------------------------------
func _load_manifest() -> void:
	if not FileAccess.file_exists(SHARED_ANIM_MANIFEST_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(SHARED_ANIM_MANIFEST_PATH))
	if parsed is Dictionary:
		var clips_d: Variant = (parsed as Dictionary).get("clips", {})
		if clips_d is Dictionary:
			for k in (clips_d as Dictionary).keys():
				var info: Variant = (clips_d as Dictionary)[k]
				if info is Dictionary:
					_loop_map[String(k)] = bool((info as Dictionary).get("loop", true))


func _bind_skeleton_scene() -> void:
	_model_root = get_node_or_null("SharedSkeletonRoot") as Node3D
	if _model_root == null and ResourceLoader.exists(SHARED_ANIM_GLB_PATH):
		var packed := ResourceLoader.load(SHARED_ANIM_GLB_PATH) as PackedScene
		if packed != null:
			_model_root = packed.instantiate() as Node3D
			if _model_root != null:
				_model_root.name = "SharedSkeletonRoot"
				add_child(_model_root)
	if _model_root == null:
		return
	_skeleton = _find_first_of_type(_model_root, "Skeleton3D") as Skeleton3D
	_anim_player = _find_first_of_type(_model_root, "AnimationPlayer") as AnimationPlayer
	# Hide the 1-triangle glTF proxy mesh so only our crisp articulated bone rig renders
	for mi in _find_all_mesh_instances(_model_root):
		mi.visible = false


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
		play_state(target, 0.25)
	elif short_name == "walk_start":
		play_state("walk", 0.18)


func _install_look_at_modifier() -> void:
	if _skeleton == null:
		return
	var mod := _ReviewLookAtModifier.new()
	mod.name = "ReviewLookAtModifier"
	mod.owner_rig = self
	mod.bind_bones(_skeleton)
	_skeleton.add_child(mod)
	_look_modifier = mod


func _color_for_bone(bname: String) -> Color:
	if bname.ends_with("_l"):
		return COL_LEFT
	if bname.ends_with("_r"):
		return COL_RIGHT
	return COL_SPINE


func _radius_for_bone(bname: String) -> float:
	if bname.begins_with("thumb_") or bname.begins_with("index_") or bname.begins_with("middle_") or bname.begins_with("ring_") or bname.begins_with("pinky_"):
		return 0.0055
	if bname.begins_with("spine") or bname == "pelvis":
		return 0.024
	if bname.begins_with("thigh") or bname.begins_with("calf"):
		return 0.020
	if bname.begins_with("upperarm") or bname.begins_with("lowerarm") or bname.begins_with("clavicle"):
		return 0.015
	return 0.013


func _build_articulated_visuals() -> void:
	if _skeleton == null:
		return
	_bone_segments.clear()
	_joint_indices.clear()

	_idx_head = _skeleton.find_bone("head")
	_idx_foot_l = _skeleton.find_bone("foot_l")
	_idx_foot_r = _skeleton.find_bone("foot_r")
	if _idx_foot_l >= 0:
		_foot_rest_y_l = _skeleton.get_bone_global_rest(_idx_foot_l).origin.y
	if _idx_foot_r >= 0:
		_foot_rest_y_r = _skeleton.get_bone_global_rest(_idx_foot_r).origin.y

	var count := _skeleton.get_bone_count()
	for i in range(count):
		var bname := _skeleton.get_bone_name(i)
		if bname == "Root":
			continue
		var col := _color_for_bone(bname)
		var is_finger := bname.begins_with("thumb_") or bname.begins_with("index_") or bname.begins_with("middle_") or bname.begins_with("ring_") or bname.begins_with("pinky_")
		_joint_indices.append({
			"idx": i,
			"radius": 0.0075 if is_finger else (0.026 if bname == "pelvis" else 0.020),
			"color": col.lerp(COL_JOINT, 0.35),
		})
		var par := _skeleton.get_bone_parent(i)
		if par >= 0 and _skeleton.get_bone_name(par) != "Root":
			_bone_segments.append({
				"parent_idx": par,
				"child_idx": i,
				"radius": _radius_for_bone(bname),
				"color": col,
			})

	# 1. Batched Bone Rods (1 draw call)
	var rod_mesh := CylinderMesh.new()
	rod_mesh.top_radius = 1.0
	rod_mesh.bottom_radius = 1.0
	rod_mesh.height = 1.0
	rod_mesh.radial_segments = 10
	var rod_mat := StandardMaterial3D.new()
	rod_mat.vertex_color_use_as_albedo = true
	rod_mat.roughness = 0.42
	rod_mat.metallic = 0.15
	var rmm := MultiMesh.new()
	rmm.transform_format = MultiMesh.TRANSFORM_3D
	rmm.use_colors = true
	rmm.mesh = rod_mesh
	rmm.instance_count = _bone_segments.size()
	for si in range(_bone_segments.size()):
		rmm.set_instance_color(si, _bone_segments[si]["color"])
	_rod_mm = MultiMeshInstance3D.new()
	_rod_mm.name = "SkeletonRods"
	_rod_mm.multimesh = rmm
	_rod_mm.material_override = rod_mat
	add_child(_rod_mm)

	# 2. Batched Joint Spheres (1 draw call)
	var sphere_mesh := SphereMesh.new()
	sphere_mesh.radius = 1.0
	sphere_mesh.height = 2.0
	sphere_mesh.radial_segments = 12
	sphere_mesh.rings = 6
	var joint_mat := StandardMaterial3D.new()
	joint_mat.vertex_color_use_as_albedo = true
	joint_mat.roughness = 0.32
	joint_mat.metallic = 0.25
	var jmm := MultiMesh.new()
	jmm.transform_format = MultiMesh.TRANSFORM_3D
	jmm.use_colors = true
	jmm.mesh = sphere_mesh
	jmm.instance_count = _joint_indices.size()
	for ji in range(_joint_indices.size()):
		jmm.set_instance_color(ji, _joint_indices[ji]["color"])
	_joint_mm = MultiMeshInstance3D.new()
	_joint_mm.name = "SkeletonJoints"
	_joint_mm.multimesh = jmm
	_joint_mm.material_override = joint_mat
	add_child(_joint_mm)

	# 3. Head Skull Volume + Cyan Forward-Facing Gaze Visor Arrow (2 draw calls)
	_head_visor = Node3D.new()
	_head_visor.name = "HeadVisorRig"
	add_child(_head_visor)

	var skull_mi := MeshInstance3D.new()
	var skull_m := SphereMesh.new()
	skull_m.radius = 0.088
	skull_m.height = 0.21
	skull_m.radial_segments = 16
	skull_m.rings = 10
	skull_mi.mesh = skull_m
	skull_mi.position = Vector3(0.0, 0.095, -0.010)
	var skull_mat := StandardMaterial3D.new()
	skull_mat.albedo_color = Color(0.32, 0.36, 0.42)
	skull_mat.roughness = 0.48
	skull_mi.material_override = skull_mat
	_head_visor.add_child(skull_mi)

	# Forward-pointing cyan visor cone + eye bar along -Z so look-at direction pops unmistakably!
	var visor_mi := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.002
	cone.bottom_radius = 0.028
	cone.height = 0.14
	cone.radial_segments = 12
	visor_mi.mesh = cone
	visor_mi.position = Vector3(0.0, 0.082, -0.155)
	visor_mi.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	var visor_mat := StandardMaterial3D.new()
	visor_mat.albedo_color = COL_VISOR
	visor_mat.emission_enabled = true
	visor_mat.emission = COL_VISOR
	visor_mat.emission_energy_multiplier = 1.15
	visor_mat.roughness = 0.18
	visor_mi.material_override = visor_mat
	_head_visor.add_child(visor_mi)

	# 4. Crisp Boot-Sole Contact Pads with Bright Emerald Bottom Contact Outline
	_sole_pad_l = _make_sole_pad("BootSolePad_L", COL_LEFT)
	_sole_pad_r = _make_sole_pad("BootSolePad_R", COL_RIGHT)
	add_child(_sole_pad_l)
	add_child(_sole_pad_r)


func _make_sole_pad(node_name: String, side_col: Color) -> Node3D:
	var pad := Node3D.new()
	pad.name = node_name

	var body := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.096, 0.016, 0.270)
	body.mesh = bm
	body.position = Vector3(0.0, 0.008, -0.052)
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = COL_SOLE_BODY.lerp(side_col, 0.18)
	bmat.roughness = 0.65
	body.material_override = bmat
	pad.add_child(body)

	var rim := MeshInstance3D.new()
	var rm := BoxMesh.new()
	rm.size = Vector3(0.102, 0.004, 0.276)
	rim.mesh = rm
	rim.position = Vector3(0.0, 0.002, -0.052)
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = COL_SOLE_RIM
	rmat.emission_enabled = true
	rmat.emission = COL_SOLE_RIM
	rmat.emission_energy_multiplier = 0.70
	rmat.roughness = 0.30
	rim.material_override = rmat
	pad.add_child(rim)
	return pad


func _build_height_ruler() -> void:
	_ruler_root = Node3D.new()
	_ruler_root.name = "HeightRulerTicks"
	_ruler_root.visible = show_height_ruler
	add_child(_ruler_root)

	var post_mi := MeshInstance3D.new()
	var pm := CylinderMesh.new()
	pm.top_radius = 0.004
	pm.bottom_radius = 0.004
	pm.height = character_height_m + 0.05
	post_mi.mesh = pm
	post_mi.position = Vector3(0.48, (character_height_m + 0.05) * 0.5, 0.0)
	var pmat := StandardMaterial3D.new()
	pmat.albedo_color = Color(0.55, 0.62, 0.70)
	post_mi.material_override = pmat
	_ruler_root.add_child(post_mi)

	for spec in [
		{"y": character_height_m, "label": "1.810 m CROWN", "col": Color(0.95, 0.85, 0.35)},
		{"y": eye_height_m, "label": "1.695 m EYE", "col": COL_VISOR},
		{"y": 1.000, "label": "1.000 m", "col": Color(0.75, 0.80, 0.85)},
		{"y": 0.000, "label": "0.000 m SOLE", "col": COL_SOLE_RIM},
	]:
		var y_val: float = spec["y"]
		var col: Color = spec["col"]
		var tick := MeshInstance3D.new()
		var tm := BoxMesh.new()
		tm.size = Vector3(0.18, 0.005, 0.005)
		tick.mesh = tm
		tick.position = Vector3(0.40, y_val, 0.0)
		var tmat := StandardMaterial3D.new()
		tmat.albedo_color = col
		tmat.emission_enabled = true
		tmat.emission = col
		tmat.emission_energy_multiplier = 0.55
		tick.material_override = tmat
		_ruler_root.add_child(tick)

		var lbl := Label3D.new()
		lbl.text = spec["label"]
		lbl.font_size = 24
		lbl.pixel_size = 0.0022
		lbl.modulate = col
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.position = Vector3(0.64, y_val + 0.015, 0.0)
		_ruler_root.add_child(lbl)


func _update_visual_poses() -> void:
	if _skeleton == null or _rod_mm == null or _joint_mm == null:
		return
	var skel_to_local := global_transform.affine_inverse() * _skeleton.global_transform
	var poses: Array[Transform3D] = []
	var bcount := _skeleton.get_bone_count()
	poses.resize(bcount)
	for i in range(bcount):
		poses[i] = skel_to_local * _skeleton.get_bone_global_pose(i)

	var rmm := _rod_mm.multimesh
	for si in range(_bone_segments.size()):
		var seg := _bone_segments[si]
		var p0 := poses[int(seg["parent_idx"])].origin
		var p1 := poses[int(seg["child_idx"])].origin
		var diff := p1 - p0
		var length := diff.length()
		if length < 0.001:
			rmm.set_instance_transform(si, Transform3D(Basis.from_scale(Vector3(0.0001, 0.0001, 0.0001)), p0))
			continue
		var up_axis := diff / length
		var ref := Vector3.FORWARD if absf(up_axis.dot(Vector3.FORWARD)) < 0.92 else Vector3.RIGHT
		var x_axis := up_axis.cross(ref).normalized()
		var z_axis := x_axis.cross(up_axis).normalized()
		var rad: float = seg["radius"]
		var basis := Basis(x_axis * rad, up_axis * length, z_axis * rad)
		rmm.set_instance_transform(si, Transform3D(basis, (p0 + p1) * 0.5))

	var jmm := _joint_mm.multimesh
	for ji in range(_joint_indices.size()):
		var jinfo := _joint_indices[ji]
		var r: float = jinfo["radius"]
		var pos := poses[int(jinfo["idx"])].origin
		jmm.set_instance_transform(ji, Transform3D(Basis.from_scale(Vector3(r, r, r)), pos))

	if _head_visor != null and _idx_head >= 0:
		_head_visor.transform = poses[_idx_head]

	if _sole_pad_l != null and _idx_foot_l >= 0:
		var fl := poses[_idx_foot_l]
		_sole_pad_l.transform = Transform3D(fl.basis, fl.origin + fl.basis * Vector3(0.0, -_foot_rest_y_l, 0.0))
	if _sole_pad_r != null and _idx_foot_r >= 0:
		var fr := poses[_idx_foot_r]
		_sole_pad_r.transform = Transform3D(fr.basis, fr.origin + fr.basis * Vector3(0.0, -_foot_rest_y_r, 0.0))


func _is_clip_looping(clip_name: String) -> bool:
	if _loop_map.has(clip_name):
		return bool(_loop_map[clip_name])
	var low := clip_name.to_lower()
	for k in ["start", "stop", "nod", "to_sit", "to_stand", "open", "close", "reach", "valve", "wave"]:
		if low.find(k) >= 0:
			return false
	return true


func _resolve_animation_name(state_name: String) -> String:
	if _anim_player == null:
		return ""
	if _anim_player.has_animation(state_name):
		return state_name
	for anim_name in _anim_player.get_animation_list():
		if anim_name == state_name or anim_name.ends_with("/" + state_name):
			return anim_name
	return ""


func _resolve_look_target_world_pos() -> Vector3:
	if _explicit_look_target != null and is_instance_valid(_explicit_look_target):
		return _explicit_look_target.global_position
	var vp := get_viewport()
	if vp != null:
		var cam := vp.get_camera_3d()
		if cam != null and is_instance_valid(cam):
			return cam.global_position
	return Vector3.INF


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
