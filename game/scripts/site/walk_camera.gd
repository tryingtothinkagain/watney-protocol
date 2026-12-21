extends CharacterBody3D
## First-person walk review & agronomy lab camera.
## WASD · mouse · Q/E or ←/→ turn · Shift sprint · C crouch · Space jump · = 5× speed · Click/F interact · Esc
## [ / ] mouse sens · O settings · Tab lab controls · B build mode · T +24h bunk skip
## F1 living · F2 basement · F3 stair top · F6 Player Lab · F11 fullscreen

@export var walk_speed: float = 4.2
@export var sprint_mult: float = 1.65
@export var crouch_mult: float = 0.55
@export var ground_accel: float = 22.0
@export var ground_decel: float = 34.0
@export var ground_turn_accel: float = 44.0
@export var air_accel: float = 7.5
@export var air_decel: float = 3.5
@export var look_sens: float = 0.0009
@export var turn_speed: float = 2.2
@export var jump_velocity: float = 3.2

const SETTINGS_PATH := "user://settings.cfg"
const HOVER_OUTLINE_SHADER := preload("res://shaders/hover_outline.gdshader")
const EvaSuitControllerScript := preload("res://scripts/core/eva_suit_controller.gd")
const MarsLandscapeBuilderScript := preload("res://scripts/site/mars_landscape_builder.gd")
const BASE_LOOK_SENS := 0.0012
const DEFAULT_SENS_SCALE := 0.75
const MIN_SENS_SCALE := 0.05
const MAX_SENS_SCALE := 2.00
const HYPERSPEED_MULT := 5.0
const DEFAULT_FLOOR_SNAP_LENGTH := 0.35
const HYPERSPEED_FLOOR_SNAP_LENGTH := 1.25
const MARS_EXPLORE_MAX_RADIUS := 9200.0
const OUTDOOR_FLOOR_CLAMP_MARGIN := 0.45
const PAD_VOID_RESCUE_Y := -12.0

const DEFAULT_SOL_LENGTH_MIN := 1477.0
const DEFAULT_TIME_SCALE_MIN_PER_SEC := 3.3
const REALTIME_MIN_PER_SEC := 1.0 / 60.0
const MAX_TIME_SCALE_MIN_PER_SEC := 198.0
const TIME_SPEED_PRESETS: Array[Dictionary] = [
	{"id": "pause", "label": "Pause (0×)", "short": "Paused (0×)", "rate": 0.0, "paused": true},
	{"id": "realtime", "label": "Real-Time (1×)", "short": "Real-Time (1×)", "rate": REALTIME_MIN_PER_SEC, "paused": false},
	{"id": "normal", "label": "Normal (Default)", "short": "Normal", "rate": 3.3, "paused": false},
	{"id": "fast", "label": "Fast (4×)", "short": "Fast (4×)", "rate": 13.2, "paused": false},
	{"id": "skywatch", "label": "Sky Watch (20×)", "short": "Sky Watch (20×)", "rate": 66.0, "paused": false},
	{"id": "ultra", "label": "Ultra (60×)", "short": "Ultra (60×)", "rate": 198.0, "paused": false},
]

const CONSTRUCTION_STAGE_PRESETS: Array[Dictionary] = [
	{"label": "Live Sol (Default)", "sol": -1.0},
	{"label": "Stage 1B: Permafrost Pits & ISRU (Sol 60)", "sol": 60.0},
	{"label": "Stage 1C: Rampless Thermal Bed (Sol 130)", "sol": 130.0},
	{"label": "Stage 2: Basement Walls & Backfill (Sol 230)", "sol": 230.0},
	{"label": "Stage 3: South Airlocks & Print (Sol 360)", "sol": 360.0},
	{"label": "Stage 4: Roof Crane (Sol 490)", "sol": 490.0},
	{"label": "Stage 5: Crew Dust Cleanout (Sol 600)", "sol": 600.0},
	{"label": "Stage 6: Crew Furniture Install (Sol 685)", "sol": 685.0},
	{"label": "Complete: Empty Walkable H4–H6 (Sol 750)", "sol": 750.0},
]

@onready var _pivot: Node3D = $Pivot
@onready var _camera: Camera3D = $Pivot/Camera3D
@onready var _collision: CollisionShape3D = $CollisionShape3D

var _yaw: float = 0.0
var _pitch: float = 0.0
var _captured: bool = true
var _crouching: bool = false
var hyperspeed_enabled: bool = false
var _hyperspeed_badge: PanelContainer = null
var _hovered_target: Object = null
var _reticle: ColorRect = null
var _prompt_label: Label = null
var _prompt_box: PanelContainer = null
var _hover_glow_mat: Material = null
var _glow_target: Object = null
var _glow_meshes: Array[MeshInstance3D] = []
var _hydro_mgr: Node = null
var _mars_clock: Node = null
var _menu_ctrl: Node = null
var _earth_ctrl: Node = null
var _shuttle_ctrl: Node = null
var _shuttle_ride_active: bool = false
var eva_suit: EvaSuitControllerScript = null

var _sens_scale: float = DEFAULT_SENS_SCALE
var _settings_open: bool = false
var _settings_panel: PanelContainer = null
var _sens_slider: HSlider = null
var _sens_value_label: Label = null
var _time_slider: HSlider = null
var _time_value_label: Label = null
var _time_preset_btns: Array[Dictionary] = []
var _time_btn_style_normal: StyleBoxFlat = null
var _time_btn_style_hover: StyleBoxFlat = null
var _time_btn_style_active: StyleBoxFlat = null
var _const_section_box: VBoxContainer = null
var _const_stage_opt: OptionButton = null
var _const_value_label: Label = null
var _ssao_ssil_enabled: bool = false
var _ssao_ssil_btn: Button = null
var _ssao_ssil_value_label: Label = null
var _toast_box: PanelContainer = null
var _toast_label: Label = null
var _toast_timer: float = 0.0
var _perimeter_toast_cooldown: float = 0.0
var _cached_gravity: float = 3.71
var _hover_ray_query: PhysicsRayQueryParameters3D = null
var _vehicle_ray_query: PhysicsRayQueryParameters3D = null
var _last_prompt_text: String = ""
var _last_prompt_box_sz: Vector2 = Vector2.ZERO
var _last_reticle_color: Color = Color(-1.0, -1.0, -1.0, -1.0)

const STAND_HEIGHT := 1.83
const CROUCH_HEIGHT := 1.18
const CAM_STAND_Y := 1.72
const CAM_CROUCH_Y := 1.08
const SPAWN_LIVING := Vector3(0.0, 0.4, 2.8)
const SPAWN_BASEMENT := Vector3(0.0, -2.5, 0.2)
const SPAWN_STAIR_TOP := Vector3(-1.55, 0.45, 1.35)
const SPAWN_PLAYER_LAB := Vector3(2.79, -2.55, -1.70) # West entrance of unified H2 B-03+B-04 Executive Suite
const INTERACT_RANGE := 3.6
const VEHICLE_TELEMETRY_RANGE := 16.0


func _ready() -> void:
	# Decouple look pivot/camera from 60 Hz physics interpolation so raw mouse look has 0-frame lag
	# and zero "[Physics interpolation] Interpolated Camera3D" warnings while body walking stays
	# smoothly interpolated at 144 Hz via get_global_transform_interpolated() in _process().
	_pivot.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_camera.top_level = true
	_camera.current = true
	set_notify_transform(true)
	floor_snap_length = DEFAULT_FLOOR_SNAP_LENGTH
	floor_max_angle = deg_to_rad(70.0)
	floor_constant_speed = true
	floor_block_on_wall = true
	safe_margin = 0.01
	_cached_gravity = float(ProjectSettings.get_setting("physics/3d/default_gravity", 3.71))
	_hover_ray_query = PhysicsRayQueryParameters3D.new()
	_hover_ray_query.collision_mask = 2
	_load_settings()
	_build_interact_hud()
	_build_settings_ui()
	_spawn_player_lab()
	eva_suit = EvaSuitControllerScript.new()
	add_child(eva_suit)
	eva_suit.setup(self, not _is_earth_tutorial(), false)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	call_deferred("_bind_hydro_manager")
	print("WalkCamera ready in H2 Player Lab at ", global_position)


func _bind_hydro_manager() -> void:
	var p := get_parent()
	_hydro_mgr = p.get_node_or_null("HydroLabManager") if p != null else null
	_menu_ctrl = p.get_node_or_null("MainMenuController") if p != null else null
	_earth_ctrl = p.get_node_or_null("EarthTutorialController") if p != null else null
	if _hydro_mgr != null and _hydro_mgr.get("hud") != null:
		var h: Object = _hydro_mgr.get("hud")
		if h.has_signal("modal_changed") and not h.is_connected("modal_changed", _on_hydro_modal_changed):
			h.connect("modal_changed", _on_hydro_modal_changed)
	if _hydro_mgr != null and "npc_dialogue_panel" in _hydro_mgr:
		var np: Variant = _hydro_mgr.get("npc_dialogue_panel")
		if np is Object and (np as Object).has_signal("modal_changed") and not (np as Object).is_connected("modal_changed", _on_hydro_modal_changed):
			(np as Object).connect("modal_changed", _on_hydro_modal_changed)
	_ensure_mars_clock()
	_ensure_shuttle_controller()
	_apply_ssao_ssil_setting()
	_refresh_time_speed_ui()
	_refresh_construction_scrubber_ui()
	_refresh_ssao_ssil_ui()
	_append_hyperspeed_to_bottom_left_hint()
	if eva_suit != null:
		eva_suit.set_enabled(not _is_earth_tutorial())
		if not eva_suit.is_initial_suit_synced():
			eva_suit.sync_initial_suit_for_position(global_position)
		else:
			eva_suit.reset_position_tracking(global_position)


