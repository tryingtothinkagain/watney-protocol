extends SceneTree
## Headless end-to-end verification of the H2 NPC Morning Routine in the real main.tscn.
## Run: godot --headless --path game -s res://tests/test_npc_morning_routine.gd

const MAIN_SCENE := preload("res://scenes/main.tscn")

var _failures: Array[String] = []
var _main: Node = null
var _test_node: Node = null
var _npc: CharacterBody3D = null
var _ctrl: Node = null

var _berth1_door: Node3D = null
var _hyg_outer_door: Node3D = null
var _shower_stall_door: Node3D = null

var _berth1_triggered: bool = false
var _hyg_outer_triggered: bool = false
var _shower_stall_triggered: bool = false
var _stall_closed_during_shower: bool = false
var _stall_locked_during_shower: bool = false
var _shower_outfit_unclad_seen: bool = false
var _sleepwear_seen_entering_shower: bool = false
var _shower_wrap_applied_while_closed: bool = false
var _shower_fx_seen_active: bool = false
var _sink_fx_seen_active: bool = false
var _max_y_err: float = 0.0

var _elapsed_wall: float = 0.0
var _phase: int = 0
var _frame_count: int = 0

func _check(cond: bool, msg: String) -> void:
	if not cond:
		_failures.append(msg)
		push_error("FAIL: " + msg)

func _find_door_near(pos: Vector3) -> Node3D:
	var best: Node3D = null
	var best_d := 1.2
	for d in get_nodes_in_group("slide_door"):
		if d is Node3D:
			var d3 := d as Node3D
			var dist := Vector2(d3.global_position.x - pos.x, d3.global_position.z - pos.z).length()
			if dist < best_d:
				best_d = dist
				best = d3
	return best

func _initialize() -> void:
	print("=== Starting H2 NPC Morning Routine Headless Verification ===")
	_main = MAIN_SCENE.instantiate()
	root.add_child(_main)

func _process(delta: float) -> bool:
	_frame_count += 1
	_elapsed_wall += delta

	if _phase == 0:
		# Wait 5 frames so _bake_static_shell() finishes baking H2 walls
		if _frame_count < 5:
			return false
		_setup_test()
		_phase = 1
		return false

	if _phase == 1:
		_observe_frame()
		if _ctrl != null and bool(_ctrl.call("is_completed")):
			_verify_completion()
			_phase = 2
			return false
		if _elapsed_wall > 45.0:
			var st: Dictionary = _ctrl.call("get_status_summary") if _ctrl != null else {}
			_check(false, "Timed out after 45s waiting for routine completion. Status=%s" % [str(st)])
			_finish()
			return true
		return false

	if _phase == 2:
		_verify_restart_and_camera()
		_finish()
		return true

	return false

