class_name WatneyAudioManager
extends Node
## Self-contained, 144 Hz-safe procedural & swappable audio engine for Watney Protocol.
##
## Features:
## - Loads all 14 swappable 44.1 kHz 16-bit PCM WAV clips directly via AudioStreamWAV.load_from_file()
##   (with ResourceLoader fallback for exported PCKs) — zero errors even in --headless AudioDriverDummy.
## - 3 smooth-crossfading stereo ambient loops ("hab", "lab", "mars_outdoor") driven by a lightweight
##   4 Hz spatial zone detector inspecting the active Camera3D / WalkCamera position.
## - Pre-allocated reusable pool of 8 2D AudioStreamPlayer + 8 3D AudioStreamPlayer3D voices
##   (zero runtime node allocations, ±5% organic pitch randomization on foley clips).
## - Safe duck-typed auto-wiring to existing AirlockController, SlideDoor, LightSwitch & WalkCamera nodes.

signal zone_changed(new_zone: String)
signal settings_changed(settings: Dictionary)

const AUDIO_DIR := "res://assets/audio/"
const GROUP_NAME := "watney_audio"
const POOL_SIZE := 8
const ZONE_POLL_INTERVAL := 0.25 # 4 Hz lightweight spatial zone check
const AMBIENT_FADE_SPEED := 2.4  # Smooth ~0.45 s exponential crossfade
const MIN_DB := -80.0

