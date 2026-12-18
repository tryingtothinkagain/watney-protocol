extends SceneTree
## Headless unit + integration test suite for the xEMU EVA Suit & PLSS O₂ survival loop:
## 1. Indoor H2 Player Lab unsuited default & hidden visor HUD + roof/tunnel zone boundaries.
## 2. Sol 1 Pad 2 (SHIP-05) outdoor arrival auto-suits with full PLSS & visible visor HUD.
## 3. Earth Tutorial automatically disables EvaSuitController & hides all EVA UI.
## 4. Airlock interlock blocks unsuited depressurization when player is inside chamber,
##    allows remote cycles on other habs, allows depressurization once suited via [G] / PLSS dock,
##    blocks doffing while depressurized, and works on rotated Block 2 habs (H5).
## 5. Duck-typed MartianEconomy.record_airlock_cycle_gas_loss(hab_id) hook.
## 6. Outdoor walking, sprinting & 5x hyperspeed PLSS O₂/battery/CO₂ drain + amber (<25%) & red (<10%) warnings.
## 7. Re-entering pressurized airlock halts drain & PLSS dock refill restores 100%.
## 8. 0% O₂ outdoors triggers safe SEV-1 crew rescue to H1 Medbay (MED M-01) + economy fee.
## 9. Lossless JSON get_state_dict() / load_state_dict() & WalkPlayer serialization round-trip.

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const EvaSuitControllerScript := preload("res://scripts/core/eva_suit_controller.gd")

var _failures: int = 0