func _setup_test() -> void:
	_test_node = _main.find_child("NpcMorningTest", true, false)
	_check(_test_node != null, "NpcMorningTest must be mounted by SiteBuilder")
	if _test_node == null:
		_finish()
		return

	_npc = _test_node.get("npc") as CharacterBody3D
	_ctrl = _test_node.get("controller")
	_check(_npc != null, "CrewNPC instance must exist")
	_check(_ctrl != null, "RoutineController instance must exist")
	if _npc == null or _ctrl == null:
		_finish()
		return

	_check(_npc.is_in_group("crew_npc"), "CrewNPC must be in group crew_npc")
	_check(bool(_npc.get("using_real_rig")), "CrewNPC must mount real res://scenes/npc/crew_visual_rig.tscn (not fallback proxy)")
	var vrig: Node = _npc.get("visual_rig")
	_check(vrig != null and vrig.has_method("get_mesh_stats"), "Mounted visual rig must expose get_mesh_stats()")
	if vrig != null and vrig.has_method("get_mesh_stats"):
		var stats: Dictionary = vrig.call("get_mesh_stats")
		print("Mounted Tessa visual rig stats: ", stats)
		_check(int(stats.get("active_tris", 0)) > 0, "Real Tessa rig must have active triangles > 0")
		_check(int(stats.get("bone_count", 0)) > 0, "Real Tessa rig must have skeleton bones > 0")
	_check(_npc.collision_layer == 4, "CrewNPC must be on collision_layer 4")
	_check(_npc.collision_mask == 1, "CrewNPC must use collision_mask 1")
	_check(is_equal_approx(float(_test_node.get("sleep_duration_sec")), 30.0), "Default sleep duration must be 30.0s")

	var init_status: Dictionary = _ctrl.call("get_status_summary")
	_check(str(init_status.get("state_name", "")) == "sleep", "Initial state must be sleep")
	_check(str(init_status.get("outfit_id", "")) == "sleepwear", "Initial outfit must be sleepwear")
	var bed_pos: Vector3 = _test_node.get("B1_BED_POS")
	_check(_npc.global_position.distance_to(bed_pos) < 0.05, "Initial NPC position must match B1_BED_POS")

	# Locate the three H2 doors along Berth 1 -> HYGIENE W -> South Shower
	_berth1_door = _find_door_near(_test_node.get("B1_DOOR_POS"))
	_hyg_outer_door = _find_door_near(_test_node.get("HYG_W_OUTER_DOOR_POS"))
	_shower_stall_door = _find_door_near(_test_node.get("HYG_W_SHOWER_DOOR_POS"))

	_check(_berth1_door != null, "Berth 1 SlideDoor must be found near B1_DOOR_POS")
	_check(_hyg_outer_door != null, "HYGIENE W outer SlideDoor must be found near HYG_W_OUTER_DOOR_POS")
	_check(_shower_stall_door != null, "HYGIENE W shower StallSlideDoor must be found near HYG_W_SHOWER_DOOR_POS")

	if _berth1_door != null:
		_berth1_door.connect("body_triggered", func(b: Node3D) -> void:
			if b == _npc:
				_berth1_triggered = true
		)
	if _hyg_outer_door != null:
		_hyg_outer_door.connect("body_triggered", func(b: Node3D) -> void:
			if b == _npc:
				_hyg_outer_triggered = true
		)
	if _shower_stall_door != null:
		_shower_stall_door.connect("body_triggered", func(b: Node3D) -> void:
			if b == _npc:
				_shower_stall_triggered = true
		)

	_ctrl.connect("step_completed", func(_idx: int, step: Dictionary) -> void:
		var lbl := str(step.get("label", ""))
		if lbl.begins_with("Closing shower stall"):
			if str(_npc.get("current_outfit")) == "sleepwear":
				_sleepwear_seen_entering_shower = true
		elif lbl.begins_with("Wrapping towel"):
			var is_wrap := (str(_npc.get("current_outfit")) == "shower_wrap")
			var still_closed := (_shower_stall_door != null and bool(_shower_stall_door.call("is_closed", 0.10)) and bool(_shower_stall_door.call("is_privacy_locked")))
			if is_wrap and still_closed:
				_shower_wrap_applied_while_closed = true
	)

	# Speed up timed holds (sleep/wake/shower/brush) 25x while keeping physical walking & doors at 1x real physics!
	_ctrl.set("hold_time_scale", 25.0)
	print("Setup OK. Running full H2 morning routine (physical locomotion 1x, timed holds 25x)…")

func _observe_frame() -> void:
	if _ctrl == null or _npc == null:
		return
	var st: Dictionary = _ctrl.call("get_status_summary")
	var state_name := str(st.get("state_name", ""))
	if state_name == "shower":
		var rig_outfit := str(st.get("outfit_id", ""))
		var vrig: Node = _npc.get("visual_rig")
		if vrig != null and vrig.has_method("get_current_outfit"):
			rig_outfit = str(vrig.call("get_current_outfit"))
		if str(st.get("outfit_id", "")) == "shower" and rig_outfit == "shower":
			_shower_outfit_unclad_seen = true
		if _shower_stall_door != null:
			if bool(_shower_stall_door.call("is_closed", 0.10)):
				_stall_closed_during_shower = true
			if bool(_shower_stall_door.call("is_privacy_locked")):
				_stall_locked_during_shower = true
		var sfx := _test_node.find_child("HygieneW_ShowerFX", true, false)
		if sfx != null and bool(sfx.get("is_active")):
			_shower_fx_seen_active = true
	elif state_name == "brush_teeth":
		var kfx := _test_node.find_child("HygieneW_SinkFX", true, false)
		if kfx != null and bool(kfx.get("is_active")):
			_sink_fx_seen_active = true
	if state_name == "walk_groggy" or state_name == "walk":
		var y_err := absf(_npc.global_position.y - 0.19)
		if y_err > _max_y_err:
			_max_y_err = y_err

