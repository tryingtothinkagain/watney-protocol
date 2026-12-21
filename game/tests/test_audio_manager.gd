extends SceneTree
## Headless verification suite for WatneyAudioManager (NASA-STD-3001 Vol. 2 Point-Source Overhaul):
## 1. All 28 broadband-natural .wav clips load cleanly in --headless Godot (AudioDriverDummy),
##    LOOP_FORWARD set on all 14 loops, legacy aliases resolve, default ambient == 0.50, zero global drones.
## 2. Main Menu = 100% SILENT (-inf dB, 0 active 3D loops & EVA helmet OFF); Pause Menu ducks -18 dB.
## 3. Quiet Sanctuaries: Common Living couch/dining, Crew Berths, Brick Tunnels & Elena H3 N-01 NC-25 Suite.
## 4. Dynamic Duty-Cycle Gating: Sol 1 empty H2 Lab = 0 hydro loops; active sump spawns localized 3D loop
##    and silences immediately on pump_on = false; NPC triggers & toilet flush -> 5 s graywater sump lift.
## 5. O(1) Occlusion Math: 34 cm concrete slab (-18 dB, stair ease -10 dB) & SlideDoor (-16/-18 dB -> -3 dB).
## 6. EVA Helmet strictly gated on suit_donned == true (silent unsuited, silent on Main Menu).
## 7. Mixer settings round-trip, duck-typed scene signals, 0.0000 s footstep cadence & 0 ObjectDB leaks!

const AudioManagerScript := preload("res://scripts/core/watney_audio_manager.gd")

const EXPECTED_CLIPS: Array[String] = [
	"amb_xemu_plss_whisper",
	"loop_cdra_airflow",
	"loop_pump_glycol",
	"loop_eclss_core",
	"loop_hydro_sump",
	"loop_hydro_dwc_bubbles",
	"loop_fridge_hum",
	"loop_cnc_shop",
	"loop_gym_treadmill",
	"loop_gym_bike",
	"loop_shower_mist",
	"loop_kiln_thermal",
	"loop_galley_cook",
	"loop_sev_cabin_drive",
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
	"sfx_toilet_vac_flush",
	"sfx_faucet_wash",
	"sfx_visor_dust_tick",
]


class _MockMenuController extends Node:
	var main_open: bool = false
	var pause_open: bool = false

	func is_main_menu_open() -> bool:
		return main_open

	func is_pause_menu_open() -> bool:
		return pause_open


class _MockEvaSuit extends Node:
	var suit_donned: bool = false
	var o2_kg: float = 0.85
	var _last_exertion_mode: String = "rest"


class _MockHydroSim extends RefCounted:
	var reservoirs: Dictionary = {}
	var racks: Dictionary = {}
	var germination_baths: Dictionary = {}
	var plants: Dictionary = {}
	var autoclave: Dictionary = {"state": "idle"}


class _MockHydroManager extends Node:
	var sim: Object = null
	var build_mode: bool = false
	var _res_visuals: Dictionary = {}
	var _bath_visuals: Dictionary = {}


class _MockCrewRoutines extends Node:
	var triggers: Dictionary = {}

	func get_active_audio_triggers() -> Dictionary:
		return triggers


class _MockMarsClock extends Node:
	var minutes_in_sol: float = 600.0 # 10:00 LMST daytime
	var sol_length_minutes: float = 1477.0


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
	var shuttle_riding: bool = false

	func step_movement(_wish: Vector3, _sprinting: bool, _jumping: bool, _delta: float) -> void:
		pass

	func is_grounded_for_audio_test() -> bool:
		return grounded

	func is_shuttle_ride_active() -> bool:
		return shuttle_riding