class _MockEconomyHook extends Node:
	var gas_loss_calls: Array[String] = []

	func record_airlock_cycle_gas_loss(hab_id: String) -> void:
		gas_loss_calls.append(hab_id)


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _step_airlock(ctrl: Node, seconds: float, dt: float = 1.0 / 60.0) -> void:
	var steps := int(ceil(seconds / dt))
	for _i in range(steps):
		if ctrl.is_physics_processing():
			ctrl.call("_physics_process", dt)


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	var player := scene.get_node_or_null("WalkPlayer") as CharacterBody3D
	_assert(player != null, "Loaded WalkPlayer from main.tscn")
	if player == null:
		quit(1)
		return

	# Keep WalkPlayer deterministic for scripted test steps
	player.set_physics_process(false)
	player.set_process(false)

	var eva: EvaSuitControllerScript = player.call("get_eva_suit_controller") as EvaSuitControllerScript
	_assert(eva != null, "WalkPlayer instantiates and exposes EvaSuitController")
	if eva == null:
		quit(1)
		return

	await _test_indoor_default_and_zones(scene, player, eva)
	_test_pad2_ship05_suited_spawn(player, eva)
	await _test_airlock_interlock_and_plss_dock(scene, player, eva)
	_test_economy_airlock_gas_loss_hook(scene, player, eva)
	_test_outdoor_plss_consumption_and_warnings(player, eva)
	_test_airlock_reentry_and_refill(scene, player, eva)
	_test_zero_o2_h1_medbay_rescue(scene, player, eva)
	_test_state_dict_and_player_roundtrip(player, eva)
	await _test_earth_tutorial_disabled()

	scene.queue_free()
	await process_frame

	if _failures == 0:
		print("PASS: all xEMU EVA Suit & PLSS O2 survival, airlock interlock, visor HUD, Medbay rescue, and serialization checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)


func _test_indoor_default_and_zones(scene: Node, player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 1] Indoor H2 Player Lab default state, hidden visor HUD & spatial zone detection...")
	_assert(eva.enabled, "EvaSuitController is enabled in Mars main.tscn")
	_assert(not eva.suit_donned, "Starts unsuited inside H2 Player Lab")
	_assert(eva.environment_zone == EvaSuitControllerScript.EnvZone.INDOORS_HAB, "Initial zone is INDOORS_HAB")
	_assert(eva.current_hab_id == "H2_PLAYER", "Initial hab detected as H2_PLAYER (got '%s')" % eva.current_hab_id)
	_assert(is_equal_approx(eva.suit_pressure_kpa, 0.0), "Unsuited indoor suit_pressure_kpa is 0.0 kPa")
	_assert(is_equal_approx(eva.ambient_pressure_kpa, 101.3), "Indoor ambient pressure is 101.3 kPa")

	var telemetry := eva.get_node_or_null("EvaVisorHUD/PlssTelemetryStrip") as Control
	var edge := eva.get_node_or_null("EvaVisorHUD/VisorEdgeOverlay") as Control
	var prompt := eva.get_node_or_null("EvaVisorHUD/AirlockSuitPrompt") as Control
	_assert(telemetry != null and not telemetry.visible, "PLSS telemetry HUD hidden when unsuited indoors")
	_assert(edge != null and not edge.visible, "Visor edge overlay hidden when unsuited indoors")
	_assert(prompt != null and not prompt.visible, "Airlock suit prompt hidden outside airlock")

	# Verify H1, H3, tunnels = INDOORS_HAB; hab roof & airlock porch = OUTDOORS_MARS
	_assert(eva.refresh_environment(Vector3(-30.0, 0.25, 2.0)) == EvaSuitControllerScript.EnvZone.INDOORS_HAB and eva.current_hab_id == "H1", "H1 living deck detected as INDOORS_HAB (H1)")
	_assert(eva.refresh_environment(Vector3(30.0, -2.60, 0.0)) == EvaSuitControllerScript.EnvZone.INDOORS_HAB and eva.current_hab_id == "H3", "H3 basement detected as INDOORS_HAB (H3)")
	_assert(eva.refresh_environment(Vector3(-15.0, -2.60, 0.0)) == EvaSuitControllerScript.EnvZone.INDOORS_HAB and eva.current_hab_id == "TUNNEL", "Tunnel_H1_H2 detected as pressurized INDOORS_HAB")
	_assert(eva.refresh_environment(Vector3(15.0, -2.60, 0.0)) == EvaSuitControllerScript.EnvZone.INDOORS_HAB and eva.current_hab_id == "TUNNEL", "Tunnel_H2_H3 detected as pressurized INDOORS_HAB")
	_assert(eva.refresh_environment(Vector3(0.0, 0.25, 9.20)) == EvaSuitControllerScript.EnvZone.OUTDOORS_MARS, "H2 exterior porch (z=9.20) detected as OUTDOORS_MARS")
	_assert(eva.refresh_environment(Vector3(0.0, 2.75, 7.10)) == EvaSuitControllerScript.EnvZone.OUTDOORS_MARS, "Standing on top of airlock roof (y=2.75) detected as OUTDOORS_MARS")
	_assert(eva.refresh_environment(Vector3(0.0, 3.05, 1.0)) == EvaSuitControllerScript.EnvZone.OUTDOORS_MARS, "Standing on top of H2 vaulted roof (y=3.05) detected as OUTDOORS_MARS")

	# Restore H2 Player Lab position cleanly
	eva.refresh_environment(player.global_position)
	await physics_frame
	# Suppress unused parameter warning cleanly
	_assert(scene.get_node_or_null("H2_PLAYER") != null, "H2_PLAYER root exists in scene")


func _test_pad2_ship05_suited_spawn(player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 2] Sol 1 Pad 2 (SHIP-05) outdoor arrival auto-suits with full PLSS & visor HUD...")
	var spawn: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
	player.call("deserialize_player_state", spawn)

	_assert(eva.suit_donned, "Pad 2 SHIP-05 outdoor spawn automatically sets suit_donned = true")
	_assert(eva.environment_zone == EvaSuitControllerScript.EnvZone.OUTDOORS_MARS, "Pad 2 spawn detected as OUTDOORS_MARS")
	_assert(is_equal_approx(eva.o2_kg, EvaSuitControllerScript.MAX_O2_KG), "Pad 2 spawn has full 0.85 kg O2 (got %.3f)" % eva.o2_kg)
	_assert(is_equal_approx(eva.battery_wh, EvaSuitControllerScript.MAX_BATTERY_WH), "Pad 2 spawn has full 1,200 Wh battery")
	_assert(is_equal_approx(eva.co2_scrubber_pct, 100.0), "Pad 2 spawn has 100%% CO2 scrubber")
	_assert(is_equal_approx(eva.suit_pressure_kpa, 29.6), "Sealed outdoor xEMU suit pressure is 29.6 kPa")
	_assert(is_equal_approx(eva.ambient_pressure_kpa, 0.6), "Outdoor Mars ambient pressure is 0.6 kPa")
	_assert(is_equal_approx(eva.ambient_temp_c, -63.0), "Outdoor Mars ambient temperature is -63 C")

	var telemetry := eva.get_node_or_null("EvaVisorHUD/PlssTelemetryStrip") as Control
	var edge := eva.get_node_or_null("EvaVisorHUD/VisorEdgeOverlay") as Control
	_assert(telemetry != null and telemetry.visible, "PLSS telemetry HUD becomes visible when suited outdoors on Pad 2")
	_assert(edge != null and edge.visible, "Visor framing overlay becomes visible when suited outdoors on Pad 2")

	# Doffing outdoors must be strictly blocked
	var doff_out := eva.doff_suit()
	_assert(not doff_out and eva.suit_donned, "Doffing xEMU suit outdoors on Mars is safely blocked")


func _test_airlock_interlock_and_plss_dock(scene: Node, player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 3] Hard-sci-fi airlock interlock, [G] & West PLSS Dock, depressurized doff lock & Block 2 H5...")
	var h2_airlock := scene.get_node_or_null("H2_PLAYER/H2_Living/AirlockController") as Node3D
	var h1_airlock := scene.get_node_or_null("H1/H2_Living/AirlockController") as Node3D
	_assert(h2_airlock != null and h1_airlock != null, "Located H1 and H2_PLAYER AirlockController nodes")
	if h2_airlock == null or h1_airlock == null:
		return

	h2_airlock.set_physics_process(false)
	h1_airlock.set_physics_process(false)

	# Verify interactive West PLSS Dock hitbox exists on collision layer 2 at x=-1.55, z in [6.2..7.8]
	var plss_btn := h2_airlock.get_node_or_null("AirlockBtn_plss_dock") as StaticBody3D
	_assert(
		plss_btn != null and plss_btn.collision_layer == 2 and absf(plss_btn.position.x - (-1.55)) < 0.05 and plss_btn.position.z >= 6.2 and plss_btn.position.z <= 7.8,
		"H2 AirlockController exposes layer-2 West AirlockBtn_plss_dock at x=-1.55, z=%.2f" % (plss_btn.position.z if plss_btn != null else -1.0)
	)

	# Place player UNSUITED inside H2 pressurized airlock chamber
	player.global_position = Vector3(0.0, 0.19, 7.10)
	eva.doff_suit(true, true)
	eva.reset_position_tracking(player.global_position)
	_assert(not eva.suit_donned and eva.is_in_pressurized_airlock(), "Unsuited player detected inside H2 pressurized airlock chamber")

	var prompt_panel := eva.get_node_or_null("EvaVisorHUD/AirlockSuitPrompt") as Control
	var prompt_lbl := eva.get_node_or_null("EvaVisorHUD/AirlockSuitPrompt/Label") as Label
	if prompt_lbl == null and prompt_panel != null and prompt_panel.get_child_count() > 0:
		prompt_lbl = prompt_panel.get_child(0) as Label
	_assert(prompt_panel != null and prompt_panel.visible, "Subtle 1-line bottom airlock prompt is visible inside pressurized chamber")
	_assert(prompt_lbl != null and prompt_lbl.text.find("Don xEMU") >= 0, "Airlock prompt instructs player to Don xEMU suit (got '%s')" % (prompt_lbl.text if prompt_lbl != null else ""))

	# Listen for interlock block signals
	var blocked_reasons: Array[String] = []
	var warn_levels: Array[String] = []
	var on_block := func(reason: String) -> void: blocked_reasons.append(reason)
	var on_warn := func(level: String, _msg: String) -> void: warn_levels.append(level)
	h2_airlock.connect("depressurize_blocked", on_block)
	eva.connect("plss_warning", on_warn)

	# Unsuited depressurization inside H2 chamber MUST BE BLOCKED!
	h2_airlock.call("trigger_action", "to_eva")
	_assert(int(h2_airlock.get("state")) == 0, "Unsuited player inside H2 airlock BLOCKS depressurization (state remains HAB_PRESSURE)")
	_assert(blocked_reasons.size() == 1 and blocked_reasons[0].find("INTERLOCK BLOCKED") >= 0, "Airlock emitted depressurize_blocked warning")
	_assert(warn_levels.has("interlock"), "EvaSuitController emitted plss_warning('interlock', ...)")
	var eva_prompt := String(h2_airlock.call("get_prompt_for", "to_eva"))
	_assert(eva_prompt.find("INTERLOCK") >= 0, "Hovering MARS EVA button while unsuited warns of INTERLOCK")

	# Remote depressurization of H1 airlock while player is in H2 MUST SUCCEED (no false block!)
	h1_airlock.call("trigger_action", "to_eva")
	_assert(int(h1_airlock.get("state")) == 1, "Remote depressurization on H1 airlock (player not inside H1) proceeds normally")
	_step_airlock(h1_airlock, 2.2)
	h1_airlock.call("trigger_action", "to_hab")
	_step_airlock(h1_airlock, 2.2)
	h1_airlock.call("trigger_action", "hab_side")
	_step_airlock(h1_airlock, 1.0)
	_assert(int(h1_airlock.get("state")) == 0, "H1 airlock cleanly restored to HAB_PRESSURE")

	# Press [G] via WalkCamera._unhandled_input to DON xEMU suit inside H2 airlock!
	var suit_changes := [0]
	var on_suit_chg := func() -> void: suit_changes[0] += 1
	eva.connect("suit_state_changed", on_suit_chg)

	var g_ev := InputEventKey.new()
	g_ev.keycode = KEY_G
	g_ev.pressed = true
	g_ev.echo = false
	player.call("_unhandled_input", g_ev)

	_assert(eva.suit_donned, "Pressing [G] inside pressurized H2 airlock dons xEMU EVA Suit")
	_assert(is_equal_approx(eva.suit_pressure_kpa, 29.6), "Donned suit pressurizes to 29.6 kPa")
	_assert(suit_changes[0] >= 1, "suit_state_changed signal emitted on donning")

	# Now depressurization MUST SUCCEED!
	h2_airlock.call("trigger_action", "to_eva")
	_assert(int(h2_airlock.get("state")) == 1, "Suited player inside H2 airlock is allowed to depressurize (state=DEPRESSURIZING)")
	_step_airlock(h2_airlock, 2.5)
	_assert(int(h2_airlock.get("state")) == 2 and is_equal_approx(float(h2_airlock.get("pressure_kpa")), 0.6), "H2 airlock finishes depressurizing to 0.6 kPa MARS_AMBIENT")

	# Doffing while airlock is depressurized MUST BE BLOCKED!
	eva.refresh_environment(player.global_position)
	_assert(eva.environment_zone == EvaSuitControllerScript.EnvZone.IN_AIRLOCK_DEPRESSURIZED, "Depressurized chamber detected as IN_AIRLOCK_DEPRESSURIZED")
	player.call("_unhandled_input", g_ev)
	_assert(eva.suit_donned, "Pressing [G] inside depressurized airlock safely refuses to doff suit")

	# Re-pressurize H2 airlock back to HAB_PRESSURE
	h2_airlock.call("trigger_action", "to_hab")
	_step_airlock(h2_airlock, 3.0)
	h2_airlock.call("trigger_action", "hab_side")
	_step_airlock(h2_airlock, 1.0)
	_assert(int(h2_airlock.get("state")) == 0, "H2 airlock re-pressurized cleanly to HAB_PRESSURE")

	# Verify rotated Block 2 hab H5 (origin=(0,0,30), rot_y=PI) airlock detection works seamlessly!
	scene.call("ensure_block2_habs_and_tunnels")
	scene.call("apply_block2_hab_state", 1, true, true, true, true, 8, 12)
	await physics_frame
	var h5_chamber_world := Vector3(0.0, 0.19, 22.90) # local (0, 0.19, 7.10) under (0,0,30) + rot_y=PI
	_assert(
		eva.refresh_environment(h5_chamber_world) == EvaSuitControllerScript.EnvZone.IN_AIRLOCK_PRESSURIZED and eva.current_hab_id == "H5",
		"Rotated Block 2 hab H5 airlock chamber detected cleanly at (0, 0.19, 22.90) as H5"
	)

	h2_airlock.disconnect("depressurize_blocked", on_block)
	eva.disconnect("plss_warning", on_warn)
	eva.disconnect("suit_state_changed", on_suit_chg)


func _test_economy_airlock_gas_loss_hook(scene: Node, player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 4] Duck-typed MartianEconomy.record_airlock_cycle_gas_loss(hab_id) hook...")
	var h2_airlock := scene.get_node_or_null("H2_PLAYER/H2_Living/AirlockController") as Node3D
	if h2_airlock == null:
		return
	var mock_econ := _MockEconomyHook.new()
	mock_econ.name = "MartianEconomy"
	mock_econ.add_to_group("martian_economy")
	scene.add_child(mock_econ)

	player.global_position = Vector3(0.0, 0.19, 7.10)
	eva.don_suit(true)
	eva.reset_position_tracking(player.global_position)

	h2_airlock.call("trigger_action", "to_eva")
	_assert(
		mock_econ.gas_loss_calls.size() == 1 and mock_econ.gas_loss_calls[0] == "H2_PLAYER",
		"Depressurizing H2_PLAYER airlock invokes record_airlock_cycle_gas_loss('H2_PLAYER') (calls=%s)" % str(mock_econ.gas_loss_calls)
	)
	_step_airlock(h2_airlock, 2.5)
	h2_airlock.call("trigger_action", "to_hab")
	_step_airlock(h2_airlock, 3.0)
	h2_airlock.call("trigger_action", "hab_side")
	_step_airlock(h2_airlock, 1.0)

	mock_econ.remove_from_group("martian_economy")
	scene.remove_child(mock_econ)
	mock_econ.free()


func _test_outdoor_plss_consumption_and_warnings(player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 5] Outdoor PLSS O2, battery & CO2 scrubber consumption (rest < walk < sprint, 5x hyperspeed) + warnings...")
	player.global_position = Vector3(0.0, 0.08, 60.0)
	eva.don_suit(true)
	eva.reset_position_tracking(player.global_position)
	_assert(eva.is_outdoors() and eva.suit_donned, "Suited player positioned outdoors on Martian plains")

	# 5a. Resting drain (10 s standing still)
	var o2_0 := eva.o2_kg
	var batt_0 := eva.battery_wh
	eva.step_plss(10.0, 0.0, false, false)
	var rest_o2_drop := o2_0 - eva.o2_kg
	var rest_batt_drop := batt_0 - eva.battery_wh
	_assert(rest_o2_drop > 0.0 and rest_batt_drop > 0.0, "Resting outdoors steadily consumes O2 (%.5f kg) and battery (%.2f Wh)" % [rest_o2_drop, rest_batt_drop])

	# 5b. Walking drain (10 s at 4.2 m/s = 42 m)
	eva.refill_plss()
	var o2_w0 := eva.o2_kg
	var batt_w0 := eva.battery_wh
	var scrub_w0 := eva.co2_scrubber_pct
	eva.step_plss(10.0, 42.0, false, false)
	var walk_o2_drop := o2_w0 - eva.o2_kg
	var walk_batt_drop := batt_w0 - eva.battery_wh
	var walk_scrub_drop := scrub_w0 - eva.co2_scrubber_pct
	_assert(walk_o2_drop > rest_o2_drop * 5.0, "Walking consumes significantly more O2 than resting (%.5f vs %.5f kg)" % [walk_o2_drop, rest_o2_drop])
	_assert(walk_batt_drop > rest_batt_drop * 2.0 and walk_scrub_drop > 0.0, "Walking consumes battery (%.2f Wh) and CO2 scrubber (%.3f%%)" % [walk_batt_drop, walk_scrub_drop])

	# 5c. Sprinting drain (10 s at 6.93 m/s = 69.3 m)
	eva.refill_plss()
	var o2_s0 := eva.o2_kg
	var batt_s0 := eva.battery_wh
	eva.step_plss(10.0, 69.3, true, false)
	var sprint_o2_drop := o2_s0 - eva.o2_kg
	var sprint_batt_drop := batt_s0 - eva.battery_wh
	_assert(sprint_o2_drop > walk_o2_drop * 2.0, "Sprinting burns O2 >2x faster than walking (%.5f vs %.5f kg)" % [sprint_o2_drop, walk_o2_drop])
	_assert(sprint_batt_drop > walk_batt_drop * 1.8, "Sprinting burns battery noticeably faster than walking (%.2f vs %.2f Wh)" % [sprint_batt_drop, walk_batt_drop])

	# 5d. 5x Hyperspeed multi-km traverse toward Bullseye Crater (~2.8 km round trip) visibly drains O2!
	eva.refill_plss()
	var hs_walk_dist := 2800.0
	var hs_time := hs_walk_dist / (4.2 * 5.0) # 133.3 s at 21 m/s
	eva.step_plss(hs_time, hs_walk_dist, false, true)
	var o2_pct_after_crater := eva.get_o2_fraction() * 100.0
	_assert(
		o2_pct_after_crater < 85.0 and o2_pct_after_crater > 50.0,
		"2.8 km Bullseye Crater round trip in 5x hyperspeed visibly ticks O2 down to %.1f%% (real range tension)" % o2_pct_after_crater
	)

	# 5e. Threshold warnings & visor edge tint modes (<25% amber, <10% pulsing red)
	var warnings: Array[String] = []
	var on_w := func(level: String, _msg: String) -> void: warnings.append(level)
	eva.connect("plss_warning", on_w)

	eva.o2_kg = EvaSuitControllerScript.MAX_O2_KG * 0.26
	eva.step_plss(5.0, 200.0, true, true) # drops below 25%
	eva.update_visuals(0.15, false, false)
	var visor := eva.get_node_or_null("EvaVisorHUD/VisorEdgeOverlay")
	_assert(warnings.has("low"), "Dropping below 25%% O2 emits plss_warning('low', ...)")
	_assert(visor != null and int(visor.get("mode")) == 2, "Visor edge overlay switches to amber tint (mode=2) below 25%% O2")

	eva.o2_kg = EvaSuitControllerScript.MAX_O2_KG * 0.11
	eva.step_plss(5.0, 200.0, true, true) # drops below 10%
	eva.update_visuals(0.15, false, false)
	_assert(warnings.has("critical"), "Dropping below 10%% O2 emits plss_warning('critical', ...)")
	_assert(visor != null and int(visor.get("mode")) == 3, "Visor edge overlay switches to pulsing red warning (mode=3) below 10%% O2")

	eva.disconnect("plss_warning", on_w)


func _test_airlock_reentry_and_refill(scene: Node, player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 6] Re-entering pressurized airlock halts PLSS drain & PLSS dock refill restores 100%...")
	var h2_airlock := scene.get_node_or_null("H2_PLAYER/H2_Living/AirlockController") as Node3D
	_assert(h2_airlock != null, "H2 AirlockController found for re-entry test")
	if h2_airlock == null:
		return

	# Simulate returning from EVA with depleted PLSS
	eva.don_suit(false)
	eva.o2_kg = 0.28
	eva.battery_wh = 540.0
	eva.co2_scrubber_pct = 38.0

	player.global_position = Vector3(0.0, 0.19, 7.10)
	eva.reset_position_tracking(player.global_position)
	_assert(eva.is_in_pressurized_airlock(), "Returning player detected inside pressurized H2 airlock")

	# Stepping PLSS inside pressurized airlock must NOT consume O2 or battery
	eva.step_plss(30.0, 0.0, false, false)
	_assert(is_equal_approx(eva.o2_kg, 0.28) and is_equal_approx(eva.battery_wh, 540.0), "PLSS drain halts inside pressurized airlock chamber")

	# Clicking West PLSS Suit Dock toggles doff AND refills O2, Battery, and CO2 scrubber to 100%
	var plss_btn := h2_airlock.get_node_or_null("AirlockBtn_plss_dock")
	_assert(plss_btn != null, "West AirlockBtn_plss_dock present for click interaction")
	if plss_btn != null:
		plss_btn.call("toggle")
	_assert(not eva.suit_donned, "Clicking West PLSS Dock inside pressurized airlock doffs suit")
	_assert(is_equal_approx(eva.o2_kg, EvaSuitControllerScript.MAX_O2_KG), "PLSS Dock restores O2 to 0.85 kg (100%%)")
	_assert(is_equal_approx(eva.battery_wh, EvaSuitControllerScript.MAX_BATTERY_WH), "PLSS Dock restores battery to 1,200 Wh (100%%)")
	_assert(is_equal_approx(eva.co2_scrubber_pct, 100.0), "PLSS Dock regenerates CO2 scrubber to 100%%")


func _test_zero_o2_h1_medbay_rescue(scene: Node, player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 7] 0% O2 outdoors triggers safe SEV-1 rescue to H1 Medbay (MED M-01) + MartianEconomy fee...")
	# Locate live MartianEconomy on HydroLabManager.sim.economy
	var econ: Object = null
	var hm := scene.get_node_or_null("HydroLabManager")
	if hm != null and "sim" in hm:
		var sim_v: Variant = hm.get("sim")
		if sim_v is Object and "economy" in (sim_v as Object):
			econ = (sim_v as Object).get("economy") as Object
	_assert(econ != null, "Located live MartianEconomy on HydroLabManager.sim")
	var cash_before := float(econ.get("cash_balance")) if econ != null else 0.0

	var rescue_reasons: Array[String] = []
	var on_rescue := func(reason: String) -> void: rescue_reasons.append(reason)
	eva.connect("emergency_rescue_triggered", on_rescue)

	# Place suited player far outdoors near Bullseye Crater with critically low O2
	player.global_position = Vector3(-717.6, -48.5, -1189.9)
	eva.don_suit(false)
	eva.o2_kg = 0.002
	eva.reset_position_tracking(player.global_position)
	_assert(eva.is_outdoors(), "Player positioned outdoors at Bullseye Crater before depletion")

	# Step PLSS so O2 reaches 0.0
	eva.step_plss(10.0, 80.0, true, false)

	_assert(rescue_reasons.size() == 1 and rescue_reasons[0] == "o2_depleted", "0%% O2 outdoors triggers emergency_rescue_triggered('o2_depleted')")
	_assert(
		player.global_position.distance_to(EvaSuitControllerScript.H1_MEDBAY_RESCUE_POS) < 0.05,
		"Player safely rescued into H1 Medbay (MED M-01) at %s" % str(player.global_position)
	)
	_assert(
		eva.environment_zone == EvaSuitControllerScript.EnvZone.INDOORS_HAB and eva.current_hab_id == "H1",
		"Post-rescue zone detected cleanly as INDOORS_HAB (H1)"
	)
	_assert(not eva.suit_donned and is_equal_approx(eva.o2_kg, EvaSuitControllerScript.MAX_O2_KG), "Post-rescue suit doffed and PLSS topped off (zero soft-lock)")
	_assert(eva.emergency_rescues_count == 1, "emergency_rescues_count incremented to 1")

	if econ != null:
		var cash_after := float(econ.get("cash_balance"))
		var billed := cash_before - cash_after
		_assert(
			absf(billed - EvaSuitControllerScript.EMERGENCY_RESCUE_FEE_USD) < 0.01,
			"Samira & Mateo billed $%.0f emergency SEV-1 rescue fee on MartianEconomy (before=%.0f, after=%.0f)" % [billed, cash_before, cash_after]
		)

	var rescue_ov := eva.get_node_or_null("EvaVisorHUD/HypoxiaRescueOverlay") as Control
	_assert(rescue_ov != null and rescue_ov.visible, "Hypoxia recovery overlay displays after SEV-1 rescue")
	eva.update_visuals(EvaSuitControllerScript.RESCUE_FADE_DURATION_S + 0.2, false, false)
	_assert(rescue_ov != null and not rescue_ov.visible, "Hypoxia recovery overlay fades out cleanly without soft-locking")

	eva.disconnect("emergency_rescue_triggered", on_rescue)


func _test_state_dict_and_player_roundtrip(player: CharacterBody3D, eva: EvaSuitControllerScript) -> void:
	print("[Test 8] Lossless JSON get_state_dict() / load_state_dict() & WalkPlayer serialization round-trip...")
	player.global_position = Vector3(120.0, 0.25, 180.0)
	eva.don_suit(false)
	eva.o2_kg = 0.412
	eva.battery_wh = 735.5
	eva.co2_scrubber_pct = 58.2
	eva.total_eva_distance_m = 1842.5
	eva.emergency_rescues_count = 2
	eva.reset_position_tracking(player.global_position)

	var snap := eva.get_state_dict()
	var json_str := JSON.stringify(snap)
	var parsed_v: Variant = JSON.parse_string(json_str)
	_assert(parsed_v is Dictionary, "get_state_dict() produces clean JSON-serializable Dictionary")
	var parsed: Dictionary = parsed_v as Dictionary

	# Mutate away completely, then restore
	eva.doff_suit(true, true)
	eva.o2_kg = 0.85
	eva.battery_wh = 1200.0
	eva.co2_scrubber_pct = 100.0
	eva.total_eva_distance_m = 0.0
	eva.emergency_rescues_count = 0

	eva.load_state_dict(parsed)
	_assert(eva.suit_donned, "Round-trip restores suit_donned = true")
	_assert(absf(eva.o2_kg - 0.412) < 0.0001, "Round-trip restores o2_kg = 0.412 (got %.4f)" % eva.o2_kg)
	_assert(absf(eva.battery_wh - 735.5) < 0.01, "Round-trip restores battery_wh = 735.5 (got %.2f)" % eva.battery_wh)
	_assert(absf(eva.co2_scrubber_pct - 58.2) < 0.01, "Round-trip restores co2_scrubber_pct = 58.2")
	_assert(absf(eva.total_eva_distance_m - 1842.5) < 0.01, "Round-trip restores total_eva_distance_m = 1842.5")
	_assert(eva.emergency_rescues_count == 2, "Round-trip restores emergency_rescues_count = 2")

	# Full WalkPlayer serialize_player_state / deserialize_player_state round-trip
	var p_state: Dictionary = player.call("serialize_player_state")
	_assert(p_state.has("eva_suit"), "WalkPlayer.serialize_player_state() includes eva_suit payload")
	eva.refill_plss()
	eva.doff_suit(true, false)
	player.call("deserialize_player_state", p_state)
	_assert(
		eva.suit_donned and absf(eva.o2_kg - 0.412) < 0.0001 and absf(eva.battery_wh - 735.5) < 0.01,
		"WalkPlayer.deserialize_player_state() restores embedded eva_suit state cleanly"
	)


func _test_earth_tutorial_disabled() -> void:
	print("[Test 9] Earth Tutorial disables EvaSuitController & hides all visor UI...")
	var packed := load("res://scenes/earth_tutorial.tscn") as PackedScene
	var earth := packed.instantiate()
	root.add_child(earth)
	for _i in range(4):
		await physics_frame

	var ep := earth.get_node_or_null("WalkPlayer") as CharacterBody3D
	var eva_e: EvaSuitControllerScript = ep.call("get_eva_suit_controller") as EvaSuitControllerScript if ep != null else null
	_assert(eva_e != null, "Earth Tutorial WalkPlayer has EvaSuitController node")
	if eva_e != null:
		_assert(not eva_e.enabled and not eva_e.suit_donned, "EvaSuitController is disabled and unsuited in Earth Tutorial")
		var tel := eva_e.get_node_or_null("EvaVisorHUD/PlssTelemetryStrip") as Control
		var prm := eva_e.get_node_or_null("EvaVisorHUD/AirlockSuitPrompt") as Control
		_assert(tel != null and not tel.visible and prm != null and not prm.visible, "All EVA visor HUD widgets remain hidden in Earth Tutorial")

	earth.queue_free()
	await process_frame
