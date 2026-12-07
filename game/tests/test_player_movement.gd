extends SceneTree
## Verifies WalkPlayer first-person movement acceleration, deceleration,
## sprint ramp-up, direction-change responsiveness, air control, modal lock,
## and stair traversal compatibility.

var _failures := 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _horiz_speed(body: CharacterBody3D) -> float:
	return Vector2(body.velocity.x, body.velocity.z).length()


func _settle_on_floor(player: CharacterBody3D, pos: Vector3) -> void:
	player.global_position = pos
	player.velocity = Vector3.ZERO
	player.set("_crouching", false)
	player.call("_apply_crouch")
	for _i in range(25):
		player.call("step_movement", Vector3.ZERO, false, false, 1.0 / 60.0)
		await physics_frame
		if player.is_on_floor():
			break
	player.velocity = Vector3.ZERO


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	var player := scene.get_node("WalkPlayer") as CharacterBody3D
	_assert(player != null, "Loaded WalkPlayer from main.tscn")
	if player == null:
		quit(1)
		return

	# Disable automatic physics ticking so every 60 Hz step is deterministic
	player.set_physics_process(false)
	player.set_process(false)
	player.set_process_input(false)
	player.set_process_unhandled_input(false)

	var dt := 1.0 / 60.0
	var walk_speed: float = float(player.get("walk_speed"))
	var sprint_mult: float = float(player.get("sprint_mult"))
	var sprint_speed: float = walk_speed * sprint_mult
	var ground_accel: float = float(player.get("ground_accel"))
	var ground_decel: float = float(player.get("ground_decel"))
	var ground_turn_accel: float = float(player.get("ground_turn_accel"))
	var air_accel: float = float(player.get("air_accel"))

	print(
		"Movement exports: walk=%.2f sprint=%.2f ground_accel=%.1f ground_decel=%.1f turn_accel=%.1f air_accel=%.1f"
		% [walk_speed, sprint_speed, ground_accel, ground_decel, ground_turn_accel, air_accel]
	)
	_assert(ground_accel > 0.0 and ground_decel > ground_accel, "ground_decel (%.1f) is snappier than ground_accel (%.1f)" % [ground_decel, ground_accel])
	_assert(ground_turn_accel >= ground_decel, "ground_turn_accel (%.1f) >= ground_decel (%.1f) for crisp direction changes" % [ground_turn_accel, ground_decel])
	_assert(air_accel > 0.0 and air_accel < ground_accel, "air_accel (%.1f) is gentler than ground_accel (%.1f)" % [air_accel, ground_accel])

	var sd: Dictionary = scene.call("_stair_dims")
	var living_top: float = float(sd.living_top)
	var basement_top: float = float(sd.basement_top)
	var stair_z: float = float(sd.z)

	# Open H2 basement central spine
	var start_pos := Vector3(-4.0, basement_top + 0.02, 0.0)
	var wish_east := Vector3(1.0, 0.0, 0.0)
	var wish_west := Vector3(-1.0, 0.0, 0.0)

	print("[Test 1] Walk ramp-up from standstill...")
	await _settle_on_floor(player, start_pos)
	_assert(player.is_on_floor(), "WalkPlayer settled cleanly on H2 basement floor (y=%.3f)" % player.global_position.y)

	var walk_speeds: Array[float] = []
	var walk_reach_time := -1.0
	var walk_monotonic := true
	var prev_s := 0.0
	for tick in range(1, 31):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
		var s := _horiz_speed(player)
		walk_speeds.append(s)
		if s < prev_s - 0.001:
			walk_monotonic = false
		prev_s = s
		if walk_reach_time < 0.0 and s >= walk_speed - 0.01:
			walk_reach_time = float(tick) * dt
	_assert(
		walk_speeds[0] > 0.05 and walk_speeds[0] < walk_speed * 0.5,
		"First walk tick ramps smoothly (v1=%.3f m/s << %.2f m/s)" % [walk_speeds[0], walk_speed]
	)
	_assert(
		walk_speeds[1] > walk_speeds[0] and walk_speeds[1] < walk_speed,
		"Second walk tick strictly increases below target (v2=%.3f m/s)" % walk_speeds[1]
	)
	_assert(walk_monotonic, "Walk acceleration curve is monotonically non-decreasing")
	_assert(
		walk_reach_time >= 0.15 and walk_reach_time <= 0.30,
		"Reaches full walk speed in expected window (t=%.3f s in [0.15..0.30] s)" % walk_reach_time
	)
	_assert(
		absf(_horiz_speed(player) - walk_speed) < 0.01,
		"Settles at exact walk speed (got %.3f m/s, expected %.3f m/s)" % [_horiz_speed(player), walk_speed]
	)

	print("[Test 2] Sprint ramp-up (walk -> sprint and standstill -> sprint)...")
	var sprint_from_walk_t := -1.0
	var sprint_tick1 := 0.0
	var sprint_monotonic := true
	prev_s = _horiz_speed(player)
	for tick in range(1, 31):
		player.call("step_movement", wish_east, true, false, dt)
		await physics_frame
		var s := _horiz_speed(player)
		if tick == 1:
			sprint_tick1 = s
		if s < prev_s - 0.001:
			sprint_monotonic = false
		prev_s = s
		if sprint_from_walk_t < 0.0 and s >= sprint_speed - 0.01:
			sprint_from_walk_t = float(tick) * dt
	_assert(
		sprint_tick1 > walk_speed + 0.05 and sprint_tick1 < sprint_speed,
		"Walk -> sprint first tick ramps smoothly (v1=%.3f m/s < %.2f m/s)" % [sprint_tick1, sprint_speed]
	)
	_assert(sprint_monotonic, "Walk -> sprint ramp is monotonically non-decreasing")
	_assert(
		sprint_from_walk_t > 0.05 and sprint_from_walk_t <= 0.25,
		"Walk -> sprint reaches target cleanly (t=%.3f s)" % sprint_from_walk_t
	)

	await _settle_on_floor(player, start_pos)
	var rest_sprint_t := -1.0
	var rest_sprint_v1 := 0.0
	for tick in range(1, 45):
		player.call("step_movement", wish_east, true, false, dt)
		await physics_frame
		var s := _horiz_speed(player)
		if tick == 1:
			rest_sprint_v1 = s
		if rest_sprint_t < 0.0 and s >= sprint_speed - 0.01:
			rest_sprint_t = float(tick) * dt
	_assert(
		rest_sprint_v1 > 0.05 and rest_sprint_v1 < sprint_speed * 0.5,
		"Standstill -> sprint first tick ramps smoothly (v1=%.3f m/s)" % rest_sprint_v1
	)
	_assert(
		rest_sprint_t >= 0.20 and rest_sprint_t <= 0.45 and absf(_horiz_speed(player) - sprint_speed) < 0.01,
		"Standstill -> sprint reaches full sprint speed smoothly (t=%.3f s, final=%.3f m/s)" % [rest_sprint_t, _horiz_speed(player)]
	)

	print("[Test 3] Deceleration to rest without residual drift...")
	await _settle_on_floor(player, start_pos)
	for _i in range(20):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	_assert(absf(_horiz_speed(player) - walk_speed) < 0.01, "Reached walk speed before release (%.3f m/s)" % _horiz_speed(player))

	var stop_t := -1.0
	var decel_v1 := 0.0
	var decel_monotonic := true
	prev_s = _horiz_speed(player)
	for tick in range(1, 31):
		player.call("step_movement", Vector3.ZERO, false, false, dt)
		await physics_frame
		var s := _horiz_speed(player)
		if tick == 1:
			decel_v1 = s
		if s > prev_s + 0.001:
			decel_monotonic = false
		prev_s = s
		if stop_t < 0.0 and s <= 0.0001:
			stop_t = float(tick) * dt
	_assert(
		decel_v1 > 0.05 and decel_v1 < walk_speed - 0.1,
		"First decel tick bleeds speed smoothly (v1=%.3f m/s)" % decel_v1
	)
	_assert(decel_monotonic, "Deceleration curve is monotonically non-increasing")
	_assert(
		stop_t >= 0.08 and stop_t <= 0.18,
		"Stops cleanly in crisp decel window (t=%.3f s)" % stop_t
	)

	var pos_at_rest := player.global_position
	for _i in range(10):
		player.call("step_movement", Vector3.ZERO, false, false, dt)
		await physics_frame
	var drift := Vector2(player.global_position.x - pos_at_rest.x, player.global_position.z - pos_at_rest.z).length()
	_assert(
		_horiz_speed(player) == 0.0 and drift < 0.0001,
		"Zero residual velocity or drift after stopping (speed=%.6f, drift=%.6f m)" % [_horiz_speed(player), drift]
	)

	print("[Test 4] Reversal & 90-degree turn responsiveness...")
	await _settle_on_floor(player, start_pos)
	for _i in range(20):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	var vx_before_rev := player.velocity.x
	var zero_cross_t := -1.0
	for tick in range(1, 20):
		player.call("step_movement", wish_west, false, false, dt)
		await physics_frame
		if zero_cross_t < 0.0 and player.velocity.x <= 0.0:
			zero_cross_t = float(tick) * dt
			break
	_assert(
		vx_before_rev > 4.0 and zero_cross_t > 0.0 and zero_cross_t <= 0.12,
		"180-deg reversal brakes crisply without skating (zero-cross t=%.3f s <= 0.12 s)" % zero_cross_t
	)

	# Open H2 living common area for 90-degree lateral cut (clear in +X and -Z)
	var cut_start := Vector3(-2.0, living_top + 0.02, 3.2)
	var wish_north := Vector3(0.0, 0.0, -1.0)
	await _settle_on_floor(player, cut_start)
	for _i in range(20):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	var vx_after_cut := 0.0
	var vz_after_cut := 0.0
	for tick in range(1, 16):
		player.call("step_movement", wish_north, false, false, dt)
		await physics_frame
		if tick == 12:
			vx_after_cut = player.velocity.x
			vz_after_cut = -player.velocity.z
	_assert(
		vx_after_cut < 0.8 and vz_after_cut > 3.5,
		"90-deg lateral cut kills forward drift crisply within 0.20 s (vx=%.2f, forward_v=%.2f)" % [vx_after_cut, vz_after_cut]
	)

	print("[Test 5] Gentler air acceleration when airborne...")
	await _settle_on_floor(player, start_pos)
	player.call("step_movement", Vector3.ZERO, false, true, dt)
	await physics_frame
	player.call("step_movement", Vector3.ZERO, false, false, dt)
	await physics_frame
	_assert(not player.is_on_floor(), "Player is airborne after jump")
	player.call("step_movement", wish_east, false, false, dt)
	await physics_frame
	var air_v1 := _horiz_speed(player)
	_assert(
		air_v1 > 0.02 and air_v1 < walk_speeds[0] * 0.6,
		"Air acceleration tick (%.3f m/s) is noticeably gentler than ground tick (%.3f m/s)" % [air_v1, walk_speeds[0]]
	)

	print("[Test 6] Movement lock (modal open) stops cleanly without sliding...")
	await _settle_on_floor(player, start_pos)
	for _i in range(20):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	var pos_before_modal := player.global_position
	player.call("set_settings_open", true)
	for _i in range(10):
		player.call("_physics_process", dt)
		await physics_frame
	var modal_slide := Vector2(player.global_position.x - pos_before_modal.x, player.global_position.z - pos_before_modal.z).length()
	_assert(
		_horiz_speed(player) == 0.0 and modal_slide < 0.0001,
		"Modal open stops cleanly without sliding (speed=%.4f, slide=%.6f m)" % [_horiz_speed(player), modal_slide]
	)
	player.call("set_settings_open", false)

	print("[Test 7] H2 stair climb with real WalkPlayer accelerated movement...")
	await _settle_on_floor(player, Vector3(1.55, basement_top + 0.02, stair_z))
	var reached_top := false
	var climb_steps := 0
	for step in range(1, 181):
		player.call("step_movement", wish_west, false, false, dt)
		await physics_frame
		if player.global_position.x <= -1.40 and player.global_position.y >= living_top - 0.05:
			reached_top = true
			climb_steps = step
			break
	_assert(
		reached_top,
		"WalkPlayer climbs H2 stairs smoothly with acceleration in %d ticks (%.2f s, end pos=%s)" % [climb_steps, float(climb_steps) * dt, str(player.global_position)]
	)

	if _failures == 0:
		print("PASS: all WalkPlayer movement acceleration, deceleration, air, modal, and stair checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)
