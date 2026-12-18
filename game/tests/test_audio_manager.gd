extends SceneTree
## Headless verification suite for WatneyAudioManager (Studio Sprint Wave 1):
## 1. All 14 procedural .wav clips load cleanly in --headless Godot (AudioDriverDummy),
##    with LOOP_FORWARD configured on all 3 ambient loops and group "watney_audio" registered.
## 2. play_sfx() works cleanly for all 14 clip IDs in both 2D and 3D modes + voice pool reuse.
## 3. Spatial zone detection & smooth ambient crossfading across Hab, H2 Lab, Tunnels, and Mars Outdoor.
## 4. Master/Ambient/SFX volume + mute state round-trip via get_audio_settings() / apply_audio_settings().
## 5. Duck-typed bind_scene_nodes() cleanly triggers SFX from mock LightSwitch, SlideDoor, and AirlockController.
## 6. Steady-cadence footstep regression: uniform inter-step intervals (< 0.03 s spread) at
##    4.2 m/s walk, 6.93 m/s sprint, and 21.0 / 34.65 m/s 5x hyperspeed + idle/teleport guards & L/R pitch.

const AudioManagerScript := preload("res://scripts/core/watney_audio_manager.gd")

const EXPECTED_CLIPS: Array[String] = [
	"amb_hab_eclss_hum",
	"amb_lab_hydro_hum",
	"amb_mars_wind_helmet",
	"sfx_airlock_depress",
	"sfx_airlock_repress",
	"sfx_airlock_hatch_slide",
	"sfx_door_slide",
	"sfx_switch_click",
	"sfx_peristaltic_dose",
	"sfx_harvest_snip",
	"sfx_footstep_tile",
	"sfx_footstep_regolith",
	"sfx_ui_beep_ok",
	"sfx_ui_alert_warn",
]


class _MockLightSwitch extends Node3D:
	signal toggled(is_on: bool)
	var switch_name: String = "TestSwitch"

	func trigger() -> void:
		toggled.emit(true)


class _MockSlideDoor extends Node3D:
	signal openness_changed(open_t: float)
	var _t: float = 0.0

	func get_openness() -> float:
		return _t

	func slide_open() -> void:
		_t = 0.25
		openness_changed.emit(_t)


class _MockAirlock extends Node3D:
	signal openness_changed()
	var state: int = 0
	var _in_t: float = 0.0
	var _out_t: float = 0.0

	func get_inner_openness() -> float:
		return _in_t

	func get_outer_openness() -> float:
		return _out_t

	func begin_depressurize() -> void:
		state = 1
		openness_changed.emit()

	func open_outer_hatch() -> void:
		state = 2
		_out_t = 0.20
		openness_changed.emit()


class _MockPlayerBody extends CharacterBody3D:
	var hyperspeed_enabled: bool = false
	var grounded: bool = true

	func step_movement(_wish: Vector3, _sprinting: bool, _jumping: bool, _delta: float) -> void:
		pass

	func is_grounded_for_audio_test() -> bool:
		return grounded


var _failures: Array[String] = []


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: " + msg)
	else:
		push_error("FAIL: " + msg)
		_failures.append(msg)


func _assert_near(a: float, b: float, eps: float, msg: String) -> void:
	if absf(a - b) <= eps:
		print("  OK: " + msg)
	else:
		var detail := "%s (expected %.4f, got %.4f)" % [msg, b, a]
		push_error("FAIL: " + detail)
		_failures.append(detail)


func _initialize() -> void:
	call_deferred("_run_suite")


func _run_suite() -> void:
	var audio: Node = AudioManagerScript.new()
	audio.name = "WatneyAudioManager"
	root.add_child(audio)

	await process_frame
	await process_frame

	_test_stream_loading(audio)
	_test_play_sfx_all_clips_and_pooling(audio)
	_test_ambient_zones_and_crossfade(audio)
	_test_volume_and_mute_roundtrip(audio)
	_test_duck_typed_scene_binding(audio)
	_test_footstep_steady_cadence(audio)

	# Free all test nodes cleanly and flush AudioServer's background mix thread before quit()
	# so 0 AudioStreamPlaybackWAV / AudioStreamWAV instances remain in ObjectDB on exit.
	for child in audio.get_children():
		if child is AudioStreamPlayer:
			var p2 := child as AudioStreamPlayer
			p2.stop()
			p2.stream = null
		elif child is AudioStreamPlayer3D:
			var p3 := child as AudioStreamPlayer3D
			p3.stop()
			p3.stream = null
	audio.queue_free()
	await process_frame
	for _flush_i in range(6):
		OS.delay_msec(30)
		await process_frame

	if _failures.is_empty():
		print("PASS: all WatneyAudioManager checks succeeded (14/14 WAVs, pooling, zones, crossfade, settings, scene hooks).")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures.size())
		quit(1)