func _append_hyperspeed_to_bottom_left_hint() -> void:
	var p := get_parent()
	if p == null:
		return
	for child in p.get_children():
		if child is CanvasLayer:
			for sub in child.get_children():
				if sub is PanelContainer:
					for leaf in sub.get_children():
						if leaf is Label:
							var lbl := leaf as Label
							if lbl.text.find("F11 Fullscreen") >= 0 and lbl.text.find("5× Speed") < 0:
								lbl.text += " · = 5× Speed"
								(sub as PanelContainer).offset_right = maxf((sub as PanelContainer).offset_right, 470.0)
								return


func is_hyperspeed_enabled() -> bool:
	return hyperspeed_enabled


func set_hyperspeed(enabled: bool, show_toast: bool = false) -> void:
	if hyperspeed_enabled == enabled:
		if _hyperspeed_badge != null:
			_hyperspeed_badge.visible = hyperspeed_enabled
		return
	hyperspeed_enabled = enabled
	floor_snap_length = HYPERSPEED_FLOOR_SNAP_LENGTH if hyperspeed_enabled else DEFAULT_FLOOR_SNAP_LENGTH
	if _hyperspeed_badge != null:
		_hyperspeed_badge.visible = hyperspeed_enabled
	if show_toast:
		if hyperspeed_enabled:
			var hs_walk := walk_speed * HYPERSPEED_MULT
			var hs_sprint := walk_speed * sprint_mult * HYPERSPEED_MULT
			_show_toast("HYPERSPEED 5× ON  ·  %.1f m/s walk / %.1f m/s sprint  ([=] toggle)" % [hs_walk, hs_sprint])
		else:
			_show_toast("Hyperspeed OFF  ·  Normal Speed (%.1f m/s walk)" % walk_speed)


func toggle_hyperspeed(show_toast: bool = true) -> void:
	set_hyperspeed(not hyperspeed_enabled, show_toast)


func _is_earth_tutorial() -> bool:
	var p := get_parent()
	if p != null and p.name == "EarthTutorialRoot":
		return true
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr) and "earth_tutorial_mode" in _hydro_mgr:
		return bool(_hydro_mgr.get("earth_tutorial_mode"))
	return false


func get_eva_suit_controller() -> EvaSuitControllerScript:
	return eva_suit


func _ensure_shuttle_controller() -> Node:
	if _shuttle_ctrl != null and is_instance_valid(_shuttle_ctrl):
		return _shuttle_ctrl
	var p := get_parent()
	if p != null:
		_shuttle_ctrl = p.get_node_or_null("ArrivalShuttleController")
	if _shuttle_ctrl == null and is_inside_tree():
		var tree := get_tree()
		if tree != null:
			_shuttle_ctrl = tree.get_first_node_in_group("arrival_shuttle_controller")
	return _shuttle_ctrl


func is_shuttle_ride_active() -> bool:
	return _shuttle_ride_active


func set_shuttle_ride_active(active: bool) -> void:
	if _shuttle_ride_active == active:
		return
	_shuttle_ride_active = active
	velocity = Vector3.ZERO
	if active:
		_hovered_target = null
		_clear_hover_glow()
		if _prompt_box != null:
			_prompt_box.visible = false
		if _reticle != null:
			_reticle.visible = false
	else:
		if _reticle != null:
			_reticle.visible = true
		if _camera != null:
			_camera.current = true
		_sync_camera_transform(false)


func serialize_player_state() -> Dictionary:
	var out := {
		"pos": [global_position.x, global_position.y, global_position.z],
		"yaw": _yaw,
		"pitch": _pitch,
		"crouching": _crouching,
	}
	if eva_suit != null:
		out["eva_suit"] = eva_suit.get_state_dict()
	return out


func deserialize_player_state(state: Dictionary) -> void:
	if state.is_empty():
		return
	var pos_v: Variant = state.get("pos", null)
	if pos_v is Array and (pos_v as Array).size() >= 3:
		var pa := pos_v as Array
		global_position = Vector3(float(pa[0]), float(pa[1]), float(pa[2]))
	velocity = Vector3.ZERO
	if state.has("yaw"):
		_yaw = float(state["yaw"])
	if state.has("pitch"):
		_pitch = clampf(float(state["pitch"]), -1.35, 1.35)
	if _pivot != null:
		_pivot.rotation = Vector3(_pitch, _yaw, 0.0)
	if state.has("crouching"):
		_crouching = bool(state["crouching"])
		_apply_crouch()
	reset_physics_interpolation()
	_sync_camera_transform(false)
	if eva_suit != null and not bool(state.get("skip_eva_sync", false)):
		var eva_v: Variant = state.get("eva_suit", null)
		if eva_v is Dictionary and not (eva_v as Dictionary).is_empty():
			eva_suit.load_state_dict(eva_v as Dictionary)
		else:
			eva_suit.sync_initial_suit_for_position(global_position)
	if not bool(state.get("skip_shuttle_sync", false)):
		var sc := _ensure_shuttle_controller()
		if sc != null and sc.has_method("evaluate_arrival_staging"):
			sc.call("evaluate_arrival_staging")


func _ensure_mars_clock() -> Node:
	if _mars_clock != null and is_instance_valid(_mars_clock):
		return _mars_clock
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		var mc: Variant = _hydro_mgr.get("mars_clock")
		if mc is Node and is_instance_valid(mc):
			_mars_clock = mc as Node
			return _mars_clock
	var p := get_parent()
	if p != null:
		var sibling := p.get_node_or_null("MarsClock")
		if sibling != null:
			_mars_clock = sibling
			return _mars_clock
		if "mars_clock" in p:
			var prop_mc: Variant = p.get("mars_clock")
			if prop_mc is Node and is_instance_valid(prop_mc):
				_mars_clock = prop_mc as Node
				return _mars_clock
	if is_inside_tree():
		var tree := get_tree()
		if tree != null and tree.root != null:
			var found := tree.root.find_child("MarsClock", true, false)
			if found != null:
				_mars_clock = found
				return _mars_clock
	return null


func _get_live_time_state() -> Dictionary:
	var mc := _ensure_mars_clock()
	if mc != null:
		var sol_len := maxf(60.0, float(mc.get("sol_length_minutes")))
		var rate := maxf(0.0, float(mc.get("time_scale_min_per_sec")))
		var is_paused := bool(mc.get("paused"))
		return {"rate": rate, "paused": is_paused, "sol_len": sol_len}
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		var sim_obj: Variant = _hydro_mgr.get("sim")
		if sim_obj is Object:
			var is_paused := bool((sim_obj as Object).get("paused"))
			var rate := maxf(0.0, float((sim_obj as Object).get("world_time_scale_min_per_sec")))
			return {"rate": rate, "paused": is_paused, "sol_len": DEFAULT_SOL_LENGTH_MIN}
	return {"rate": DEFAULT_TIME_SCALE_MIN_PER_SEC, "paused": false, "sol_len": DEFAULT_SOL_LENGTH_MIN}


func set_time_speed(rate_min_per_sec: float, is_paused: bool = false) -> void:
	var rate := clampf(rate_min_per_sec, 0.0, MAX_TIME_SCALE_MIN_PER_SEC)
	var pause_now := is_paused or rate <= 0.0001
	var mc := _ensure_mars_clock()

	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		if pause_now:
			if _hydro_mgr.has_method("set_world_clock_paused"):
				_hydro_mgr.call("set_world_clock_paused", true)
		else:
			if _hydro_mgr.has_method("set_world_clock_rate"):
				_hydro_mgr.call("set_world_clock_rate", rate)

	# Also directly update MarsClock in case HydroLabManager is absent or unbound.
	if mc != null:
		if pause_now:
			mc.set("paused", true)
		else:
			mc.set("paused", false)
			mc.set("time_scale_min_per_sec", rate)

	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		var h: Variant = _hydro_mgr.get("hud")
		if h is Object and (h as Object).has_method("refresh_status"):
			(h as Object).call("refresh_status")

	_refresh_time_speed_ui()


func _rate_to_slider(rate: float, is_paused: bool) -> float:
	if is_paused or rate <= 0.0001:
		return 0.0
	var lo := log(REALTIME_MIN_PER_SEC)
	var hi := log(MAX_TIME_SCALE_MIN_PER_SEC)
	var clamped := clampf(rate, REALTIME_MIN_PER_SEC, MAX_TIME_SCALE_MIN_PER_SEC)
	var t := clampf((log(clamped) - lo) / maxf(0.0001, hi - lo), 0.0, 1.0)
	return 1.0 + t * 99.0