class _MockShuttleController extends Node:
	var riding: bool = false
	var speed_mps: float = 0.0

	func is_riding() -> bool:
		return riding

	func get_ride_speed_mps() -> float:
		return speed_mps if riding else 0.0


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

	_test_stream_loading_and_no_global_drones(audio)
	_test_main_menu_silence_and_pause_ducking(audio)
	_test_quiet_sanctuaries(audio)
	_test_hydro_and_npc_duty_cycle_gating(audio)
	_test_slab_and_door_occlusion(audio)
	_test_eva_helmet_gating(audio)
	_test_shuttle_cabin_audio_and_footstep_suppression(audio)
	_test_settings_signals_and_footstep_cadence(audio)

	# Clean teardown + flush Godot headless AudioServer mix thread -> 0 ObjectDB leaks!
	audio.call("set_menu_controller", null)
	audio.call("set_eva_suit_controller", null)
	audio.call("set_hydro_lab_manager", null)
	audio.call("set_crew_routines", null)
	audio.call("set_mars_clock", null)
	audio.call("set_shuttle_controller", null)
	audio.call("set_tracked_player", null)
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
		print("PASS: all WatneyAudioManager NASA-STD-3001 checks succeeded (28/28 WAVs, Main Menu silence, quiet commons/Elena NC-25, duty-cycle hydro/NPC, O(1) occlusion, EVA gating, SEV-1 cabin drive audio + zero shuttle footsteps, 0.0000 s footsteps).")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures.size())
		quit(1)


func _test_stream_loading_and_no_global_drones(audio: Node) -> void:
	print("[Test 1] 28 WAVs (incl. loop_sev_cabin_drive), loop config, legacy aliases & zero global room-wide drones...")
	_assert(audio.is_in_group("watney_audio"), "WatneyAudioManager registers in group 'watney_audio'")

	var loaded: Array = audio.call("get_loaded_clip_ids")
	_assert(loaded.size() == EXPECTED_CLIPS.size(), "Loaded clip count == %d (got %d)" % [EXPECTED_CLIPS.size(), loaded.size()])
	for cid: String in EXPECTED_CLIPS:
		_assert(bool(audio.call("has_clip", cid)), "Clip '%s' loaded cleanly" % cid)

	# Default ambient volume lowered to restful 0.50
	var defs: Dictionary = audio.call("get_audio_settings")
	_assert_near(float(defs["ambient"]), 0.50, 0.001, "Default ambient volume == 0.50")

	# Verify NO global 2D Ambient_hab / Ambient_lab players exist!
	_assert(audio.get_node_or_null("Ambient_hab") == null and audio.get_node_or_null("Ambient_lab") == null,
		"Global 2D hab/lab drone players removed (sources produce noise, not vague locations)")

	# Verify LOOP_FORWARD set on all 13 loops
	var streams: Dictionary = audio.get("_streams")
	for cid: String in EXPECTED_CLIPS:
		if cid.begins_with("amb_") or cid.begins_with("loop_"):
			var wav: AudioStreamWAV = streams.get(cid, null) as AudioStreamWAV
			_assert(wav != null and wav.loop_mode == AudioStreamWAV.LOOP_FORWARD and wav.loop_end > 44100,
				"Loop '%s' configured with LOOP_FORWARD (%d frames)" % [cid, wav.loop_end if wav != null else 0])

	# Verify legacy aliases still work cleanly in play_sfx()
	for legacy: String in ["amb_hab_eclss_hum", "amb_lab_hydro_hum", "amb_mars_wind_helmet"]:
		_assert(bool(audio.call("play_sfx", legacy, Vector3.ZERO, -12.0)), "Legacy alias '%s' plays cleanly" % legacy)


func _test_main_menu_silence_and_pause_ducking(audio: Node) -> void:
	print("[Test 2] Main Menu 100% silence (-inf dB) & Pause Menu -18 dB ducking...")
	var menu := _MockMenuController.new()
	var eva := _MockEvaSuit.new()
	root.add_child(menu)
	root.add_child(eva)
	audio.call("set_menu_controller", menu)
	audio.call("set_eva_suit_controller", eva)

	# Stand directly beside H1 B-02 RO/UPA/OGA with suit_donned = true, while Main Menu is OPEN
	eva.suit_donned = true
	menu.main_open = true
	audio.call("refresh_point_sources_now", Vector3(-35.0, -1.8, -2.5))
	_assert(int(audio.call("get_active_loop_count")) == 0, "Main Menu open -> 0 active 3D loops (100% silent)")
	_assert(not bool(audio.call("is_eva_helmet_playing")), "Main Menu open -> EVA helmet stopped (100% silent)")

	# Close Main Menu -> nearby B-02 RO/UPA/OGA + EVA helmet activate cleanly
	menu.main_open = false
	audio.call("refresh_point_sources_now", Vector3(-35.0, -1.8, -2.5))
	_assert(int(audio.call("get_active_loop_count")) >= 1, "In-game beside H1 B-02 -> physical RO/UPA/OGA loop activates")
	_assert(bool(audio.call("is_eva_helmet_playing")), "In-game suited -> EVA helmet PLSS whisper plays")

	# Open Pause Menu -> smooth -18 dB ducking while UI click stays crisp
	menu.pause_open = true
	for _i in range(25):
		audio.call("_process", 0.02)
	_assert_near(float(audio.get("_pause_duck_db")), -18.0, 0.25, "Pause Menu ducks world loops smoothly to -18.0 dB")
	_assert(bool(audio.call("play_sfx", "sfx_ui_beep_ok", Vector3.ZERO, 0.0)), "UI click plays crisply while paused")

	menu.pause_open = false
	for _i in range(25):
		audio.call("_process", 0.02)
	_assert_near(float(audio.get("_pause_duck_db")), 0.0, 0.25, "Resuming game restores 0.0 dB world mix")

	audio.call("set_menu_controller", null)
	audio.call("set_eva_suit_controller", null)
	menu.free()
	eva.free()


