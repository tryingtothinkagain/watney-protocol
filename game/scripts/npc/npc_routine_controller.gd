extends Node
## Modular, data-driven NPC routine step runner.
## Supports sleep/timed holds, wake transitions, physics waypoint locomotion
## with smooth turning, door wait/pass-through, privacy stall close, and fixture FX.

signal step_started(step_index: int, step: Dictionary)
signal step_completed(step_index: int, step: Dictionary)
signal routine_completed
signal door_triggered(door_node: Node3D, action: String)

## Optional multiplier for timed hold steps (sleep/wake/interact) used by automated tests.
## Movement always runs at physical speed so collision & Area3D triggers remain faithful.
@export var hold_time_scale: float = 1.0
@export var default_turn_speed: float = 5.5

var _npc: CharacterBody3D = null
var _steps: Array[Dictionary] = []
var _step_index: int = -1
var _step_elapsed: float = 0.0
var _active: bool = false
var _completed: bool = false

# Wake interpolation state
var _wake_start_pos: Vector3 = Vector3.ZERO
var _wake_start_yaw: float = 0.0
var _wake_start_vis_xf: Transform3D = Transform3D.IDENTITY
var _wake_stood_up: bool = false

# Move / interact state
var _wp_index: int = 0
var _waiting_for_door: bool = false
var _door_wait_timer: float = 0.0
var _stall_timer: float = 0.0
var _stall_anchor: Vector3 = Vector3.ZERO
var _stall_nudge_sign: float = 1.0
var _triggered_doors_this_step: Dictionary = {}
var _mid_outfit_applied: bool = false
var _mid_fx_applied: bool = false
var _active_door_node: Node3D = null
var _move_speed_current: float = 0.0

# Registered fixture FX nodes (fx_id -> Node)
var _fx_registry: Dictionary = {}

# Observability log for tests
var state_history: Array[String] = []
var waypoint_arrivals: Array[Vector3] = []
var door_events: Array[Dictionary] = []
var stall_recovery_count: int = 0
var door_timeout_count: int = 0

func _ready() -> void:
	_npc = get_parent() as CharacterBody3D

func register_fx(fx_id: String, node: Node) -> void:
	_fx_registry[fx_id] = node

func set_fx_active(fx_id: String, active: bool) -> void:
	if fx_id.is_empty() or not _fx_registry.has(fx_id):
		return
	var node: Node = _fx_registry[fx_id]
	if node == null or not is_instance_valid(node):
		return
	if node.has_method("set_active"):
		node.call("set_active", active)
	elif "emitting" in node:
		node.set("emitting", active)
	elif node is Node3D:
		(node as Node3D).visible = active

func set_routine(steps: Array[Dictionary], auto_start: bool = true) -> void:
	_steps.clear()
	for s in steps:
		_steps.append(s.duplicate(true))
	if auto_start:
		restart()

func restart() -> void:
	if _npc == null:
		_npc = get_parent() as CharacterBody3D
	_deactivate_all_fx()
	_reset_all_doors()
	state_history.clear()
	waypoint_arrivals.clear()
	door_events.clear()
	stall_recovery_count = 0
	door_timeout_count = 0
	_step_index = -1
	_step_elapsed = 0.0
	_completed = false
	_active = not _steps.is_empty()
	if _active:
		_advance_step()

func stop() -> void:
	_active = false
	_deactivate_all_fx()
	if _npc != null:
		_npc.velocity = Vector3.ZERO
		if _npc.has_method("set_move_speed"):
			_npc.call("set_move_speed", 0.0)

func is_completed() -> bool:
	return _completed

func get_current_step() -> Dictionary:
	if _step_index >= 0 and _step_index < _steps.size():
		return _steps[_step_index]
	return {}

func get_status_summary() -> Dictionary:
	var step := get_current_step()
	var dur := float(step.get("duration", 0.0))
	var rem := maxf(dur - _step_elapsed, 0.0) if dur > 0.0 else 0.0
	var st := ""
	var outfit := ""
	if _npc != null:
		if "current_state" in _npc:
			st = str(_npc.get("current_state"))
		if "current_outfit" in _npc:
			outfit = str(_npc.get("current_outfit"))
	return {
		"step_index": _step_index,
		"step_count": _steps.size(),
		"step_type": str(step.get("type", "none")),
		"step_label": str(step.get("label", "Idle")),
		"state_name": st,
		"outfit_id": outfit,
		"elapsed": _step_elapsed,
		"duration": dur,
		"remaining": rem,
		"waiting_for_door": _waiting_for_door,
		"completed": _completed,
		"position": _npc.global_position if _npc != null else Vector3.ZERO,
	}