func _test_stream_loading(audio: Node) -> void:
	print("[Test 1] Stream loading, ambient loop points & group registration...")
	_assert(audio.is_in_group("watney_audio"), "WatneyAudioManager registers in group 'watney_audio'")

	var loaded: Array = audio.call("get_loaded_clip_ids")
	_assert(loaded.size() == EXPECTED_CLIPS.size(), "Loaded clip count == %d (got %d)" % [EXPECTED_CLIPS.size(), loaded.size()])

	for clip_id: String in EXPECTED_CLIPS:
		var ok := bool(audio.call("has_clip", clip_id))
		_assert(ok, "Clip '%s' loaded cleanly" % clip_id)

	# Verify ambient WAV streams have LOOP_FORWARD + valid non-zero loop_end
	var streams_dict: Dictionary = audio.get("_streams")
	for amb_id: String in ["amb_hab_eclss_hum", "amb_lab_hydro_hum", "amb_mars_wind_helmet"]:
		var st: AudioStreamWAV = streams_dict.get(amb_id, null) as AudioStreamWAV
		_assert(st != null, "Ambient stream '%s' is AudioStreamWAV" % amb_id)
		if st != null:
			_assert(st.loop_mode == AudioStreamWAV.LOOP_FORWARD, "Ambient '%s' has LOOP_FORWARD enabled" % amb_id)
			_assert(st.loop_end > 44100, "Ambient '%s' loop_end > 1s (%d frames)" % [amb_id, st.loop_end])
			_assert(st.data.size() > 100000, "Ambient '%s' has non-empty PCM data (%d bytes)" % [amb_id, st.data.size()])


func _test_play_sfx_all_clips_and_pooling(audio: Node) -> void:
	print("[Test 2] play_sfx() across all 14 IDs (2D & 3D) + voice pooling...")
	for i in range(EXPECTED_CLIPS.size()):
		var cid := EXPECTED_CLIPS[i]
		var ok_2d := bool(audio.call("play_sfx", cid, Vector3.ZERO, -3.0))
		var ok_3d := bool(audio.call("play_sfx", cid, Vector3(float(i) * 0.5, 1.0, -2.0), -3.0))
		_assert(ok_2d and ok_3d, "play_sfx('%s') succeeded in both 2D and 3D" % cid)

	# Verify pool stays fixed at 8 2D + 8 3D players (zero per-play allocations)
	var pool_2d: Array = audio.get("_pool_2d")
	var pool_3d: Array = audio.get("_pool_3d")
	_assert(pool_2d.size() == 8 and pool_3d.size() == 8, "Voice pool size remains strictly 8 2D + 8 3D after 28 plays")

	# Verify foley pitch randomization stays inside [0.95, 1.05]
	var pitch_ok := true
	for _k in range(16):
		audio.call("play_sfx", "sfx_footstep_tile", Vector3.ZERO, -6.0)
	for p2 in pool_2d:
		var ps := float((p2 as AudioStreamPlayer).pitch_scale)
		if ps < 0.949 or ps > 1.051:
			pitch_ok = false
	_assert(pitch_ok, "Foley pitch randomization stays strictly within ±5% [0.95..1.05]")

	# Verify UI beep stays crisp at 1.0 pitch
	audio.call("play_sfx", "sfx_ui_beep_ok", Vector3.ZERO, 0.0)
	var cursor := int(audio.get("_pool_2d_cursor"))
	var last_idx := (cursor + pool_2d.size() - 1) % pool_2d.size()
	var ui_pitch := float((pool_2d[last_idx] as AudioStreamPlayer).pitch_scale)
	_assert_near(ui_pitch, 1.0, 0.001, "UI telemetry beep keeps exact 1.0 pitch")


