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

	print("[Test 8] Airlock handrail colliders (block walk-through, walkable top, jump-to-roof across H1/H2/H3)...")
	# Verify both West & East handrail StaticBody3D colliders exist on layer 1 across all 3 habs
	for hab_name: String in ["H1", "H2_PLAYER", "H3"]:
		var hab_node := scene.get_node_or_null(hab_name)
		var air_static := hab_node.get_node_or_null("H2_Living/AirlockStatic") if hab_node != null else null
		var col_w := air_static.get_node_or_null("AirlockHandrailCollider_W") as StaticBody3D if air_static != null else null
		var col_e := air_static.get_node_or_null("AirlockHandrailCollider_E") as StaticBody3D if air_static != null else null
		_assert(
			col_w != null and col_e != null and col_w.collision_layer == 1 and col_e.collision_layer == 1,
			"%s has West & East layer-1 AirlockHandrailCollider bodies" % hab_name
		)

	# 8a. Walking into porch & sloped ramp handrails is strictly blocked (cannot pass through)
	var porch_y := living_top # 0.19 m
	var rail_top_y := porch_y + 1.12 # 1.31 m
	await _settle_on_floor(player, Vector3(0.40, porch_y + 0.05, 9.20))
	for _i in range(45):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	_assert(
		player.global_position.x < 0.90,
		"East porch handrail blocks walk-through from porch (stopped at x=%.3f < 0.90)" % player.global_position.x
	)

	await _settle_on_floor(player, Vector3(-0.40, porch_y + 0.05, 9.20))
	for _i in range(45):
		player.call("step_movement", wish_west, false, false, dt)
		await physics_frame
	_assert(
		player.global_position.x > -0.90,
		"West porch handrail blocks walk-through from porch (stopped at x=%.3f > -0.90)" % player.global_position.x
	)

	await _settle_on_floor(player, Vector3(0.40, porch_y + 0.05, 10.45))
	for _i in range(45):
		player.call("step_movement", wish_east, false, false, dt)
		await physics_frame
	_assert(
		player.global_position.x < 0.90,
		"East sloped ramp handrail blocks walk-through from ramp (stopped at x=%.3f < 0.90)" % player.global_position.x
	)

	# 8b. Standing on top of porch & ramp handrails is supported + walkable without sliding off
	for side_x: float in [-1.24, 1.24]:
		await _settle_on_floor(player, Vector3(side_x, rail_top_y + 0.08, 9.55))
		_assert(
			player.is_on_floor() and absf(player.global_position.y - rail_top_y) < 0.03,
			"WalkPlayer stands stably on porch rail at x=%.2f (on_floor=%s, y=%.3f vs %.3f)" % [side_x, str(player.is_on_floor()), player.global_position.y, rail_top_y]
		)
		var stayed_on_rail := true
		for _i in range(15):
			player.call("step_movement", wish_north, false, false, dt)
			await physics_frame
			if not player.is_on_floor() or absf(player.global_position.y - rail_top_y) > 0.05:
				stayed_on_rail = false
				break
		_assert(
			stayed_on_rail and player.global_position.z < 9.10,
			"WalkPlayer walks smoothly along porch top rail at x=%.2f without sliding off (z=%.3f, y=%.3f)" % [side_x, player.global_position.z, player.global_position.y]
		)

	# Sloped ramp rail top is also walkable (supported on floor)
	await _settle_on_floor(player, Vector3(1.24, rail_top_y + 0.05, 10.44))
	_assert(
		player.is_on_floor() and player.global_position.y > 1.14 and player.global_position.y < 1.26,
		"WalkPlayer stands cleanly on sloped ramp rail top (on_floor=%s, y=%.3f)" % [str(player.is_on_floor()), player.global_position.y]
	)

	# 8c. Jumping from porch onto rail succeeds cleanly (steer onto x=1.24 rail top)
	await _settle_on_floor(player, Vector3(0.75, porch_y + 0.05, 9.20))
	var landed_on_rail := false
	for tick in range(1, 105):
		var want_jump := (tick == 1)
		var dx := 1.24 - player.global_position.x
		var dir := Vector3.ZERO
		if dx > 0.08 and player.velocity.x < 1.2:
			dir = wish_east
		elif dx < -0.05 or (dx < 0.20 and player.velocity.x > 0.8):
			dir = wish_west
		player.call("step_movement", dir, false, want_jump, dt)
		await physics_frame
		if tick > 20 and player.is_on_floor() and absf(player.global_position.y - rail_top_y) < 0.05 and absf(player.global_position.x - 1.24) < 0.25:
			landed_on_rail = true
			break
	_assert(
		landed_on_rail,
		"WalkPlayer jumps from porch deck (y=%.2f) onto East handrail top (pos=%s)" % [porch_y, str(player.global_position)]
	)

	# 8d. Jumping from BOTH West & East porch handrails onto the airlock roof succeeds cleanly
	for side_x: float in [-1.24, 1.24]:
		await _settle_on_floor(player, Vector3(side_x, rail_top_y + 0.08, 9.15))
		var landed_airlock_roof := false
		var peak_y := player.global_position.y
		for tick in range(1, 95):
			var want_jump := (tick == 1)
			var dir := wish_north if player.global_position.z > 8.15 else Vector3.ZERO
			player.call("step_movement", dir, false, want_jump, dt)
			await physics_frame
			peak_y = maxf(peak_y, player.global_position.y)
			if tick > 25 and player.is_on_floor() and player.global_position.y >= 2.45 and player.global_position.z <= 8.65:
				landed_airlock_roof = true
				break
		_assert(
			landed_airlock_roof,
			"WalkPlayer jumps from x=%.2f porch handrail onto airlock roof (peak_y=%.3f, end=%s)" % [side_x, peak_y, str(player.global_position)]
		)

	# 8e. From airlock roof, WalkPlayer hops cleanly onto main H2 vaulted roof
	await _settle_on_floor(player, Vector3(0.0, 2.75, 6.45))
	var landed_hab_roof := false
	for tick in range(1, 80):
		var want_jump := (tick == 1)
		var dir := wish_north if player.global_position.z > 5.30 else Vector3.ZERO
		player.call("step_movement", dir, false, want_jump, dt)
		await physics_frame
		if tick > 20 and player.is_on_floor() and player.global_position.y >= 2.88 and player.global_position.z <= 5.65:
			landed_hab_roof = true
			break
	_assert(
		landed_hab_roof,
		"WalkPlayer hops from airlock roof onto main H2 hab roof (end=%s)" % str(player.global_position)
	)

	print("[Test 9] Hyperspeed 5x toggle ('=' / KEY_EQUAL), HUD badge, grounded 5x travel distance & modal guard...")
	_assert(not bool(player.call("is_hyperspeed_enabled")), "Hyperspeed starts OFF by default")
	var hs_badge := player.get("_hyperspeed_badge") as Control
	_assert(hs_badge != null and not hs_badge.visible, "Hyperspeed HUD badge exists and starts hidden")

	# 9a. Simulate real KEY_EQUAL ('=') press via _unhandled_input
	var eq_ev := InputEventKey.new()
	eq_ev.keycode = KEY_EQUAL
	eq_ev.pressed = true
	eq_ev.echo = false
	player.call("_unhandled_input", eq_ev)
	_assert(bool(player.call("is_hyperspeed_enabled")), "KEY_EQUAL ('=') toggles hyperspeed ON")
	_assert(hs_badge != null and hs_badge.visible, "Hyperspeed HUD badge becomes visible when ON")
	_assert(player.floor_snap_length >= 1.0, "Hyperspeed increases floor_snap_length for smooth slope traversal (%.2f m)" % player.floor_snap_length)

	# KEY_EQUAL must be ignored while settings modal is open
	player.call("set_settings_open", true)
	player.call("_unhandled_input", eq_ev)
	_assert(bool(player.call("is_hyperspeed_enabled")), "KEY_EQUAL is ignored while settings modal is open")
	player.call("set_settings_open", false)

	# Second KEY_EQUAL press toggles hyperspeed back OFF
	player.call("_unhandled_input", eq_ev)
	_assert(not bool(player.call("is_hyperspeed_enabled")), "Second KEY_EQUAL ('=') toggles hyperspeed OFF")
	_assert(hs_badge != null and not hs_badge.visible, "Hyperspeed HUD badge hides cleanly when OFF")
	_assert(absf(player.floor_snap_length - 0.35) < 0.01, "floor_snap_length restores to 0.35 m when OFF")

	# 9b. Compare 1.0 s (60 ticks) horizontal distance on open Martian exterior ground: Normal vs 5x Hyperspeed
	var open_pad_start := Vector3(0.0, 0.08, 30.0)
	var wish_south_pad := Vector3(0.0, 0.0, 1.0) # +Z open plains north of H2 pad
	await _settle_on_floor(player, open_pad_start)
	_assert(player.is_on_floor(), "WalkPlayer settled cleanly on open Martian exterior ground (y=%.3f)" % player.global_position.y)

	var p0_norm := player.global_position
	var norm_all_grounded := true
	for _i in range(60):
		player.call("step_movement", wish_south_pad, false, false, dt)
		await physics_frame
		if not player.is_on_floor():
			norm_all_grounded = false
	var norm_speed_end := _horiz_speed(player)
	var norm_dist := Vector2(player.global_position.x - p0_norm.x, player.global_position.z - p0_norm.z).length()

	# Now enable 5x hyperspeed via toggle_hyperspeed() and run the exact same 1.0 s walk
	player.call("toggle_hyperspeed", false)
	_assert(bool(player.call("is_hyperspeed_enabled")), "toggle_hyperspeed() enables hyperspeed")
	await _settle_on_floor(player, open_pad_start)
	var p0_hs := player.global_position
	var hs_all_grounded := true
	for _i in range(60):
		player.call("step_movement", wish_south_pad, false, false, dt)
		await physics_frame
		if not player.is_on_floor():
			hs_all_grounded = false
	var hs_speed_end := _horiz_speed(player)
	var hs_dist := Vector2(player.global_position.x - p0_hs.x, player.global_position.z - p0_hs.z).length()
	var dist_ratio := hs_dist / maxf(0.001, norm_dist)

	_assert(norm_all_grounded and hs_all_grounded, "Player stays grounded throughout both normal and 5x hyperspeed walks")
	_assert(
		absf(hs_speed_end - walk_speed * 5.0) < 0.05,
		"Hyperspeed walk settles at 5x walk speed (%.2f m/s vs %.2f m/s normal)" % [hs_speed_end, norm_speed_end]
	)
	_assert(
		dist_ratio >= 4.85 and dist_ratio <= 5.15,
		"Hyperspeed 1.0 s walk distance is ~5.0x normal (%.2f m vs %.2f m, ratio=%.3fx)" % [hs_dist, norm_dist, dist_ratio]
	)

	# Verify hyperspeed sprint reaches 5x sprint speed
	for _i in range(30):
		player.call("step_movement", wish_south_pad, true, false, dt)
		await physics_frame
	var hs_sprint_end := _horiz_speed(player)
	_assert(
		absf(hs_sprint_end - sprint_speed * 5.0) < 0.05,
		"Hyperspeed sprint reaches 5x sprint speed (%.2f m/s vs %.2f m/s normal)" % [hs_sprint_end, sprint_speed]
	)
	player.call("set_hyperspeed", false, false)

	print("[Test 10] Standing 6'0\" player stature (1.83 m / 1.72 m eye height) & dim Fresnel hover outline shader...")
	player.set("_crouching", false)
	player.call("_apply_crouch")
	var col_shape := player.get_node_or_null("CollisionShape3D") as CollisionShape3D
	var cap_shape := col_shape.shape as CapsuleShape3D if col_shape != null else null
	var pivot_node := player.get_node_or_null("Pivot") as Node3D
	_assert(
		cap_shape != null and absf(cap_shape.height - 1.83) < 0.005,
		"Standing capsule height is 1.83 m / 6'0\" (got %.3f m)" % (cap_shape.height if cap_shape != null else -1.0)
	)
	_assert(
		col_shape != null and absf(col_shape.position.y - 0.915) < 0.005,
		"Standing capsule center y is 0.915 m (got %.3f m)" % (col_shape.position.y if col_shape != null else -1.0)
	)
	_assert(
		pivot_node != null and absf(pivot_node.position.y - 1.72) < 0.005,
		"Standing camera eye height Pivot.y is 1.72 m (got %.3f m)" % (pivot_node.position.y if pivot_node != null else -1.0)
	)
	var hover_mat: Variant = player.get("_hover_glow_mat")
	var is_outline_shader := false
	var shader_path := ""
	if hover_mat is ShaderMaterial and (hover_mat as ShaderMaterial).shader != null:
		shader_path = String((hover_mat as ShaderMaterial).shader.resource_path)
		is_outline_shader = shader_path.ends_with("hover_outline.gdshader")
	_assert(
		is_outline_shader,
		"Hover highlight uses ShaderMaterial with hover_outline.gdshader (got '%s')" % shader_path
	)

	if _failures == 0:
		print("PASS: all WalkPlayer movement acceleration, deceleration, air, modal, stair, airlock handrail/roof, hyperspeed 5x, 6'0\" stature, and hover outline checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)