func _deactivate_all_fx() -> void:
	for fx_id: String in _fx_registry.keys():
		set_fx_active(fx_id, false)

func _reset_all_doors() -> void:
	if not is_inside_tree():
		return
	for d in get_tree().get_nodes_in_group("slide_door"):
		if d != null and is_instance_valid(d) and d.has_method("reset_door"):
			d.call("reset_door")

func _apply_state(state_name: String, blend_time: float = 0.25, backwards: bool = false) -> void:
	if state_name.is_empty() or _npc == null:
		return
	if _npc.has_method("play_state"):
		_npc.call("play_state", state_name, blend_time, backwards)
	if state_history.is_empty() or state_history[-1] != state_name:
		state_history.append(state_name)

func _apply_outfit(outfit_id: String) -> void:
	if outfit_id.is_empty() or _npc == null:
		return
	if _npc.has_method("set_outfit"):
		_npc.call("set_outfit", outfit_id)

func _set_move_speed(speed_mps: float) -> void:
	if _npc != null and _npc.has_method("set_move_speed"):
		_npc.call("set_move_speed", speed_mps)

func _advance_step() -> void:
	if _step_index >= 0 and _step_index < _steps.size():
		var prev := _steps[_step_index]
		_on_exit_step(prev)
		step_completed.emit(_step_index, prev)

	_step_index += 1
	_step_elapsed = 0.0
	_waiting_for_door = false
	_door_wait_timer = 0.0
	_stall_timer = 0.0
	_triggered_doors_this_step.clear()
	_mid_outfit_applied = false
	_mid_fx_applied = false
	_active_door_node = null

	if _step_index >= _steps.size():
		_active = false
		_completed = true
		_set_move_speed(0.0)
		routine_completed.emit()
		return

	var step := _steps[_step_index]
	_on_enter_step(step)
	step_started.emit(_step_index, step)

func _on_enter_step(step: Dictionary) -> void:
	if _npc == null:
		return
	var stype := str(step.get("type", ""))
	_apply_outfit(str(step.get("outfit", step.get("outfit_on_start", ""))))

	match stype:
		"sleep":
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", false)
			if step.has("bed_pos"):
				_npc.global_position = step["bed_pos"] as Vector3
			if step.has("bed_yaw"):
				_npc.rotation = Vector3(0.0, float(step["bed_yaw"]), 0.0)
			var bed_xf := Transform3D.IDENTITY
			if _npc.has_method("get_bed_pose_offset"):
				bed_xf = _npc.call("get_bed_pose_offset") as Transform3D
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", bed_xf)
			_set_move_speed(0.0)
			_apply_state(str(step.get("state", "sleep")), 0.0)
		"wake":
			_wake_start_pos = _npc.global_position
			_wake_start_yaw = _npc.rotation.y
			_wake_start_vis_xf = Transform3D.IDENTITY
			if _npc.get("visual_rig") != null:
				_wake_start_vis_xf = (_npc.get("visual_rig") as Node3D).transform
			_wake_stood_up = false
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", false)
			_set_move_speed(0.0)
			_apply_state(str(step.get("state", "wake_groggy")), 0.30)
		"move":
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", true)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			_wp_index = 0
			_stall_anchor = _npc.global_position
			_stall_timer = 0.0
			_move_speed_current = 0.0
			_apply_state(str(step.get("state", "walk")), 0.25)
		"door_privacy":
			_set_move_speed(0.0)
			var door := _find_nearest_door(step.get("door_pos", _npc.global_position) as Vector3, 1.8)
			if door != null:
				var want_closed := bool(step.get("closed", true))
				if want_closed:
					if door.has_method("set_privacy_closed"):
						door.call("set_privacy_closed", true)
					_record_door_event(door, "privacy_close")
				else:
					if door.has_method("set_privacy_closed"):
						door.call("set_privacy_closed", false)
					if bool(step.get("open_after", true)) and door.has_method("request_open"):
						door.call("request_open", true)
					_record_door_event(door, "privacy_open")
		"door_release":
			var door_r := _find_nearest_door(step.get("door_pos", _npc.global_position) as Vector3, 1.8)
			if door_r != null and door_r.has_method("release_open"):
				door_r.call("release_open")
				_record_door_event(door_r, "release")
		"door_interact":
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", true)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			_npc.velocity.x = 0.0
			_npc.velocity.z = 0.0
			_set_move_speed(0.0)
			var d_node := _find_nearest_door(step.get("door_pos", _npc.global_position) as Vector3, 2.0)
			_active_door_node = d_node
			if d_node != null:
				if d_node.has_method("set_manual_control"):
					d_node.call("set_manual_control", true)
				if d_node.has_method("set_open_fraction_direct"):
					d_node.call("set_open_fraction_direct", float(step.get("start_open", 0.0)))
				var end_o := float(step.get("end_open", 1.0))
				_record_door_event(d_node, "hand_open" if end_o > 0.5 else "hand_close")
			_apply_state(str(step.get("state", "door_open")), 0.18, bool(step.get("reverse_anim", false)))
		"interact":
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", true)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			_npc.velocity.x = 0.0
			_npc.velocity.z = 0.0
			_set_move_speed(0.0)
			_apply_state(str(step.get("state", "idle")), 0.22, bool(step.get("reverse_anim", false)))
			if not step.has("fx_on_at_sec") and not step.has("fx_off_at_sec"):
				set_fx_active(str(step.get("fx_id", "")), true)
		"idle":
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", true)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			_npc.velocity.x = 0.0
			_npc.velocity.z = 0.0
			_set_move_speed(0.0)
			_apply_state(str(step.get("state", "idle")), 0.30)
			_completed = true
			_active = false
			routine_completed.emit()