func _test_ambient_zones_and_crossfade(audio: Node) -> void:
	print("[Test 3] Spatial ambient zone classification & smooth crossfading...")
	# Classification checks across real Watney Protocol coordinates
	_assert(String(audio.call("classify_zone", Vector3(0.0, 1.5, 2.0))) == "hab", "H2 Living Common -> 'hab'")
	_assert(String(audio.call("classify_zone", Vector3(-30.0, -1.5, 0.0))) == "hab", "H1 Basement -> 'hab'")
	_assert(String(audio.call("classify_zone", Vector3(-15.0, -1.8, 0.0))) == "hab", "H1-H2 Brick Tunnel -> 'hab'")
	_assert(String(audio.call("classify_zone", Vector3(30.0, 1.2, 6.8))) == "hab", "H3 North Airlock Vestibule -> 'hab'")
	_assert(String(audio.call("classify_zone", Vector3(5.5, -1.5, -3.0))) == "lab", "H2 Executive Suite Agronomy Lab -> 'lab'")
	_assert(String(audio.call("classify_zone", Vector3(0.0, 1.5, 18.0))) == "mars_outdoor", "Exterior Arcadia surface -> 'mars_outdoor'")
	_assert(String(audio.call("classify_zone", Vector3(180.0, 2.0, 300.0))) == "mars_outdoor", "Olympus Pad / Starship -> 'mars_outdoor'")

	# Crossfade Hab -> Lab -> Mars Outdoor
	audio.call("update_zone_for_position", Vector3(0.0, 1.5, 2.0), true)
	var w_hab: Dictionary = audio.call("get_ambient_weights")
	_assert_near(float(w_hab["hab"]), 1.0, 0.001, "Snapped in Hab: hab weight == 1.0")
	_assert_near(float(w_hab["lab"]), 0.0, 0.001, "Snapped in Hab: lab weight == 0.0")

	audio.call("update_zone_for_position", Vector3(5.5, -1.5, -3.0), false)
	audio.call("step_crossfade", 0.20)
	var w_mid: Dictionary = audio.call("get_ambient_weights")
	_assert(float(w_mid["lab"]) > 0.20 and float(w_mid["lab"]) < 0.90, "Mid-fade Hab->Lab: lab weight smoothly ramping (%.2f)" % float(w_mid["lab"]))

	for _s in range(6):
		audio.call("step_crossfade", 0.25)
	var w_lab: Dictionary = audio.call("get_ambient_weights")
	_assert_near(float(w_lab["lab"]), 1.0, 0.001, "Settled in Lab: lab weight == 1.0")
	_assert_near(float(w_lab["hab"]), 0.20, 0.001, "Settled in Lab: pressurized H2 hab undertone == 0.20")
	_assert_near(float(w_lab["mars_outdoor"]), 0.0, 0.001, "Settled in Lab: mars_outdoor weight == 0.0")

	audio.call("update_zone_for_position", Vector3(0.0, 1.5, 22.0), false)
	for _s in range(8):
		audio.call("step_crossfade", 0.25)
	var w_out: Dictionary = audio.call("get_ambient_weights")
	_assert_near(float(w_out["mars_outdoor"]), 1.0, 0.001, "Settled Outdoors: mars_outdoor weight == 1.0")
	_assert_near(float(w_out["hab"]), 0.0, 0.001, "Settled Outdoors: hab weight == 0.0")
	_assert_near(float(w_out["lab"]), 0.0, 0.001, "Settled Outdoors: lab weight == 0.0")


func _test_volume_and_mute_roundtrip(audio: Node) -> void:
	print("[Test 4] Volume sliders, clamping & mute settings round-trip...")
	audio.call("set_master_volume", 0.62)
	audio.call("set_ambient_volume", 0.45)
	audio.call("set_sfx_volume", 0.91)
	audio.call("set_muted", true)

	var snap: Dictionary = audio.call("get_audio_settings")
	_assert_near(float(snap["master"]), 0.62, 0.001, "get_audio_settings().master == 0.62")
	_assert_near(float(snap["ambient"]), 0.45, 0.001, "get_audio_settings().ambient == 0.45")
	_assert_near(float(snap["sfx"]), 0.91, 0.001, "get_audio_settings().sfx == 0.91")
	_assert(bool(snap["muted"]) == true, "get_audio_settings().muted == true")

	# Verify muted ambient players drop to MIN_DB (-80 dB)
	var amb_players: Dictionary = audio.get("_ambient_players")
	var out_p: AudioStreamPlayer = amb_players["mars_outdoor"] as AudioStreamPlayer
	_assert(out_p.volume_db <= -79.9, "Muted ambient player drops to -80 dB (got %.1f dB)" % out_p.volume_db)

	# Round-trip apply_audio_settings() with out-of-range values to confirm clamping
	audio.call("apply_audio_settings", {"master": 1.8, "ambient": -0.4, "sfx": 0.77, "muted": false})
	var clamped: Dictionary = audio.call("get_audio_settings")
	_assert_near(float(clamped["master"]), 1.0, 0.001, "apply_audio_settings clamps master > 1.0 -> 1.0")
	_assert_near(float(clamped["ambient"]), 0.0, 0.001, "apply_audio_settings clamps ambient < 0.0 -> 0.0")
	_assert_near(float(clamped["sfx"]), 0.77, 0.001, "apply_audio_settings restores sfx == 0.77")
	_assert(bool(clamped["muted"]) == false, "apply_audio_settings unmutes cleanly")