func _slider_to_rate(slider_val: float) -> float:
	if slider_val < 0.75:
		return 0.0
	var lo := log(REALTIME_MIN_PER_SEC)
	var hi := log(MAX_TIME_SCALE_MIN_PER_SEC)
	var t := clampf((slider_val - 1.0) / 99.0, 0.0, 1.0)
	var rate := exp(lerpf(lo, hi, t))
	# Gentle snap when dragging very close to a named preset
	for p: Dictionary in TIME_SPEED_PRESETS:
		if bool(p["paused"]):
			continue
		var pr := float(p["rate"])
		if absf(slider_val - _rate_to_slider(pr, false)) <= 0.8:
			return pr
	return clampf(rate, REALTIME_MIN_PER_SEC, MAX_TIME_SCALE_MIN_PER_SEC)


func _match_time_preset_id(rate: float, is_paused: bool) -> String:
	if is_paused or rate <= 0.0001:
		return "pause"
	for p: Dictionary in TIME_SPEED_PRESETS:
		if bool(p["paused"]):
			continue
		var pr := float(p["rate"])
		if pr > 0.0 and absf(rate - pr) <= maxf(0.002, pr * 0.03):
			return String(p["id"])
	return ""


func _format_sol_duration(rate: float, sol_len_min: float) -> String:
	if rate <= 0.0001:
		return "paused"
	var sol_sec := sol_len_min / rate
	if sol_sec >= 3600.0:
		return "~%.1fh/sol" % (sol_sec / 3600.0)
	if sol_sec >= 60.0:
		return "~%.1fm/sol" % (sol_sec / 60.0)
	return "~%.1fs/sol" % sol_sec


func _format_time_speed_readout(rate: float, is_paused: bool, sol_len_min: float) -> String:
	if is_paused or rate <= 0.0001:
		return "Paused (0×) · Clock Stopped"
	var dur := _format_sol_duration(rate, sol_len_min)
	var rate_txt: String
	if rate < 0.1:
		rate_txt = "%.2f min/s" % rate
	elif rate < 10.0:
		rate_txt = "%.1f min/s" % rate
	else:
		rate_txt = "%.1f min/s" % rate if absf(rate - roundf(rate)) > 0.05 else "%.0f min/s" % rate

	var preset_id := _match_time_preset_id(rate, false)
	if preset_id != "":
		for p: Dictionary in TIME_SPEED_PRESETS:
			if String(p["id"]) == preset_id:
				return "%s · %s (%s)" % [String(p["short"]), rate_txt, dur]

	var mult := rate / DEFAULT_TIME_SCALE_MIN_PER_SEC
	if mult < 0.1:
		return "Custom (%.1f× real) · %s (%s)" % [rate / REALTIME_MIN_PER_SEC, rate_txt, dur]
	if mult < 10.0:
		return "Custom (%.2f×) · %s (%s)" % [mult, rate_txt, dur]
	return "Custom (%.1f×) · %s (%s)" % [mult, rate_txt, dur]


func _refresh_time_speed_ui() -> void:
	var st := _get_live_time_state()
	var rate := float(st["rate"])
	var is_paused := bool(st["paused"])
	var sol_len := float(st["sol_len"])

	if _time_value_label != null:
		_time_value_label.text = _format_time_speed_readout(rate, is_paused, sol_len)
		_time_value_label.add_theme_color_override(
			"font_color",
			Color(0.95, 0.56, 0.44) if is_paused else Color(0.92, 0.72, 0.46)
		)

	if _time_slider != null:
		var target_val := _rate_to_slider(rate, is_paused)
		if not is_equal_approx(_time_slider.value, target_val):
			_time_slider.set_value_no_signal(target_val)

	var active_id := _match_time_preset_id(rate, is_paused)
	for entry: Dictionary in _time_preset_btns:
		var btn: Button = entry["button"] as Button
		if btn == null or not is_instance_valid(btn):
			continue
		var is_active := String(entry["id"]) == active_id
		if is_active and _time_btn_style_active != null:
			btn.add_theme_stylebox_override("normal", _time_btn_style_active)
			btn.add_theme_stylebox_override("hover", _time_btn_style_active)
			btn.add_theme_color_override("font_color", Color(1.0, 0.96, 0.88))
		elif _time_btn_style_normal != null:
			btn.add_theme_stylebox_override("normal", _time_btn_style_normal)
			if _time_btn_style_hover != null:
				btn.add_theme_stylebox_override("hover", _time_btn_style_hover)
			btn.add_theme_color_override("font_color", Color(0.84, 0.86, 0.90))


func _on_hydro_modal_changed(is_open: bool) -> void:
	if is_open:
		_captured = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_clear_hover_glow()
		if _prompt_box != null:
			_prompt_box.visible = false
	else:
		if not _is_modal_open():
			_captured = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _is_menu_blocking() -> bool:
	if _menu_ctrl == null or not is_instance_valid(_menu_ctrl):
		var p := get_parent()
		if p != null:
			_menu_ctrl = p.get_node_or_null("MainMenuController")
	if _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("is_menu_or_pause_open"):
		if bool(_menu_ctrl.call("is_menu_or_pause_open")):
			return true
	if _earth_ctrl == null or not is_instance_valid(_earth_ctrl):
		var p2 := get_parent()
		if p2 != null:
			_earth_ctrl = p2.get_node_or_null("EarthTutorialController")
	if _earth_ctrl != null and is_instance_valid(_earth_ctrl) and "_active_modal" in _earth_ctrl:
		if String(_earth_ctrl.get("_active_modal")) != "":
			return true
	return false


func _is_modal_open() -> bool:
	var hydro_open := _hydro_mgr != null and _hydro_mgr.has_method("is_modal_open") and bool(_hydro_mgr.call("is_modal_open"))
	return _is_menu_blocking() or hydro_open or _settings_open


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		_sens_scale = clampf(float(cfg.get_value("controls", "mouse_sensitivity", DEFAULT_SENS_SCALE)), MIN_SENS_SCALE, MAX_SENS_SCALE)
		_ssao_ssil_enabled = bool(cfg.get_value("graphics", "ssao_ssil_enabled", false))
	else:
		_sens_scale = DEFAULT_SENS_SCALE
		_ssao_ssil_enabled = false
	look_sens = BASE_LOOK_SENS * _sens_scale


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)
	cfg.set_value("controls", "mouse_sensitivity", snappedf(_sens_scale, 0.01))
	cfg.set_value("graphics", "ssao_ssil_enabled", _ssao_ssil_enabled)
	cfg.save(SETTINGS_PATH)


func _apply_ssao_ssil_setting() -> void:
	var p := get_parent()
	if p != null and p.has_method("set_ssao_ssil_enabled"):
		p.call("set_ssao_ssil_enabled", _ssao_ssil_enabled)
		return
	if p != null:
		var we := p.get_node_or_null("WorldEnvironment") as WorldEnvironment
		if we == null:
			for ch in p.get_children():
				if ch is WorldEnvironment:
					we = ch as WorldEnvironment
					break
		if we != null and we.environment != null:
			we.environment.ssao_enabled = _ssao_ssil_enabled
			we.environment.ssil_enabled = _ssao_ssil_enabled


func set_ssao_ssil_enabled(enabled: bool, show_toast: bool = false) -> void:
	_ssao_ssil_enabled = enabled
	_apply_ssao_ssil_setting()
	_refresh_ssao_ssil_ui()
	_save_settings()
	if show_toast:
		_show_toast("SSAO / SSIL GI: %s" % ("ON (Ultra Quality)" if _ssao_ssil_enabled else "OFF (144 Hz Performance)"))


func _refresh_ssao_ssil_ui() -> void:
	if _ssao_ssil_btn != null:
		_ssao_ssil_btn.text = "SSAO / SSIL GI: ON (Click for 144 Hz OFF)" if _ssao_ssil_enabled else "SSAO / SSIL GI: OFF (144 Hz Default · Click to Enable)"
	if _ssao_ssil_value_label != null:
		_ssao_ssil_value_label.text = "ON (Ultra)" if _ssao_ssil_enabled else "OFF (144 Hz)"
		_ssao_ssil_value_label.add_theme_color_override(
			"font_color",
			Color(0.96, 0.78, 0.36) if _ssao_ssil_enabled else Color(0.56, 0.92, 0.68)
		)


func set_sensitivity_scale(new_scale: float, show_toast: bool = false) -> void:
	_sens_scale = clampf(snappedf(new_scale, 0.01), MIN_SENS_SCALE, MAX_SENS_SCALE)
	look_sens = BASE_LOOK_SENS * _sens_scale
	if _sens_slider != null and not is_equal_approx(_sens_slider.value, _sens_scale):
		_sens_slider.set_value_no_signal(_sens_scale)
	if _sens_value_label != null:
		_sens_value_label.text = "%.2fx" % _sens_scale
	_save_settings()
	if show_toast:
		_show_toast("Mouse Sensitivity: %.2fx   ([ / ] adjust · O Settings)" % _sens_scale)


func _step_sensitivity(dir: int) -> void:
	var step := 0.05 if (_sens_scale < 0.30 or (_sens_scale <= 0.30 and dir < 0)) else 0.10
	set_sensitivity_scale(_sens_scale + float(dir) * step, true)


func show_toast(msg: String) -> void:
	_show_toast(msg)


func _show_toast(msg: String) -> void:
	if _toast_box == null or _toast_label == null:
		return
	_toast_label.text = msg
	_toast_box.visible = true
	_toast_box.modulate.a = 1.0
	_toast_timer = 2.4