func _verify_completion() -> void:
	var expected_states: Array[String] = [
		"sleep",
		"wake_groggy",
		"walk_groggy",
		"door_open",
		"walk_groggy",
		"door_close",
		"walk_groggy",
		"undress",
		"shower_valve_on",
		"shower",
		"shower_valve_off",
		"redress_wrap",
		"walk",
		"door_open",
		"walk",
		"brush_teeth",
		"idle",
	]
	var actual_states: Array = _ctrl.get("state_history")
	print("Observed state sequence: ", actual_states)
	_check(actual_states == expected_states, "State sequence mismatch: got %s expected %s" % [str(actual_states), str(expected_states)])

	var arrivals: Array = _ctrl.get("waypoint_arrivals")
	print("Waypoint arrivals count: ", arrivals.size())
	_check(arrivals.size() == 10, "Expected 10 waypoint arrivals, got %d" % arrivals.size())

	var vanity_pos: Vector3 = _test_node.get("WP_VANITY_STAND_POS")
	var dist_vanity := Vector2(_npc.global_position.x - vanity_pos.x, _npc.global_position.z - vanity_pos.z).length()
	print("Final NPC pos: ", _npc.global_position, " (dist to vanity=", snappedf(dist_vanity, 0.001), ", max walk Y err=", snappedf(_max_y_err, 0.001), ")")
	_check(dist_vanity < 0.15, "Final NPC position should be at vanity stand spot (dist=%.3f)" % dist_vanity)
	_check(absf(_npc.global_position.y - 0.19) < 0.05, "Final NPC Y should rest on floor_top 0.19 (got %.3f)" % _npc.global_position.y)
	_check(_max_y_err < 0.08, "NPC Y stayed grounded during walk (max err=%.3f)" % _max_y_err)

	var st: Dictionary = _ctrl.call("get_status_summary")
	_check(str(st.get("state_name", "")) == "idle", "Final state must be idle")
	_check(str(st.get("outfit_id", "")) == "shower_wrap", "Final outfit must be shower_wrap")

	_check(_berth1_triggered, "Berth 1 SlideDoor must be triggered by NPC proximity")
	_check(_hyg_outer_triggered, "HYGIENE W outer SlideDoor must be triggered by NPC proximity")
	_check(_shower_stall_triggered, "HYGIENE W shower StallSlideDoor must be triggered by NPC proximity")
	_check(_stall_closed_during_shower, "Shower StallSlideDoor must close during shower")
	_check(_stall_locked_during_shower, "Shower StallSlideDoor must be privacy-locked during shower")
	_check(_sleepwear_seen_entering_shower, "NPC must enter shower stall in sleepwear before privacy close")
	_check(_shower_outfit_unclad_seen, "NPC must switch to outfit 'shower' (unclad) during shower behind closed door")
	_check(_shower_wrap_applied_while_closed, "NPC must switch to 'shower_wrap' after shower while stall door is still privacy-closed")
	_check(_shower_fx_seen_active, "Shower spray/steam FX must activate during shower")
	_check(_sink_fx_seen_active, "Sink water FX must activate during brush_teeth")

	var sfx := _test_node.find_child("HygieneW_ShowerFX", true, false)
	var kfx := _test_node.find_child("HygieneW_SinkFX", true, false)
	_check(sfx != null and not bool(sfx.get("is_active")), "Shower FX must deactivate after shower")
	_check(kfx != null and not bool(kfx.get("is_active")), "Sink FX must deactivate after brush_teeth")

	if _shower_stall_door != null:
		_check(not bool(_shower_stall_door.call("is_privacy_locked")), "Shower stall privacy lock must be released after exit")

	var stalls := int(_ctrl.get("stall_recovery_count"))
	var timeouts := int(_ctrl.get("door_timeout_count"))
	var events: Array = _ctrl.get("door_events")
	print("Stall recoveries: ", stalls, " | Door timeouts: ", timeouts, " | Door events: ", events.size())
	_check(stalls == 0, "Expected zero stall recoveries on unobstructed path (got %d)" % stalls)
	_check(timeouts == 0, "Expected zero door wait timeouts (got %d)" % timeouts)
	_check(events.size() >= 3, "Expected at least 3 recorded door events, got %d" % events.size())
	_check(absf(float(_npc.call("get_eye_height")) - 1.56) < 0.05, "Eye height contract must be ~1.56 m (got %.3f)" % float(_npc.call("get_eye_height")))
	_check(_npc.call("get_bed_pose_offset") is Transform3D, "get_bed_pose_offset must return Transform3D")

func _verify_restart_and_camera() -> void:
	# Verify F6 watch camera + F7 full restart
	_test_node.call("teleport_camera_to_watch", false)
	_test_node.call("restart_morning_test")
	_test_node.call("teleport_camera_to_watch", true)
	var st: Dictionary = _ctrl.call("get_status_summary")
	var bed_pos: Vector3 = _test_node.get("B1_BED_POS")
	_check(str(st.get("state_name", "")) == "sleep", "After F7 restart, state must be sleep")
	_check(str(st.get("outfit_id", "")) == "sleepwear", "After F7 restart, outfit must be sleepwear")
	_check(_npc.global_position.distance_to(bed_pos) < 0.05, "After F7 restart, NPC must return to B1_BED_POS")

	var player := _main.find_child("WalkPlayer", true, false) as CharacterBody3D
	var cam_berth: Vector3 = _test_node.get("CAM_BERTH1_POS")
	_check(player != null and player.global_position.distance_to(cam_berth) < 0.05, "F6/F7 camera teleport must land at CAM_BERTH1_POS")

func _finish() -> void:
	if _failures.is_empty():
		print("=== PASS: H2 NPC Morning Routine verified end-to-end in %.2fs ===" % _elapsed_wall)
		quit(0)
	else:
		print("=== FAIL: %d assertion(s) failed ===" % _failures.size())
		for f in _failures:
			print("  - ", f)
		quit(1)
