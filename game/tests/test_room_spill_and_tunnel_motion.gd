extends SceneTree
## Verifies across H1, H2, H3, Tunnel_H1_H2, and Tunnel_H2_H3:
## 1. Doorway ambient light spill for enclosed small rooms (0 closed, proportional half-open,
##    ~50% fully open, tracks neighbor switches + Mars daylight for airlock, clamped for multi-door).
## 2. Underground tunnel fractional ambient light spill from adjacent H1/H2/H3 basement spines
##    (bounded probe, 0 closed/dark, proportional & ~50% open, clamped when both ends open).
## 3. Switchless motion-activated underground tunnels (zero manual switches, default OFF,
##    no false trigger in basement spine/threshold, immediate doorframe activation + snappy ~0.20s ramp,
##    own motion ambient contribution without bleed, smooth auto-off after empty).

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


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	var player := scene.get_node("WalkPlayer") as CharacterBody3D
	if player != null:
		player.set_physics_process(false)
		player.set_process(false)
		player.set_process_input(false)
		player.set_process_unhandled_input(false)
		# Park player well away from all doors and tunnels initially
		player.global_position = Vector3(0.0, 20.0, 0.0)
	for _i in range(4):
		await physics_frame

	_test_doorway_ambient_spill(scene)
	_test_tunnel_ambient_spill(scene)
	await _test_tunnel_motion_lights(scene, player)

	if _failures == 0:
		print("PASS: all doorway ambient spill and tunnel motion light checks succeeded across H1/H2/H3.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)


func _test_doorway_ambient_spill(sb: Node) -> void:
	print("[Test 1] Doorway ambient light spill for enclosed small rooms across H1, H2, H3...")
	var hab_names := ["H1", "H2_PLAYER", "H3"]
	var small_ids := [
		"berth1", "berth2", "berth3", "berth4",
		"hygiene_w", "hygiene_e", "hall_w", "hall_e", "airlock",
		"lab_a", "lab_b", "lab_c", "player_lab", "storm_haven", "medical",
	]
	var large_ids := ["common", "basement_spine", "basement_storage"]

	for hab: String in hab_names:
		for zid: String in large_ids:
			var z: Dictionary = sb.call("get_ambient_zone", hab, zid)
			_assert(not z.is_empty() and not bool(z.get("is_small_room", true)), "%s.%s registered as large non-small-room zone" % [hab, zid])
		for zid: String in small_ids:
			var z: Dictionary = sb.call("get_ambient_zone", hab, zid)
			_assert(not z.is_empty() and bool(z.get("is_small_room", false)), "%s.%s registered as enclosed small room" % [hab, zid])

		# Test representative small rooms (living + basement, including BOTH doors of unified B-03+B-04 Executive Suite & N-01)
		for pair: Array in [
			["berth1", "hall_w"],
			["hygiene_w", "hall_w"],
			["lab_a", "basement_spine"],
			["lab_c", "basement_spine"],
			["player_lab", "basement_spine"],
			["medical", "basement_spine"],
			["storm_haven", "basement_spine"],
		]:
			var room_id: String = pair[0]
			var nbr_id: String = pair[1]
			var z_room: Dictionary = sb.call("get_ambient_zone", hab, room_id)
			var z_nbr: Dictionary = sb.call("get_ambient_zone", hab, nbr_id)
			var link: Dictionary = z_room["spill_links"][0]
			var door: Node = link["door"] as Node
			var rp: ReflectionProbe = z_room["probes"][0] as ReflectionProbe

			# Turn room's own lights OFF, ensure door is closed
			_set_zone_lights(z_room, false)
			door.call("set_openness", 0.0)
			sb.call("_update_ambient_zones")
			var nbr_e: float = float(z_nbr["effective_energy"])
			_assert(nbr_e > 0.15, "%s.%s neighbor has active ambient (%.3f)" % [hab, nbr_id, nbr_e])
			_assert(
				is_equal_approx(rp.ambient_color_energy, 0.0),
				"%s.%s gets 0.0 spill with door closed (got %.4f)" % [hab, room_id, rp.ambient_color_energy]
			)

			# Half-open (0.5) -> proportional (~25% of neighbor)
			door.call("set_openness", 0.5)
			var expected_half := nbr_e * 0.50 * 0.5
			_assert(
				absf(rp.ambient_color_energy - expected_half) < 0.002,
				"%s.%s half-open door gets proportional spill (expected %.4f, got %.4f)" % [hab, room_id, expected_half, rp.ambient_color_energy]
			)

			# Fully open (1.0) -> ~50% of neighbor ambient
			door.call("set_openness", 1.0)
			var expected_full := nbr_e * 0.50
			_assert(
				absf(rp.ambient_color_energy - expected_full) < 0.002,
				"%s.%s fully-open door gets 50%% neighbor spill (expected %.4f, got %.4f)" % [hab, room_id, expected_full, rp.ambient_color_energy]
			)

			# Turn neighbor lights OFF (and common if hall_w) -> spill drops smoothly to 0
			var z_common: Dictionary = sb.call("get_ambient_zone", hab, "common")
			_set_zone_lights(z_nbr, false)
			if nbr_id == "hall_w":
				_set_zone_lights(z_common, false)
			sb.call("_update_ambient_zones")
			_assert(
				is_equal_approx(rp.ambient_color_energy, 0.0),
				"%s.%s spill drops to 0.0 when neighbor goes dark (got %.4f)" % [hab, room_id, rp.ambient_color_energy]
			)

			# Restore lights & close door
			_set_zone_lights(z_nbr, true)
			if nbr_id == "hall_w":
				_set_zone_lights(z_common, true)
			_set_zone_lights(z_room, true)
			door.call("set_openness", 0.0)
			sb.call("_update_ambient_zones")

		# Multi-door clamping test on hall_w: with hall_w light OFF, common ON, berth1 & berth2 ON & OPEN
		var z_hw: Dictionary = sb.call("get_ambient_zone", hab, "hall_w")
		var z_com: Dictionary = sb.call("get_ambient_zone", hab, "common")
		var z_b1: Dictionary = sb.call("get_ambient_zone", hab, "berth1")
		var z_b2: Dictionary = sb.call("get_ambient_zone", hab, "berth2")
		var d_b1: Node = z_b1["spill_links"][0]["door"] as Node
		var d_b2: Node = z_b2["spill_links"][0]["door"] as Node
		_set_zone_lights(z_hw, false)
		_set_zone_lights(z_b1, true)
		_set_zone_lights(z_b2, true)
		d_b1.call("set_openness", 1.0)
		d_b2.call("set_openness", 1.0)
		sb.call("_update_ambient_zones")
		var hw_rp: ReflectionProbe = z_hw["probes"][0] as ReflectionProbe
		var max_allowed := float(z_com["effective_energy"]) * 0.50 + 0.002
		_assert(
			hw_rp.ambient_color_energy <= max_allowed and hw_rp.ambient_color_energy > 0.10,
			"%s.hall_w multi-door spill clamped cleanly to <=50%% brightest neighbor (%.4f <= %.4f)" % [hab, hw_rp.ambient_color_energy, max_allowed]
		)
		_set_zone_lights(z_hw, true)
		_set_zone_lights(z_b1, false)
		_set_zone_lights(z_b2, false)
		d_b1.call("set_openness", 0.0)
		d_b2.call("set_openness", 0.0)
		sb.call("_update_ambient_zones")

		# Airlock inner (Common) + outer (Mars daylight) spill test
		var z_air: Dictionary = sb.call("get_ambient_zone", hab, "airlock")
		var air_rp: ReflectionProbe = z_air["probes"][0] as ReflectionProbe
		var air_ctrl: Node = z_air["spill_links"][0]["door"] as Node
		var mars_clock: Node = sb.get("mars_clock") as Node
		_set_zone_lights(z_air, false)
		air_ctrl.set("_inner_t", 0.0)
		air_ctrl.set("_outer_t", 0.0)
		sb.call("_update_ambient_zones")
		_assert(is_equal_approx(air_rp.ambient_color_energy, 0.0), "%s.airlock gets 0.0 with both hatches closed" % hab)

		air_ctrl.set("_inner_t", 1.0)
		sb.call("_update_ambient_zones")
		var exp_air_in := float(z_com["effective_energy"]) * 0.50
		_assert(
			absf(air_rp.ambient_color_energy - exp_air_in) < 0.002,
			"%s.airlock inner hatch open gets 50%% Common spill (expected %.4f, got %.4f)" % [hab, exp_air_in, air_rp.ambient_color_energy]
		)

		air_ctrl.set("_inner_t", 0.0)
		air_ctrl.set("_outer_t", 1.0)
		mars_clock.call("set_time", 1, 0.0) # Mars midnight 00:00 -> triggers _on_mars_time_changed
		_assert(
			is_equal_approx(air_rp.ambient_color_energy, 0.0),
			"%s.airlock outer hatch open at Mars midnight drops to 0.0 (got %.4f)" % [hab, air_rp.ambient_color_energy]
		)
		mars_clock.call("set_time", 1, 738.0) # solar noon ~12:18 -> triggers _on_mars_time_changed automatically
		_assert(
			absf(air_rp.ambient_color_energy - 0.17) < 0.005,
			"%s.airlock outer hatch open at Mars noon gets daylight spill (~0.17, got %.4f)" % [hab, air_rp.ambient_color_energy]
		)
		# Restore airlock & Mars clock
		air_ctrl.set("_outer_t", 0.0)
		_set_zone_lights(z_air, true)
		mars_clock.call("set_time", 1, 540.0)
		sb.call("_update_ambient_zones")


func _test_tunnel_ambient_spill(sb: Node) -> void:
	print("[Test 2] Underground tunnel fractional ambient light spill (Tunnel_H1_H2 & Tunnel_H2_H3)...")
	var tunnel_specs := [
		["Tunnel_H1_H2", "H1", "H2_PLAYER"],
		["Tunnel_H2_H3", "H2_PLAYER", "H3"],
	]
	for spec: Array in tunnel_specs:
		var tname: String = spec[0]
		var west_hab: String = spec[1]
		var east_hab: String = spec[2]

		var z_tun: Dictionary = sb.call("get_ambient_zone", tname, "tunnel")
		_assert(not z_tun.is_empty() and bool(z_tun.get("is_small_room", false)), "%s.tunnel registered as enclosed ambient zone" % tname)
		if z_tun.is_empty():
			continue

		var rp: ReflectionProbe = z_tun["probes"][0] as ReflectionProbe
		_assert(rp != null, "%s has bounded ReflectionProbe" % tname)
		if rp != null:
			var r_in: float = float(sb.get("TUNNEL_R_IN"))
			var r_out: float = float(sb.get("TUNNEL_R_OUT"))
			var y_c: float = float(sb.get("TUNNEL_Y_C"))
			var y_floor: float = float(sb.get("BASEMENT_Y")) + float(sb.get("FLOOR_T")) * 0.5
			var blend: float = rp.blend_distance
			var half_z := rp.size.z * 0.5
			var top_y := rp.global_position.y + rp.size.y * 0.5
			var bot_y := rp.global_position.y - rp.size.y * 0.5
			_assert(
				half_z > r_in + blend + 0.01 and half_z <= r_out,
				"%s probe Z half-extent strictly covers curved equator + blend (%.3f > %.3f, <= %.3f)" % [tname, half_z, r_in + blend, r_out]
			)
			_assert(
				top_y - blend > y_c + r_in and top_y < -0.16,
				"%s probe Y top covers inner crown at full strength & stays buried (full_top=%.3f > %.3f, top_y=%.3f < -0.16)" % [tname, top_y - blend, y_c + r_in, top_y]
			)
			_assert(
				bot_y + blend < y_floor,
				"%s probe Y bottom covers walkable floor at full strength (full_bot=%.3f < %.3f)" % [tname, bot_y + blend, y_floor]
			)
			var half_x := rp.size.x * 0.5
			var shell_span: float = (float(sb.get("HAB_SPACING_X")) - 2.0 * (float(sb.get("H2_X1")) + float(sb.get("WALL_T")))) * 0.5
			_assert(
				half_x - blend > shell_span and half_x < shell_span + float(sb.get("WALL_T")) * 0.5,
				"%s probe X covers tunnel end collars at full strength without crossing door leaf (half_x=%.3f, span=%.3f)" % [tname, half_x, shell_span]
			)

		var links: Array = z_tun["spill_links"]
		_assert(links.size() == 2, "%s has 2 basement-spine spill links (got %d)" % [tname, links.size()])
		if links.size() < 2:
			continue

		var d_west: Node = links[0]["door"] as Node
		var d_east: Node = links[1]["door"] as Node
		var z_west: Dictionary = sb.call("get_ambient_zone", west_hab, "basement_spine")
		var z_east: Dictionary = sb.call("get_ambient_zone", east_hab, "basement_spine")
		_assert(d_west != null and d_east != null, "%s linked to both west (%s) and east (%s) tunnel doors" % [tname, west_hab, east_hab])

		# Closed doors + motion OFF -> 0.0 spill
		d_west.call("set_openness", 0.0)
		d_east.call("set_openness", 0.0)
		sb.call("_update_ambient_zones")
		var west_e: float = float(z_west["effective_energy"])
		var east_e: float = float(z_east["effective_energy"])
		_assert(west_e > 0.15 and east_e > 0.15, "%s adjacent basement spines active (W=%.3f, E=%.3f)" % [tname, west_e, east_e])
		_assert(
			is_equal_approx(rp.ambient_color_energy, 0.0),
			"%s gets 0.0 ambient with both bulkhead doors closed & motion OFF (got %.4f)" % [tname, rp.ambient_color_energy]
		)

		# West door half-open -> proportional (~25% of west basement spine)
		d_west.call("set_openness", 0.5)
		var exp_half := west_e * 0.50 * 0.5
		_assert(
			absf(rp.ambient_color_energy - exp_half) < 0.002,
			"%s west door half-open gets proportional spill (expected %.4f, got %.4f)" % [tname, exp_half, rp.ambient_color_energy]
		)

		# West door fully open -> ~50% of west basement spine
		d_west.call("set_openness", 1.0)
		var exp_west := west_e * 0.50
		_assert(
			absf(rp.ambient_color_energy - exp_west) < 0.002 and rp.ambient_color_energy > 0.05,
			"%s west door open gets fractional %s spine spill (expected %.4f, got %.4f)" % [tname, west_hab, exp_west, rp.ambient_color_energy]
		)

		# West basement spine dark while west door open -> spill drops to 0.0
		_set_zone_lights(z_west, false)
		sb.call("_update_ambient_zones")
		_assert(
			is_equal_approx(rp.ambient_color_energy, 0.0),
			"%s spill drops to 0.0 when open %s basement spine goes dark (got %.4f)" % [tname, west_hab, rp.ambient_color_energy]
		)
		_set_zone_lights(z_west, true)
		d_west.call("set_openness", 0.0)
		sb.call("_update_ambient_zones")

		# East door fully open -> ~50% of east basement spine
		d_east.call("set_openness", 1.0)
		var exp_east := east_e * 0.50
		_assert(
			absf(rp.ambient_color_energy - exp_east) < 0.002 and rp.ambient_color_energy > 0.05,
			"%s east door open gets fractional %s spine spill (expected %.4f, got %.4f)" % [tname, east_hab, exp_east, rp.ambient_color_energy]
		)

		# Both doors open simultaneously -> clamped cleanly to <= 50% of brightest neighbor
		d_west.call("set_openness", 1.0)
		var max_both := maxf(west_e, east_e) * 0.50 + 0.002
		_assert(
			rp.ambient_color_energy <= max_both and rp.ambient_color_energy > 0.05,
			"%s dual-door spill clamped cleanly (%.4f <= %.4f)" % [tname, rp.ambient_color_energy, max_both]
		)

		# Restore doors closed
		d_west.call("set_openness", 0.0)
		d_east.call("set_openness", 0.0)
		sb.call("_update_ambient_zones")
		_assert(is_equal_approx(rp.ambient_color_energy, 0.0), "%s returns to 0.0 after closing both doors" % tname)

		# Verify night dimming scales tunnel open-doorway spill cleanly to 50%
		var mars_clock: Node = sb.get("mars_clock") as Node
		d_west.call("set_openness", 1.0)
		mars_clock.call("set_time", 1, 0.0) # Mars midnight -> 50% dim
		var exp_night_spill := west_e * 0.50 * 0.50
		_assert(
			absf(rp.ambient_color_energy - exp_night_spill) < 0.003,
			"%s west door open at Mars midnight inherits 50%% dimmed spine spill (expected %.4f, got %.4f)" % [tname, exp_night_spill, rp.ambient_color_energy]
		)
		d_west.call("set_openness", 0.0)
		mars_clock.call("set_time", 1, 540.0)
		sb.call("_update_ambient_zones")


func _test_tunnel_motion_lights(sb: Node, player: CharacterBody3D) -> void:
	print("[Test 3] Switchless snappy motion-activated underground tunnels (Tunnel_H1_H2 & Tunnel_H2_H3)...")
	# Verify ZERO manual tunnel light switches exist anywhere in the scene
	var tunnel_switches: Array[Node] = []
	_collect_tunnel_switches(sb, tunnel_switches)
	_assert(tunnel_switches.is_empty(), "Zero manual tunnel light switches exist anywhere (found %d)" % tunnel_switches.size())

	var trigger_inset: float = float(sb.get("TUNNEL_TRIGGER_INSET"))
	_assert(trigger_inset > 0.35 and trigger_inset <= 0.45, "TUNNEL_TRIGGER_INSET is tightly fitted just past doorframe (%.2f m)" % trigger_inset)

	for tname: String in ["Tunnel_H1_H2", "Tunnel_H2_H3"]:
		var tnode := sb.get_node_or_null(tname) as Node3D
		_assert(tnode != null, "Found tunnel node %s" % tname)
		if tnode == null:
			continue
		var motion := tnode.get_node_or_null("TunnelMotionLight") as Node3D
		_assert(motion != null, "%s has TunnelMotionLight controller" % tname)
		if motion == null:
			continue
		var z_tun: Dictionary = sb.call("get_ambient_zone", tname, "tunnel")
		var tun_rp: ReflectionProbe = z_tun["probes"][0] as ReflectionProbe if not z_tun.is_empty() else null

		var trig: Vector2 = motion.call("get_trigger_x_range")
		var x0 := trig.x - trigger_inset # tunnel west outer shell face (doorframe tunnel edge)
		var x1 := trig.y + trigger_inset # tunnel east outer shell face (doorframe tunnel edge)

		# 3a. Default OFF at startup + zero idle physics processing
		_assert(
			not bool(motion.call("is_lit")) and is_equal_approx(float(motion.call("get_level")), 0.0) and not motion.is_physics_processing(),
			"%s defaults strictly OFF and idle at startup" % tname
		)

		# 3b. Standing outside in basement spine or right at doorframe threshold does NOT false-trigger
		for test_x: float in [x0 - 0.65, x0 - 0.30, x0 - 0.15, x1 + 0.15, x1 + 0.30, x1 + 0.65]:
			player.global_position = Vector3(test_x, -2.65, 0.0)
			for _i in range(4):
				await physics_frame
			_assert(
				not bool(motion.call("is_lit")) and int(motion.call("get_occupant_count")) == 0,
				"%s stays OFF in basement spine / before crossing doorframe (x=%.2f)" % [tname, test_x]
			)

		# 3c. Passing right through the west doorframe activates IMMEDIATELY and ramps snappily (<= 0.25s)
		player.global_position = Vector3(x0 + 0.12, -2.65, 0.0)
		for _i in range(2):
			await physics_frame
		_assert(
			int(motion.call("get_occupant_count")) == 1 and bool(motion.call("is_lit")) and float(motion.call("get_level")) > 0.05,
			"%s ignites immediately upon passing west doorframe (x=%.2f, level=%.3f)" % [tname, x0 + 0.12, float(motion.call("get_level"))]
		)
		_step_motion(motion, 0.25)
		_assert(
			bool(motion.call("is_lit")) and float(motion.call("get_level")) >= 0.99 and not motion.is_physics_processing(),
			"%s ramps snappily to full ON within 0.25s & sleeps while occupied (level=%.3f)" % [tname, float(motion.call("get_level"))]
		)
		if tun_rp != null:
			_assert(
				absf(tun_rp.ambient_color_energy - 0.24) < 0.005,
				"%s active motion lights drive tunnel own ambient energy to ~0.24 (got %.4f)" % [tname, tun_rp.ambient_color_energy]
			)

		# 3d. Leaving tunnel holds lights ON for timeout, then auto-OFFs cleanly
		player.global_position = Vector3(0.0, 20.0, 0.0)
		for _i in range(4):
			await physics_frame
		_assert(int(motion.call("get_occupant_count")) == 0, "%s clears occupancy on player exit" % tname)
		_step_motion(motion, 4.5)
		_assert(
			bool(motion.call("is_lit")) and float(motion.call("get_level")) >= 0.99,
			"%s stays ON before empty timeout (at 4.5s)" % tname
		)
		_step_motion(motion, 2.0) # 6.5s total > 5.5s delay + 0.55s fade
		_assert(
			not bool(motion.call("is_lit")) and is_equal_approx(float(motion.call("get_level")), 0.0) and not motion.is_physics_processing(),
			"%s auto-OFFs completely & sleeps after empty timeout (level=%.3f)" % [tname, float(motion.call("get_level"))]
		)
		if tun_rp != null:
			# Close both tunnel doors explicitly (west proximity door opened when player crossed doorframe)
			for link: Dictionary in z_tun["spill_links"]:
				var d: Node = link["door"] as Node
				if d != null:
					d.call("set_openness", 0.0)
			sb.call("_update_ambient_zones")
			_assert(
				is_equal_approx(tun_rp.ambient_color_energy, 0.0),
				"%s ambient returns to 0.0 after motion auto-OFF with doors closed (got %.4f)" % [tname, tun_rp.ambient_color_energy]
			)

		# 3e. Also verify east doorframe activates immediately and ramps snappily
		player.global_position = Vector3(x1 - 0.12, -2.65, 0.0)
		for _i in range(2):
			await physics_frame
		_assert(
			int(motion.call("get_occupant_count")) == 1 and bool(motion.call("is_lit")),
			"%s ignites immediately upon passing east doorframe (x=%.2f)" % [tname, x1 - 0.12]
		)
		_step_motion(motion, 0.25)
		_assert(
			bool(motion.call("is_lit")) and float(motion.call("get_level")) >= 0.99,
			"%s ramps snappily to full ON from east doorframe (level=%.3f)" % [tname, float(motion.call("get_level"))]
		)
		player.global_position = Vector3(0.0, 20.0, 0.0)
		for _i in range(4):
			await physics_frame
		_step_motion(motion, 6.5)


func _set_zone_lights(zone: Dictionary, on: bool) -> void:
	for pair: Array in zone["lights"]:
		var l: Light3D = pair[0] as Light3D
		if l != null:
			l.visible = on


func _step_motion(motion: Node, seconds: float) -> void:
	var dt := 0.05
	var steps := int(roundi(seconds / dt))
	for _i in range(steps):
		if motion.is_physics_processing():
			motion.call("_physics_process", dt)


func _collect_tunnel_switches(n: Node, out: Array[Node]) -> void:
	if n.name.to_upper().contains("SWITCHPANEL_TUNNEL"):
		out.append(n)
	if n is StaticBody3D and n.has_method("toggle"):
		var nm := str(n.get("switch_name")).to_upper()
		if nm.contains("TUNNEL") or n.get_parent().name.to_upper().contains("TUNNEL"):
			out.append(n)
	for ch in n.get_children():
		_collect_tunnel_switches(ch, out)