func set_settings_open(open: bool) -> void:
	if _settings_open == open:
		return
	_settings_open = open
	if _settings_panel != null:
		_settings_panel.visible = open
	if open:
		_captured = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_clear_hover_glow()
		if _prompt_box != null:
			_prompt_box.visible = false
		_refresh_time_speed_ui()
		_refresh_construction_scrubber_ui()
		_refresh_ssao_ssil_ui()
	else:
		if not _is_modal_open():
			_captured = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _build_settings_ui() -> void:
	var layer := CanvasLayer.new()
	layer.name = "SettingsHUD"
	layer.layer = 12
	add_child(layer)

	# Brief top-center toast for [ / ] sensitivity adjustments
	_toast_box = PanelContainer.new()
	_toast_box.anchor_left = 0.5
	_toast_box.anchor_top = 0.0
	_toast_box.anchor_right = 0.5
	_toast_box.anchor_bottom = 0.0
	_toast_box.offset_left = -215
	_toast_box.offset_top = 16
	_toast_box.offset_right = 215
	_toast_box.offset_bottom = 48
	_toast_box.visible = false
	_toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tsb := StyleBoxFlat.new()
	tsb.bg_color = Color(0.08, 0.09, 0.12, 0.86)
	tsb.border_color = Color(0.76, 0.48, 0.28, 0.72)
	tsb.set_border_width_all(1)
	tsb.set_corner_radius_all(6)
	tsb.content_margin_left = 14
	tsb.content_margin_right = 14
	tsb.content_margin_top = 6
	tsb.content_margin_bottom = 6
	_toast_box.add_theme_stylebox_override("panel", tsb)
	layer.add_child(_toast_box)

	_toast_label = Label.new()
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_font_size_override("font_size", 13)
	_toast_label.add_theme_color_override("font_color", Color(0.96, 0.92, 0.86))
	_toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_box.add_child(_toast_label)

	# Toggleable Settings Panel (O key)
	_settings_panel = PanelContainer.new()
	_settings_panel.name = "SettingsPanel"
	_settings_panel.anchor_left = 0.5
	_settings_panel.anchor_top = 0.5
	_settings_panel.anchor_right = 0.5
	_settings_panel.anchor_bottom = 0.5
	_settings_panel.offset_left = -285
	_settings_panel.offset_top = -310
	_settings_panel.offset_right = 285
	_settings_panel.offset_bottom = 310
	_settings_panel.visible = false
	var psb := StyleBoxFlat.new()
	psb.bg_color = Color(0.08, 0.09, 0.12, 0.94)
	psb.border_color = Color(0.76, 0.48, 0.28, 0.78)
	psb.set_border_width_all(2)
	psb.set_corner_radius_all(8)
	psb.content_margin_left = 20
	psb.content_margin_right = 20
	psb.content_margin_top = 16
	psb.content_margin_bottom = 16
	_settings_panel.add_theme_stylebox_override("panel", psb)
	layer.add_child(_settings_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 11)
	_settings_panel.add_child(vbox)

	var title_row := HBoxContainer.new()
	vbox.add_child(title_row)
	var title := Label.new()
	title.text = "OPTIONS · CONTROLS & TIME SPEED"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 16)
	title.add_theme_color_override("font_color", Color(0.96, 0.92, 0.86))
	title_row.add_child(title)
	var close_x := Button.new()
	close_x.text = "Close (O)"
	close_x.pressed.connect(func() -> void: set_settings_open(false))
	title_row.add_child(close_x)

	var sep := HSeparator.new()
	vbox.add_child(sep)

	var label_row := HBoxContainer.new()
	vbox.add_child(label_row)
	var sl_lbl := Label.new()
	sl_lbl.text = "Mouse Look Sensitivity"
	sl_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sl_lbl.add_theme_font_size_override("font_size", 14)
	label_row.add_child(sl_lbl)
	_sens_value_label = Label.new()
	_sens_value_label.text = "%.2fx" % _sens_scale
	_sens_value_label.add_theme_font_size_override("font_size", 14)
	_sens_value_label.add_theme_color_override("font_color", Color(0.92, 0.72, 0.46))
	label_row.add_child(_sens_value_label)

	_sens_slider = HSlider.new()
	_sens_slider.min_value = MIN_SENS_SCALE
	_sens_slider.max_value = MAX_SENS_SCALE
	_sens_slider.step = 0.05
	_sens_slider.value = _sens_scale
	_sens_slider.custom_minimum_size = Vector2(460, 24)
	_sens_slider.value_changed.connect(func(v: float) -> void: set_sensitivity_scale(v, false))
	vbox.add_child(_sens_slider)

	var preset_row := HBoxContainer.new()
	preset_row.add_theme_constant_override("separation", 8)
	vbox.add_child(preset_row)
	for preset: Array in [["0.15x Ultra-Low", 0.15], ["0.40x Low", 0.40], ["0.75x Default", 0.75], ["1.30x Fast", 1.30]]:
		var b := Button.new()
		b.text = str(preset[0])
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var val := float(preset[1])
		b.pressed.connect(func() -> void: set_sensitivity_scale(val, false))
		preset_row.add_child(b)

	var hint := Label.new()
	hint.text = "Quick hotkeys anytime: [ slower  ·  ] faster  ·  = 5× Speed  ·  Saved automatically"
	hint.add_theme_font_size_override("font_size", 12)
	hint.add_theme_color_override("font_color", Color(0.72, 0.74, 0.78))
	vbox.add_child(hint)

	var sep_time := HSeparator.new()
	vbox.add_child(sep_time)

	var time_header := HBoxContainer.new()
	vbox.add_child(time_header)
	var time_lbl := Label.new()
	time_lbl.text = "Mars Time Speed"
	time_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	time_lbl.add_theme_font_size_override("font_size", 14)
	time_header.add_child(time_lbl)
	_time_value_label = Label.new()
	_time_value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_time_value_label.add_theme_font_size_override("font_size", 13)
	_time_value_label.add_theme_color_override("font_color", Color(0.92, 0.72, 0.46))
	time_header.add_child(_time_value_label)

	_time_slider = HSlider.new()
	_time_slider.min_value = 0.0
	_time_slider.max_value = 100.0
	_time_slider.step = 0.5
	_time_slider.custom_minimum_size = Vector2(460, 24)
	_time_slider.value_changed.connect(func(v: float) -> void:
		if v < 0.75:
			set_time_speed(0.0, true)
		else:
			set_time_speed(_slider_to_rate(v), false)
	)
	vbox.add_child(_time_slider)

	_time_btn_style_normal = StyleBoxFlat.new()
	_time_btn_style_normal.bg_color = Color(0.14, 0.16, 0.21, 0.92)
	_time_btn_style_normal.border_color = Color(0.32, 0.36, 0.44, 0.75)
	_time_btn_style_normal.set_border_width_all(1)
	_time_btn_style_normal.set_corner_radius_all(5)
	_time_btn_style_normal.content_margin_left = 8
	_time_btn_style_normal.content_margin_right = 8
	_time_btn_style_normal.content_margin_top = 6
	_time_btn_style_normal.content_margin_bottom = 6

	_time_btn_style_hover = StyleBoxFlat.new()
	_time_btn_style_hover.bg_color = Color(0.20, 0.23, 0.30, 0.96)
	_time_btn_style_hover.border_color = Color(0.62, 0.48, 0.34, 0.85)
	_time_btn_style_hover.set_border_width_all(1)
	_time_btn_style_hover.set_corner_radius_all(5)
	_time_btn_style_hover.content_margin_left = 8
	_time_btn_style_hover.content_margin_right = 8
	_time_btn_style_hover.content_margin_top = 6
	_time_btn_style_hover.content_margin_bottom = 6

	_time_btn_style_active = StyleBoxFlat.new()
	_time_btn_style_active.bg_color = Color(0.42, 0.24, 0.13, 0.96)
	_time_btn_style_active.border_color = Color(0.94, 0.66, 0.38, 0.98)
	_time_btn_style_active.set_border_width_all(2)
	_time_btn_style_active.set_corner_radius_all(5)
	_time_btn_style_active.content_margin_left = 8
	_time_btn_style_active.content_margin_right = 8
	_time_btn_style_active.content_margin_top = 6
	_time_btn_style_active.content_margin_bottom = 6

	_time_preset_btns.clear()
	var time_grid := GridContainer.new()
	time_grid.columns = 3
	time_grid.add_theme_constant_override("h_separation", 8)
	time_grid.add_theme_constant_override("v_separation", 8)
	vbox.add_child(time_grid)
	for preset: Dictionary in TIME_SPEED_PRESETS:
		var tb := Button.new()
		tb.text = String(preset["label"])
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tb.add_theme_font_size_override("font_size", 13)
		var pr := float(preset["rate"])
		var pp := bool(preset["paused"])
		tb.pressed.connect(func() -> void: set_time_speed(pr, pp))
		time_grid.add_child(tb)
		_time_preset_btns.append({"id": String(preset["id"]), "button": tb})

	var time_hint := Label.new()
	time_hint.text = "Syncs live with Mars sky, moons & Hydro Lab · Try Sky Watch (20×) for Phobos & Deimos"
	time_hint.add_theme_font_size_override("font_size", 12)
	time_hint.add_theme_color_override("font_color", Color(0.72, 0.74, 0.78))
	vbox.add_child(time_hint)

	# Block 2 Construction Stage Scrubber (H4-H6 Wave 2 Inspector)
	_const_section_box = VBoxContainer.new()
	_const_section_box.name = "ConstructionInspectorSection"
	_const_section_box.add_theme_constant_override("separation", 6)
	vbox.add_child(_const_section_box)

	_const_section_box.add_child(HSeparator.new())
	var const_hdr := HBoxContainer.new()
	_const_section_box.add_child(const_hdr)
	var const_lbl := Label.new()
	const_lbl.text = "Block 2 Construction Inspector (H4–H6)"
	const_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	const_lbl.add_theme_font_size_override("font_size", 14)
	const_hdr.add_child(const_lbl)
	_const_value_label = Label.new()
	_const_value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_const_value_label.add_theme_font_size_override("font_size", 12)
	_const_value_label.add_theme_color_override("font_color", Color(0.56, 0.88, 0.96))
	const_hdr.add_child(_const_value_label)

	_const_stage_opt = OptionButton.new()
	_const_stage_opt.name = "ConstructionStageOption"
	_const_stage_opt.focus_mode = Control.FOCUS_NONE
	_const_stage_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_const_stage_opt.add_theme_font_size_override("font_size", 13)
	for ci in range(CONSTRUCTION_STAGE_PRESETS.size()):
		_const_stage_opt.add_item(String(CONSTRUCTION_STAGE_PRESETS[ci]["label"]), ci)
	_const_stage_opt.selected = 0
	_const_stage_opt.item_selected.connect(func(sel_i: int) -> void:
		if sel_i >= 0 and sel_i < CONSTRUCTION_STAGE_PRESETS.size():
			set_construction_sol_override(float(CONSTRUCTION_STAGE_PRESETS[sel_i]["sol"]))
	)
	_const_section_box.add_child(_const_stage_opt)

	var const_hint := Label.new()
	const_hint.text = "Scrubs Block 2 (H4–H6) construction geometry live without altering MarsClock · Default: Live Sol"
	const_hint.add_theme_font_size_override("font_size", 11)
	const_hint.add_theme_color_override("font_color", Color(0.72, 0.74, 0.78))
	_const_section_box.add_child(const_hint)

	# Graphics: 144 Hz Native vs Ultra SSAO/SSIL Screen-Space GI live toggle
	vbox.add_child(HSeparator.new())
	var gfx_hdr := HBoxContainer.new()
	vbox.add_child(gfx_hdr)
	var gfx_lbl := Label.new()
	gfx_lbl.text = "Screen-Space AO / GI (SSAO + SSIL)"
	gfx_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gfx_lbl.add_theme_font_size_override("font_size", 14)
	gfx_hdr.add_child(gfx_lbl)
	_ssao_ssil_value_label = Label.new()
	_ssao_ssil_value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ssao_ssil_value_label.add_theme_font_size_override("font_size", 12)
	gfx_hdr.add_child(_ssao_ssil_value_label)

	_ssao_ssil_btn = Button.new()
	_ssao_ssil_btn.name = "SsaoSsilToggleButton"
	_ssao_ssil_btn.focus_mode = Control.FOCUS_NONE
	_ssao_ssil_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_ssao_ssil_btn.add_theme_font_size_override("font_size", 13)
	_ssao_ssil_btn.pressed.connect(func() -> void: set_ssao_ssil_enabled(not _ssao_ssil_enabled, true))
	vbox.add_child(_ssao_ssil_btn)

	var gfx_hint := Label.new()
	gfx_hint.text = "OFF (Default) keeps native 1440p locked at 144 Hz (~5.7 ms indoors) · ON adds ~5 ms screen-space GI"
	gfx_hint.add_theme_font_size_override("font_size", 11)
	gfx_hint.add_theme_color_override("font_color", Color(0.72, 0.74, 0.78))
	vbox.add_child(gfx_hint)

	_refresh_time_speed_ui()
	_refresh_construction_scrubber_ui()
	_refresh_ssao_ssil_ui()