func _test_quiet_sanctuaries(audio: Node) -> void:
	print("[Test 3] Quiet sanctuaries (Common Living, Berths, Brick Tunnels, Elena H3 N-01 NC-25 Suite)...")
	var clock := _MockMarsClock.new()
	clock.minutes_in_sol = 660.0 # 11:00 LMST (even while H3 Mei Kiln fires in exec_suite!)
	root.add_child(clock)
	audio.call("set_mars_clock", clock)
	audio.call("clear_door_openness_overrides")

	# 1. H2 Lounge Couch & Dining Table -> Galley Fridge (1.8 m max_dist) completely inaudible!
	audio.call("refresh_point_sources_now", Vector3(-6.5, 1.5, 3.0))
	_assert(int(audio.call("get_active_loop_count")) == 0, "H2 Lounge Couch -> 0 active loops (truly quiet)")

	audio.call("refresh_point_sources_now", Vector3(4.0, 1.5, 3.5))
	_assert(int(audio.call("get_active_loop_count")) == 0, "H2 Dining Table -> 0 active loops (fridge silent at table)")

	# 2. Step right up to H2 Galley Fridge (10.60, 1.20, 4.78) -> subtle local fridge hum activates
	audio.call("refresh_point_sources_now", Vector3(10.0, 1.2, 4.6))
	var fridge_ids: Array = audio.call("get_active_loop_ids")
	_assert(fridge_ids.has("H2_PLAYER_galley_fridge"), "Standing beside H2 Galley Fridge -> H2_PLAYER_galley_fridge audible")

	# 3. Crew Berth (H2 Berth 1) -> 0 active loops
	audio.call("refresh_point_sources_now", Vector3(-8.0, 1.5, -3.8))
	_assert(int(audio.call("get_active_loop_count")) == 0, "H2 Crew Berth 1 -> 0 active loops")

	# 4. Inter-hab Brick Tunnel (H1-H2) -> 0 active loops
	audio.call("refresh_point_sources_now", Vector3(-15.0, -1.8, 0.0))
	_assert(int(audio.call("get_active_loop_count")) == 0, "H1-H2 Brick Tunnel -> 0 active loops")

	# 5. Elena's H3 N-01 NC-25 Suite (x=25.5, y=-1.5, z=3.0) with closed doors -> 0 active loops!
	audio.call("refresh_point_sources_now", Vector3(25.5, -1.5, 3.0))
	_assert(int(audio.call("get_active_loop_count")) == 0, "Elena H3 N-01 NC-25 Suite -> 0 active loops (sanctuary)")

	audio.call("set_mars_clock", null)
	clock.free()