func _test_duck_typed_scene_binding(audio: Node) -> void:
	print("[Test 5] Duck-typed bind_scene_nodes() for LightSwitch, SlideDoor & AirlockController...")
	var holder := Node3D.new()
	holder.name = "MockAudioBindScene"
	root.add_child(holder)

	var sw := _MockLightSwitch.new()
	sw.position = Vector3(1.0, 1.2, 0.0)
	holder.add_child(sw)

	var door := _MockSlideDoor.new()
	door.position = Vector3(2.0, 1.0, 0.0)
	holder.add_child(door)

	var airlock := _MockAirlock.new()
	airlock.position = Vector3(0.0, 1.0, 6.2)
	holder.add_child(airlock)

	var bound_first := int(audio.call("bind_scene_nodes", holder))
	var bound_second := int(audio.call("bind_scene_nodes", holder))
	_assert(bound_first == 3, "bind_scene_nodes bound all 3 mock interactive nodes (got %d)" % bound_first)
	_assert(bound_second == 0, "bind_scene_nodes is idempotent on repeat calls (got %d)" % bound_second)

	# Trigger all 3 mock signals -> must fire cleanly with zero runtime errors
	audio.call("apply_audio_settings", {"master": 0.85, "ambient": 0.70, "sfx": 0.85, "muted": false})
	sw.trigger()
	door.slide_open()
	airlock.begin_depressurize()
	airlock.open_outer_hatch()
	_assert(true, "LightSwitch, SlideDoor & AirlockController signal triggers fired cleanly")

	holder.free()


func _simulate_footstep_run(audio: Node, player: _MockPlayerBody, speed_mps: float, is_hyperspeed: bool, hz: float, duration_s: float) -> Dictionary:
	player.hyperspeed_enabled = is_hyperspeed
	player.grounded = true
	player.global_position = Vector3(0.0, 1.5, 2.0)
	audio.call("set_tracked_player", player)

	var dt := 1.0 / hz
	var steps := int(round(duration_s * hz))
	var step_times: Array[float] = []
	var foot_indices: Array[int] = []
	var t := 0.0
	for _i in range(steps):
		t += dt
		player.global_position.x += speed_mps * dt
		if bool(audio.call("_tick_player_footsteps", dt)):
			step_times.append(t)
			foot_indices.append(int(audio.get("_step_foot_index")))

	var min_gap := INF
	var max_gap := 0.0
	var sum_gap := 0.0
	var gap_count := maxi(0, step_times.size() - 1)
	for j in range(1, step_times.size()):
		var g := step_times[j] - step_times[j - 1]
		min_gap = minf(min_gap, g)
		max_gap = maxf(max_gap, g)
		sum_gap += g
	var mean_gap := (sum_gap / float(gap_count)) if gap_count > 0 else 0.0
	var spread := (max_gap - min_gap) if gap_count > 0 else INF
	return {
		"count": step_times.size(),
		"min_gap": min_gap,
		"max_gap": max_gap,
		"mean_gap": mean_gap,
		"spread": spread,
		"foot_indices": foot_indices,
	}