func _on_exit_step(step: Dictionary) -> void:
	var stype := str(step.get("type", ""))
	if stype == "interact":
		var mid_outfit := str(step.get("outfit_mid", ""))
		if not mid_outfit.is_empty() and not _mid_outfit_applied:
			_apply_outfit(mid_outfit)
			_mid_outfit_applied = true
		var fx_id := str(step.get("fx_id", ""))
		if step.has("fx_on_at_sec") and not _mid_fx_applied:
			set_fx_active(fx_id, true)
			_mid_fx_applied = true
		elif step.has("fx_off_at_sec") and not _mid_fx_applied:
			set_fx_active(fx_id, false)
			_mid_fx_applied = true
		if not bool(step.get("fx_persist_on_exit", false)):
			set_fx_active(fx_id, false)
	elif stype == "door_interact":
		if _active_door_node != null and is_instance_valid(_active_door_node):
			var end_open := float(step.get("end_open", 1.0))
			if _active_door_node.has_method("set_open_fraction_direct"):
				_active_door_node.call("set_open_fraction_direct", end_open)
			if end_open <= 0.05:
				if _active_door_node.has_method("set_privacy_closed"):
					_active_door_node.call("set_privacy_closed", true)
			else:
				if _active_door_node.has_method("request_open"):
					_active_door_node.call("request_open", true)
		_active_door_node = null
	var exit_outfit := str(step.get("outfit_on_exit", ""))
	if not exit_outfit.is_empty():
		_apply_outfit(exit_outfit)