func _find_wave2_construction_controller() -> Node:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null:
		return null
	return tree.get_first_node_in_group("wave2_construction_controller")


func set_construction_sol_override(sol_val: float) -> bool:
	var ctrl := _find_wave2_construction_controller()
	if ctrl == null or not is_instance_valid(ctrl):
		_refresh_construction_scrubber_ui()
		return false
	if ctrl.has_method("set_sol_override"):
		ctrl.call("set_sol_override", sol_val)
	elif "debug_sol_override" in ctrl:
		ctrl.set("debug_sol_override", sol_val)
	_refresh_construction_scrubber_ui()
	return true


func _refresh_construction_scrubber_ui() -> void:
	if _const_section_box == null:
		return
	var is_earth := _is_earth_tutorial()
	_const_section_box.visible = not is_earth
	if is_earth:
		return
	var ctrl := _find_wave2_construction_controller()
	var cur_ov := -1.0
	if ctrl != null and is_instance_valid(ctrl) and "debug_sol_override" in ctrl:
		cur_ov = float(ctrl.get("debug_sol_override"))
	if _const_value_label != null:
		if ctrl == null:
			_const_value_label.text = "Offline"
		elif cur_ov < 0.0:
			_const_value_label.text = "Live Sol (Default)"
			_const_value_label.add_theme_color_override("font_color", Color(0.56, 0.88, 0.96))
		else:
			_const_value_label.text = "Override: Sol %.0f" % cur_ov
			_const_value_label.add_theme_color_override("font_color", Color(0.96, 0.78, 0.36))
	if _const_stage_opt != null:
		var match_idx := 0
		for ci in range(CONSTRUCTION_STAGE_PRESETS.size()):
			var ps := float(CONSTRUCTION_STAGE_PRESETS[ci]["sol"])
			if (cur_ov < 0.0 and ps < 0.0) or (cur_ov >= 0.0 and ps >= 0.0 and absf(cur_ov - ps) < 0.5):
				match_idx = ci
				break
		if _const_stage_opt.selected != match_idx:
			_const_stage_opt.select(match_idx)


func _sync_camera_transform(use_interpolated: bool = true) -> void:
	if _camera == null or _pivot == null or not is_inside_tree():
		return
	var eye_y := CAM_CROUCH_Y if _crouching else CAM_STAND_Y
	var origin := get_global_transform_interpolated().origin if (use_interpolated and not Engine.is_in_physics_frame()) else global_position
	_camera.global_transform = Transform3D(_pivot.basis, origin + Vector3(0.0, eye_y, 0.0))


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED and not is_processing() and _camera != null and _pivot != null and is_inside_tree():
		_sync_camera_transform(false)


func _process(delta: float) -> void:
	if not _shuttle_ride_active:
		_sync_camera_transform(true)
	if _perimeter_toast_cooldown > 0.0:
		_perimeter_toast_cooldown = maxf(0.0, _perimeter_toast_cooldown - delta)
	if _toast_timer > 0.0 and _toast_box != null:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_box.visible = false
		elif _toast_timer < 0.55:
			_toast_box.modulate.a = clampf(_toast_timer / 0.55, 0.0, 1.0)
	if eva_suit != null:
		eva_suit.update_visuals(delta, _is_modal_open() or _shuttle_ride_active, _is_menu_blocking())