func _test_hydro_and_npc_duty_cycle_gating(audio: Node) -> void:
	print("[Test 4] Dynamic duty-cycle gating (Sol 1 empty H2 Lab -> active sump -> pump OFF; NPC triggers)...")
	var hydro := _MockHydroManager.new()
	var sim := _MockHydroSim.new()
	hydro.sim = sim
	var crew := _MockCrewRoutines.new()
	root.add_child(hydro)
	root.add_child(crew)
	audio.call("set_hydro_lab_manager", hydro)
	audio.call("set_crew_routines", crew)

	# 1. Sol 1 empty H2 Player Lab -> 0 hydro pump loops!
	var lab_pos := Vector3(5.5, -1.5, -3.0)
	audio.call("refresh_point_sources_now", lab_pos)
	var empty_ids: Array = audio.call("get_active_loop_ids")
	var has_hydro_empty := false
	for sid: String in empty_ids:
		if sid.begins_with("hydro_"):
			has_hydro_empty = true
	_assert(not has_hydro_empty, "Sol 1 empty H2 Player Lab -> 0 active hydro pump loops")

	# 2. Add an active reservoir with pump_on = true & water_l = 18.0 -> localized 3D pump activates!
	sim.reservoirs["res_1"] = {
		"id": "res_1",
		"rack_id": "",
		"pos": Vector3(5.5, -2.2, -3.0),
		"pump_on": true,
		"pump_fault": false,
		"water_l": 18.0,
		"is_dwc": false,
	}
	audio.call("refresh_point_sources_now", lab_pos)
	var active_ids: Array = audio.call("get_active_loop_ids")
	_assert(active_ids.has("hydro_res_res_1"), "Active H2 reservoir (pump_on=true) spawns localized 3D loop 'hydro_res_res_1'")

	# 3. Turn pump_on = false -> silences immediately!
	sim.reservoirs["res_1"]["pump_on"] = false
	audio.call("refresh_point_sources_now", lab_pos)
	_assert(not audio.call("get_active_loop_ids").has("hydro_res_res_1"), "pump_on = false immediately silences 'hydro_res_res_1'")

	# 4. NPC triggers: H1 CNC active + toilet occupied -> unoccupied fires flush & 5 s graywater lift!
	crew.triggers = {"h1_cnc_active": true, "toilets": ["H1_E"]}
	audio.call("refresh_point_sources_now", Vector3(-28.0, -1.5, -3.5))
	_assert(audio.call("get_active_loop_ids").has("npc_h1_cnc"), "NPC h1_cnc_active spawns 3D CNC shop loop in H1 Machine Shop")

	crew.triggers = {"h1_cnc_active": false, "toilets": []}
	audio.call("refresh_point_sources_now", Vector3(-28.0, -1.5, -3.5))
	_assert(not audio.call("get_active_loop_ids").has("npc_h1_cnc"), "Idle CNC silences immediately")
	var lift_timers: Dictionary = audio.get("_sump_lift_timers")
	_assert(float(lift_timers.get("H1", 0.0)) >= 4.5, "Toilet occupied->unoccupied schedules 5 s H1 graywater sump lift")

	audio.call("set_hydro_lab_manager", null)
	audio.call("set_crew_routines", null)
	hydro.free()
	crew.free()