func _physics_process(delta: float) -> void:
	if not _active or _npc == null:
		return
	if _step_index < 0 or _step_index >= _steps.size():
		return

	var step := _steps[_step_index]
	var stype := str(step.get("type", ""))
	var hold_dt := delta * maxf(hold_time_scale, 0.1)

	match stype:
		"sleep":
			_step_elapsed += hold_dt
			if _step_elapsed >= float(step.get("duration", 1.0)):
				_advance_step()
		"wake":
			_process_wake(step, delta, hold_dt)
		"move":
			_step_elapsed += delta
			_process_move(step, delta)
		"door_privacy":
			_step_elapsed += delta
			_process_door_privacy(step)
		"door_release":
			_advance_step()
		"door_interact":
			_step_elapsed += hold_dt
			_apply_gravity_only(delta)
			if step.has("face_yaw") and not is_nan(float(step["face_yaw"])):
				_turn_toward_yaw(float(step["face_yaw"]), default_turn_speed * 1.4, delta)
			var dur_d := maxf(float(step.get("duration", 1.8)), 0.05)
			var u := clampf(_step_elapsed / dur_d, 0.0, 1.0)
			# Sync physical door travel directly to Tessa's hand grab-and-slide phase [0.32..0.72]
			var slide_u := clampf((u - 0.32) / 0.40, 0.0, 1.0)
			var smooth_s := slide_u * slide_u * (3.0 - 2.0 * slide_u)
			if _active_door_node != null and is_instance_valid(_active_door_node) and _active_door_node.has_method("set_open_fraction_direct"):
				var start_o := float(step.get("start_open", 0.0))
				var end_o := float(step.get("end_open", 1.0))
				_active_door_node.call("set_open_fraction_direct", lerpf(start_o, end_o, smooth_s))
			if _step_elapsed >= dur_d:
				_advance_step()
		"interact":
			_step_elapsed += hold_dt
			_apply_gravity_only(delta)
			if step.has("face_yaw") and not is_nan(float(step["face_yaw"])):
				_turn_toward_yaw(float(step["face_yaw"]), default_turn_speed, delta)
			if not _mid_outfit_applied and step.has("outfit_mid") and _step_elapsed >= float(step.get("outfit_at_sec", 0.0)):
				_apply_outfit(str(step["outfit_mid"]))
				_mid_outfit_applied = true
			if not _mid_fx_applied and step.has("fx_on_at_sec") and _step_elapsed >= float(step["fx_on_at_sec"]):
				set_fx_active(str(step.get("fx_id", "")), true)
				_mid_fx_applied = true
			elif not _mid_fx_applied and step.has("fx_off_at_sec") and _step_elapsed >= float(step["fx_off_at_sec"]):
				set_fx_active(str(step.get("fx_id", "")), false)
				_mid_fx_applied = true
			if _step_elapsed >= float(step.get("duration", 1.0)):
				_advance_step()
		"idle":
			_apply_gravity_only(delta)
		_:
			_advance_step()

func _process_wake(step: Dictionary, delta: float, hold_dt: float) -> void:
	_step_elapsed += hold_dt
	var stand_pos: Vector3 = step.get("stand_pos", _wake_start_pos) as Vector3
	var stand_yaw := float(step.get("stand_yaw", _wake_start_yaw))

	if step.has("sit_pos"):
		# Two-phase wake synced with Tessa's wake_groggy animation:
		# 0..stir_sec: stir supine on bed; stir_sec..sit_sec: swing legs out to sit on bed edge;
		# sit_sec..stand_start_sec: sit rubbing eyes; stand_start_sec..stand_end_sec: stand beside bed.
		var sit_pos: Vector3 = step["sit_pos"] as Vector3
		var sit_yaw := float(step.get("sit_yaw", stand_yaw))
		var stir_sec := float(step.get("stir_sec", 0.65))
		var sit_sec := float(step.get("sit_sec", 2.05))
		var stand_start_sec := float(step.get("stand_start_sec", 3.25))
		var stand_end_sec := float(step.get("stand_end_sec", 4.25))

		if _step_elapsed <= stir_sec:
			_npc.global_position = _wake_start_pos
			_npc.rotation.y = _wake_start_yaw
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", _wake_start_vis_xf)
		elif _step_elapsed <= sit_sec:
			var t1 := clampf((_step_elapsed - stir_sec) / maxf(sit_sec - stir_sec, 0.05), 0.0, 1.0)
			var s1 := t1 * t1 * (3.0 - 2.0 * t1)
			_npc.global_position = _wake_start_pos.lerp(sit_pos, s1)
			_npc.rotation.y = lerp_angle(_wake_start_yaw, sit_yaw, s1)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", _wake_start_vis_xf.interpolate_with(Transform3D.IDENTITY, s1))
		elif _step_elapsed <= stand_start_sec:
			_npc.global_position = sit_pos
			_npc.rotation.y = sit_yaw
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
		elif not _wake_stood_up:
			var t2 := clampf((_step_elapsed - stand_start_sec) / maxf(stand_end_sec - stand_start_sec, 0.05), 0.0, 1.0)
			var s2 := t2 * t2 * (3.0 - 2.0 * t2)
			_npc.global_position = sit_pos.lerp(stand_pos, s2)
			_npc.rotation.y = lerp_angle(sit_yaw, stand_yaw, s2)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			if t2 >= 1.0:
				_wake_stood_up = true
				_npc.global_position = stand_pos
				_npc.rotation.y = stand_yaw
				if _npc.has_method("set_physics_enabled"):
					_npc.call("set_physics_enabled", true)
		else:
			_apply_gravity_only(delta)
			_turn_toward_yaw(stand_yaw, default_turn_speed, delta)
	else:
		var trans_sec := maxf(float(step.get("transition_sec", 1.4)), 0.05)
		if not _wake_stood_up:
			var t := clampf(_step_elapsed / trans_sec, 0.0, 1.0)
			var smooth_t := t * t * (3.0 - 2.0 * t)
			_npc.global_position = _wake_start_pos.lerp(stand_pos, smooth_t)
			_npc.rotation.y = lerp_angle(_wake_start_yaw, stand_yaw, smooth_t)
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", _wake_start_vis_xf.interpolate_with(Transform3D.IDENTITY, smooth_t))
			if t >= 1.0:
				_wake_stood_up = true
				_npc.global_position = stand_pos
				_npc.rotation.y = stand_yaw
				if _npc.has_method("set_visual_local_transform"):
					_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
				if _npc.has_method("set_physics_enabled"):
					_npc.call("set_physics_enabled", true)
		else:
			_apply_gravity_only(delta)
			_turn_toward_yaw(stand_yaw, default_turn_speed, delta)

	if _step_elapsed >= float(step.get("duration", 4.5)):
		if not _wake_stood_up:
			_wake_stood_up = true
			_npc.global_position = stand_pos
			_npc.rotation.y = stand_yaw
			if _npc.has_method("set_visual_local_transform"):
				_npc.call("set_visual_local_transform", Transform3D.IDENTITY)
			if _npc.has_method("set_physics_enabled"):
				_npc.call("set_physics_enabled", true)
		_advance_step()