const CLIP_IDS: Array[String] = [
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

const AMBIENT_CHANNEL_CLIPS := {
	"hab": "amb_hab_eclss_hum",
	"lab": "amb_lab_hydro_hum",
	"mars_outdoor": "amb_mars_wind_helmet",
}

# Clips that benefit from subtle ±5% pitch variation so rapid repeats never sound robotic
const PITCH_VARIED_CLIPS := {
	"sfx_airlock_hatch_slide": true,
	"sfx_door_slide": true,
	"sfx_switch_click": true,
	"sfx_peristaltic_dose": true,
	"sfx_harvest_snip": true,
	"sfx_footstep_tile": true,
	"sfx_footstep_regolith": true,
}

# Habitat architecture spatial bounds (aligned with SiteBuilder & HydroLabManager)
# Block 1 habs: H1 (-30, 0), H2_PLAYER (0, 0), H3 (+30, 0)
# Block 2 habs: H4 (-30, 30), H5 (0, 30), H6 (+30, 30)
const HAB_CENTERS_XZ: Array[Vector2] = [
	Vector2(-30.0, 0.0),
	Vector2(0.0, 0.0),
	Vector2(30.0, 0.0),
	Vector2(-30.0, 30.0),
	Vector2(0.0, 30.0),
	Vector2(30.0, 30.0),
]
const HAB_LOCAL_X_HALF := 11.45
const HAB_LOCAL_Z_MIN := -5.45
const HAB_LOCAL_Z_MAX := 5.85
const HAB_AIRLOCK_Z_MAX := 8.35
const HAB_AIRLOCK_X_HALF := 1.85
const HAB_Y_MIN := -3.20
const HAB_Y_MAX := 4.45

# H2 Executive Suite Agronomy Lab (B-03 + B-04 unified double-width basement bay)
const H2_LAB_X0 := 0.05
const H2_LAB_X1 := 11.15
const H2_LAB_Z0 := -5.20
const H2_LAB_Z1 := -0.90
const H2_LAB_Y0 := -3.15
const H2_LAB_Y1 := -0.05

var _streams: Dictionary = {}          # clip_id -> AudioStream
var _ambient_players: Dictionary = {}  # zone_key -> AudioStreamPlayer
var _ambient_weights: Dictionary = {"hab": 0.0, "lab": 0.0, "mars_outdoor": 0.0}
var _ambient_targets: Dictionary = {"hab": 0.0, "lab": 0.0, "mars_outdoor": 0.0}

var _pool_2d: Array[AudioStreamPlayer] = []
var _pool_3d: Array[AudioStreamPlayer3D] = []
var _pool_2d_cursor: int = 0
var _pool_3d_cursor: int = 0

var _master_volume: float = 0.85
var _ambient_volume: float = 0.70
var _sfx_volume: float = 0.85
var _muted: bool = false

var _current_zone: String = "hab"
var _zone_poll_accum: float = 0.0
var _zone_override_active: bool = false

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

# Duck-typed scene signal tracking (avoid duplicate binds & per-frame spam)
var _bound_node_ids: Dictionary = {}     # instance_id -> true
var _door_states: Dictionary = {}        # instance_id -> {prev_t: float, cooldown: float}
var _airlock_states: Dictionary = {}     # instance_id -> {prev_state: int, prev_in: float, prev_out: float, hatch_cd: float}
var _tracked_player: CharacterBody3D = null
var _tracked_player_has_hyperspeed: bool = false
var _tracked_player_has_test_ground: bool = false
var _last_step_pos: Vector3 = Vector3.ZERO
var _has_last_step_pos: bool = false
var _step_dist_accum: float = 0.0
var _step_idle_time: float = 0.0
var _step_speed_ema: float = 0.0
var _step_foot_index: int = 0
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


func _ready() -> void:
	add_to_group(GROUP_NAME)
	_rng.randomize()
	_load_all_streams()
	_build_ambient_channels()
	_build_sfx_pools()
	_apply_ambient_targets_for_zone(_current_zone, true)
	_refresh_ambient_volumes()
	call_deferred("_auto_bind_scene_signals")


func _exit_tree() -> void:
	for p_v in _ambient_players.values():
		var p := p_v as AudioStreamPlayer
		if p != null and is_instance_valid(p):
			p.stop()
			p.stream = null
	for p2 in _pool_2d:
		if p2 != null and is_instance_valid(p2):
			p2.stop()
			p2.stream = null
	for p3 in _pool_3d:
		if p3 != null and is_instance_valid(p3):
			p3.stop()
			p3.stream = null
	_streams.clear()
	_ambient_players.clear()
	_pool_2d.clear()
	_pool_3d.clear()
	_bound_node_ids.clear()
	_door_states.clear()
	_airlock_states.clear()
	_tracked_player = null
	_tracked_player_has_hyperspeed = false
	_tracked_player_has_test_ground = false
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
	for clip_id: String in CLIP_IDS:
		var stream := _load_wav_stream(clip_id)
		if stream != null:
			_streams[clip_id] = stream
		else:
			push_warning("WatneyAudioManager: failed to load audio clip '%s'" % clip_id)


func _load_wav_stream(clip_id: String) -> AudioStream:
	var res_path := AUDIO_DIR + clip_id + ".wav"
	var abs_path := ProjectSettings.globalize_path(res_path)
	var is_ambient := clip_id.begins_with("amb_")
	var stream: AudioStream = null

	# Prefer direct AudioStreamWAV.load_from_file() so headless CLI & freshly swapped WAVs work with zero .import lag
	if FileAccess.file_exists(abs_path):
		var wav := AudioStreamWAV.load_from_file(abs_path)
		if wav != null:
			if is_ambient:
				_configure_wav_loop(wav)
			stream = wav

	# Fallback to ResourceLoader for exported .pck builds
	if stream == null and ResourceLoader.exists(res_path):
		var loaded := ResourceLoader.load(res_path)
		if loaded is AudioStream:
			if is_ambient and loaded is AudioStreamWAV:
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


func get_loaded_clip_ids() -> Array[String]:
	var out: Array[String] = []
	for k: String in _streams.keys():
		out.append(k)
	out.sort()
	return out


func has_clip(clip_id: String) -> bool:
	return _streams.has(clip_id) and _streams[clip_id] != null


# ==============================================================================
# AMBIENT CHANNELS & SFX POOLS
# ==============================================================================

func _build_ambient_channels() -> void:
	for zone_key: String in AMBIENT_CHANNEL_CLIPS.keys():
		var p := AudioStreamPlayer.new()
		p.name = "Ambient_" + zone_key
		p.bus = "Master"
		p.volume_db = MIN_DB
		var clip_id: String = String(AMBIENT_CHANNEL_CLIPS[zone_key])
		if _streams.has(clip_id):
			p.stream = _streams[clip_id] as AudioStream
		add_child(p)
		_ambient_players[zone_key] = p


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
		p3.unit_size = 3.5
		p3.max_distance = 22.0
		p3.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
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
# PUBLIC PLAYBACK & VOLUME API
# ==============================================================================

func play_sfx(sfx_id: String, world_pos: Vector3 = Vector3.ZERO, volume_db: float = 0.0, pitch_override: float = -1.0) -> bool:
	if not _streams.has(sfx_id):
		push_warning("WatneyAudioManager.play_sfx: unknown clip '%s'" % sfx_id)
		return false
	var stream: AudioStream = _streams[sfx_id] as AudioStream
	if stream == null:
		return false

	var eff_linear := 0.0 if _muted else (_master_volume * _sfx_volume)
	var final_db := MIN_DB if eff_linear <= 0.0001 else clampf(linear_to_db(eff_linear) + volume_db, MIN_DB, 6.0)
	var pitch: float
	if pitch_override > 0.0:
		pitch = pitch_override
	elif PITCH_VARIED_CLIPS.has(sfx_id):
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
		p3.stream = stream
		p3.volume_db = final_db
		p3.pitch_scale = pitch
		p3.play()
	return true


func set_master_volume(linear: float) -> void:
	_master_volume = clampf(linear, 0.0, 1.0)
	_refresh_ambient_volumes()
	settings_changed.emit(get_audio_settings())


func set_ambient_volume(linear: float) -> void:
	_ambient_volume = clampf(linear, 0.0, 1.0)
	_refresh_ambient_volumes()
	settings_changed.emit(get_audio_settings())


func set_sfx_volume(linear: float) -> void:
	_sfx_volume = clampf(linear, 0.0, 1.0)
	settings_changed.emit(get_audio_settings())


func set_muted(muted: bool) -> void:
	_muted = muted
	if AudioServer.get_bus_count() > 0:
		AudioServer.set_bus_mute(0, _muted)
	_refresh_ambient_volumes()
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
	_refresh_ambient_volumes()
	settings_changed.emit(get_audio_settings())


# ==============================================================================
# 4 HZ SPATIAL ZONE DETECTOR & SMOOTH AMBIENT CROSSFADING
# ==============================================================================

func classify_zone(world_pos: Vector3) -> String:
	# 1. H2 Executive Suite Agronomy Lab (B-03 + B-04 basement bay)
	if (
		world_pos.x >= H2_LAB_X0 and world_pos.x <= H2_LAB_X1
		and world_pos.z >= H2_LAB_Z0 and world_pos.z <= H2_LAB_Z1
		and world_pos.y >= H2_LAB_Y0 and world_pos.y <= H2_LAB_Y1
	):
		return "lab"

	# 2. Pressurized Habitat Shells & North EVA Airlock Vestibules (H1-H3, H4-H6)
	if world_pos.y >= HAB_Y_MIN and world_pos.y <= HAB_Y_MAX:
		for hc: Vector2 in HAB_CENTERS_XZ:
			var lx := world_pos.x - hc.x
			var lz := world_pos.z - hc.y
			if absf(lx) <= HAB_LOCAL_X_HALF and lz >= HAB_LOCAL_Z_MIN and lz <= HAB_LOCAL_Z_MAX:
				return "hab"
			if absf(lx) <= HAB_AIRLOCK_X_HALF and lz > HAB_LOCAL_Z_MAX and lz <= HAB_AIRLOCK_Z_MAX and world_pos.y >= -0.25:
				return "hab"

	# 3. Underground Inter-Hab Pressurized Tunnels (Block 1 E-W spine & Block 2 N-S/E-W tie-ins)
	if world_pos.y >= HAB_Y_MIN and world_pos.y <= -0.05:
		if absf(world_pos.z) <= 1.85 and world_pos.x >= -41.4 and world_pos.x <= 41.4:
			return "hab"
		if absf(world_pos.z - 30.0) <= 1.85 and world_pos.x >= -41.4 and world_pos.x <= 41.4:
			return "hab"
		if absf(world_pos.x - 45.0) <= 2.2 and world_pos.z >= -2.0 and world_pos.z <= 32.0:
			return "hab"

	# 4. Exterior Martian Surface (Arcadia Planitia)
	return "mars_outdoor"


func get_current_zone() -> String:
	return _current_zone


func get_ambient_weights() -> Dictionary:
	return _ambient_weights.duplicate()


func get_ambient_targets() -> Dictionary:
	return _ambient_targets.duplicate()


func update_zone_for_position(world_pos: Vector3, snap: bool = false) -> String:
	var next_zone := classify_zone(world_pos)
	if next_zone != _current_zone or snap:
		_current_zone = next_zone
		_apply_ambient_targets_for_zone(_current_zone, snap)
		zone_changed.emit(_current_zone)
	return _current_zone


func _apply_ambient_targets_for_zone(zone: String, snap: bool = false) -> void:
	match zone:
		"lab":
			# Lab sits inside pressurized H2 — full hydro burble + gentle 20% hab ECLSS undertone
			_ambient_targets["lab"] = 1.0
			_ambient_targets["hab"] = 0.20
			_ambient_targets["mars_outdoor"] = 0.0
		"mars_outdoor":
			_ambient_targets["lab"] = 0.0
			_ambient_targets["hab"] = 0.0
			_ambient_targets["mars_outdoor"] = 1.0
		_:
			_ambient_targets["lab"] = 0.0
			_ambient_targets["hab"] = 1.0
			_ambient_targets["mars_outdoor"] = 0.0

	if snap:
		for k: String in _ambient_weights.keys():
			_ambient_weights[k] = float(_ambient_targets[k])
		_refresh_ambient_volumes()


func _process(delta: float) -> void:
	# 1. Tick per-door & per-airlock debounce timers (zero per-frame key-array allocations)
	for did in _door_states:
		var st: Dictionary = _door_states[did]
		if float(st["cooldown"]) > 0.0:
			st["cooldown"] = maxf(0.0, float(st["cooldown"]) - delta)
	for aid in _airlock_states:
		var ast: Dictionary = _airlock_states[aid]
		if float(ast["hatch_cd"]) > 0.0:
			ast["hatch_cd"] = maxf(0.0, float(ast["hatch_cd"]) - delta)

	# 2. High-resolution per-frame footstep cadence (uses cached _tracked_player; zero tree lookups!)
	_tick_player_footsteps(delta)

	# 3. Lightweight 4 Hz spatial zone detector (drift-free accumulator) + stale player cache check
	_zone_poll_accum += delta
	if _zone_poll_accum >= ZONE_POLL_INTERVAL:
		_zone_poll_accum = fmod(_zone_poll_accum, ZONE_POLL_INTERVAL)
		if _tracked_player == null or not is_instance_valid(_tracked_player):
			_resolve_cached_player()
		var listener_pos := _resolve_listener_position()
		if not _zone_override_active and listener_pos.is_finite():
			update_zone_for_position(listener_pos, false)

	# 4. Smooth ambient crossfade interpolation
	var changed := false
	var step := clampf(delta * AMBIENT_FADE_SPEED, 0.0, 1.0)
	for k: String in _ambient_weights:
		var cur := float(_ambient_weights[k])
		var tgt := float(_ambient_targets[k])
		if absf(cur - tgt) > 0.001:
			_ambient_weights[k] = move_toward(cur, tgt, step)
			changed = true
		elif cur != tgt:
			_ambient_weights[k] = tgt
			changed = true
	if changed:
		_refresh_ambient_volumes()


func step_crossfade(delta: float) -> void:
	## Deterministic helper (used by tests & manual stepping) to advance ambient crossfades cleanly.
	var step := clampf(delta * AMBIENT_FADE_SPEED, 0.0, 1.0)
	for k: String in _ambient_weights.keys():
		var cur := float(_ambient_weights[k])
		var tgt := float(_ambient_targets[k])
		_ambient_weights[k] = move_toward(cur, tgt, step)
	_refresh_ambient_volumes()


func _refresh_ambient_volumes() -> void:
	var bus_lin := 0.0 if _muted else (_master_volume * _ambient_volume)
	for zone_key: String in _ambient_players.keys():
		var p: AudioStreamPlayer = _ambient_players[zone_key] as AudioStreamPlayer
		if p == null or p.stream == null:
			continue
		var w := clampf(float(_ambient_weights.get(zone_key, 0.0)), 0.0, 1.0)
		var eff := bus_lin * w
		if eff <= 0.0005:
			p.volume_db = MIN_DB
			if p.playing:
				p.stop()
		else:
			p.volume_db = clampf(linear_to_db(eff), MIN_DB, 0.0)
			if not p.playing:
				p.play()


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
# SAFE DUCK-TYPED SCENE SIGNAL AUTO-BINDING
# ==============================================================================

func _auto_bind_scene_signals() -> void:
	var tree := get_tree()
	if tree == null or tree.root == null:
		return
	bind_scene_nodes(tree.root)


func bind_scene_nodes(scan_root: Node = null) -> int:
	## Duck-types and connects cleanly to LightSwitch, SlideDoor, AirlockController, and WalkCamera nodes.
	## Safe to call repeatedly (idempotent per instance_id; zero hard script dependencies).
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

		var iid := n.get_instance_id()
		if _bound_node_ids.has(iid):
			continue

		# 1. Wall rocker LightSwitch (has_signal("toggled") + switch_name property)
		if n.has_signal("toggled") and ("switch_name" in n):
			n.connect("toggled", _on_light_switch_toggled.bind(n))
			_bound_node_ids[iid] = true
			newly_bound += 1
			continue

		# 2. EVA AirlockController (openness_changed + get_inner_openness + get_outer_openness)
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

		# 3. Interior proximity SlideDoor (openness_changed(open_t) + get_openness)
		if n.has_signal("openness_changed") and n.has_method("get_openness"):
			_door_states[iid] = {
				"prev_t": float(n.call("get_openness")),
				"cooldown": 0.0,
			}
			n.connect("openness_changed", _on_slide_door_changed.bind(n))
			_bound_node_ids[iid] = true
			newly_bound += 1
			continue

		# 4. WalkCamera / Player CharacterBody3D (duck-typed via step_movement)
		if n is CharacterBody3D and n.has_method("step_movement"):
			set_tracked_player(n as CharacterBody3D)
			_bound_node_ids[iid] = true
			newly_bound += 1

	return newly_bound


func set_tracked_player(player: CharacterBody3D) -> void:
	_tracked_player = player
	_tracked_player_has_hyperspeed = (player != null and is_instance_valid(player) and ("hyperspeed_enabled" in player))
	_tracked_player_has_test_ground = (player != null and is_instance_valid(player) and player.has_method("is_grounded_for_audio_test"))
	_step_dist_accum = 0.0
	_step_idle_time = 0.0
	_step_speed_ema = 0.0
	_step_foot_index = 0
	if player != null and is_instance_valid(player):
		_last_step_pos = player.global_position
		_has_last_step_pos = true
	else:
		_has_last_step_pos = false


func _resolve_cached_player() -> void:
	## Called only on the 4 Hz tick when _tracked_player is null/invalid (zero per-frame overhead).
	var tree := get_tree()
	if tree == null or tree.root == null:
		return
	var stack: Array[Node] = [tree.root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n == null or not is_instance_valid(n):
			continue
		if n is CharacterBody3D and n.has_method("step_movement"):
			set_tracked_player(n as CharacterBody3D)
			return
		for c in n.get_children():
			stack.append(c)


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
		# AirlockController.State: 1 = DEPRESSURIZING, 3 = PRESSURIZING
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


func compute_effective_stride(horiz_speed: float, is_hyperspeed: bool) -> float:
	## Smooth athletic stride curve across crouch (2.31 m/s -> 1.30 m), walk (4.20 m/s -> 1.75 m),
	## sprint (6.93 m/s -> 2.15 m), and 5x hyperspeed, bounded cleanly by FOOTSTEP_MIN_INTERVAL_S
	## so footsteps stay rhythmically even without beat-aliasing or machine-gunning.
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
	if not _has_last_step_pos:
		_last_step_pos = pos
		_has_last_step_pos = true
		return false

	var dx := pos.x - _last_step_pos.x
	var dz := pos.z - _last_step_pos.z
	var delta_xz := sqrt(dx * dx + dz * dz)
	_last_step_pos = pos

	# Speed-aware per-frame teleport guard (allows 34.65 m/s 5x hyperspeed sprint even at low FPS,
	# while still catching instant spawn / F1-F6 room teleports).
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
	# Short EMA on speed eliminates float32 position jitter & 1-frame slope spikes on stride length
	_step_speed_ema = horiz_speed if _step_speed_ema <= 0.01 else lerpf(_step_speed_ema, horiz_speed, clampf(delta * 14.0, 0.0, 1.0))
	var is_hyperspeed := _tracked_player_has_hyperspeed and bool(body.get("hyperspeed_enabled"))
	var effective_stride := compute_effective_stride(_step_speed_ema, is_hyperspeed)
	_step_dist_accum += delta_xz
	if _step_dist_accum >= effective_stride - 1e-4:
		_step_dist_accum = maxf(0.0, _step_dist_accum - effective_stride)
		if _step_dist_accum >= effective_stride:
			_step_dist_accum = fmod(_step_dist_accum, effective_stride)
		# Alternating Left/Right bipedal micro-pitch bias (±2% L/R + ±2.5% organic variance -> [0.955..1.046])
		var lr_bias := 0.98 if _step_foot_index == 0 else 1.02
		_step_foot_index = 1 - _step_foot_index
		var step_pitch := lr_bias * _rng.randf_range(0.975, 1.025)
		var clip := "sfx_footstep_regolith" if _current_zone == "mars_outdoor" else "sfx_footstep_tile"
		play_sfx(clip, Vector3.ZERO, -9.0, step_pitch)
		return true
	return false