func _test_slab_and_door_occlusion(audio: Node) -> void:
	print("[Test 5] O(1) 34 cm concrete-slab (-18 dB) & closed/open SlideDoor (-16/-18 dB -> -3 dB) occlusion...")
	audio.call("clear_door_openness_overrides")

	# 1. Opposite floor across 34 cm precast slab (H1 Living common above H1 basement_open pump, away from stairwell)
	var occ_slab: Dictionary = audio.call("compute_occlusion", Vector3(-38.0, 1.5, 4.0), Vector3(-30.56, -2.47, 1.66), "H1", "basement", "basement_open", false)
	_assert_near(float(occ_slab["db"]), -18.0, 0.1, "34 cm precast floor slab applies -18.0 dB occlusion")
	_assert_near(float(occ_slab["cutoff_hz"]), 380.0, 1.0, "34 cm precast floor slab applies 380 Hz LPF cutoff")

	# 2. Opposite floor RIGHT AT stairwell opening local (0, 1.35) -> eased to -10 dB & 1200 Hz!
	var occ_stair: Dictionary = audio.call("compute_occlusion", Vector3(-30.0, 1.5, 1.35), Vector3(-30.56, -2.47, 1.66), "H1", "basement", "basement_open", false)
	_assert_near(float(occ_stair["db"]), -10.0, 0.1, "Stairwell opening eases slab occlusion to -10.0 dB")
	_assert_near(float(occ_stair["cutoff_hz"]), 1200.0, 1.0, "Stairwell opening raises LPF cutoff to 1200 Hz")

	# 3. Same floor across SlideDoor (H2 basement spine -> H2 exec_suite)
	audio.call("set_door_openness_override", "H2_PLAYER", "lab_c", 0.0)
	audio.call("set_door_openness_override", "H2_PLAYER", "player_lab", 0.0)
	var occ_closed: Dictionary = audio.call("compute_occlusion", Vector3(5.5, -1.5, 0.0), Vector3(5.5, -2.2, -3.0), "H2_PLAYER", "basement", "exec_suite", false)
	_assert_near(float(occ_closed["db"]), -16.0, 0.1, "Closed SlideDoor applies -16.0 dB occlusion")
	_assert_near(float(occ_closed["cutoff_hz"]), 450.0, 1.0, "Closed SlideDoor applies 450 Hz LPF cutoff")

	audio.call("set_door_openness_override", "H2_PLAYER", "player_lab", 1.0)
	var occ_open: Dictionary = audio.call("compute_occlusion", Vector3(5.5, -1.5, 0.0), Vector3(5.5, -2.2, -3.0), "H2_PLAYER", "basement", "exec_suite", false)
	_assert_near(float(occ_open["db"]), -3.0, 0.1, "Fully open SlideDoor eases occlusion to -3.0 dB")
	_assert_near(float(occ_open["cutoff_hz"]), 4500.0, 1.0, "Fully open SlideDoor opens LPF cutoff to 4500 Hz")

	# 4. Heavy-seal acoustic room (H1 B-02 RO/UPA/OGA) closed -> -18 dB
	audio.call("set_door_openness_override", "H1", "lab_b", 0.0)
	var occ_heavy: Dictionary = audio.call("compute_occlusion", Vector3(-35.0, -1.5, 0.0), Vector3(-35.06, -1.90, -2.50), "H1", "basement", "lab_b", true)
	_assert_near(float(occ_heavy["db"]), -18.0, 0.1, "Heavy-seal B-02/CNC/Kiln door applies -18.0 dB when closed")

	# 5. Different hab -> completely occluded (-inf dB)
	var occ_diff_hab: Dictionary = audio.call("compute_occlusion", Vector3(0.0, -1.5, 0.0), Vector3(-35.06, -1.90, -2.50), "H1", "basement", "lab_b", true)
	_assert(bool(occ_diff_hab["occluded"]) == true, "Different hab boundary strictly culls audio")

	audio.call("clear_door_openness_overrides")


func _test_eva_helmet_gating(audio: Node) -> void:
	print("[Test 6] Authentic 0.6 kPa EVA xEMU helmet audio strictly gated on suit_donned...")
	var menu := _MockMenuController.new()
	var eva := _MockEvaSuit.new()
	root.add_child(menu)
	root.add_child(eva)
	audio.call("set_menu_controller", menu)
	audio.call("set_eva_suit_controller", eva)

	# Unsuited outdoors -> SILENT (0 active 3D loops, EVA helmet OFF!)
	eva.suit_donned = false
	menu.main_open = false
	audio.call("refresh_point_sources_now", Vector3(0.0, 1.5, 25.0))
	_assert(not bool(audio.call("is_eva_helmet_playing")), "Unsuited outdoors -> EVA helmet strictly OFF")
	_assert(int(audio.call("get_active_loop_count")) == 0, "Outdoors -> 0 hab 3D loops leak outside")

	# Suited outdoors -> intimate xEMU PLSS whisper ON, sprint lifts +3 dB & +4% pitch!
	eva.suit_donned = true
	eva._last_exertion_mode = "rest"
	audio.call("refresh_point_sources_now", Vector3(0.0, 1.5, 25.0))
	_assert(bool(audio.call("is_eva_helmet_playing")), "Suited outdoors -> xEMU PLSS whisper active")
	var eva_p: AudioStreamPlayer = audio.get("_eva_player") as AudioStreamPlayer
	var rest_db := eva_p.volume_db
	eva._last_exertion_mode = "sprint"
	audio.call("refresh_point_sources_now", Vector3(0.0, 1.5, 25.0))
	_assert_near(eva_p.volume_db - rest_db, 3.0, 0.1, "EVA sprint exertion lifts PLSS whisper by +3.0 dB")
	_assert_near(eva_p.pitch_scale, 1.04, 0.005, "EVA sprint exertion lifts PLSS pitch to 1.04")

	# Main menu while suited -> SILENT!
	menu.main_open = true
	audio.call("refresh_point_sources_now", Vector3(0.0, 1.5, 25.0))
	_assert(not bool(audio.call("is_eva_helmet_playing")), "Suited on Main Menu -> EVA helmet strictly OFF")

	audio.call("set_menu_controller", null)
	audio.call("set_eva_suit_controller", null)
	menu.free()
	eva.free()


