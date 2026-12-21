class_name WatneyAudioManager
extends Node
## Diegetic Point-Source Audio Engine for Watney Protocol (NASA-STD-3001 Vol. 2).
##
## Core Acoustic Philosophy ("Sources produce noise, not vague locations"):
## - Main Menu (SPLASH / MAIN_MENU / ARRIVAL_CARD): 100% SILENT (-inf dB, reserved for orchestral score).
## - Pause Menu: smoothly ducks world point-sources & EVA helmet by -18 dB while keeping UI clicks crisp.
## - Zero vague room-wide 2D drones: Common Living, Lounge, Galley, Crew Berths, Brick Tunnels, and
##   Elena's H3 N-01 NC-25 Suite are genuinely quiet unless a nearby physical machine is actively running.
## - Physical 3D point-source pool (<= 6 concurrent active loops) with ATTENUATION_INVERSE_SQUARE_DISTANCE,
##   tight unit_size/max_distance, random phase start offsets, distance culling, and O(1) zero-raycast
##   room/SlideDoor/34 cm concrete-slab occlusion evaluated at 4 Hz.
## - Dynamic duty-cycle gating for H2 HydroSim hardware (0 active pumps = 0 sound!), NPC-operated machines
##   (CNC, gym, medbay, science hoods, showers, toilets, galley), and H3 daytime kiln firing.
## - Authentic 0.6 kPa xEMU helmet PLSS airflow whisper strictly gated on `suit_donned == true` + sparse
##   electrostatic visor dust ticks during DUST_STORM outdoors.
## - High-resolution 144 Hz per-frame footstep cadence (0.0000 s spread) with zero per-frame allocations.

signal zone_changed(new_zone: String)
signal settings_changed(settings: Dictionary)

const AUDIO_DIR := "res://assets/audio/"
const GROUP_NAME := "watney_audio"
const POOL_SIZE := 8
const MAX_ACTIVE_3D_LOOPS := 6
const ZONE_POLL_INTERVAL := 0.25 # 4 Hz lightweight spatial zone, source & occlusion evaluation
const PAUSE_DUCK_DB := -18.0
const PAUSE_FADE_SPEED := 6.0
const MIN_DB := -80.0
const CULL_DB_FLOOR := -55.0