func _process_move(step: Dictionary, delta: float) -> void:
	var wps: Array = step.get("waypoints", [])
	if _wp_index >= wps.size():
		if step.has("final_yaw") and not is_nan(float(step["final_yaw"])):
			var target_yaw := float(step["final_yaw"])
			_turn_toward_yaw(target_yaw, float(step.get("turn_speed", default_turn_speed)), delta)
			_apply_gravity_only(delta)
			_set_move_speed(0.0)
			if absf(angle_difference(_npc.rotation.y, target_yaw)) < 0.06:
				_npc.rotation.y = target_yaw
				_advance_step()
		else:
			_advance_step()
		return

	var wp: Vector3 = wps[_wp_index] as Vector3
	var pos := _npc.global_position
	var to_wp := Vector3(wp.x - pos.x, 0.0, wp.z - pos.z)
	var dist := to_wp.length()
	var arrive_dist := float(step.get("arrive_dist", 0.14))

	if dist <= arrive_dist:
		waypoint_arrivals.append(wp)
		_wp_index += 1
		_stall_timer = 0.0
		_stall_anchor = _npc.global_position
		if _wp_index >= wps.size():
			_npc.velocity.x = 0.0
			_npc.velocity.z = 0.0
			_set_move_speed(0.0)
			if not step.has("final_yaw") or is_nan(float(step["final_yaw"])):
				_advance_step()
		return

	var dir := to_wp / dist
	var target_yaw := atan2(-dir.x, -dir.z)
	var turn_spd := float(step.get("turn_speed", default_turn_speed))
	_turn_toward_yaw(target_yaw, turn_spd, delta)

	# Door check along travel direction
	var blocking_door := _find_blocking_door_ahead(pos, dir, dist)
	if blocking_door != null:
		_waiting_for_door = true
		_door_wait_timer += delta
		var did := blocking_door.get_instance_id()
		if not _triggered_doors_this_step.has(did):
			_triggered_doors_this_step[did] = true
			_record_door_event(blocking_door, "approach_open")
		if blocking_door.has_method("is_privacy_locked") and not bool(blocking_door.call("is_privacy_locked")):
			if blocking_door.has_method("request_open"):
				blocking_door.call("request_open", false)
		if _door_wait_timer < 2.5:
			_move_speed_current = move_toward(_move_speed_current, 0.0, 4.5 * delta)
			_apply_gravity_only(delta)
			_set_move_speed(0.0)
			return
		door_timeout_count += 1
	else:
		_waiting_for_door = false
		_door_wait_timer = 0.0

	# Move toward waypoint with obstacle stall recovery
	var speed := float(step.get("speed", 1.0))
	var move_dir := dir

	var moved_since_anchor := Vector2(pos.x - _stall_anchor.x, pos.z - _stall_anchor.z).length()
	if moved_since_anchor > 0.08:
		_stall_anchor = pos
		_stall_timer = 0.0
	else:
		_stall_timer += delta
		if _stall_timer > 0.75:
			stall_recovery_count += 1
			# Gentle lateral slide to clear jamb/corner edges
			var perp := Vector3(-dir.z, 0.0, dir.x) * _stall_nudge_sign
			move_dir = (dir * 0.65 + perp * 0.75).normalized()
		if _stall_timer > 1.8:
			_stall_nudge_sign *= -1.0
			_stall_timer = 0.5

	var grav := float(ProjectSettings.get_setting("physics/3d/default_gravity", 3.71))
	if not _npc.is_on_floor():
		_npc.velocity.y -= grav * delta
	elif _npc.velocity.y < 0.0:
		_npc.velocity.y = 0.0

	# Smooth walk-start acceleration and gentle approach deceleration on final waypoint
	var target_speed := speed
	if _wp_index == wps.size() - 1 and dist < 0.45:
		target_speed = maxf(0.32, speed * (dist / 0.45))
	var desired_speed := minf(target_speed, maxf(dist / maxf(delta, 0.016), 0.25))
	var ramp_rate := 3.2 if desired_speed >= _move_speed_current else 4.5
	_move_speed_current = move_toward(_move_speed_current, desired_speed, ramp_rate * delta)

	_npc.velocity.x = move_dir.x * _move_speed_current
	_npc.velocity.z = move_dir.z * _move_speed_current
	_npc.move_and_slide()

	var real_horiz := Vector2(_npc.velocity.x, _npc.velocity.z).length()
	_set_move_speed(real_horiz)