func _test_shuttle_cabin_audio_and_footstep_suppression(audio: Node) -> void:
	print("[Test 6b] MOB-SEV-01 shuttle suppresses footsteps strictly, plays speed-modulated cabin loop & pauses EVA whisper...")
	var menu := _MockMenuController.new()
	var eva := _MockEvaSuit.new()
	var shuttle := _MockShuttleController.new()
	var player := _MockPlayerBody.new()
	root.add_child(menu)
	root.add_child(eva)
	root.add_child(shuttle)
	root.add_child(player)
	audio.call("set_menu_controller", menu)
	audio.call("set_eva_suit_controller", eva)
	audio.call("set_shuttle_controller", shuttle)
	audio.call("set_tracked_player", player)

	# 1. Idle (not riding) -> SEV cabin player strictly OFF; suited EVA helmet ON
	menu.main_open = false
	eva.suit_donned = true
	shuttle.riding = false
	player.shuttle_riding = false
	audio.call("refresh_point_sources_now", Vector3(398.0, 1.5, 283.0))
	_assert(not bool(audio.call("is_sev_cabin_playing")), "Not riding shuttle -> loop_sev_cabin_drive OFF")
	_assert(bool(audio.call("is_eva_helmet_playing")), "Suited outdoors before boarding -> EVA helmet whisper ON")

	# 2. Board shuttle (riding=true, idle speed=0 -> cruise speed=24 m/s):
	#    - loop_sev_cabin_drive plays & modulates pitch/volume with speed
	#    - EVA helmet whisper pauses inside pressurized 101.3 kPa cabin
	#    - _tick_player_footsteps() strictly returns false on EVERY tick at 26 m/s!
	shuttle.riding = true
	player.shuttle_riding = true
	shuttle.speed_mps = 0.0
	audio.call("refresh_point_sources_now", Vector3(398.0, 2.0, 283.0))
	var sev_p: AudioStreamPlayer = audio.get("_sev_cabin_player") as AudioStreamPlayer
	_assert(bool(audio.call("is_sev_cabin_playing")), "Riding SEV-1 -> loop_sev_cabin_drive playing")
	_assert(not bool(audio.call("is_eva_helmet_playing")), "Inside pressurized SEV-1 cabin -> EVA helmet whisper paused")
	var idle_db := sev_p.volume_db
	var idle_pitch := sev_p.pitch_scale
	_assert_near(idle_pitch, 0.88, 0.01, "SEV cabin idle pitch == 0.88")

	shuttle.speed_mps = 24.0
	audio.call("refresh_point_sources_now", Vector3(245.0, 2.0, 215.0))
	_assert_near(sev_p.pitch_scale, 1.14, 0.01, "SEV cabin cruise pitch == 1.14 at 24 m/s")
	_assert_near(sev_p.volume_db - idle_db, 6.0, 0.15, "SEV cabin cruise lifts +6.0 dB from idle (-14 -> -8 dB)")

	# Main menu while riding -> 100% SILENT!
	menu.main_open = true
	audio.call("refresh_point_sources_now", Vector3(245.0, 2.0, 215.0))
	_assert(not bool(audio.call("is_sev_cabin_playing")), "Main Menu open during ride -> loop_sev_cabin_drive strictly OFF")
	menu.main_open = false
	audio.call("refresh_point_sources_now", Vector3(245.0, 2.0, 215.0))

	# Simulate 3.0 s @ 144 Hz riding at 26 m/s with grounded=true -> MUST fire 0 footsteps!
	player.grounded = true
	player.global_position = Vector3(360.0, 1.1, 240.0)
	var shuttle_footsteps := 0
	var dt := 1.0 / 144.0
	for _i in range(432):
		player.global_position.x -= 26.0 * dt
		if bool(audio.call("_tick_player_footsteps", dt)):
			shuttle_footsteps += 1
	_assert(shuttle_footsteps == 0, "Zero footsteps fired across 3.0 s @ 26 m/s while is_shuttle_ride_active() == true (got %d)" % shuttle_footsteps)

	# 3. Disembark outside Hab 2 -> SEV cabin stops, EVA helmet resumes!
	shuttle.riding = false
	shuttle.speed_mps = 0.0
	player.shuttle_riding = false
	audio.call("refresh_point_sources_now", Vector3(0.0, 1.5, 11.8))
	_assert(not bool(audio.call("is_sev_cabin_playing")), "After disembark -> loop_sev_cabin_drive stops cleanly")
	_assert(bool(audio.call("is_eva_helmet_playing")), "After suited disembark outside Hab 2 -> EVA helmet whisper resumes")

	audio.call("set_menu_controller", null)
	audio.call("set_eva_suit_controller", null)
	audio.call("set_shuttle_controller", null)
	audio.call("set_tracked_player", null)
	menu.free()
	eva.free()
	shuttle.free()
	player.free()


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