const CLIP_IDS: Array[String] = [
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

# Backwards-compatible aliases for legacy Wave 1 clip IDs
const LEGACY_CLIP_ALIASES := {
	"amb_hab_eclss_hum": "loop_cdra_airflow",
	"amb_lab_hydro_hum": "loop_hydro_sump",
	"amb_mars_wind_helmet": "amb_xemu_plss_whisper",
}

const PITCH_VARIED_CLIPS := {
	"sfx_airlock_hatch_slide": true,
	"sfx_door_slide": true,
	"sfx_switch_click": true,
	"sfx_peristaltic_dose": true,
	"sfx_harvest_snip": true,
	"sfx_footstep_tile": true,
	"sfx_footstep_regolith": true,
	"sfx_toilet_vac_flush": true,
	"sfx_faucet_wash": true,
	"sfx_visor_dust_tick": true,
}

# Habitat architecture spatial bounds (aligned with SiteBuilder & HydroLabManager)
const HAB_DEFS: Array[Dictionary] = [
	{"id": "H1", "x": -30.0, "z": 0.0},
	{"id": "H2_PLAYER", "x": 0.0, "z": 0.0},
	{"id": "H3", "x": 30.0, "z": 0.0},
	{"id": "H4", "x": -30.0, "z": 30.0},
	{"id": "H5", "x": 0.0, "z": 30.0},
	{"id": "H6", "x": 30.0, "z": 30.0},
]
const HAB_LOCAL_X_HALF := 11.45
const HAB_LOCAL_Z_MIN := -5.45
const HAB_LOCAL_Z_MAX := 5.85
const HAB_AIRLOCK_Z_MAX := 8.35
const HAB_AIRLOCK_X_HALF := 1.85
const HAB_Y_MIN := -3.20
const HAB_Y_MAX := 4.45
const SLAB_SPLIT_Y := -0.15 # Underside of 34 cm precast concrete inter-floor slab

# H2 Executive Suite Agronomy Lab (B-03 + B-04 unified double-width basement bay)
const H2_LAB_X0 := 0.05
const H2_LAB_X1 := 11.15
const H2_LAB_Z0 := -5.20
const H2_LAB_Z1 := -0.90
const H2_LAB_Y0 := -3.15
const H2_LAB_Y1 := -0.05

# Stairwell acoustic coupling opening (local X=0.0, Z=1.35)
const STAIR_OPENING_LOCAL_XZ := Vector2(0.0, 1.35)
const STAIR_EASE_RADIUS_M := 2.50

# Room-level acoustic constants (NASA-STD-3001 Vol. 2 occlusion model)
const SLAB_OCCLUSION_DB := -18.0
const SLAB_STAIR_EASE_DB := -10.0
const SLAB_CUTOFF_HZ := 380.0
const SLAB_STAIR_CUTOFF_HZ := 1200.0
const DOOR_CLOSED_DB := -16.0
const DOOR_HEAVY_CLOSED_DB := -18.0
const DOOR_OPEN_DB := -3.0
const DOOR_CLOSED_CUTOFF_HZ := 450.0
const DOOR_OPEN_CUTOFF_HZ := 4500.0
const DOUBLE_ROOM_CLOSED_DB := -24.0
const DOUBLE_ROOM_OPEN_DB := -6.0
const DOUBLE_ROOM_CLOSED_CUTOFF_HZ := 320.0
const DOUBLE_ROOM_OPEN_CUTOFF_HZ := 3000.0
const SAME_ROOM_CUTOFF_HZ := 16000.0

# xEMU Helmet PLSS audio constants
const EVA_BASE_DB := -16.0 # Over -18 dBFS clip -> ~-34 dB perceived intimate laminar airflow
const EVA_SPRINT_DB_BOOST := 3.0
const EVA_SPRINT_PITCH := 1.04

# MOB-SEV-01 pressurized rover cabin drive audio constants (101.3 kPa interior)
const SEV_CABIN_IDLE_DB := -14.0
const SEV_CABIN_CRUISE_DB := -8.0
const SEV_CABIN_MIN_PITCH := 0.88
const SEV_CABIN_MAX_PITCH := 1.14
const SEV_CABIN_REF_SPEED_MPS := 24.0

# Footstep cadence constants (exact 144 Hz zero-aliasing athletic stride)
const FOOTSTEP_STRIDE_CROUCH_M := 1.30
const FOOTSTEP_STRIDE_WALK_M := 1.75
const FOOTSTEP_STRIDE_SPRINT_M := 2.15
const FOOTSTEP_CROUCH_SPEED := 2.31
const FOOTSTEP_WALK_SPEED := 4.20
const FOOTSTEP_SPRINT_SPEED := 6.93
const FOOTSTEP_HYPERSPEED_MULT := 5.0
const FOOTSTEP_HYPERSPEED_STRIDE_MULT := 3.6
const FOOTSTEP_MIN_INTERVAL_S := 0.24
const FOOTSTEP_IDLE_RESET_S := 0.18
const FOOTSTEP_MIN_SPEED := 0.15

var _streams: Dictionary = {} # clip_id -> AudioStream
var _clip_durations: Dictionary = {} # clip_id -> float seconds

# Dedicated xEMU Helmet PLSS stereo player (ONLY active when suit_donned && !main_menu && !shuttle_riding)
var _eva_player: AudioStreamPlayer = null
var _eva_exertion_t: float = 0.0
var _dust_tick_timer: float = 1.8

# Dedicated MOB-SEV-01 pressurized cabin drive loop player (active ONLY while riding shuttle && !main_menu)
var _sev_cabin_player: AudioStreamPlayer = null
var _sev_speed_norm: float = 0.0

# Pre-allocated 3D point-source loop pool (strictly <= 6 concurrent active loops!)
var _loop_slots: Array[Dictionary] = [] # [{player: AudioStreamPlayer3D, source_id: String, clip_id: String}]
var _static_emitters: Array[Dictionary] = [] # Precomputed static 24/7 machinery definitions
var _active_loop_ids: Array[String] = []

# One-shot SFX voice pools (8 2D + 8 3D, zero runtime allocations)
var _pool_2d: Array[AudioStreamPlayer] = []
var _pool_3d: Array[AudioStreamPlayer3D] = []
var _pool_2d_cursor: int = 0
var _pool_3d_cursor: int = 0

# Mixer settings (default ambient = 0.50 for genuinely restful NASA-STD-3001 balance!)
var _master_volume: float = 0.85
var _ambient_volume: float = 0.50
var _sfx_volume: float = 0.85
var _muted: bool = false
var _pause_duck_db: float = 0.0

var _current_zone: String = "hab"
var _zone_poll_accum: float = 0.0
var _zone_override_active: bool = false
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

# Cached external scene controllers (duck-typed cleanly, re-resolved only on 4 Hz tick if null)
var _menu_ctrl: Node = null
var _eva_suit: Node = null
var _site_builder: Node = null
var _hydro_mgr: Node = null
var _crew_routines: Node = null
var _mars_clock: Node = null
var _shuttle_ctrl: Node = null
var _economy_ref: Object = null
var _hab_doors_cache: Dictionary = {} # hab_id -> {door_key -> SlideDoor}
var _door_overrides: Dictionary = {}  # "H1:lab_b" -> float (0..1) for deterministic tests

# Dynamic state transition trackers (toilets -> flush + 5 s sump lift; autoclave -> vent burst)
var _prev_active_toilets: Dictionary = {} # stall_key -> true
var _sump_lift_timers: Dictionary = {"H1": 0.0, "H2_PLAYER": 0.0, "H3": 0.0}
var _prev_autoclave_state: String = "idle"

# Duck-typed scene signal tracking & footstep state
var _bound_node_ids: Dictionary = {}
var _door_states: Dictionary = {}
var _airlock_states: Dictionary = {}
var _tracked_player: CharacterBody3D = null
var _tracked_player_has_hyperspeed: bool = false
var _tracked_player_has_test_ground: bool = false
var _tracked_player_has_shuttle_check: bool = false
var _last_step_pos: Vector3 = Vector3.ZERO
var _has_last_step_pos: bool = false
var _step_dist_accum: float = 0.0
var _step_idle_time: float = 0.0
var _step_speed_ema: float = 0.0
var _step_foot_index: int = 0


func _ready() -> void:
	add_to_group(GROUP_NAME)
	_rng.randomize()
	_load_all_streams()
	_build_static_emitter_catalog()
	_build_eva_player()
	_build_sev_cabin_player()
	_build_loop_3d_pool()
	_build_sfx_pools()
	call_deferred("_auto_bind_scene_signals")


func _exit_tree() -> void:
	_stop_all_world_loops()
	if _eva_player != null and is_instance_valid(_eva_player):
		_eva_player.stop()
		_eva_player.stream = null
	if _sev_cabin_player != null and is_instance_valid(_sev_cabin_player):
		_sev_cabin_player.stop()
		_sev_cabin_player.stream = null
	for slot: Dictionary in _loop_slots:
		var lp: AudioStreamPlayer3D = slot["player"] as AudioStreamPlayer3D
		if lp != null and is_instance_valid(lp):
			lp.stop()
			lp.stream = null
	for p2 in _pool_2d:
		if p2 != null and is_instance_valid(p2):
			p2.stop()
			p2.stream = null
	for p3 in _pool_3d:
		if p3 != null and is_instance_valid(p3):
			p3.stop()
			p3.stream = null
	_streams.clear()
	_clip_durations.clear()
	_loop_slots.clear()
	_static_emitters.clear()
	_active_loop_ids.clear()
	_pool_2d.clear()
	_pool_3d.clear()
	_bound_node_ids.clear()
	_door_states.clear()
	_airlock_states.clear()
	_hab_doors_cache.clear()
	_door_overrides.clear()
	_prev_active_toilets.clear()
	_menu_ctrl = null
	_eva_suit = null
	_site_builder = null
	_hydro_mgr = null
	_crew_routines = null
	_mars_clock = null
	_shuttle_ctrl = null
	_economy_ref = null
	_tracked_player = null
	_tracked_player_has_hyperspeed = false
	_tracked_player_has_test_ground = false
	_tracked_player_has_shuttle_check = false
	_sev_speed_norm = 0.0
	_has_last_step_pos = false
	_step_dist_accum = 0.0
	_step_idle_time = 0.0
	_step_speed_ema = 0.0
	_step_foot_index = 0


# ==============================================================================
# STREAM LOADING (HEADLESS & EXPORT SAFE)
# ==============================================================================

func _load_all_streams() -> void:
	_streams.clear()
	_clip_durations.clear()
	for clip_id: String in CLIP_IDS:
		var stream := _load_wav_stream(clip_id)
		if stream != null:
			_streams[clip_id] = stream
			_clip_durations[clip_id] = maxf(0.1, stream.get_length())
		else:
			push_warning("WatneyAudioManager: failed to load audio clip '%s'" % clip_id)


func _load_wav_stream(clip_id: String) -> AudioStream:
	var res_path := AUDIO_DIR + clip_id + ".wav"
	var abs_path := ProjectSettings.globalize_path(res_path)
	var is_loop := clip_id.begins_with("amb_") or clip_id.begins_with("loop_")
	var stream: AudioStream = null

	if FileAccess.file_exists(abs_path):
		var wav := AudioStreamWAV.load_from_file(abs_path)
		if wav != null:
			if is_loop:
				_configure_wav_loop(wav)
			stream = wav

	if stream == null and ResourceLoader.exists(res_path):
		var loaded := ResourceLoader.load(res_path)
		if loaded is AudioStream:
			if is_loop and loaded is AudioStreamWAV:
				_configure_wav_loop(loaded as AudioStreamWAV)
			stream = loaded as AudioStream

	return stream


func _configure_wav_loop(wav: AudioStreamWAV) -> void:
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wav.loop_begin = 0
	var bytes_per_sample := 2 if wav.format == AudioStreamWAV.FORMAT_16_BITS else 1
	var channels := 2 if wav.stereo else 1
	var frame_bytes := maxi(1, bytes_per_sample * channels)
	var total_frames := int(wav.data.size() / frame_bytes)
	if total_frames > 0:
		wav.loop_end = total_frames


func _resolve_clip_id(raw_id: String) -> String:
	if _streams.has(raw_id):
		return raw_id
	if LEGACY_CLIP_ALIASES.has(raw_id):
		var mapped := String(LEGACY_CLIP_ALIASES[raw_id])
		if _streams.has(mapped):
			return mapped
	return raw_id


func get_loaded_clip_ids() -> Array[String]:
	var out: Array[String] = []
	for k: String in _streams:
		out.append(k)
	out.sort()
	return out


func has_clip(clip_id: String) -> bool:
	var resolved := _resolve_clip_id(clip_id)
	return _streams.has(resolved) and _streams[resolved] != null


# ==============================================================================
# PHYSICAL 3D POINT-SOURCE CATALOG & PRE-ALLOCATED POOLS
# ==============================================================================

func _make_emitter(
	id: String,
	clip_id: String,
	pos: Vector3,
	hab: String,
	floor_name: String,
	room: String,
	base_db: float,
	unit_size: float,
	max_dist: float,
	heavy_seal: bool = false,
	kind: String = "static"
) -> Dictionary:
	return {
		"id": id,
		"clip": clip_id,
		"pos": pos,
		"hab": hab,
		"floor": floor_name,
		"room": room,
		"base_db": base_db,
		"unit_size": unit_size,
		"max_dist": max_dist,
		"heavy_seal": heavy_seal,
		"kind": kind,
	}


func _build_static_emitter_catalog() -> void:
	## Exact NASA-STD-3001 Vol. 2 physical machinery catalog across H1 (-30), H2_PLAYER (0), H3 (+30).
	## ZERO emitters inside Elena's H3 N-01 NC-25 Suite, zero vague room-wide drones,
	## and Galley Fridge capped at 1.8 m so dining tables & lounge couches stay truly quiet!
	_static_emitters.clear()

	# Per-hab Under-Stair Glycol Pump & Galley Fridge (H1, H2_PLAYER, H3)
	for hspec: Dictionary in [
		{"id": "H1", "x": -30.0},
		{"id": "H2_PLAYER", "x": 0.0},
		{"id": "H3", "x": 30.0},
	]:
		var hid := String(hspec["id"])
		var hx := float(hspec["x"])
		_static_emitters.append(_make_emitter(
			"%s_glycol_pump" % hid, "loop_pump_glycol",
			Vector3(hx - 0.56, -2.47, 1.66), hid, "basement", "basement_open",
			-29.0, 0.9, 5.5, false, "glycol_pump"
		))
		_static_emitters.append(_make_emitter(
			"%s_galley_fridge" % hid, "loop_fridge_hum",
			Vector3(hx + 10.60, 1.20, 4.78), hid, "living", "common",
			-36.0, 0.45, 1.8, false, "static"
		))

	# Local CDRA / AHU units (-3 dB night setback 22:00..05:30 LMST)
	_static_emitters.append(_make_emitter(
		"H1_cdra_ahu", "loop_cdra_airflow",
		Vector3(-30.54, -1.65, -1.86), "H1", "basement", "lab_b",
		-27.0, 1.1, 6.5, true, "cdra"
	))
	_static_emitters.append(_make_emitter(
		"H2_cdra_ahu", "loop_cdra_airflow",
		Vector3(9.45, -1.65, 5.14), "H2_PLAYER", "basement", "basement_open",
		-27.0, 1.1, 6.5, false, "cdra"
	))
	_static_emitters.append(_make_emitter(
		"H3_cdra_ahu", "loop_cdra_airflow",
		Vector3(39.45, -1.65, 5.14), "H3", "basement", "basement_open",
		-27.0, 1.1, 6.5, false, "cdra"
	))

	# H1 Specialized Basement Machinery (B-02 Central RO/UPA/OGA sealed; B-01 NOC SCADA Rack)
	_static_emitters.append(_make_emitter(
		"H1_eclss_ro_upa_oga", "loop_eclss_core",
		Vector3(-35.06, -1.90, -2.50), "H1", "basement", "lab_b",
		-22.0, 1.1, 6.0, true, "static"
	))
	_static_emitters.append(_make_emitter(
		"H1_noc_scada_rack", "loop_cdra_airflow",
		Vector3(-40.58, -1.69, -2.15), "H1", "basement", "lab_a",
		-32.0, 0.8, 4.5, false, "static"
	))

	# H2 Specialized Machinery (CHX Dehumidifier scales with active plants; Keiko -80 C Cryo Freezer)
	_static_emitters.append(_make_emitter(
		"H2_chx_dehumidifier", "loop_cdra_airflow",
		Vector3(7.50, -1.78, 5.18), "H2_PLAYER", "basement", "basement_open",
		-33.0, 1.0, 6.0, false, "chx_dehum"
	))
	_static_emitters.append(_make_emitter(
		"H2_keiko_cryo_freezer", "loop_fridge_hum",
		Vector3(-6.12, -1.72, -3.35), "H2_PLAYER", "basement", "lab_a",
		-31.0, 0.7, 3.8, false, "static"
	))

	# H3 Specialized Machinery (ZERO inside Elena's H3 N-01 medical NC-25 Suite!)
	_static_emitters.append(_make_emitter(
		"H3_lukas_ice_chest", "loop_fridge_hum",
		Vector3(23.88, -2.21, -2.95), "H3", "basement", "lab_a",
		-35.0, 0.6, 2.8, false, "static"
	))
	_static_emitters.append(_make_emitter(
		"H3_ollie_liion_vault", "loop_fridge_hum",
		Vector3(25.03, -1.74, -3.65), "H3", "basement", "lab_b",
		-34.0, 0.6, 2.8, false, "static"
	))
	_static_emitters.append(_make_emitter(
		"H3_east_rf_coldplate", "loop_pump_glycol",
		Vector3(37.50, -1.70, 5.14), "H3", "basement", "basement_open",
		-31.0, 0.8, 4.5, false, "static"
	))
	_static_emitters.append(_make_emitter(
		"H3_ollie_berth_nas", "loop_fridge_hum",
		Vector3(36.58, 1.02, -2.10), "H3", "living", "berth4",
		-42.0, 0.35, 1.2, false, "static"
	))


func _build_eva_player() -> void:
	_eva_player = AudioStreamPlayer.new()
	_eva_player.name = "EvaHelmetPlss"
	_eva_player.bus = "Master"
	_eva_player.volume_db = MIN_DB
	if _streams.has("amb_xemu_plss_whisper"):
		_eva_player.stream = _streams["amb_xemu_plss_whisper"] as AudioStream
	add_child(_eva_player)


func _build_sev_cabin_player() -> void:
	_sev_cabin_player = AudioStreamPlayer.new()
	_sev_cabin_player.name = "SevCabinDrive"
	_sev_cabin_player.bus = "Ambient" if AudioServer.get_bus_index("Ambient") >= 0 else "Master"
	_sev_cabin_player.volume_db = MIN_DB
	if _streams.has("loop_sev_cabin_drive"):
		_sev_cabin_player.stream = _streams["loop_sev_cabin_drive"] as AudioStream
	add_child(_sev_cabin_player)


func _build_loop_3d_pool() -> void:
	_loop_slots.clear()
	for i in range(MAX_ACTIVE_3D_LOOPS):
		var p3 := AudioStreamPlayer3D.new()
		p3.name = "PointLoop3D_%d" % i
		p3.bus = "Master"
		p3.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_SQUARE_DISTANCE
		p3.attenuation_filter_db = -24.0
		p3.attenuation_filter_cutoff_hz = SAME_ROOM_CUTOFF_HZ
		p3.unit_size = 0.8
		p3.max_distance = 5.0
		p3.volume_db = MIN_DB
		add_child(p3)
		_loop_slots.append({
			"player": p3,
			"source_id": "",
			"clip_id": "",
		})


func _build_sfx_pools() -> void:
	_pool_2d.clear()
	_pool_3d.clear()
	for i in range(POOL_SIZE):
		var p2 := AudioStreamPlayer.new()
		p2.name = "SfxPool2D_%d" % i
		p2.bus = "Master"
		add_child(p2)
		_pool_2d.append(p2)

		var p3 := AudioStreamPlayer3D.new()
		p3.name = "SfxPool3D_%d" % i
		p3.bus = "Master"
		p3.unit_size = 2.8
		p3.max_distance = 18.0
		p3.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_SQUARE_DISTANCE
		add_child(p3)
		_pool_3d.append(p3)


func _acquire_player_2d() -> AudioStreamPlayer:
	for i in range(_pool_2d.size()):
		var idx := (_pool_2d_cursor + i) % _pool_2d.size()
		var p := _pool_2d[idx]
		if not p.playing:
			_pool_2d_cursor = (idx + 1) % _pool_2d.size()
			return p
	var stolen := _pool_2d[_pool_2d_cursor]
	_pool_2d_cursor = (_pool_2d_cursor + 1) % _pool_2d.size()
	return stolen


func _acquire_player_3d() -> AudioStreamPlayer3D:
	for i in range(_pool_3d.size()):
		var idx := (_pool_3d_cursor + i) % _pool_3d.size()
		var p := _pool_3d[idx]
		if not p.playing:
			_pool_3d_cursor = (idx + 1) % _pool_3d.size()
			return p
	var stolen := _pool_3d[_pool_3d_cursor]
	_pool_3d_cursor = (_pool_3d_cursor + 1) % _pool_3d.size()
	return stolen


# ==============================================================================
# PUBLIC PLAYBACK & MIXER SETTINGS API
# ==============================================================================

func play_sfx(sfx_id: String, world_pos: Vector3 = Vector3.ZERO, volume_db: float = 0.0, pitch_override: float = -1.0) -> bool:
	var resolved_id := _resolve_clip_id(sfx_id)
	if not _streams.has(resolved_id):
		push_warning("WatneyAudioManager.play_sfx: unknown clip '%s'" % sfx_id)
		return false
	var stream: AudioStream = _streams[resolved_id] as AudioStream
	if stream == null:
		return false

	var eff_linear := 0.0 if _muted else (_master_volume * _sfx_volume)
	var final_db := MIN_DB if eff_linear <= 0.0001 else clampf(linear_to_db(eff_linear) + volume_db, MIN_DB, 6.0)
	var pitch: float
	if pitch_override > 0.0:
		pitch = pitch_override
	elif PITCH_VARIED_CLIPS.has(resolved_id):
		pitch = _rng.randf_range(0.95, 1.05)
	else:
		pitch = 1.0

	if world_pos == Vector3.ZERO:
		var p2 := _acquire_player_2d()
		p2.stop()
		p2.stream = stream
		p2.volume_db = final_db
		p2.pitch_scale = pitch
		p2.play()
	else:
		var p3 := _acquire_player_3d()
		p3.stop()
		p3.global_position = world_pos
		p3.attenuation_filter_cutoff_hz = SAME_ROOM_CUTOFF_HZ
		p3.stream = stream
		p3.volume_db = final_db
		p3.pitch_scale = pitch
		p3.play()
	return true


func set_master_volume(linear: float) -> void:
	_master_volume = clampf(linear, 0.0, 1.0)
	_refresh_point_sources_and_eva(0.0)
	settings_changed.emit(get_audio_settings())


func set_ambient_volume(linear: float) -> void:
	_ambient_volume = clampf(linear, 0.0, 1.0)
	_refresh_point_sources_and_eva(0.0)
	settings_changed.emit(get_audio_settings())


func set_sfx_volume(linear: float) -> void:
	_sfx_volume = clampf(linear, 0.0, 1.0)
	settings_changed.emit(get_audio_settings())


func set_muted(muted: bool) -> void:
	_muted = muted
	if AudioServer.get_bus_count() > 0:
		AudioServer.set_bus_mute(0, _muted)
	_refresh_point_sources_and_eva(0.0)
	settings_changed.emit(get_audio_settings())


func get_audio_settings() -> Dictionary:
	return {
		"master": _master_volume,
		"ambient": _ambient_volume,
		"sfx": _sfx_volume,
		"muted": _muted,
	}


func apply_audio_settings(d: Dictionary) -> void:
	if d.has("master"):
		_master_volume = clampf(float(d["master"]), 0.0, 1.0)
	if d.has("ambient"):
		_ambient_volume = clampf(float(d["ambient"]), 0.0, 1.0)
	if d.has("sfx"):
		_sfx_volume = clampf(float(d["sfx"]), 0.0, 1.0)
	if d.has("muted"):
		_muted = bool(d["muted"])
	if AudioServer.get_bus_count() > 0:
		AudioServer.set_bus_mute(0, _muted)
	_refresh_point_sources_and_eva(0.0)
	settings_changed.emit(get_audio_settings())


# Explicit controller injection hooks (for tests & modular mounting)
func set_menu_controller(node: Node) -> void:
	_menu_ctrl = node


func set_eva_suit_controller(node: Node) -> void:
	_eva_suit = node


func set_hydro_lab_manager(node: Node) -> void:
	_hydro_mgr = node


func set_crew_routines(node: Node) -> void:
	_crew_routines = node


func set_mars_clock(node: Node) -> void:
	_mars_clock = node


func set_shuttle_controller(node: Node) -> void:
	_shuttle_ctrl = node


func set_economy(econ: Object) -> void:
	_economy_ref = econ


func set_door_openness_override(hab_id: String, door_key: String, openness: float) -> void:
	_door_overrides["%s:%s" % [hab_id, door_key]] = clampf(openness, 0.0, 1.0)


func clear_door_openness_overrides() -> void:
	_door_overrides.clear()


# ==============================================================================
# O(1) ZERO-RAYCAST HAB / FLOOR / ROOM CLASSIFIER & OCCLUSION MODEL
# ==============================================================================

func classify_acoustic_room(world_pos: Vector3) -> Dictionary:
	## O(1) architectural room classification across H1..H6, tunnels, and Martian surface.
	if world_pos.y >= HAB_Y_MIN and world_pos.y <= HAB_Y_MAX:
		for h: Dictionary in HAB_DEFS:
			var hx := float(h["x"])
			var hz := float(h["z"])
			var lx := world_pos.x - hx
			var lz := world_pos.z - hz
			var in_shell := absf(lx) <= HAB_LOCAL_X_HALF and lz >= HAB_LOCAL_Z_MIN and lz <= HAB_LOCAL_Z_MAX
			var in_airlock := absf(lx) <= HAB_AIRLOCK_X_HALF and lz > HAB_LOCAL_Z_MAX and lz <= HAB_AIRLOCK_Z_MAX and world_pos.y >= -0.25
			if not in_shell and not in_airlock:
				continue
			var hid := String(h["id"])
			if world_pos.y < SLAB_SPLIT_Y:
				# Basement floor (below 34 cm precast slab)
				if lz <= -0.8:
					if lx < -5.575:
						return {"hab": hid, "floor": "basement", "room": "lab_a", "lx": lx, "lz": lz}
					if lx < 0.0:
						return {"hab": hid, "floor": "basement", "room": "lab_b", "lx": lx, "lz": lz}
					return {"hab": hid, "floor": "basement", "room": "exec_suite", "lx": lx, "lz": lz}
				if lz >= 0.8:
					if lx < -6.7:
						return {"hab": hid, "floor": "basement", "room": "storm_haven", "lx": lx, "lz": lz}
					if lx < -2.4:
						return {"hab": hid, "floor": "basement", "room": "medical", "lx": lx, "lz": lz}
					return {"hab": hid, "floor": "basement", "room": "basement_open", "lx": lx, "lz": lz}
				return {"hab": hid, "floor": "basement", "room": "basement_open", "lx": lx, "lz": lz}
			else:
				# Living floor (above 34 cm precast slab)
				if in_airlock:
					return {"hab": hid, "floor": "living", "room": "airlock", "lx": lx, "lz": lz}
				if lz <= 0.30:
					if lx <= -4.6:
						return {"hab": hid, "floor": "living", "room": ("berth1" if lz < -2.475 else "berth2"), "lx": lx, "lz": lz}
					if lx >= 4.6:
						return {"hab": hid, "floor": "living", "room": ("berth3" if lz < -2.475 else "berth4"), "lx": lx, "lz": lz}
					if lx >= -2.15 and lx < 0.0:
						return {"hab": hid, "floor": "living", "room": "hygiene_w", "lx": lx, "lz": lz}
					if lx >= 0.0 and lx <= 2.15:
						return {"hab": hid, "floor": "living", "room": "hygiene_e", "lx": lx, "lz": lz}
				return {"hab": hid, "floor": "living", "room": "common", "lx": lx, "lz": lz}

	# Underground inter-hab pressurized Martian brick tunnels (acoustically isolated from hab rooms)
	if world_pos.y >= HAB_Y_MIN and world_pos.y <= -0.05:
		if absf(world_pos.z) <= 1.85 and world_pos.x >= -41.4 and world_pos.x <= 41.4:
			return {"hab": "TUNNEL", "floor": "basement", "room": "tunnel", "lx": 0.0, "lz": 0.0}
		if absf(world_pos.z - 30.0) <= 1.85 and world_pos.x >= -41.4 and world_pos.x <= 41.4:
			return {"hab": "TUNNEL", "floor": "basement", "room": "tunnel", "lx": 0.0, "lz": 0.0}
		if absf(world_pos.x - 45.0) <= 2.2 and world_pos.z >= -2.0 and world_pos.z <= 32.0:
			return {"hab": "TUNNEL", "floor": "basement", "room": "tunnel", "lx": 0.0, "lz": 0.0}

	return {"hab": "OUTDOOR", "floor": "surface", "room": "outdoor", "lx": 0.0, "lz": 0.0}


func classify_zone(world_pos: Vector3) -> String:
	## Backwards-compatible coarse zone helper ("hab" | "lab" | "mars_outdoor").
	if (
		world_pos.x >= H2_LAB_X0 and world_pos.x <= H2_LAB_X1
		and world_pos.z >= H2_LAB_Z0 and world_pos.z <= H2_LAB_Z1
		and world_pos.y >= H2_LAB_Y0 and world_pos.y <= H2_LAB_Y1
	):
		return "lab"
	var info := classify_acoustic_room(world_pos)
	if String(info["hab"]) == "OUTDOOR":
		return "mars_outdoor"
	return "hab"


func get_current_zone() -> String:
	return _current_zone


func update_zone_for_position(world_pos: Vector3, _snap: bool = false) -> String:
	var next_zone := classify_zone(world_pos)
	if next_zone != _current_zone:
		_current_zone = next_zone
		zone_changed.emit(_current_zone)
	return _current_zone


func _is_open_room(room_key: String) -> bool:
	return room_key == "common" or room_key == "basement_open"


func _get_door_openness(hab_id: String, room_key: String) -> float:
	if room_key == "exec_suite":
		var o_c := _get_single_door_openness(hab_id, "lab_c")
		var o_p := _get_single_door_openness(hab_id, "player_lab")
		return maxf(o_c, o_p)
	return _get_single_door_openness(hab_id, room_key)


func _get_single_door_openness(hab_id: String, door_key: String) -> float:
	var ov_key := "%s:%s" % [hab_id, door_key]
	if _door_overrides.has(ov_key):
		return float(_door_overrides[ov_key])
	if _hab_doors_cache.has(hab_id):
		var dmap: Dictionary = _hab_doors_cache[hab_id]
		if dmap.has(door_key):
			var dnode: Object = dmap[door_key]
			if dnode != null and is_instance_valid(dnode):
				if dnode.has_method("get_openness"):
					return clampf(float(dnode.call("get_openness")), 0.0, 1.0)
				if dnode.has_method("get_inner_openness"):
					return clampf(float(dnode.call("get_inner_openness")), 0.0, 1.0)
	# Default conservative closed seal when no door node is found
	return 0.0


func compute_occlusion(
	listener_pos: Vector3,
	_source_pos: Vector3,
	source_hab: String,
	source_floor: String,
	source_room: String,
	heavy_seal: bool = false
) -> Dictionary:
	## O(1) zero-raycast acoustic occlusion between listener and physical point source:
	## - Different hab or indoor<->outdoor: culled (-inf dB).
	## - Opposite floor across 34 cm precast slab: -18 dB & 380 Hz LPF (eased to -10 dB within 2.5 m of stairwell).
	## - Same floor, enclosed room across SlideDoor: closed -16 dB (-18 dB heavy) & 450 Hz -> open -3 dB & 4500 Hz.
	## - Same room: 0 dB & 16000 Hz.
	var linfo := classify_acoustic_room(listener_pos)
	var lhab := String(linfo["hab"])
	var lfloor := String(linfo["floor"])
	var lroom := String(linfo["room"])

	# Different hab or sealed pressure shell boundary -> completely culled
	if lhab != source_hab or lhab == "OUTDOOR" or lhab == "TUNNEL":
		return {"occluded": true, "db": MIN_DB, "cutoff_hz": 250.0}

	# Opposite floor across 34 cm precast concrete slab
	if lfloor != source_floor:
		var stair_dist := Vector2(float(linfo["lx"]) - STAIR_OPENING_LOCAL_XZ.x, float(linfo["lz"]) - STAIR_OPENING_LOCAL_XZ.y).length()
		var stair_t := clampf(1.0 - (stair_dist / STAIR_EASE_RADIUS_M), 0.0, 1.0)
		var slab_db := lerpf(SLAB_OCCLUSION_DB, SLAB_STAIR_EASE_DB, stair_t)
		var slab_hz := lerpf(SLAB_CUTOFF_HZ, SLAB_STAIR_CUTOFF_HZ, stair_t)
		# Additional attenuation if source or listener is also behind a closed room door
		if not _is_open_room(source_room):
			var s_open := _get_door_openness(source_hab, source_room)
			slab_db += lerpf(-8.0, -1.0, s_open)
		if not _is_open_room(lroom):
			var l_open := _get_door_openness(lhab, lroom)
			slab_db += lerpf(-8.0, -1.0, l_open)
		return {"occluded": false, "db": slab_db, "cutoff_hz": slab_hz}

	# Same floor, same room (or both open)
	if lroom == source_room or (_is_open_room(lroom) and _is_open_room(source_room)):
		return {"occluded": false, "db": 0.0, "cutoff_hz": SAME_ROOM_CUTOFF_HZ}

	# Same floor: one room enclosed, one open -> governed smoothly by matching SlideDoor openness
	if _is_open_room(lroom) or _is_open_room(source_room):
		var enclosed_room := source_room if _is_open_room(lroom) else lroom
		var open_t := _get_door_openness(source_hab, enclosed_room)
		var is_heavy := heavy_seal or (source_hab == "H3" and enclosed_room == "medical")
		var closed_db := DOOR_HEAVY_CLOSED_DB if is_heavy else DOOR_CLOSED_DB
		if open_t < 0.05:
			return {"occluded": false, "db": closed_db, "cutoff_hz": DOOR_CLOSED_CUTOFF_HZ}
		return {
			"occluded": false,
			"db": lerpf(closed_db, DOOR_OPEN_DB, open_t),
			"cutoff_hz": lerpf(DOOR_CLOSED_CUTOFF_HZ, DOOR_OPEN_CUTOFF_HZ, open_t),
		}

	# Same floor: two DIFFERENT enclosed rooms (e.g., Elena H3 medical NC-25 Suite vs H3 exec_suite Kiln)
	var d_src := _get_door_openness(source_hab, source_room)
	var d_lis := _get_door_openness(lhab, lroom)
	var pair_t := minf(d_src, d_lis)
	var base_double_db := DOUBLE_ROOM_CLOSED_DB - (2.0 if heavy_seal else 0.0)
	return {
		"occluded": false,
		"db": lerpf(base_double_db, DOUBLE_ROOM_OPEN_DB, pair_t),
		"cutoff_hz": lerpf(DOUBLE_ROOM_CLOSED_CUTOFF_HZ, DOUBLE_ROOM_OPEN_CUTOFF_HZ, pair_t),
	}


# ==============================================================================
# MAIN LOOP, MENU SILENCE / PAUSE DUCKING, EVA HELMET & 3D POINT-SOURCE MIXER
# ==============================================================================

func _is_main_menu_open() -> bool:
	if _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("is_main_menu_open"):
		return bool(_menu_ctrl.call("is_main_menu_open"))
	return false


func _is_pause_menu_open() -> bool:
	if _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("is_pause_menu_open"):
		return bool(_menu_ctrl.call("is_pause_menu_open"))
	return false


func _is_suit_donned() -> bool:
	if _eva_suit != null and is_instance_valid(_eva_suit) and ("suit_donned" in _eva_suit):
		return bool(_eva_suit.get("suit_donned"))
	return false


func _is_shuttle_ride_active() -> bool:
	if _tracked_player != null and is_instance_valid(_tracked_player) and _tracked_player_has_shuttle_check:
		if bool(_tracked_player.call("is_shuttle_ride_active")):
			return true
	if _shuttle_ctrl != null and is_instance_valid(_shuttle_ctrl) and _shuttle_ctrl.has_method("is_riding"):
		if bool(_shuttle_ctrl.call("is_riding")):
			return true
	return false


func _get_shuttle_ride_speed_mps() -> float:
	if _shuttle_ctrl != null and is_instance_valid(_shuttle_ctrl) and _shuttle_ctrl.has_method("get_ride_speed_mps"):
		return maxf(0.0, float(_shuttle_ctrl.call("get_ride_speed_mps")))
	return 0.0


func _is_player_sprinting() -> bool:
	if _eva_suit != null and is_instance_valid(_eva_suit) and ("_last_exertion_mode" in _eva_suit):
		if String(_eva_suit.get("_last_exertion_mode")) == "sprint":
			return true
	return _step_speed_ema > (FOOTSTEP_WALK_SPEED * 1.25)


func _get_storm_state() -> String:
	if _economy_ref != null and is_instance_valid(_economy_ref) and ("storm_state" in _economy_ref):
		return String(_economy_ref.get("storm_state"))
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		var sim_v: Variant = _hydro_mgr.get("sim")
		if sim_v is Object and ("economy" in (sim_v as Object)):
			var econ_v: Variant = (sim_v as Object).get("economy")
			if econ_v is Object and ("storm_state" in (econ_v as Object)):
				return String((econ_v as Object).get("storm_state"))
	return "CLEAR"


func _get_mars_minutes_in_sol() -> float:
	if _mars_clock != null and is_instance_valid(_mars_clock) and ("minutes_in_sol" in _mars_clock):
		return float(_mars_clock.get("minutes_in_sol"))
	return 540.0 # Default 09:00 LMST morning


func _is_night_setback() -> bool:
	var m := _get_mars_minutes_in_sol()
	return m >= 1320.0 or m < 330.0 # 22:00..05:30 LMST


func _is_kiln_daytime_firing() -> bool:
	var m := _get_mars_minutes_in_sol()
	return m >= 450.0 and m <= 1140.0 # 07:30..19:00 LMST


func _stop_all_world_loops() -> void:
	for slot: Dictionary in _loop_slots:
		var p3: AudioStreamPlayer3D = slot["player"] as AudioStreamPlayer3D
		if p3 != null and is_instance_valid(p3):
			p3.volume_db = MIN_DB
			if p3.playing:
				p3.stop()
		slot["source_id"] = ""
		slot["clip_id"] = ""
	_active_loop_ids.clear()


func get_active_loop_ids() -> Array[String]:
	return _active_loop_ids.duplicate()


func get_active_loop_count() -> int:
	return _active_loop_ids.size()


func is_eva_helmet_playing() -> bool:
	return _eva_player != null and is_instance_valid(_eva_player) and _eva_player.playing and _eva_player.volume_db > (MIN_DB + 1.0)


func is_sev_cabin_playing() -> bool:
	return _sev_cabin_player != null and is_instance_valid(_sev_cabin_player) and _sev_cabin_player.playing and _sev_cabin_player.volume_db > (MIN_DB + 1.0)


func refresh_point_sources_now(listener_pos_override: Vector3 = Vector3(INF, INF, INF)) -> void:
	## Deterministic evaluation helper for runtime & headless unit tests.
	_refresh_point_sources_and_eva(0.0, listener_pos_override)


func _process(delta: float) -> void:
	# 1. Tick per-door, airlock, and graywater sump lift timers (zero heap allocations)
	for did in _door_states:
		var st: Dictionary = _door_states[did]
		if float(st["cooldown"]) > 0.0:
			st["cooldown"] = maxf(0.0, float(st["cooldown"]) - delta)
	for aid in _airlock_states:
		var ast: Dictionary = _airlock_states[aid]
		if float(ast["hatch_cd"]) > 0.0:
			ast["hatch_cd"] = maxf(0.0, float(ast["hatch_cd"]) - delta)
	for hid in _sump_lift_timers:
		var lt := float(_sump_lift_timers[hid])
		if lt > 0.0:
			_sump_lift_timers[hid] = maxf(0.0, lt - delta)

	# 2. Smooth pause-menu ducking (-18 dB when paused, 0 dB in game)
	var target_duck := PAUSE_DUCK_DB if _is_pause_menu_open() else 0.0
	if not is_equal_approx(_pause_duck_db, target_duck):
		_pause_duck_db = move_toward(_pause_duck_db, target_duck, delta * PAUSE_FADE_SPEED * 18.0)

	# 3. High-resolution per-frame footstep cadence (suppressed cleanly during menus & shuttle rides!)
	if not _is_main_menu_open() and not _is_pause_menu_open():
		_tick_player_footsteps(delta)

	# 3b. Smooth per-frame MOB-SEV-01 pressurized cabin drive loop modulation
	var shuttle_active := _is_shuttle_ride_active()
	if shuttle_active or (_sev_cabin_player != null and is_instance_valid(_sev_cabin_player) and _sev_cabin_player.playing):
		var mm_open := _is_main_menu_open()
		var blin := 0.0 if (_muted or mm_open) else (_master_volume * _ambient_volume)
		var bdb := MIN_DB if blin <= 0.0005 else (linear_to_db(blin) + _pause_duck_db)
		_update_sev_cabin_audio(delta, mm_open, blin, bdb)

	# 4. Sparse electrostatic visor dust ticks during DUST_STORM outdoors
	_tick_dust_storm_visor(delta)

	# 5. Lightweight 4 Hz zone, controller cache, 3D point-source & EVA helmet update
	_zone_poll_accum += delta
	if _zone_poll_accum >= ZONE_POLL_INTERVAL:
		_zone_poll_accum = fmod(_zone_poll_accum, ZONE_POLL_INTERVAL)
		_ensure_cached_scene_refs()
		var listener_pos := _resolve_listener_position()
		if not _zone_override_active and listener_pos.is_finite():
			update_zone_for_position(listener_pos, false)
		_refresh_point_sources_and_eva(ZONE_POLL_INTERVAL, listener_pos)


func _tick_dust_storm_visor(delta: float) -> void:
	if _is_main_menu_open() or _is_pause_menu_open() or _muted or _is_shuttle_ride_active():
		return
	if _current_zone != "mars_outdoor" or not _is_suit_donned():
		return
	if _get_storm_state() != "DUST_STORM":
		return
	_dust_tick_timer -= delta
	if _dust_tick_timer <= 0.0:
		_dust_tick_timer = _rng.randf_range(1.2, 3.5)
		play_sfx("sfx_visor_dust_tick", Vector3.ZERO, -28.0)


func _collect_dynamic_emitters(listener_pos: Vector3) -> Array[Dictionary]:
	var out: Array[Dictionary] = []

	# A. H3 Mei Kiln — daytime firing only (07:30..19:00 LMST), cools silent at night!
	if _is_kiln_daytime_firing():
		out.append(_make_emitter(
			"H3_mei_kiln", "loop_kiln_thermal",
			Vector3(32.65, -1.60, -4.26), "H3", "basement", "exec_suite",
			-27.0, 1.0, 5.5, true, "kiln"
		))

	# B. H2 Player Lab HydroSim hardware — 0 active racks/baths = 0 sound!
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		var sim_v: Variant = _hydro_mgr.get("sim")
		if sim_v is Object:
			var sim_obj := sim_v as Object
			var res_dict: Dictionary = sim_obj.get("reservoirs") if ("reservoirs" in sim_obj) else {}
			var racks_dict: Dictionary = sim_obj.get("racks") if ("racks" in sim_obj) else {}
			var res_vis: Dictionary = _hydro_mgr.get("_res_visuals") if ("_res_visuals" in _hydro_mgr) else {}

			var active_res: Array[Dictionary] = []
			for rid: String in res_dict:
				var r: Dictionary = res_dict[rid]
				if bool(r.get("pump_on", false)) and not bool(r.get("pump_fault", false)) and float(r.get("water_l", 0.0)) > 0.25:
					active_res.append(r)

			# Log-clamp multi-reservoir mix so N active sumps never sum above -22 dB!
			var n_res := active_res.size()
			var res_db := -28.0
			if n_res > 1:
				var log_sum_db := 10.0 * (log(float(n_res)) / log(10.0))
				res_db = minf(-28.0, -22.0 - log_sum_db)

			for r: Dictionary in active_res:
				var rid := String(r.get("id", ""))
				var wpos := _resolve_reservoir_world_pos(r, racks_dict, res_vis)
				var clip := "loop_hydro_dwc_bubbles" if bool(r.get("is_dwc", false)) else "loop_hydro_sump"
				out.append(_make_emitter(
					"hydro_res_" + rid, clip, wpos, "H2_PLAYER", "basement", "exec_suite",
					res_db, 0.85, 4.5, false, "hydro_res"
				))

			# Active Mini-DWC Germination Trays (aerator_on && water_l > 0.2)
			var baths_dict: Dictionary = sim_obj.get("germination_baths") if ("germination_baths" in sim_obj) else {}
			var bath_vis: Dictionary = _hydro_mgr.get("_bath_visuals") if ("_bath_visuals" in _hydro_mgr) else {}
			for bid: String in baths_dict:
				var gb: Dictionary = baths_dict[bid]
				if bool(gb.get("aerator_on", false)) and float(gb.get("water_l", 0.0)) > 0.20:
					var bpos := _resolve_bath_world_pos(gb, racks_dict, bath_vis)
					out.append(_make_emitter(
						"hydro_bath_" + bid, "loop_hydro_dwc_bubbles", bpos, "H2_PLAYER", "basement", "exec_suite",
						-34.0, 0.5, 2.2, false, "hydro_bath"
					))

			# Benchtop Steam Autoclave (active only during heating / sterilizing / venting)
			var ac: Dictionary = sim_obj.get("autoclave") if ("autoclave" in sim_obj) else {}
			var ac_st := String(ac.get("state", "idle"))
			var ac_pos := Vector3(0.72, -2.20, -4.82)
			if ac_st == "venting" and _prev_autoclave_state != "venting" and not _is_main_menu_open():
				var occ_ac := compute_occlusion(listener_pos, ac_pos, "H2_PLAYER", "basement", "exec_suite", false)
				if not bool(occ_ac["occluded"]):
					play_sfx("sfx_airlock_depress", ac_pos, -10.0 + float(occ_ac["db"]))
			_prev_autoclave_state = ac_st
			if ac_st in ["heating", "sterilizing", "venting"]:
				var ac_clip := "loop_shower_mist" if ac_st == "venting" else "loop_galley_cook"
				out.append(_make_emitter(
					"hydro_autoclave", ac_clip, ac_pos, "H2_PLAYER", "basement", "exec_suite",
					-24.0, 0.9, 4.5, false, "autoclave"
				))

	# C. NPC-Driven Duty-Cycle Machines via Hab1CrewRoutines.get_active_audio_triggers()
	if _crew_routines != null and is_instance_valid(_crew_routines) and _crew_routines.has_method("get_active_audio_triggers"):
		var tr_v: Variant = _crew_routines.call("get_active_audio_triggers")
		if tr_v is Dictionary:
			var tr := tr_v as Dictionary
			if bool(tr.get("h1_cnc_active", false)):
				out.append(_make_emitter("npc_h1_cnc", "loop_cnc_shop", Vector3(-28.35, -1.58, -4.15), "H1", "basement", "exec_suite", -18.0, 1.2, 7.5, true, "npc"))
			if bool(tr.get("h1_gym_treadmill", false)):
				out.append(_make_emitter("npc_h1_treadmill", "loop_gym_treadmill", Vector3(-22.05, -2.59, 4.54), "H1", "basement", "basement_open", -22.0, 1.0, 6.5, false, "npc"))
			if bool(tr.get("h1_gym_bike", false)):
				out.append(_make_emitter("npc_h1_bike", "loop_gym_bike", Vector3(-20.65, -2.59, 4.58), "H1", "basement", "basement_open", -26.0, 0.9, 5.0, false, "npc"))
			if bool(tr.get("h1_med_centrifuge", false)):
				out.append(_make_emitter("npc_h1_centrifuge", "loop_cnc_shop", Vector3(-36.20, -1.66, 2.17), "H1", "basement", "medical", -26.0, 0.7, 3.5, false, "npc"))
			if bool(tr.get("h2_keiko_bsc", false)):
				out.append(_make_emitter("npc_h2_keiko_bsc", "loop_cdra_airflow", Vector3(-10.52, -1.25, -2.95), "H2_PLAYER", "basement", "lab_a", -27.0, 0.9, 4.5, false, "npc"))
			if bool(tr.get("h2_tessa_hood", false)):
				out.append(_make_emitter("npc_h2_tessa_hood", "loop_cdra_airflow", Vector3(-4.60, -1.35, -3.50), "H2_PLAYER", "basement", "lab_b", -25.0, 0.9, 4.8, false, "npc"))
			if bool(tr.get("h2_kwame_saw", false)):
				out.append(_make_emitter("npc_h2_kwame_saw", "loop_cnc_shop", Vector3(-5.45, -1.57, 5.00), "H2_PLAYER", "basement", "medical", -21.0, 1.0, 5.5, false, "npc"))
			if bool(tr.get("h3_mei_crusher", false)):
				out.append(_make_emitter("npc_h3_mei_crusher", "loop_cnc_shop", Vector3(36.05, -2.00, -4.52), "H3", "basement", "exec_suite", -20.0, 1.0, 5.5, true, "npc"))

			# Showers: ["H1_W", "H3_E", ...] -> local (±1.10, 1.6, -4.15)
			var showers: Array = tr.get("showers", [])
			for sh_raw in showers:
				var parsed := _parse_hygiene_tag(String(sh_raw))
				if not parsed.is_empty():
					var hx := float(parsed["hx"])
					var side := float(parsed["side"])
					out.append(_make_emitter(
						"npc_shower_" + String(sh_raw), "loop_shower_mist",
						Vector3(hx + side * 1.10, 1.60, -4.15), String(parsed["hab"]), "living", String(parsed["room"]),
						-22.0, 0.8, 5.0, false, "npc"
					))

			# Vanities: ["H1_W", ...] -> local (±0.90, 1.1, -2.25)
			var vanities: Array = tr.get("vanities", [])
			for vn_raw in vanities:
				var parsed := _parse_hygiene_tag(String(vn_raw))
				if not parsed.is_empty():
					var hx := float(parsed["hx"])
					var side := float(parsed["side"])
					out.append(_make_emitter(
						"npc_vanity_" + String(vn_raw), "loop_galley_cook",
						Vector3(hx + side * 0.90, 1.10, -2.25), String(parsed["hab"]), "living", String(parsed["room"]),
						-28.0, 0.6, 3.2, false, "npc"
					))

			# Toilets: occupied -> unoccupied fires 1-shot vacuum flush + 5 s graywater sump lift!
			var cur_toilets := {}
			for tl_raw in tr.get("toilets", []):
				cur_toilets[String(tl_raw)] = true
			for prev_k: String in _prev_active_toilets:
				if not cur_toilets.has(prev_k):
					var parsed := _parse_hygiene_tag(prev_k)
					if not parsed.is_empty():
						var hab_t := String(parsed["hab"])
						var tpos := Vector3(float(parsed["hx"]) + float(parsed["side"]) * 0.55, 0.70, -0.55)
						_sump_lift_timers[hab_t] = 5.0
						if not _is_main_menu_open():
							var occ_t := compute_occlusion(listener_pos, tpos, hab_t, "living", String(parsed["room"]), false)
							if not bool(occ_t["occluded"]):
								play_sfx("sfx_toilet_vac_flush", tpos, -20.0 + float(occ_t["db"]))
			_prev_active_toilets = cur_toilets

			# Galley activity: ["H1_stove", "H2_sink", "H2_coffee", ...]
			for gl_raw in tr.get("galley_active", []):
				var gstr := String(gl_raw)
				var hab_g := _hab_from_prefix(gstr)
				if hab_g != "":
					var hx := _hab_origin_x(hab_g)
					var gz := 3.70 if gstr.to_lower().find("sink") >= 0 else 2.65
					out.append(_make_emitter(
						"npc_galley_" + gstr, "loop_galley_cook",
						Vector3(hx + 10.60, 1.10, gz), hab_g, "living", "common",
						-28.0, 0.7, 3.8, false, "npc"
					))

	return out


func _has_living_hydro_plants() -> bool:
	if _hydro_mgr == null or not is_instance_valid(_hydro_mgr):
		return false
	var sim_v: Variant = _hydro_mgr.get("sim")
	if not (sim_v is Object):
		return false
	var sim_obj := sim_v as Object
	if "plants" in sim_obj:
		var plants_d: Dictionary = sim_obj.get("plants")
		return not plants_d.is_empty()
	return false


func _resolve_reservoir_world_pos(r: Dictionary, racks_dict: Dictionary, res_vis: Dictionary) -> Vector3:
	var rid := String(r.get("id", ""))
	if res_vis.has(rid):
		var v: Dictionary = res_vis[rid]
		var rnode: Variant = v.get("root", null)
		if rnode is Node3D and is_instance_valid(rnode) and (rnode as Node3D).is_inside_tree():
			return (rnode as Node3D).global_position + Vector3(0.0, 0.25, 0.0)
	var rack_id := String(r.get("rack_id", ""))
	if rack_id != "" and racks_dict.has(rack_id):
		var rk: Dictionary = racks_dict[rack_id]
		if rk.get("pos", null) is Vector3:
			return (rk["pos"] as Vector3) + Vector3(0.0, 0.35, 0.0)
	if r.get("pos", null) is Vector3:
		return (r["pos"] as Vector3) + Vector3(0.0, 0.25, 0.0)
	return Vector3(5.55, -2.20, -3.05)


func _resolve_bath_world_pos(gb: Dictionary, racks_dict: Dictionary, bath_vis: Dictionary) -> Vector3:
	var bid := String(gb.get("id", ""))
	if bath_vis.has(bid):
		var bv: Dictionary = bath_vis[bid]
		var bnode: Variant = bv.get("root", null)
		if bnode is Node3D and is_instance_valid(bnode) and (bnode as Node3D).is_inside_tree():
			return (bnode as Node3D).global_position + Vector3(0.0, 0.30, 0.0)
	var pid := String(gb.get("parent_id", ""))
	if pid != "" and racks_dict.has(pid):
		var rk: Dictionary = racks_dict[pid]
		if rk.get("pos", null) is Vector3:
			return (rk["pos"] as Vector3) + Vector3(0.0, 0.90, 0.0)
	if gb.get("pos", null) is Vector3:
		return (gb["pos"] as Vector3) + Vector3(0.0, 0.50, 0.0)
	return Vector3(5.55, -2.00, -3.05)


func _hab_from_prefix(tag: String) -> String:
	var u := tag.to_upper()
	if u.begins_with("H1"):
		return "H1"
	if u.begins_with("H2"):
		return "H2_PLAYER"
	if u.begins_with("H3"):
		return "H3"
	return ""


func _hab_origin_x(hab_id: String) -> float:
	match hab_id:
		"H1": return -30.0
		"H3": return 30.0
		_: return 0.0


func _parse_hygiene_tag(tag: String) -> Dictionary:
	var hab := _hab_from_prefix(tag)
	if hab == "":
		return {}
	var is_east := tag.to_upper().ends_with("_E")
	return {
		"hab": hab,
		"hx": _hab_origin_x(hab),
		"side": 1.0 if is_east else -1.0,
		"room": "hygiene_e" if is_east else "hygiene_w",
	}


func _update_sev_cabin_audio(dt: float, main_menu: bool, bus_lin: float, bus_db: float) -> void:
	if _sev_cabin_player == null or not is_instance_valid(_sev_cabin_player) or _sev_cabin_player.stream == null:
		return
	var riding := _is_shuttle_ride_active()
	if main_menu or bus_lin <= 0.0005 or not riding:
		_sev_speed_norm = 0.0
		_sev_cabin_player.volume_db = MIN_DB
		if _sev_cabin_player.playing:
			_sev_cabin_player.stop()
		return

	# Pause xEMU EVA helmet whisper immediately inside the 101.3 kPa pressurized rover cabin!
	if _eva_player != null and is_instance_valid(_eva_player) and _eva_player.playing:
		_eva_exertion_t = 0.0
		_eva_player.volume_db = MIN_DB
		_eva_player.stop()

	var speed_mps := _get_shuttle_ride_speed_mps()
	var target_norm := clampf(speed_mps / SEV_CABIN_REF_SPEED_MPS, 0.0, 1.0)
	if dt > 0.0:
		_sev_speed_norm = move_toward(_sev_speed_norm, target_norm, dt * 3.0)
	else:
		_sev_speed_norm = target_norm
	var cabin_db := clampf(lerpf(SEV_CABIN_IDLE_DB, SEV_CABIN_CRUISE_DB, _sev_speed_norm) + bus_db, MIN_DB, 0.0)
	_sev_cabin_player.volume_db = cabin_db
	_sev_cabin_player.pitch_scale = lerpf(SEV_CABIN_MIN_PITCH, SEV_CABIN_MAX_PITCH, _sev_speed_norm)
	if not _sev_cabin_player.playing:
		_sev_cabin_player.play()


func _refresh_point_sources_and_eva(dt: float, listener_pos_override: Vector3 = Vector3(INF, INF, INF)) -> void:
	# 1. MAIN MENU = 100% SILENT (-inf dB) — Stop ALL 3D loops, EVA helmet & SEV cabin immediately!
	var main_menu := _is_main_menu_open()
	var bus_lin := 0.0 if (_muted or main_menu) else (_master_volume * _ambient_volume)
	if main_menu or bus_lin <= 0.0005:
		_stop_all_world_loops()
		if _eva_player != null and is_instance_valid(_eva_player):
			_eva_player.volume_db = MIN_DB
			if _eva_player.playing:
				_eva_player.stop()
		_update_sev_cabin_audio(0.0, true, 0.0, MIN_DB)
		return

	var bus_db := linear_to_db(bus_lin) + _pause_duck_db
	var listener_pos := listener_pos_override if listener_pos_override.is_finite() else _resolve_listener_position()
	var shuttle_riding := _is_shuttle_ride_active()

	# 2. MOB-SEV-01 pressurized rover cabin drive loop (active ONLY during shuttle ride)
	_update_sev_cabin_audio(dt, main_menu, bus_lin, bus_db)

	# 2b. Authentic 0.6 kPa xEMU Helmet PLSS Whisper (strictly gated on suit_donned && NOT inside pressurized rover cabin!)
	if _eva_player != null and is_instance_valid(_eva_player) and _eva_player.stream != null:
		if _is_suit_donned() and not shuttle_riding:
			var want_sprint := 1.0 if _is_player_sprinting() else 0.0
			if dt > 0.0:
				_eva_exertion_t = move_toward(_eva_exertion_t, want_sprint, dt * 2.5)
			else:
				_eva_exertion_t = want_sprint
			var eva_db := clampf(EVA_BASE_DB + EVA_SPRINT_DB_BOOST * _eva_exertion_t + bus_db, MIN_DB, 0.0)
			_eva_player.volume_db = eva_db
			_eva_player.pitch_scale = lerpf(1.0, EVA_SPRINT_PITCH, _eva_exertion_t)
			if not _eva_player.playing:
				_eva_player.play()
		else:
			_eva_exertion_t = 0.0
			_eva_player.volume_db = MIN_DB
			if _eva_player.playing:
				_eva_player.stop()

	if not listener_pos.is_finite():
		_stop_all_world_loops()
		return

	# 3. Gather & score all active static + dynamic 3D physical emitters
	var night_setback := _is_night_setback()
	var has_plants := _has_living_hydro_plants()
	var candidates: Array[Dictionary] = []

	var all_sources: Array[Dictionary] = []
	for em: Dictionary in _static_emitters:
		all_sources.append(em)
	for dem: Dictionary in _collect_dynamic_emitters(listener_pos):
		all_sources.append(dem)

	for em: Dictionary in all_sources:
		var spos: Vector3 = em["pos"]
		var max_d := float(em["max_dist"])
		var dist := listener_pos.distance_to(spos)
		if dist > max_d + 1.5:
			continue

		var occ := compute_occlusion(
			listener_pos, spos,
			String(em["hab"]), String(em["floor"]), String(em["room"]),
			bool(em["heavy_seal"])
		)
		if bool(occ["occluded"]):
			continue

		var base_db := float(em["base_db"])
		var kind := String(em["kind"])
		if kind == "cdra" and night_setback:
			base_db -= 3.0
		elif kind == "chx_dehum":
			base_db = -26.0 if has_plants else -33.0
		elif kind == "glycol_pump" and float(_sump_lift_timers.get(String(em["hab"]), 0.0)) > 0.0:
			base_db += 5.0

		var occ_db := float(occ["db"])
		var combined_source_db := base_db + occ_db
		if combined_source_db < CULL_DB_FLOOR:
			continue

		# Estimate inverse-square perceived loudness and cull cleanly when < -55 dB
		var unit_s := maxf(0.15, float(em["unit_size"]))
		var dist_atten_db := 0.0
		if dist > unit_s:
			dist_atten_db = -20.0 * (log(dist / unit_s) / log(10.0))
		var est_db := combined_source_db + dist_atten_db
		if est_db < CULL_DB_FLOOR:
			continue

		candidates.append({
			"id": String(em["id"]),
			"clip": String(em["clip"]),
			"pos": spos,
			"unit_size": unit_s,
			"max_dist": max_d,
			"target_db": clampf(combined_source_db + bus_db, MIN_DB, 0.0),
			"cutoff_hz": float(occ["cutoff_hz"]),
			"score": est_db,
		})

	# Sort loudest perceived sources first and cap strictly to <= 6 concurrent active 3D loops!
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return float(a["score"]) > float(b["score"])
	)
	if candidates.size() > MAX_ACTIVE_3D_LOOPS:
		candidates.resize(MAX_ACTIVE_3D_LOOPS)

	# Sticky slot assignment: preserve already-playing sources in their slot (zero phase glitch!)
	var wanted_by_id := {}
	for c: Dictionary in candidates:
		wanted_by_id[String(c["id"])] = c

	var assigned_ids := {}
	for slot: Dictionary in _loop_slots:
		var sid := String(slot["source_id"])
		var p3: AudioStreamPlayer3D = slot["player"] as AudioStreamPlayer3D
		if sid != "" and wanted_by_id.has(sid):
			var c: Dictionary = wanted_by_id[sid]
			_apply_candidate_to_slot(slot, c, false)
			assigned_ids[sid] = true
		else:
			if p3 != null and is_instance_valid(p3):
				p3.volume_db = MIN_DB
				if p3.playing:
					p3.stop()
			slot["source_id"] = ""
			slot["clip_id"] = ""

	# Assign newly audible emitters into free slots with random phase start offset
	for c: Dictionary in candidates:
		var cid := String(c["id"])
		if assigned_ids.has(cid):
			continue
		for slot: Dictionary in _loop_slots:
			if String(slot["source_id"]) == "":
				_apply_candidate_to_slot(slot, c, true)
				assigned_ids[cid] = true
				break

	_active_loop_ids.clear()
	for c: Dictionary in candidates:
		var sid := String(c["id"])
		if assigned_ids.has(sid):
			_active_loop_ids.append(sid)