func _process_door_privacy(step: Dictionary) -> void:
	var wait_settled := bool(step.get("wait_settled", true))
	var timeout := float(step.get("timeout", 2.0))
	if not wait_settled or _step_elapsed >= timeout:
		_advance_step()
		return
	var door := _find_nearest_door(step.get("door_pos", _npc.global_position) as Vector3, 1.8)
	if door == null:
		_advance_step()
		return
	var want_closed := bool(step.get("closed", true))
	if want_closed:
		if door.has_method("is_closed") and bool(door.call("is_closed", 0.08)):
			_advance_step()
	else:
		if door.has_method("is_open") and bool(door.call("is_open", 0.80)):
			_advance_step()

func _apply_gravity_only(delta: float) -> void:
	var grav := float(ProjectSettings.get_setting("physics/3d/default_gravity", 3.71))
	if not _npc.is_on_floor():
		_npc.velocity.y -= grav * delta
	elif _npc.velocity.y < 0.0:
		_npc.velocity.y = 0.0
	_npc.velocity.x = 0.0
	_npc.velocity.z = 0.0
	_npc.move_and_slide()

func _turn_toward_yaw(target_yaw: float, turn_speed: float, delta: float) -> void:
	var diff := angle_difference(_npc.rotation.y, target_yaw)
	var max_step := turn_speed * delta
	if absf(diff) <= max_step:
		_npc.rotation.y = target_yaw
	else:
		_npc.rotation.y += signf(diff) * max_step

func _find_nearest_door(pos: Vector3, max_dist: float) -> Node3D:
	if not is_inside_tree():
		return null
	var best: Node3D = null
	var best_d := max_dist
	for n in get_tree().get_nodes_in_group("slide_door"):
		if n is Node3D and is_instance_valid(n):
			var d3 := n as Node3D
			var d_xz := Vector2(d3.global_position.x - pos.x, d3.global_position.z - pos.z).length()
			if d_xz < best_d:
				best_d = d_xz
				best = d3
	return best

func _find_blocking_door_ahead(pos: Vector3, dir: Vector3, wp_dist: float) -> Node3D:
	if not is_inside_tree():
		return null
	for n in get_tree().get_nodes_in_group("slide_door"):
		if not (n is Node3D) or not is_instance_valid(n):
			continue
		var d3 := n as Node3D
		var to_d := Vector3(d3.global_position.x - pos.x, 0.0, d3.global_position.z - pos.z)
		var d_xz := to_d.length()
		if d_xz < 0.15 or d_xz > 1.05:
			continue
		if d_xz > wp_dist + 0.40:
			continue
		var dot := (to_d / d_xz).dot(dir)
		if dot < 0.45:
			continue
		if d3.has_method("is_manual_npc_open") and bool(d3.call("is_manual_npc_open")):
			continue
		if d3.has_method("is_open") and not bool(d3.call("is_open", 0.78)):
			return d3
	return null

func _record_door_event(door: Node3D, action: String) -> void:
	door_events.append({
		"door_name": door.name,
		"door_pos": door.global_position,
		"action": action,
		"step_index": _step_index,
	})
	door_triggered.emit(door, action)