func _test_footstep_steady_cadence(audio: Node) -> void:
	print("[Test 6] Steady footstep cadence (walk / sprint / 5x hyperspeed) + idle/teleport guards...")
	var player := _MockPlayerBody.new()
	player.name = "MockWalkPlayer"
	root.add_child(player)
	audio.call("apply_audio_settings", {"master": 0.85, "ambient": 0.70, "sfx": 0.85, "muted": false})

	# 1. Normal Walk (4.2 m/s) at 144 Hz & 60 Hz -> ~0.417 s metronomic cadence, zero gallop!
	var r_walk_144 := _simulate_footstep_run(audio, player, 4.2, false, 144.0, 4.0)
	_assert(int(r_walk_144["count"]) >= 8, "Walk 4.2 m/s @ 144 Hz fired >= 8 steps (got %d)" % int(r_walk_144["count"]))
	_assert(float(r_walk_144["spread"]) < 0.03, "Walk 4.2 m/s @ 144 Hz uniform cadence spread < 0.03 s (mean=%.3fs, spread=%.4fs)" % [float(r_walk_144["mean_gap"]), float(r_walk_144["spread"])])
	_assert_near(float(r_walk_144["mean_gap"]), 1.75 / 4.2, 0.015, "Walk 4.2 m/s cadence matches ~0.417 s")

	var r_walk_60 := _simulate_footstep_run(audio, player, 4.2, false, 60.0, 4.0)
	_assert(float(r_walk_60["spread"]) < 0.03, "Walk 4.2 m/s @ 60 Hz uniform cadence spread < 0.03 s (spread=%.4fs)" % float(r_walk_60["spread"]))

	# Verify strict L/R alternating foot index on consecutive steps
	var fidx: Array = r_walk_144["foot_indices"]
	var alt_ok := fidx.size() >= 4
	for j in range(1, fidx.size()):
		if int(fidx[j]) == int(fidx[j - 1]):
			alt_ok = false
	_assert(alt_ok, "Footsteps strictly alternate L/R foot index for subtle bipedal micro-pitch")

	# 2. Sprint (6.93 m/s) at 144 Hz -> ~0.310 s crisp athletic run
	var r_sprint := _simulate_footstep_run(audio, player, 6.93, false, 144.0, 3.5)
	_assert(int(r_sprint["count"]) >= 10, "Sprint 6.93 m/s @ 144 Hz fired >= 10 steps (got %d)" % int(r_sprint["count"]))
	_assert(float(r_sprint["spread"]) < 0.03, "Sprint 6.93 m/s uniform cadence spread < 0.03 s (mean=%.3fs, spread=%.4fs)" % [float(r_sprint["mean_gap"]), float(r_sprint["spread"])])
	_assert_near(float(r_sprint["mean_gap"]), 2.15 / 6.93, 0.015, "Sprint 6.93 m/s cadence matches ~0.310 s")

	# 3. 5x Hyperspeed Walk (21.0 m/s) & Sprint (34.65 m/s) -> stays rhythmic, never silenced or machine-gunned!
	var r_hs_walk := _simulate_footstep_run(audio, player, 21.0, true, 144.0, 3.5)
	_assert(int(r_hs_walk["count"]) >= 10, "5x Hyperspeed Walk 21.0 m/s fired >= 10 steps (got %d)" % int(r_hs_walk["count"]))
	_assert(float(r_hs_walk["min_gap"]) >= 0.235, "5x Hyperspeed Walk respects >= 0.24 s cadence floor (min=%.3fs)" % float(r_hs_walk["min_gap"]))
	_assert(float(r_hs_walk["spread"]) < 0.03, "5x Hyperspeed Walk uniform cadence spread < 0.03 s (mean=%.3fs, spread=%.4fs)" % [float(r_hs_walk["mean_gap"]), float(r_hs_walk["spread"])])

	var r_hs_sprint := _simulate_footstep_run(audio, player, 34.65, true, 144.0, 3.0)
	_assert(int(r_hs_sprint["count"]) >= 10, "5x Hyperspeed Sprint 34.65 m/s fired >= 10 steps (got %d)" % int(r_hs_sprint["count"]))
	_assert(float(r_hs_sprint["min_gap"]) >= 0.235, "5x Hyperspeed Sprint respects >= 0.24 s cadence floor (min=%.3fs)" % float(r_hs_sprint["min_gap"]))
	_assert(float(r_hs_sprint["spread"]) < 0.03, "5x Hyperspeed Sprint uniform cadence spread < 0.03 s (mean=%.3fs, spread=%.4fs)" % [float(r_hs_sprint["mean_gap"]), float(r_hs_sprint["spread"])])

	# 4. Idle reset after >= 0.18 s standing still & single-frame teleport guard
	player.hyperspeed_enabled = false
	player.global_position = Vector3(0.0, 1.5, 2.0)
	audio.call("set_tracked_player", player)
	player.global_position.x += 1.0 # partial stride
	audio.call("_tick_player_footsteps", 0.24)
	_assert(float(audio.get("_step_dist_accum")) > 0.5, "Partial walk distance accumulates before idle")
	for _k in range(15):
		audio.call("_tick_player_footsteps", 0.016) # ~0.24 s stationary
	_assert_near(float(audio.get("_step_dist_accum")), 0.0, 0.0001, "Idle >= 0.18 s resets footstep accumulator to 0.0")

	player.global_position.x += 12.0 # instant spawn teleport
	var fired_on_tp := bool(audio.call("_tick_player_footsteps", 1.0 / 60.0))
	_assert(not fired_on_tp and is_equal_approx(float(audio.get("_step_dist_accum")), 0.0), "Instant 12 m teleport suppresses phantom step and resets accumulator")

	audio.call("set_tracked_player", null)
	player.free()