func _apply_candidate_to_slot(slot: Dictionary, c: Dictionary, fresh_start: bool) -> void:
	var p3: AudioStreamPlayer3D = slot["player"] as AudioStreamPlayer3D
	if p3 == null or not is_instance_valid(p3):
		return
	var clip_id := String(c["clip"])
	var stream: AudioStream = _streams.get(clip_id, null) as AudioStream
	if stream == null:
		return

	p3.global_position = c["pos"] as Vector3
	p3.unit_size = float(c["unit_size"])
	p3.max_distance = float(c["max_dist"])
	p3.volume_db = float(c["target_db"])
	p3.attenuation_filter_cutoff_hz = float(c["cutoff_hz"])

	if fresh_start or String(slot["clip_id"]) != clip_id or not p3.playing:
		p3.stop()
		p3.stream = stream
		var dur := float(_clip_durations.get(clip_id, 3.0))
		var offset := _rng.randf() * maxf(0.05, dur - 0.1)
		p3.play(offset)

	slot["source_id"] = String(c["id"])
	slot["clip_id"] = clip_id


func _resolve_listener_position() -> Vector3:
	var vp := get_viewport()
	if vp != null:
		var cam := vp.get_camera_3d()
		if cam != null and is_instance_valid(cam):
			return cam.global_position
	if _tracked_player != null and is_instance_valid(_tracked_player):
		return _tracked_player.global_position
	return Vector3(INF, INF, INF)