func _build_interact_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "InteractHUD"
	add_child(layer)

	_reticle = ColorRect.new()
	_reticle.size = Vector2(4, 4)
	_reticle.color = Color(1.0, 1.0, 1.0, 0.55)
	_reticle.anchor_left = 0.5
	_reticle.anchor_top = 0.5
	_reticle.anchor_right = 0.5
	_reticle.anchor_bottom = 0.5
	_reticle.offset_left = -2
	_reticle.offset_top = -2
	_reticle.offset_right = 2
	_reticle.offset_bottom = 2
	_reticle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_reticle)

	# Floating screen-space name pill projected above hovered clickable objects (zero center-screen box clutter)
	_prompt_box = PanelContainer.new()
	_prompt_box.name = "FloatingHoverTag"
	_prompt_box.anchor_left = 0.0
	_prompt_box.anchor_top = 0.0
	_prompt_box.anchor_right = 0.0
	_prompt_box.anchor_bottom = 0.0
	_prompt_box.visible = false
	_prompt_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pill_sb := StyleBoxFlat.new()
	pill_sb.bg_color = Color(0.05, 0.075, 0.105, 0.86)
	pill_sb.border_color = Color(0.45, 0.82, 0.94, 0.58)
	pill_sb.set_border_width_all(1)
	pill_sb.set_corner_radius_all(10)
	pill_sb.content_margin_left = 12
	pill_sb.content_margin_right = 12
	pill_sb.content_margin_top = 4
	pill_sb.content_margin_bottom = 4
	_prompt_box.add_theme_stylebox_override("panel", pill_sb)
	layer.add_child(_prompt_box)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_font_size_override("font_size", 13)
	_prompt_label.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	_prompt_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt_box.add_child(_prompt_label)

	# Unobtrusive bottom-left Hyperspeed 5x active badge (hidden when OFF)
	_hyperspeed_badge = PanelContainer.new()
	_hyperspeed_badge.name = "HyperspeedBadge"
	_hyperspeed_badge.anchor_left = 0.0
	_hyperspeed_badge.anchor_top = 1.0
	_hyperspeed_badge.anchor_right = 0.0
	_hyperspeed_badge.anchor_bottom = 1.0
	_hyperspeed_badge.offset_left = 16
	_hyperspeed_badge.offset_top = -124
	_hyperspeed_badge.offset_right = 198
	_hyperspeed_badge.offset_bottom = -94
	_hyperspeed_badge.visible = hyperspeed_enabled
	_hyperspeed_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var hs_sb := StyleBoxFlat.new()
	hs_sb.bg_color = Color(0.06, 0.11, 0.16, 0.90)
	hs_sb.border_color = Color(0.40, 0.86, 0.96, 0.88)
	hs_sb.set_border_width_all(1)
	hs_sb.border_width_left = 3
	hs_sb.set_corner_radius_all(6)
	hs_sb.content_margin_left = 10
	hs_sb.content_margin_right = 10
	hs_sb.content_margin_top = 4
	hs_sb.content_margin_bottom = 4
	_hyperspeed_badge.add_theme_stylebox_override("panel", hs_sb)
	layer.add_child(_hyperspeed_badge)

	var hs_lbl := Label.new()
	hs_lbl.text = "HYPERSPEED 5×  [=]"
	hs_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hs_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hs_lbl.add_theme_font_size_override("font_size", 12)
	hs_lbl.add_theme_color_override("font_color", Color(0.68, 0.96, 1.0))
	hs_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hyperspeed_badge.add_child(hs_lbl)

	# Dim grazing-angle Fresnel rim-only outline shader for hovered clickable meshes & NPCs
	var rim_mat := ShaderMaterial.new()
	rim_mat.shader = HOVER_OUTLINE_SHADER
	rim_mat.set_shader_parameter("rim_color", Color(0.68, 0.89, 1.0))
	rim_mat.set_shader_parameter("rim_start", 0.54)
	rim_mat.set_shader_parameter("rim_end", 0.94)
	rim_mat.set_shader_parameter("rim_power", 1.9)
	rim_mat.set_shader_parameter("rim_strength", 0.34)
	_hover_glow_mat = rim_mat


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if _settings_open:
			if event.keycode == KEY_ESCAPE or event.keycode == KEY_O:
				set_settings_open(false)
				return
			return
		if _is_menu_blocking():
			if event.keycode == KEY_ESCAPE and _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("is_pause_menu_open") and bool(_menu_ctrl.call("is_pause_menu_open")):
				_menu_ctrl.call("close_pause_menu")
			return
		if _is_modal_open():
			var h: Object = _hydro_mgr.get("hud") if _hydro_mgr != null else null
			var np_v: Variant = _hydro_mgr.get("npc_dialogue_panel") if (_hydro_mgr != null and "npc_dialogue_panel" in _hydro_mgr) else null
			if event.keycode == KEY_ESCAPE:
				if np_v is Object and (np_v as Object).has_method("is_open") and bool((np_v as Object).call("is_open")):
					(np_v as Object).call("close")
					return
				if h != null and h.has_method("close_modal"):
					h.call("close_modal")
				return
			if event.keycode == KEY_TAB:
				if np_v is Object and (np_v as Object).has_method("is_open") and bool((np_v as Object).call("is_open")):
					(np_v as Object).call("close")
					return
				if h != null and h.has_method("close_modal"):
					h.call("close_modal")
				return
			if event.keycode == KEY_B and h != null and h.has_method("is_build_catalog_open") and bool(h.call("is_build_catalog_open")):
				h.call("close_modal")
				return
			return

		if _shuttle_ride_active:
			if event.keycode == KEY_SPACE:
				var sc_skip := _ensure_shuttle_controller()
				if sc_skip != null and sc_skip.has_method("skip_shuttle_ride"):
					sc_skip.call("skip_shuttle_ride")
				return
			if event.keycode == KEY_ESCAPE:
				if _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("open_pause_menu"):
					_menu_ctrl.call("open_pause_menu")
				return
			return

		if event.keycode == KEY_BRACKETLEFT:
			_step_sensitivity(-1)
			return
		if event.keycode == KEY_BRACKETRIGHT:
			_step_sensitivity(1)
			return
		if event.keycode == KEY_O:
			set_settings_open(true)
			return
		if event.keycode == KEY_EQUAL:
			var vp := get_viewport()
			var focus_owner: Control = vp.gui_get_focus_owner() if vp != null else null
			if focus_owner is LineEdit or focus_owner is TextEdit:
				return
			toggle_hyperspeed(true)
			return

		if _hydro_mgr != null and _hydro_mgr.has_method("handle_build_key"):
			if bool(_hydro_mgr.call("handle_build_key", event.keycode)):
				return

		match event.keycode:
			KEY_ESCAPE:
				if _menu_ctrl != null and is_instance_valid(_menu_ctrl) and _menu_ctrl.has_method("open_pause_menu"):
					_menu_ctrl.call("open_pause_menu")
				elif not _is_earth_tutorial():
					_captured = not _captured
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _captured else Input.MOUSE_MODE_VISIBLE
			KEY_F1:
				if not _is_earth_tutorial():
					_spawn_living()
			KEY_F2:
				if not _is_earth_tutorial():
					_spawn_basement()
			KEY_F3:
				if not _is_earth_tutorial():
					_spawn_stair_top()
			KEY_F6:
				if not _is_earth_tutorial():
					_spawn_player_lab()
			KEY_F4:
				if not _is_earth_tutorial():
					for n in get_tree().get_nodes_in_group("review_roof"):
						n.visible = not n.visible
			KEY_F5:
				if not _is_earth_tutorial():
					for n in get_tree().get_nodes_in_group("review_living"):
						n.visible = not n.visible
			KEY_F11:
				var cur_mode := DisplayServer.window_get_mode()
				if cur_mode == DisplayServer.WINDOW_MODE_FULLSCREEN or cur_mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
					DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
				else:
					DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
			KEY_C:
				_crouching = not _crouching
				_apply_crouch()
			KEY_F:
				_try_interact()
			KEY_G:
				if not _is_earth_tutorial() and eva_suit != null:
					var vp_g := get_viewport()
					var focus_g: Control = vp_g.gui_get_focus_owner() if vp_g != null else null
					if not (focus_g is LineEdit or focus_g is TextEdit):
						eva_suit.toggle_suit_at_airlock()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		if _shuttle_ride_active:
			return
		if _is_modal_open():
			var h_r: Object = _hydro_mgr.get("hud") if _hydro_mgr != null else null
			if h_r != null and h_r.has_method("is_build_catalog_open") and bool(h_r.call("is_build_catalog_open")):
				h_r.call("close_modal")
			return
		if _hydro_mgr != null and bool(_hydro_mgr.get("build_mode")):
			if _hydro_mgr.has_method("return_to_build_catalog"):
				_hydro_mgr.call("return_to_build_catalog")
			else:
				_hydro_mgr.call("set_build_mode", false)
			return
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _is_modal_open():
			return
		if not _captured:
			_captured = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		if _shuttle_ride_active:
			return
		if _hydro_mgr != null and bool(_hydro_mgr.get("build_mode")):
			_hydro_mgr.call("try_build_action")
			return
		_try_interact()
	elif event is InputEventMouseMotion and _captured and not _is_modal_open():
		if _shuttle_ride_active:
			var sc_look := _ensure_shuttle_controller()
			if sc_look != null and sc_look.has_method("apply_look_delta"):
				sc_look.call("apply_look_delta", event.relative * look_sens)
			return
		_yaw -= event.relative.x * look_sens
		_pitch = clampf(_pitch - event.relative.y * look_sens, -1.35, 1.35)
		_pivot.rotation = Vector3(_pitch, _yaw, 0.0)
		_sync_camera_transform(true)


func _try_interact() -> void:
	if _hovered_target == null:
		return
	if _hovered_target.has_method("interact"):
		_hovered_target.call("interact")
	elif _hovered_target.has_method("toggle"):
		_hovered_target.call("toggle")


func _is_light_switch(obj: Object) -> bool:
	if obj == null:
		return false
	if "switch_name" in obj:
		return true
	var scr: Variant = obj.get_script()
	if scr is Script and String((scr as Script).resource_path).ends_with("light_switch.gd"):
		return true
	if obj is Node and String((obj as Node).name).to_lower().find("lightswitch") >= 0:
		return true
	return false


func _clean_hover_name(raw: String) -> String:
	var s := raw.strip_edges()
	for pref in ["[Click / F] ", "[Click/F] ", "[F] "]:
		if s.begins_with(pref):
			s = s.substr(pref.length()).strip_edges()
	return s


func _resolve_hover_root(col: Object) -> Node3D:
	if col == null or not (col is Node3D):
		return null
	var n := col as Node3D
	if _is_light_switch(col):
		return n
	var scr: Variant = col.get_script()
	if scr is Script and String((scr as Script).resource_path).ends_with("airlock_button.gd"):
		return n
	if "kind" in col:
		var p := n.get_parent()
		if p is Node3D:
			var pname := String(p.name)
			if not (pname in ["HydroHardware", "HydroLabManager", "Site", "World", "Main", "H2_PLAYER"]):
				return p as Node3D
	return n


func _collect_hover_meshes(node: Node, root_node: Node, out: Array[MeshInstance3D]) -> void:
	if node != root_node:
		var nname := String(node.name)
		if nname == "LabPCWorkstation" or nname.begins_with("Res_") or nname.begins_with("Ch_") or nname.begins_with("LED_") or nname.begins_with("MiniDWCGerminationBath_") or nname.begins_with("DWC_"):
			return
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.is_visible_in_tree() and mi.name != "PCScreenQuad":
			var aabb := mi.get_aabb()
			if aabb.size.length() <= 6.5:
				out.append(mi)
	for c in node.get_children():
		_collect_hover_meshes(c, root_node, out)