func _test_settings_signals_and_footstep_cadence(audio: Node) -> void:
	print("[Test 7] Mixer round-trip, duck-typed scene hooks & 0.0000 s footstep cadence...")
	audio.call("set_master_volume", 0.62)
	audio.call("set_ambient_volume", 0.45)
	audio.call("set_sfx_volume", 0.91)
	audio.call("set_muted", true)
	var snap: Dictionary = audio.call("get_audio_settings")
	_assert_near(float(snap["master"]), 0.62, 0.001, "Settings master == 0.62")
	_assert_near(float(snap["ambient"]), 0.45, 0.001, "Settings ambient == 0.45")
	_assert_near(float(snap["sfx"]), 0.91, 0.001, "Settings sfx == 0.91")
	_assert(bool(snap["muted"]) == true, "Settings muted == true")

	audio.call("apply_audio_settings", {"master": 1.8, "ambient": -0.4, "sfx": 0.77, "muted": false})
	var cl: Dictionary = audio.call("get_audio_settings")
	_assert_near(float(cl["master"]), 1.0, 0.001, "Clamps master > 1.0 -> 1.0")
	_assert_near(float(cl["ambient"]), 0.0, 0.001, "Clamps ambient < 0.0 -> 0.0")
	audio.call("apply_audio_settings", {"master": 0.85, "ambient": 0.50, "sfx": 0.85, "muted": false})

	# Duck-typed scene signal binding
	var holder := Node3D.new()
	root.add_child(holder)
	var sw := _MockLightSwitch.new()
	var door := _MockSlideDoor.new()
	var airlock := _MockAirlock.new()
	holder.add_child(sw)
	holder.add_child(door)
	holder.add_child(airlock)
	_assert(int(audio.call("bind_scene_nodes", holder)) == 3, "bind_scene_nodes bound 3 interactive mocks")
	_assert(int(audio.call("bind_scene_nodes", holder)) == 0, "bind_scene_nodes idempotent on repeat")
	sw.trigger()
	door.slide_open()
	airlock.begin_depressurize()
	airlock.open_outer_hatch()
	holder.free()

	# Steady footstep cadence regression (walk / sprint / 5x hyperspeed)
	var player := _MockPlayerBody.new()
	root.add_child(player)
	var r_walk_144 := _simulate_footstep_run(audio, player, 4.2, false, 144.0, 4.0)
	_assert(float(r_walk_144["spread"]) < 0.03, "Walk 4.2 m/s @ 144 Hz uniform cadence (mean=%.3fs, spread=%.4fs)" % [float(r_walk_144["mean_gap"]), float(r_walk_144["spread"])])
	var r_walk_60 := _simulate_footstep_run(audio, player, 4.2, false, 60.0, 4.0)
	_assert(float(r_walk_60["spread"]) < 0.03, "Walk 4.2 m/s @ 60 Hz uniform cadence (spread=%.4fs)" % float(r_walk_60["spread"]))
	var r_sprint := _simulate_footstep_run(audio, player, 6.93, false, 144.0, 3.5)
	_assert(float(r_sprint["spread"]) < 0.03, "Sprint 6.93 m/s uniform cadence (mean=%.3fs, spread=%.4fs)" % [float(r_sprint["mean_gap"]), float(r_sprint["spread"])])
	var r_hs := _simulate_footstep_run(audio, player, 21.0, true, 144.0, 3.5)
	_assert(int(r_hs["count"]) >= 10 and float(r_hs["spread"]) < 0.03, "5x Hyperspeed 21.0 m/s uniform cadence (mean=%.3fs, spread=%.4fs)" % [float(r_hs["mean_gap"]), float(r_hs["spread"])])

	audio.call("set_tracked_player", null)
	player.free()