# ==============================================================================
# SAFE DUCK-TYPED SCENE CONTROLLER DISCOVERY & SIGNAL AUTO-BINDING
# ==============================================================================

func _auto_bind_scene_signals() -> void:
	var tree := get_tree()
	if tree == null or tree.root == null:
		return
	bind_scene_nodes(tree.root)
	_refresh_point_sources_and_eva(0.0)


func _ensure_cached_scene_refs() -> void:
	var need_scan := (
		(_tracked_player == null or not is_instance_valid(_tracked_player))
		or (_menu_ctrl == null or not is_instance_valid(_menu_ctrl))
		or (_eva_suit == null or not is_instance_valid(_eva_suit))
		or (_site_builder == null or not is_instance_valid(_site_builder))
		or (_hydro_mgr == null or not is_instance_valid(_hydro_mgr))
		or (_shuttle_ctrl == null or not is_instance_valid(_shuttle_ctrl))
	)
	if not need_scan:
		return
	var tree := get_tree()
	if tree == null or tree.root == null:
		return
	var stack: Array[Node] = [tree.root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n == null or not is_instance_valid(n):
			continue
		_inspect_controller_node(n)
		for c in n.get_children():
			stack.append(c)


func _inspect_controller_node(n: Node) -> void:
	if (_menu_ctrl == null or not is_instance_valid(_menu_ctrl)) and n.has_method("is_main_menu_open") and n.has_method("is_pause_menu_open"):
		_menu_ctrl = n
	if (_eva_suit == null or not is_instance_valid(_eva_suit)) and ("suit_donned" in n) and ("o2_kg" in n):
		_eva_suit = n
	if (_site_builder == null or not is_instance_valid(_site_builder)) and ("_hab_doors" in n):
		_site_builder = n
		var hd_v: Variant = n.get("_hab_doors")
		if hd_v is Dictionary:
			_hab_doors_cache = hd_v as Dictionary
	if (_hydro_mgr == null or not is_instance_valid(_hydro_mgr)) and ("sim" in n) and ("build_mode" in n):
		_hydro_mgr = n
	if (_crew_routines == null or not is_instance_valid(_crew_routines)) and n.has_method("get_active_audio_triggers"):
		_crew_routines = n
	if (_mars_clock == null or not is_instance_valid(_mars_clock)) and ("minutes_in_sol" in n) and ("sol_length_minutes" in n):
		_mars_clock = n
	if (_shuttle_ctrl == null or not is_instance_valid(_shuttle_ctrl)) and n.has_method("is_riding") and n.has_method("get_ride_speed_mps"):
		_shuttle_ctrl = n
	if (_tracked_player == null or not is_instance_valid(_tracked_player)) and (n is CharacterBody3D) and n.has_method("step_movement"):
		set_tracked_player(n as CharacterBody3D)


func bind_scene_nodes(scan_root: Node = null) -> int:
	## Duck-types and connects cleanly to LightSwitch, SlideDoor, AirlockController, WalkCamera,
	## and caches MainMenuController, EvaSuitController, SiteBuilder, HydroLabManager & Hab1CrewRoutines.
	var start_node := scan_root
	if start_node == null:
		var tree := get_tree()
		if tree == null or tree.root == null:
			return 0
		start_node = tree.root

	var newly_bound := 0
	var stack: Array[Node] = [start_node]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n == null or not is_instance_valid(n):
			continue
		for c in n.get_children():
			stack.append(c)

		_inspect_controller_node(n)

		var iid := n.get_instance_id()
		if _bound_node_ids.has(iid):
			continue

		if n.has_signal("toggled") and ("switch_name" in n):
			n.connect("toggled", _on_light_switch_toggled.bind(n))
			_bound_node_ids[iid] = true
			newly_bound += 1
			continue

		if n.has_signal("openness_changed") and n.has_method("get_inner_openness") and n.has_method("get_outer_openness"):
			var init_state := int(n.get("state")) if ("state" in n) else 0
			_airlock_states[iid] = {
				"prev_state": init_state,
				"prev_in": float(n.call("get_inner_openness")),
				"prev_out": float(n.call("get_outer_openness")),
				"hatch_cd": 0.0,
			}
			n.connect("openness_changed", _on_airlock_changed.bind(n))
			_bound_node_ids[iid] = true
			newly_bound += 1
			continue

		if n.has_signal("openness_changed") and n.has_method("get_openness"):
			_door_states[iid] = {
				"prev_t": float(n.call("get_openness")),
				"cooldown": 0.0,
			}
			n.connect("openness_changed", _on_slide_door_changed.bind(n))
			_bound_node_ids[iid] = true
			newly_bound += 1
			continue

		if n is CharacterBody3D and n.has_method("step_movement"):
			set_tracked_player(n as CharacterBody3D)
			_bound_node_ids[iid] = true
			newly_bound += 1

	return newly_bound


func set_tracked_player(player: CharacterBody3D) -> void:
	_tracked_player = player
	_tracked_player_has_hyperspeed = (player != null and is_instance_valid(player) and ("hyperspeed_enabled" in player))
	_tracked_player_has_test_ground = (player != null and is_instance_valid(player) and player.has_method("is_grounded_for_audio_test"))
	_tracked_player_has_shuttle_check = (player != null and is_instance_valid(player) and player.has_method("is_shuttle_ride_active"))
	_step_dist_accum = 0.0
	_step_idle_time = 0.0
	_step_speed_ema = 0.0
	_step_foot_index = 0
	if player != null and is_instance_valid(player):
		_last_step_pos = player.global_position
		_has_last_step_pos = true
	else:
		_has_last_step_pos = false


func _on_light_switch_toggled(_is_on: bool, sw_node: Node) -> void:
	var pos := (sw_node as Node3D).global_position if (sw_node is Node3D and is_instance_valid(sw_node)) else Vector3.ZERO
	play_sfx("sfx_switch_click", pos, -2.0)


func _on_slide_door_changed(open_t: float, door_node: Node) -> void:
	if door_node == null or not is_instance_valid(door_node):
		return
	var iid := door_node.get_instance_id()
	if not _door_states.has(iid):
		return
	var st: Dictionary = _door_states[iid]
	var prev_t := float(st["prev_t"])
	st["prev_t"] = open_t
	var started_moving := (prev_t <= 0.02 and open_t > 0.02) or (prev_t >= 0.98 and open_t < 0.98)
	if started_moving and float(st["cooldown"]) <= 0.0:
		st["cooldown"] = 0.35
		var pos := (door_node as Node3D).global_position if door_node is Node3D else Vector3.ZERO
		play_sfx("sfx_door_slide", pos, -3.5)


func _on_airlock_changed(ctrl_node: Node) -> void:
	if ctrl_node == null or not is_instance_valid(ctrl_node):
		return
	var iid := ctrl_node.get_instance_id()
	if not _airlock_states.has(iid):
		return
	var ast: Dictionary = _airlock_states[iid]
	var pos := (ctrl_node as Node3D).global_position if ctrl_node is Node3D else Vector3.ZERO

	var cur_state := int(ctrl_node.get("state")) if ("state" in ctrl_node) else 0
	var prev_state := int(ast["prev_state"])
	if cur_state != prev_state:
		ast["prev_state"] = cur_state
		if cur_state == 1:
			play_sfx("sfx_airlock_depress", pos, 0.0)
		elif cur_state == 3:
			play_sfx("sfx_airlock_repress", pos, 0.0)

	var in_t := float(ctrl_node.call("get_inner_openness"))
	var out_t := float(ctrl_node.call("get_outer_openness"))
	var prev_in := float(ast["prev_in"])
	var prev_out := float(ast["prev_out"])
	ast["prev_in"] = in_t
	ast["prev_out"] = out_t

	var in_started := (prev_in <= 0.02 and in_t > 0.02) or (prev_in >= 0.98 and in_t < 0.98)
	var out_started := (prev_out <= 0.02 and out_t > 0.02) or (prev_out >= 0.98 and out_t < 0.98)
	if (in_started or out_started) and float(ast["hatch_cd"]) <= 0.0:
		ast["hatch_cd"] = 0.65
		play_sfx("sfx_airlock_hatch_slide", pos, -1.0)


# ==============================================================================
# HIGH-RESOLUTION 144 HZ FOOTSTEP CADENCE ENGINE (0.0000 S SPREAD)
# ==============================================================================

func compute_effective_stride(horiz_speed: float, is_hyperspeed: bool) -> float:
	var base_speed := (horiz_speed / FOOTSTEP_HYPERSPEED_MULT) if is_hyperspeed else horiz_speed
	var base_stride: float
	if base_speed <= FOOTSTEP_WALK_SPEED:
		var t := clampf((base_speed - FOOTSTEP_CROUCH_SPEED) / (FOOTSTEP_WALK_SPEED - FOOTSTEP_CROUCH_SPEED), 0.0, 1.0)
		base_stride = lerpf(FOOTSTEP_STRIDE_CROUCH_M, FOOTSTEP_STRIDE_WALK_M, t)
	else:
		var t := clampf((base_speed - FOOTSTEP_WALK_SPEED) / (FOOTSTEP_SPRINT_SPEED - FOOTSTEP_WALK_SPEED), 0.0, 1.0)
		base_stride = lerpf(FOOTSTEP_STRIDE_WALK_M, FOOTSTEP_STRIDE_SPRINT_M, t)
	var stride := (base_stride * FOOTSTEP_HYPERSPEED_STRIDE_MULT) if is_hyperspeed else base_stride
	return maxf(stride, horiz_speed * FOOTSTEP_MIN_INTERVAL_S)


func _is_player_grounded(body: CharacterBody3D) -> bool:
	if body.is_on_floor():
		return true
	if _tracked_player_has_test_ground:
		return bool(body.call("is_grounded_for_audio_test"))
	return false


func _tick_player_footsteps(delta: float) -> bool:
	if delta <= 0.0 or _tracked_player == null or not is_instance_valid(_tracked_player):
		return false
	var body := _tracked_player
	var pos := body.global_position
	# Suppress footsteps completely while riding inside pressurized MOB-SEV-01 shuttle!
	if _is_shuttle_ride_active():
		_last_step_pos = pos
		_has_last_step_pos = true
		_step_dist_accum = 0.0
		_step_idle_time = 0.0
		_step_speed_ema = 0.0
		_step_foot_index = 0
		return false
	if not _has_last_step_pos:
		_last_step_pos = pos
		_has_last_step_pos = true
		return false

	var dx := pos.x - _last_step_pos.x
	var dz := pos.z - _last_step_pos.z
	var delta_xz := sqrt(dx * dx + dz * dz)
	_last_step_pos = pos

	var max_frame_jump := maxf(2.0, delta * 60.0)
	if delta_xz > max_frame_jump or not _is_player_grounded(body):
		_step_dist_accum = 0.0
		_step_idle_time = 0.0
		_step_speed_ema = 0.0
		return false

	var horiz_speed := delta_xz / delta
	if horiz_speed < FOOTSTEP_MIN_SPEED:
		_step_idle_time += delta
		if _step_idle_time >= FOOTSTEP_IDLE_RESET_S:
			_step_dist_accum = 0.0
			_step_speed_ema = 0.0
			_step_foot_index = 0
		return false

	_step_idle_time = 0.0
	_step_speed_ema = horiz_speed if _step_speed_ema <= 0.01 else lerpf(_step_speed_ema, horiz_speed, clampf(delta * 14.0, 0.0, 1.0))
	var is_hyperspeed := _tracked_player_has_hyperspeed and bool(body.get("hyperspeed_enabled"))
	var effective_stride := compute_effective_stride(_step_speed_ema, is_hyperspeed)
	_step_dist_accum += delta_xz
	if _step_dist_accum >= effective_stride - 1e-4:
		_step_dist_accum = maxf(0.0, _step_dist_accum - effective_stride)
		if _step_dist_accum >= effective_stride:
			_step_dist_accum = fmod(_step_dist_accum, effective_stride)
		var lr_bias := 0.98 if _step_foot_index == 0 else 1.02
		_step_foot_index = 1 - _step_foot_index
		var step_pitch := lr_bias * _rng.randf_range(0.975, 1.025)
		var is_out := (_current_zone == "mars_outdoor")
		var clip := "sfx_footstep_regolith" if is_out else "sfx_footstep_tile"
		var step_db := -11.5 if is_out else -24.5 # Damn near silent padded indoor sole; keep EVA regolith at -11.5 dB
		play_sfx(clip, Vector3.ZERO, step_db, step_pitch)
		return true
	return false