func _clear_hover_glow() -> void:
	for mi in _glow_meshes:
		if is_instance_valid(mi):
			mi.material_overlay = null
	_glow_meshes.clear()
	_glow_target = null


func _is_humanoid_npc_target(target: Object, glow_root: Node) -> bool:
	# Only suppress Fresnel rim overlay on sculpted HumanNpcRig faces (e.g. Dr. Harlan Reeves);
	# geometric placeholder crew avatars (CrewTPose_*) keep the dim grazing-angle Fresnel hover outline!
	if glow_root != null:
		if glow_root is HumanNpcRig:
			return true
		for child in glow_root.get_children():
			if child is HumanNpcRig:
				return true
		var gn := String(glow_root.name).to_lower()
		if gn.find("harlan") >= 0:
			return true
	if target is Node:
		var tn := String((target as Node).name).to_lower()
		if tn.find("harlan") >= 0:
			return true
	return false


func _apply_hover_glow(target: Object) -> void:
	if target == _glow_target:
		return
	_clear_hover_glow()
	if target == null or _hover_glow_mat == null:
		return
	var glow_root := _resolve_hover_root(target)
	if glow_root == null:
		return
	_glow_target = target
	_collect_hover_meshes(glow_root, glow_root, _glow_meshes)
	# Suppress Fresnel white rim overlay on humanoid NPCs so looking at faces stays clean
	# while keeping _glow_meshes populated for floating hover prompt placement above their head!
	if _is_humanoid_npc_target(target, glow_root):
		return
	for mi in _glow_meshes:
		mi.material_overlay = _hover_glow_mat


func _compute_hover_world_top(target: Object, fallback_pos: Vector3) -> Vector3:
	var has_bounds := false
	var min_p := Vector3(INF, INF, INF)
	var max_p := Vector3(-INF, -INF, -INF)
	for mi in _glow_meshes:
		if not is_instance_valid(mi) or not mi.is_inside_tree():
			continue
		var aabb := mi.get_aabb()
		if aabb.size.length_squared() < 1e-8:
			continue
		var xf := mi.global_transform
		var p0 := aabb.position
		var sz := aabb.size
		# Transform all 8 AABB corners with zero heap allocations
		var c0 := xf * p0
		var c1 := xf * Vector3(p0.x + sz.x, p0.y, p0.z)
		var c2 := xf * Vector3(p0.x, p0.y + sz.y, p0.z)
		var c3 := xf * Vector3(p0.x + sz.x, p0.y + sz.y, p0.z)
		var c4 := xf * Vector3(p0.x, p0.y, p0.z + sz.z)
		var c5 := xf * Vector3(p0.x + sz.x, p0.y, p0.z + sz.z)
		var c6 := xf * Vector3(p0.x, p0.y + sz.y, p0.z + sz.z)
		var c7 := xf * Vector3(p0.x + sz.x, p0.y + sz.y, p0.z + sz.z)
		min_p = min_p.min(c0).min(c1).min(c2).min(c3).min(c4).min(c5).min(c6).min(c7)
		max_p = max_p.max(c0).max(c1).max(c2).max(c3).max(c4).max(c5).max(c6).max(c7)
		has_bounds = true
	if has_bounds:
		return Vector3((min_p.x + max_p.x) * 0.5, max_p.y + 0.08, (min_p.z + max_p.z) * 0.5)
	if target is Node3D and (target as Node3D).is_inside_tree():
		return (target as Node3D).global_position + Vector3(0.0, 0.22, 0.0)
	return fallback_pos + Vector3(0.0, 0.16, 0.0)


func _set_reticle_color(col: Color) -> void:
	if _reticle != null and _last_reticle_color != col:
		_last_reticle_color = col
		_reticle.color = col


func _update_interact_hover() -> void:
	if _shuttle_ride_active or _is_modal_open() or (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))):
		_hovered_target = null
		_clear_hover_glow()
		if _prompt_box != null and _prompt_box.visible:
			_prompt_box.visible = false
		_set_reticle_color(Color(0.40, 0.95, 0.65, 0.85) if (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))) else Color(1.0, 1.0, 1.0, 0.35))
		return

	var space := get_world_3d().direct_space_state
	_sync_camera_transform(false)
	var origin := _camera.global_position
	var forward := -_camera.global_transform.basis.z
	if _hover_ray_query == null:
		_hover_ray_query = PhysicsRayQueryParameters3D.new()
		_hover_ray_query.collision_mask = 2
	_hover_ray_query.from = origin
	_hover_ray_query.to = origin + forward * INTERACT_RANGE
	var hit := space.intersect_ray(_hover_ray_query)
	var found: Object = null
	var hit_pos := origin + forward * 1.5
	if not hit.is_empty():
		var col: Object = hit.get("collider", null)
		hit_pos = hit.get("position", hit_pos)
		if col != null and (col.has_method("interact") or col.has_method("toggle")):
			found = col
	_hovered_target = found
	_apply_hover_glow(_hovered_target)

	if _hovered_target != null:
		_set_reticle_color(Color(0.55, 1.0, 0.65, 0.95))
		# Light switches get the faint ghost glow ONLY — NO floating name tag!
		if _is_light_switch(_hovered_target):
			if _prompt_box.visible:
				_prompt_box.visible = false
			return
		var raw_name := ""
		if _hovered_target.has_method("get_prompt_text"):
			raw_name = String(_hovered_target.call("get_prompt_text"))
		elif _hovered_target.has_method("get_prompt"):
			raw_name = String(_hovered_target.call("get_prompt"))
		var clean_name := _clean_hover_name(raw_name)
		if clean_name == "":
			if _prompt_box.visible:
				_prompt_box.visible = false
			return
		if clean_name != _last_prompt_text:
			_last_prompt_text = clean_name
			_prompt_label.text = clean_name
			_prompt_box.reset_size()
			_last_prompt_box_sz = _prompt_box.get_combined_minimum_size()
		var world_top := _compute_hover_world_top(_hovered_target, hit_pos)
		if _camera.is_position_behind(world_top):
			if _prompt_box.visible:
				_prompt_box.visible = false
			return
		var screen_pt := _camera.unproject_position(world_top)
		var vp_sz := get_viewport().get_visible_rect().size
		var box_sz := _last_prompt_box_sz
		var margin := 16.0
		var px := clampf(screen_pt.x - box_sz.x * 0.5, margin, maxf(margin, vp_sz.x - box_sz.x - margin))
		var py := clampf(screen_pt.y - box_sz.y - 8.0, margin, maxf(margin, vp_sz.y - box_sz.y - margin))
		_prompt_box.position = Vector2(px, py)
		if not _prompt_box.visible:
			_prompt_box.visible = true
	else:
		# Subtle close-range (~15 m) diegetic reticle telemetry for Block 2 autonomous construction fleet!
		var veh_tel: String = ""
		var veh_top := Vector3.ZERO
		if _vehicle_ray_query == null:
			_vehicle_ray_query = PhysicsRayQueryParameters3D.new()
			_vehicle_ray_query.collision_mask = 1
			_vehicle_ray_query.exclude = [get_rid()]
		_vehicle_ray_query.from = origin
		_vehicle_ray_query.to = origin + forward * VEHICLE_TELEMETRY_RANGE
		var vhit := space.intersect_ray(_vehicle_ray_query)
		if not vhit.is_empty():
			var vcol: Object = vhit.get("collider", null)
			if vcol != null and vcol.has_meta("construction_vehicle_id") and vcol.has_meta("construction_controller"):
				var vctrl: Object = vcol.get_meta("construction_controller") as Object
				var vid: String = str(vcol.get_meta("construction_vehicle_id"))
				if vctrl != null and is_instance_valid(vctrl) and vctrl.has_method("get_vehicle_hover_telemetry"):
					veh_tel = str(vctrl.call("get_vehicle_hover_telemetry", vid))
					var vhit_pos: Vector3 = vhit.get("position", origin + forward * 6.0) as Vector3
					var vpar: Node = (vcol as Node).get_parent() if vcol is Node else null
					if vpar is Node3D and (vpar as Node3D).is_inside_tree():
						veh_top = (vpar as Node3D).global_position + Vector3(0.0, 2.35, 0.0)
					else:
						veh_top = vhit_pos + Vector3(0.0, 1.35, 0.0)
		if veh_tel != "" and not _camera.is_position_behind(veh_top):
			_set_reticle_color(Color(1.0, 0.80, 0.36, 0.88))
			if veh_tel != _last_prompt_text:
				_last_prompt_text = veh_tel
				_prompt_label.text = veh_tel
				_prompt_box.reset_size()
				_last_prompt_box_sz = _prompt_box.get_combined_minimum_size()
			var vscreen := _camera.unproject_position(veh_top)
			var vvp := get_viewport().get_visible_rect().size
			var vbox := _last_prompt_box_sz
			var vmargin := 16.0
			var vpx := clampf(vscreen.x - vbox.x * 0.5, vmargin, maxf(vmargin, vvp.x - vbox.x - vmargin))
			var vpy := clampf(vscreen.y - vbox.y - 8.0, vmargin, maxf(vmargin, vvp.y - vbox.y - vmargin))
			_prompt_box.position = Vector2(vpx, vpy)
			if not _prompt_box.visible:
				_prompt_box.visible = true
		else:
			_set_reticle_color(Color(1.0, 1.0, 1.0, 0.45))
			if _prompt_box.visible:
				_prompt_box.visible = false


func compute_horizontal_velocity(current: Vector2, wish_dir: Vector2, target_speed: float, on_floor: bool, delta: float) -> Vector2:
	var accel_scale := HYPERSPEED_MULT if hyperspeed_enabled else 1.0
	if wish_dir == Vector2.ZERO or target_speed <= 0.0:
		var decel := (ground_decel if on_floor else air_decel) * accel_scale
		return current.move_toward(Vector2.ZERO, decel * delta)

	var wish_unit := wish_dir.normalized()
	var target := wish_unit * target_speed
	if not on_floor:
		return current.move_toward(target, air_accel * accel_scale * delta)

	var rate := ground_accel * accel_scale
	var cur_speed_sq := current.length_squared()
	if cur_speed_sq > 0.0001:
		var cur_speed := sqrt(cur_speed_sq)
		var align := (current / cur_speed).dot(wish_unit)
		if align < 0.99:
			var turn_t := clampf(1.0 - align, 0.0, 1.0)
			rate = lerpf(ground_accel, ground_turn_accel, turn_t) * accel_scale
			if cur_speed > target_speed:
				rate = maxf(rate, ground_decel * accel_scale)
		elif cur_speed > target_speed:
			rate = ground_decel * accel_scale

	return current.move_toward(target, rate * delta)


func _enforce_mars_outdoor_safety() -> void:
	## Hard anti-tunneling safety floor clamp outdoors + soft 9.2 km Arcadia exploration perimeter.
	## Strictly skipped on Earth tutorial and strictly bypassed inside the graded Outpost Pad
	## (so H1-H6 basements, H1-H3 stairs, underground tunnels, and Block 2 excavated pits stay 100% open).
	if _is_earth_tutorial():
		return
	var px := global_position.x
	var pz := global_position.z
	if MarsLandscapeBuilderScript.is_inside_outpost_pad(px, pz):
		# Only rescue extreme below-void catastrophe (well below any basement/tunnel/pit floor at -2.5..-3.8 m)
		if global_position.y < PAD_VOID_RESCUE_Y:
			global_position.y = MarsLandscapeBuilderScript.PAD_Y + 0.15
			velocity.y = maxf(velocity.y, 0.0)
			reset_physics_interpolation()
		return

	# Soft outer Mars exploration perimeter (stays comfortably inside the 10 km visual horizon)
	var r_sq := px * px + pz * pz
	if r_sq > MARS_EXPLORE_MAX_RADIUS * MARS_EXPLORE_MAX_RADIUS:
		var r := sqrt(r_sq)
		var inv_r := 1.0 / r
		var nx := px * inv_r
		var nz := pz * inv_r
		px = nx * MARS_EXPLORE_MAX_RADIUS
		pz = nz * MARS_EXPLORE_MAX_RADIUS
		global_position.x = px
		global_position.z = pz
		var out_v := velocity.x * nx + velocity.z * nz
		if out_v > 0.0:
			velocity.x -= nx * out_v
			velocity.z -= nz * out_v
		if _perimeter_toast_cooldown <= 0.0:
			_perimeter_toast_cooldown = 6.0
			_show_toast("EVA telemetry perimeter reached (9.2 km from Base)")
		reset_physics_interpolation()

	# Hard outdoor anti-tunneling floor guard (even at 5x hyperspeed or physics hitch, never fall into void)
	var ground_y := MarsLandscapeBuilderScript.sample_terrain_height(px, pz)
	if global_position.y < ground_y - OUTDOOR_FLOOR_CLAMP_MARGIN:
		global_position.y = ground_y + 0.02
		velocity.y = maxf(velocity.y, 0.0)
		reset_physics_interpolation()


func step_locked_movement(delta: float) -> void:
	var grav: float = _cached_gravity
	if not is_on_floor():
		velocity.y -= grav * delta
	elif velocity.y < 0.0:
		velocity.y = 0.0
	velocity.x = 0.0
	velocity.z = 0.0
	if not is_on_floor():
		move_and_slide()
	_enforce_mars_outdoor_safety()


func step_movement(wish: Vector3, sprinting: bool, jumping: bool, delta: float) -> void:
	var grav: float = _cached_gravity
	if not is_on_floor():
		velocity.y -= grav * delta
	else:
		if jumping:
			velocity.y = jump_velocity
		elif velocity.y < 0.0:
			velocity.y = 0.0

	var flat_wish := Vector2(wish.x, wish.z)
	if flat_wish != Vector2.ZERO:
		flat_wish = flat_wish.normalized()

	var speed := walk_speed
	if _crouching:
		speed *= crouch_mult
	elif sprinting:
		speed *= sprint_mult
	if hyperspeed_enabled:
		speed *= HYPERSPEED_MULT

	var horiz := compute_horizontal_velocity(
		Vector2(velocity.x, velocity.z),
		flat_wish,
		speed,
		is_on_floor(),
		delta
	)
	velocity.x = horiz.x
	velocity.z = horiz.y
	move_and_slide()
	_enforce_mars_outdoor_safety()


func _physics_process(delta: float) -> void:
	if _shuttle_ride_active:
		velocity = Vector3.ZERO
		return
	if _is_modal_open():
		step_locked_movement(delta)
		_update_interact_hover()
		return

	var turn := 0.0
	if Input.is_key_pressed(KEY_Q) or Input.is_key_pressed(KEY_LEFT):
		turn += 1.0
	if Input.is_key_pressed(KEY_E) or Input.is_key_pressed(KEY_RIGHT):
		turn -= 1.0
	if turn != 0.0:
		_yaw += turn * turn_speed * delta
		_pivot.rotation = Vector3(_pitch, _yaw, 0.0)
		_sync_camera_transform(false)

	var wish := Vector3.ZERO
	var basis := Basis(Vector3.UP, _yaw)
	if Input.is_key_pressed(KEY_W):
		wish -= basis.z
	if Input.is_key_pressed(KEY_S):
		wish += basis.z
	if Input.is_key_pressed(KEY_A):
		wish -= basis.x
	if Input.is_key_pressed(KEY_D):
		wish += basis.x
	wish.y = 0.0
	if wish != Vector3.ZERO:
		wish = wish.normalized()

	var sprinting := Input.is_key_pressed(KEY_SHIFT)
	step_movement(wish, sprinting, Input.is_key_pressed(KEY_SPACE), delta)
	if eva_suit != null:
		eva_suit.step_from_player(delta, sprinting, hyperspeed_enabled)
	_update_interact_hover()


func _apply_crouch() -> void:
	var capsule := _collision.shape as CapsuleShape3D
	if capsule == null:
		return
	if _crouching:
		capsule.height = CROUCH_HEIGHT
		_collision.position.y = CROUCH_HEIGHT * 0.5
		_pivot.position.y = CAM_CROUCH_Y
	else:
		capsule.height = STAND_HEIGHT
		_collision.position.y = STAND_HEIGHT * 0.5
		_pivot.position.y = CAM_STAND_Y
	_sync_camera_transform(false)


func _spawn_living() -> void:
	for n in get_tree().get_nodes_in_group("review_living"):
		n.visible = true
	global_position = SPAWN_LIVING
	velocity = Vector3.ZERO
	_yaw = 0.0
	_pitch = 0.0
	_pivot.rotation = Vector3.ZERO
	_crouching = false
	_apply_crouch()
	reset_physics_interpolation()
	_sync_camera_transform(false)
	if eva_suit != null:
		eva_suit.reset_position_tracking(global_position)


func _spawn_basement() -> void:
	for n in get_tree().get_nodes_in_group("review_living"):
		n.visible = true
	global_position = SPAWN_BASEMENT
	velocity = Vector3.ZERO
	_yaw = PI
	_pitch = 0.0
	_pivot.rotation = Vector3(0.0, _yaw, 0.0)
	_crouching = false
	_apply_crouch()
	reset_physics_interpolation()
	_sync_camera_transform(false)
	if eva_suit != null:
		eva_suit.reset_position_tracking(global_position)


func _spawn_stair_top() -> void:
	for n in get_tree().get_nodes_in_group("review_living"):
		n.visible = true
	global_position = SPAWN_STAIR_TOP
	velocity = Vector3.ZERO
	_yaw = -PI * 0.5
	_pitch = 0.0
	_pivot.rotation = Vector3(0.0, _yaw, 0.0)
	_crouching = false
	_apply_crouch()
	reset_physics_interpolation()
	_sync_camera_transform(false)
	if eva_suit != null:
		eva_suit.reset_position_tracking(global_position)


func _spawn_player_lab() -> void:
	for n in get_tree().get_nodes_in_group("review_living"):
		n.visible = true
	global_position = SPAWN_PLAYER_LAB
	velocity = Vector3.ZERO
	_yaw = 0.0 # look south (-Z) straight into H2 Player Lab
	_pitch = -0.10
	_pivot.rotation = Vector3(_pitch, _yaw, 0.0)
	_crouching = false
	_apply_crouch()
	reset_physics_interpolation()
	_sync_camera_transform(false)
	if eva_suit != null:
		eva_suit.reset_position_tracking(global_position)
