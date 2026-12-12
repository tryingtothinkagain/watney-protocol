class_name MainMenuController
extends CanvasLayer
## Splash Screen, Option C Live-Contrast-Vignette Main Menu, Ship 4 Arrival Card,
## In-Game Esc Pause Menu, and Versioned Save/Load Browser for Watney Protocol.
##
## Headless / CLI Bypass:
## Automatically disables Splash & Main Menu whenever `DisplayServer.get_name() == "headless"`
## or `--skip-menu` / `--watch-npc` is present in command-line args so all automated
## headless SceneTree tests run with zero regressions.

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")

const EARTH_TUTORIAL_SCENE: String = "res://scenes/earth_tutorial.tscn"
const MARS_MAIN_SCENE: String = "res://scenes/main.tscn"

const SPLASH_DURATION_S: float = 2.4
const SPLASH_FADE_IN_S: float = 0.35
const SPLASH_FADE_OUT_S: float = 0.42
const ARRIVAL_DURATION_S: float = 2.6
const ARRIVAL_FADE_OUT_S: float = 0.55
const VIGNETTE_CYCLE_S: float = 13.0
const VIGNETTE_FADE_HALF_S: float = 0.40 # 0.8 s total fade-through-dark transition

# Watney Protocol restrained NASA / telemetry palette
const COL_BG_CHARCOAL := Color(0.047, 0.059, 0.078, 1.0)
const COL_RAIL_BG := Color(0.052, 0.068, 0.094, 0.86)
const COL_PANEL_BG := Color(0.068, 0.084, 0.114, 0.96)
const COL_CARD_BG := Color(0.092, 0.112, 0.148, 0.94)
const COL_AMBER := Color(0.84, 0.50, 0.27, 1.0)
const COL_AMBER_SOFT := Color(0.76, 0.48, 0.28, 0.72)
const COL_AMBER_TEXT := Color(0.95, 0.74, 0.50, 1.0)
const COL_TEAL := Color(0.40, 0.78, 0.88, 1.0)
const COL_TEAL_MUTED := Color(0.58, 0.75, 0.82, 1.0)
const COL_TEXT_PRIMARY := Color(0.96, 0.94, 0.90, 1.0)
const COL_TEXT_SECONDARY := Color(0.68, 0.73, 0.79, 1.0)
const COL_BORDER_SUBTLE := Color(0.28, 0.34, 0.43, 0.62)

enum MenuState {
	IN_GAME,
	SPLASH,
	ARRIVAL_CARD,
	MAIN_MENU,
	PAUSE_MENU,
}

# Restrained geometric horizon rule + minimal vector sprout-arc motif for Splash & Arrival Card
class _SproutHorizonMotif extends Control:
	var accent_amber: Color = Color(0.84, 0.50, 0.27, 0.92)
	var accent_teal: Color = Color(0.40, 0.80, 0.72, 0.95)

	func _draw() -> void:
		var w := size.x
		var h := size.y
		var cx := w * 0.5
		var hy := h * 0.64

		# Subtle outer horizon wings + warm Martian-amber core rule
		draw_line(Vector2(0.0, hy), Vector2(w, hy), Color(accent_amber.r, accent_amber.g, accent_amber.b, 0.28), 1.0, true)
		draw_line(Vector2(w * 0.16, hy), Vector2(w * 0.84, hy), Color(accent_amber.r, accent_amber.g, accent_amber.b, 0.88), 1.5, true)

		# Subtle Martian planetary limb arc tangent to the horizon center
		var arc_r := w * 0.62
		var arc_center := Vector2(cx, hy + arc_r + 2.0)
		draw_arc(arc_center, arc_r, -PI * 0.5 - 0.26, -PI * 0.5 + 0.26, 48, Color(accent_amber.r, accent_amber.g, accent_amber.b, 0.45), 1.25, true)

		# Minimal telemetry ticks on horizon rule
		for frac in [0.16, 0.34, 0.66, 0.84]:
			var tx := w * float(frac)
			draw_line(Vector2(tx, hy - 3.0), Vector2(tx, hy + 3.0), Color(accent_amber.r, accent_amber.g, accent_amber.b, 0.55), 1.0, true)

		# Minimal vector sprout rising cleanly from the horizon center
		var stem_bot := Vector2(cx, hy)
		var stem_top := Vector2(cx, hy - 20.0)
		draw_line(stem_bot, stem_top, accent_teal, 1.8, true)
		draw_circle(stem_bot, 2.4, accent_amber)

		# Right leaf arc
		var r_leaf: PackedVector2Array = PackedVector2Array([
			Vector2(cx + 1.0, hy - 12.0),
			Vector2(cx + 7.5, hy - 21.0),
			Vector2(cx + 15.0, hy - 21.5),
			Vector2(cx + 10.5, hy - 13.5),
		])
		draw_colored_polygon(r_leaf, Color(accent_teal.r, accent_teal.g, accent_teal.b, 0.88))

		# Left leaf arc (slightly lower for balanced natural telemetry glyph)
		var l_leaf: PackedVector2Array = PackedVector2Array([
			Vector2(cx - 1.0, hy - 10.0),
			Vector2(cx - 7.0, hy - 17.5),
			Vector2(cx - 13.5, hy - 18.0),
			Vector2(cx - 9.0, hy - 11.2),
		])
		draw_colored_polygon(l_leaf, Color(accent_teal.r, accent_teal.g, accent_teal.b, 0.72))


var _state: MenuState = MenuState.IN_GAME
var _bypassed: bool = false
var _has_entered_gameplay_once: bool = false
var _save_dir: String = SaveManagerScript.DEFAULT_SAVE_DIR

# Live scene references (resolved deferred once SiteBuilder finishes building)
var _scene_root: Node = null
var _walk_player: Node = null
var _player_camera: Camera3D = null
var _mars_clock: Node = null
var _hydro_mgr: Node = null
var _vignette_cam: Camera3D = null

# Clock & HUD preservation state
var _saved_clock_snapshot: Dictionary = {}
var _has_clock_snapshot: bool = false
var _prior_pause_clock_paused: bool = false
var _hidden_hud_layers: Array[Dictionary] = []
var _options_opened_from_menu: bool = false

# Timers & transitions
var _splash_elapsed: float = 0.0
var _arrival_elapsed: float = 0.0
var _vignette_idx: int = 0
var _vignette_timer: float = 0.0
var _vignette_fading: bool = false
var _vignette_fade_t: float = 0.0
var _vignette_swapped: bool = false
var _vignette_next_idx: int = 0
var _vignette_bookmarks: Array[Dictionary] = []

# UI root nodes
var _fade_overlay: ColorRect = null
var _splash_root: Control = null
var _arrival_root: Control = null
var _main_menu_root: Control = null
var _pause_menu_root: Control = null
var _save_modal_root: Control = null

# Dynamic Main Menu widgets
var _continue_btn: Button = null
var _continue_sub_label: Label = null
var _vignette_tag_label: Label = null
var _latest_save_entry: Dictionary = {}

# Save/Load modal state & widgets
var _modal_mode: String = "load" # "load" | "save"
var _modal_return_state: MenuState = MenuState.MAIN_MENU
var _modal_title_label: Label = null
var _modal_save_bar: HBoxContainer = null
var _modal_name_input: LineEdit = null
var _modal_list_box: VBoxContainer = null
var _modal_status_label: Label = null
var _confirm_delete_slot: String = ""
var _overwrite_confirm_box: PanelContainer = null
var _overwrite_confirm_label: Label = null
var _pending_overwrite_slot: String = ""
var _pending_overwrite_label: String = ""
var _arrival_loaded_existing_save: bool = false
var _boot_launch_req: Dictionary = {}

# Toast overlay
var _toast_box: PanelContainer = null
var _toast_label: Label = null
var _toast_timer: float = 0.0

# Cached reusable StyleBoxes
var _sb_btn_normal: StyleBoxFlat = null
var _sb_btn_hover: StyleBoxFlat = null
var _sb_btn_pressed: StyleBoxFlat = null
var _sb_btn_primary: StyleBoxFlat = null
var _sb_btn_primary_hover: StyleBoxFlat = null
var _sb_btn_subtle: StyleBoxFlat = null
var _sb_btn_subtle_hover: StyleBoxFlat = null
var _sb_btn_danger: StyleBoxFlat = null


func _ready() -> void:
	name = "MainMenuController"
	layer = 11 # Above gameplay HUDs (1, 5) and strictly below WalkCamera SettingsHUD (12)
	process_mode = Node.PROCESS_MODE_ALWAYS

	_init_vignette_bookmarks()
	_build_styles()
	_build_all_ui()

	# 1. Always honor an explicit cross-scene Mars launch handshake FIRST (even in headless tests!)
	if SaveManagerScript.has_pending_mars_launch():
		_boot_launch_req = SaveManagerScript.consume_mars_launch_request()
		var want_card := bool(_boot_launch_req.get("show_arrival_card", false)) and DisplayServer.get_name() != "headless"
		if want_card:
			_state = MenuState.ARRIVAL_CARD
			_arrival_elapsed = 0.0
			_show_only_screen(_arrival_root)
			call_deferred("_init_for_arrival_card")
		else:
			_state = MenuState.IN_GAME
			_hide_all_screens()
			call_deferred("_init_direct_gameplay")
		return

	# 2. Default headless / CLI bypass for automated SceneTree tests (leaves WalkPlayer untouched in H2 Lab)
	if _should_bypass_boot_menu():
		_bypassed = true
		_state = MenuState.IN_GAME
		_hide_all_screens()
		call_deferred("_bind_scene_refs_only")
		return

	# 3. Standard cold launch: 2.4 s Splash Screen -> Option C Live-Contrast-Vignette Main Menu
	_state = MenuState.SPLASH
	_splash_elapsed = 0.0
	_show_only_screen(_splash_root)
	_splash_root.modulate.a = 0.0
	call_deferred("_init_for_splash_and_menu")


func _should_bypass_boot_menu() -> bool:
	if DisplayServer.get_name() == "headless":
		return true
	var args: PackedStringArray = OS.get_cmdline_args()
	var user_args: PackedStringArray = OS.get_cmdline_user_args()
	for arg in args:
		if arg == "--skip-menu" or arg == "--watch-npc":
			return true
	for uarg in user_args:
		if uarg == "--skip-menu" or uarg == "--watch-npc":
			return true
	return false


# ==============================================================================
# PUBLIC API (FOR WAVE 2 WALK_CAMERA.GD WIRING & TESTS)
# ==============================================================================

func open_pause_menu() -> void:
	if _state != MenuState.IN_GAME:
		return
	_resolve_scene_refs()
	_state = MenuState.PAUSE_MENU
	_close_save_modal(false)

	# Pause MarsClock and remember prior pause state so Resume restores it accurately
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_prior_pause_clock_paused = bool(_mars_clock.get("paused"))
		_set_clock_paused_clean(true)
	else:
		_prior_pause_clock_paused = false

	_set_player_captured(false)
	_show_only_screen(_pause_menu_root)


func close_pause_menu() -> void:
	if _state != MenuState.PAUSE_MENU:
		return
	_close_save_modal(false)
	_options_opened_from_menu = false
	_state = MenuState.IN_GAME
	_hide_all_screens()

	if _mars_clock != null and is_instance_valid(_mars_clock):
		_set_clock_paused_clean(_prior_pause_clock_paused)

	_set_player_captured(true)


func is_menu_or_pause_open() -> bool:
	return _state != MenuState.IN_GAME


func is_main_menu_open() -> bool:
	return _state == MenuState.MAIN_MENU or _state == MenuState.SPLASH or _state == MenuState.ARRIVAL_CARD


func is_pause_menu_open() -> bool:
	return _state == MenuState.PAUSE_MENU


func return_to_main_menu() -> void:
	_close_save_modal(false)
	_options_opened_from_menu = false
	_resolve_scene_refs()
	_enter_main_menu()


func open_load_modal() -> void:
	_open_save_modal("load")


func open_save_modal() -> void:
	_open_save_modal("save")


func set_save_dir(dir_path: String) -> void:
	_save_dir = dir_path
	_refresh_continue_button()


# ==============================================================================
# DEFERRED BOOT INITIALIZATION & SCENE BINDING
# ==============================================================================

func _resolve_scene_refs() -> void:
	if _scene_root == null or not is_instance_valid(_scene_root):
		_scene_root = get_parent()
		if _scene_root == null and is_inside_tree():
			_scene_root = get_tree().current_scene

	if _scene_root == null:
		return

	if _walk_player == null or not is_instance_valid(_walk_player):
		_walk_player = _scene_root.get_node_or_null("WalkPlayer")
		if _walk_player == null:
			_walk_player = _scene_root.find_child("WalkPlayer", true, false)

	if _walk_player != null and (_player_camera == null or not is_instance_valid(_player_camera)):
		var cam := _walk_player.get_node_or_null("Pivot/Camera3D")
		if cam is Camera3D:
			_player_camera = cam as Camera3D

	if _mars_clock == null or not is_instance_valid(_mars_clock):
		_mars_clock = _scene_root.get_node_or_null("MarsClock")
		if _mars_clock == null and "mars_clock" in _scene_root:
			var mc_v: Variant = _scene_root.get("mars_clock")
			if mc_v is Node and is_instance_valid(mc_v):
				_mars_clock = mc_v as Node

	if _hydro_mgr == null or not is_instance_valid(_hydro_mgr):
		_hydro_mgr = _scene_root.get_node_or_null("HydroLabManager")


func _bind_scene_refs_only() -> void:
	_resolve_scene_refs()
	_has_entered_gameplay_once = true


func _init_direct_gameplay() -> void:
	_resolve_scene_refs()
	_has_entered_gameplay_once = true
	var loaded_save := false
	var load_slot := String(_boot_launch_req.get("load_slot", ""))
	var spawn_starship := bool(_boot_launch_req.get("spawn_at_starship", false)) or bool(_boot_launch_req.get("show_arrival_card", false))
	_boot_launch_req.clear()

	if not load_slot.is_empty():
		var res: Dictionary = SaveManagerScript.load_game(load_slot, _scene_root, _save_dir)
		if bool(res.get("ok", false)):
			loaded_save = true
			_show_toast("Loaded: %s" % String(res.get("label", load_slot)))
		else:
			_show_toast("Load failed: %s" % String(res.get("error", "Unknown error")))
	if spawn_starship and not loaded_save:
		_apply_starship_arrival_spawn()

	if _walk_player != null and is_instance_valid(_walk_player):
		_walk_player.set_physics_process(true)
	if _mars_clock != null and is_instance_valid(_mars_clock) and not loaded_save:
		_set_clock_paused_clean(false)
	_hide_all_screens()
	_set_gameplay_huds_visible(true)
	_activate_player_camera()
	_set_player_captured(true)


func _init_for_arrival_card() -> void:
	_resolve_scene_refs()
	_arrival_loaded_existing_save = false
	var load_slot := String(_boot_launch_req.get("load_slot", ""))
	_boot_launch_req.clear()

	_set_gameplay_huds_visible(false)
	_set_player_captured(false)
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_prior_pause_clock_paused = bool(_mars_clock.get("paused"))
		_set_clock_paused_clean(true)
	if not load_slot.is_empty():
		var res: Dictionary = SaveManagerScript.load_game(load_slot, _scene_root, _save_dir)
		_arrival_loaded_existing_save = bool(res.get("ok", false))
	else:
		# Place player at the foot of Ship 4's external crew lift so the moment the card fades
		# they are standing on the sintered basalt pad looking out toward the outpost!
		_apply_starship_arrival_spawn()


func _apply_starship_arrival_spawn() -> void:
	_resolve_scene_refs()
	if _walk_player == null or not is_instance_valid(_walk_player):
		return
	var spawn: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
	if _walk_player.has_method("deserialize_player_state"):
		_walk_player.call("deserialize_player_state", spawn)
	elif _walk_player is Node3D:
		var p3d := _walk_player as Node3D
		p3d.global_position = spawn["pos_vec3"] as Vector3
		if "velocity" in _walk_player:
			_walk_player.set("velocity", Vector3.ZERO)
		if "_yaw" in _walk_player:
			_walk_player.set("_yaw", float(spawn["yaw"]))
		if "_pitch" in _walk_player:
			_walk_player.set("_pitch", float(spawn["pitch"]))
		var pivot := _walk_player.get_node_or_null("Pivot") as Node3D
		if pivot != null:
			pivot.rotation = Vector3(float(spawn["pitch"]), float(spawn["yaw"]), 0.0)
		p3d.reset_physics_interpolation()


func _init_for_splash_and_menu() -> void:
	_resolve_scene_refs()
	_refine_starship_bookmark()
	_set_gameplay_huds_visible(false)
	_set_player_captured(false)
	_snapshot_and_freeze_clock_for_menu()
	_ensure_vignette_camera()
	_vignette_idx = 0
	_vignette_timer = 0.0
	_apply_vignette_bookmark(0)
	_refresh_continue_button()


# ==============================================================================
# LIVE-CONTRAST-VIGNETTE CAMERA BOOKMARKS
# ==============================================================================

func _init_vignette_bookmarks() -> void:
	_vignette_bookmarks = [
		{
			"id": "facility_orbit",
			"motion": "orbit",
			"tag": "CAM 01/03  ·  ARCADIA PLANITIA · FULL FACILITY ORBIT",
			"orbit_center": Vector3(15.0, 2.0, 45.0),
			"orbit_radius": 300.0,
			"orbit_alt_start": 83.0,
			"orbit_alt_end": 89.0,
			"orbit_angle_start_deg": -112.0,
			"orbit_angle_end_deg": -82.0,
			"pos": Vector3(-97.4, 83.0, -233.2),
			"target": Vector3(15.0, 2.0, 45.0),
			"drift": Vector3.ZERO,
			"sol": 1,
			"minutes": 615.0, # Sol 1 10:15 crisp Martian morning/midday
			"fov": 62.0,
			"live_clock": false,
			"time_scale": 3.3,
		},
		{
			"id": "ship4_olympus",
			"motion": "drift",
			"tag": "CAM 02/03  ·  ICON PROJECT OLYMPUS · SHIP 4 LANDER",
			"pos": Vector3(128.0, 12.5, 248.0),
			"target": Vector3(180.0, 22.0, 300.0),
			"drift": Vector3(4.5, 0.75, -3.2),
			"sol": 1,
			"minutes": 505.0, # Sol 1 08:25 golden Martian morning
			"fov": 52.0,
			"live_clock": false,
			"time_scale": 3.3,
		},
		{
			"id": "night_sky_timelapse",
			"motion": "static",
			"tag": "CAM 03/03  ·  ARCADIA PLANITIA · NIGHT SKY TIME-LAPSE (20×)",
			"pos": Vector3(0.0, 1.85, 52.0), # Ground level ~50 m North of H1–H3 habs
			"target": Vector3(0.0, 26.0, 0.0), # Angled up: habs small along bottom ~20%, night sky ~80%
			"drift": Vector3.ZERO,
			"sol": 1,
			"minutes": 1260.0, # Sol 1 21:00 Martian night
			"fov": 85.0,
			"live_clock": true,
			"time_scale": 66.0, # 20× Sky Watch so Cygnus Milky Way & Phobos visibly sweep across sky!
		},
	]


func _refine_starship_bookmark() -> void:
	if _scene_root == null or _vignette_bookmarks.size() < 2:
		return
	var ship := _scene_root.find_child("Starship_Ship4", true, false)
	if ship is Node3D:
		var sp := (ship as Node3D).global_position
		_vignette_bookmarks[1]["target"] = Vector3(sp.x, sp.y + 22.0, sp.z)


func _ensure_vignette_camera() -> void:
	if _scene_root == null:
		return
	if _vignette_cam == null or not is_instance_valid(_vignette_cam):
		var existing := _scene_root.get_node_or_null("MenuVignetteCam")
		if existing is Camera3D:
			_vignette_cam = existing as Camera3D
		else:
			_vignette_cam = Camera3D.new()
			_vignette_cam.name = "MenuVignetteCam"
			_vignette_cam.far = 4500.0
			_vignette_cam.near = 0.08
			_vignette_cam.fov = 56.0
			_scene_root.add_child(_vignette_cam)
	_vignette_cam.far = 4500.0
	_vignette_cam.current = true


func _activate_player_camera() -> void:
	if _vignette_cam != null and is_instance_valid(_vignette_cam):
		_vignette_cam.current = false
	if _player_camera != null and is_instance_valid(_player_camera):
		_player_camera.current = true


func _apply_vignette_bookmark(idx: int) -> void:
	if _vignette_bookmarks.is_empty():
		return
	var safe_idx := posmod(idx, _vignette_bookmarks.size())
	_vignette_idx = safe_idx
	var bm: Dictionary = _vignette_bookmarks[safe_idx]

	# Preview vignette Sol/time on MarsClock without advancing HydroSim!
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_suppress_hydro_clock(true)
		_mars_clock.set("paused", true)
		if _mars_clock.has_method("set_time"):
			_mars_clock.call("set_time", int(bm["sol"]), float(bm["minutes"]))
		if bool(bm.get("live_clock", false)):
			_mars_clock.set("time_scale_min_per_sec", float(bm.get("time_scale", 66.0)))
			_mars_clock.set("paused", false)
		else:
			_mars_clock.set("paused", true)

	if _vignette_cam != null and is_instance_valid(_vignette_cam):
		_vignette_cam.fov = float(bm.get("fov", 62.0))
		_vignette_cam.current = true
		_update_vignette_camera_pose(0.0)

	if _vignette_tag_label != null:
		_vignette_tag_label.text = String(bm.get("tag", ""))


func _update_vignette_camera_pose(t_sec: float) -> void:
	if _vignette_cam == null or not is_instance_valid(_vignette_cam) or _vignette_bookmarks.is_empty():
		return
	var bm: Dictionary = _vignette_bookmarks[_vignette_idx]
	var motion := String(bm.get("motion", "drift"))
	var target: Vector3 = bm["target"]
	var cam_pos: Vector3 = bm["pos"]

	if motion == "static":
		cam_pos = bm["pos"]
	elif motion == "orbit":
		var u := clampf(t_sec / maxf(1.0, VIGNETTE_CYCLE_S), 0.0, 1.0)
		var center: Vector3 = bm["orbit_center"]
		var radius: float = float(bm.get("orbit_radius", 300.0))
		var ang_deg: float = lerpf(
			float(bm.get("orbit_angle_start_deg", -112.0)),
			float(bm.get("orbit_angle_end_deg", -82.0)),
			u
		)
		var ang_rad := deg_to_rad(ang_deg)
		var alt: float = lerpf(
			float(bm.get("orbit_alt_start", 83.0)),
			float(bm.get("orbit_alt_end", 89.0)),
			u
		)
		cam_pos = Vector3(
			center.x + cos(ang_rad) * radius,
			alt,
			center.z + sin(ang_rad) * radius
		)
		target = center
	else:
		var base_pos: Vector3 = bm["pos"]
		var drift: Vector3 = bm["drift"]
		var phase := (t_sec / maxf(1.0, VIGNETTE_CYCLE_S)) * PI
		var offset := Vector3(
			sin(phase) * drift.x,
			sin(phase * 1.4 + 0.4) * drift.y,
			cos(phase) * drift.z * 0.5
		)
		cam_pos = base_pos + offset

	_vignette_cam.global_position = cam_pos
	_vignette_cam.look_at(target, Vector3.UP)


func _start_vignette_transition(next_idx: int) -> void:
	if _vignette_fading or _vignette_bookmarks.is_empty():
		return
	_vignette_fading = true
	_vignette_fade_t = 0.0
	_vignette_swapped = false
	_vignette_next_idx = posmod(next_idx, _vignette_bookmarks.size())


# ==============================================================================
# CLOCK, HUD & PLAYER INPUT PRESERVATION
# ==============================================================================

func _suppress_hydro_clock(suppress: bool) -> void:
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
		if "_suppress_clock_signal" in _hydro_mgr:
			_hydro_mgr.set("_suppress_clock_signal", suppress)
		var sim_v: Variant = _hydro_mgr.get("sim")
		if sim_v is Object and "paused" in (sim_v as Object):
			if suppress:
				(sim_v as Object).set("paused", true)


func _snapshot_and_freeze_clock_for_menu() -> void:
	if _mars_clock == null or not is_instance_valid(_mars_clock):
		return
	if not _has_clock_snapshot:
		_saved_clock_snapshot = {
			"sol": int(_mars_clock.get("sol")),
			"minutes_in_sol": float(_mars_clock.get("minutes_in_sol")),
			"paused": bool(_mars_clock.get("paused")),
			"time_scale_min_per_sec": float(_mars_clock.get("time_scale_min_per_sec")),
		}
		_has_clock_snapshot = true
	_suppress_hydro_clock(true)
	_mars_clock.set("paused", true)


func _restore_clock_after_menu(apply_snapshot: bool) -> void:
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_suppress_hydro_clock(true)
		if apply_snapshot and _has_clock_snapshot:
			_mars_clock.set("time_scale_min_per_sec", float(_saved_clock_snapshot.get("time_scale_min_per_sec", 3.3)))
			if _mars_clock.has_method("set_time"):
				_mars_clock.call(
					"set_time",
					int(_saved_clock_snapshot.get("sol", 1)),
					float(_saved_clock_snapshot.get("minutes_in_sol", 540.0))
				)
			_mars_clock.set("paused", bool(_saved_clock_snapshot.get("paused", false)))
		if _hydro_mgr != null and is_instance_valid(_hydro_mgr):
			if _hydro_mgr.has_method("bind_mars_clock"):
				_hydro_mgr.call("bind_mars_clock", _mars_clock)
			if "_suppress_clock_signal" in _hydro_mgr:
				_hydro_mgr.set("_suppress_clock_signal", false)
	_has_clock_snapshot = false


func _set_clock_paused_clean(is_paused: bool) -> void:
	if _hydro_mgr != null and is_instance_valid(_hydro_mgr) and _hydro_mgr.has_method("set_world_clock_paused"):
		_hydro_mgr.call("set_world_clock_paused", is_paused)
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_mars_clock.set("paused", is_paused)


func _set_player_captured(captured: bool) -> void:
	if _walk_player != null and is_instance_valid(_walk_player):
		if "_captured" in _walk_player:
			_walk_player.set("_captured", captured)
		if not captured and _walk_player.has_method("_clear_hover_glow"):
			_walk_player.call("_clear_hover_glow")
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if captured else Input.MOUSE_MODE_VISIBLE


func _set_gameplay_huds_visible(vis: bool) -> void:
	if not vis:
		if not _hidden_hud_layers.is_empty():
			return
		if _scene_root == null or not is_instance_valid(_scene_root):
			return
		_collect_gameplay_hud_layers(_scene_root)
		for rec: Dictionary in _hidden_hud_layers:
			var cl: CanvasLayer = rec["layer"] as CanvasLayer
			if cl != null and is_instance_valid(cl):
				cl.visible = false
	else:
		for rec: Dictionary in _hidden_hud_layers:
			var cl: CanvasLayer = rec["layer"] as CanvasLayer
			if cl != null and is_instance_valid(cl):
				cl.visible = bool(rec["was_visible"])
		_hidden_hud_layers.clear()


func _collect_gameplay_hud_layers(node: Node) -> void:
	if node == self:
		return
	if node is CanvasLayer:
		var cl := node as CanvasLayer
		# Keep WalkCamera's SettingsHUD (layer 12) untouched so Options works from Main Menu!
		if cl.name != "SettingsHUD":
			_hidden_hud_layers.append({"layer": cl, "was_visible": cl.visible})
	for child in node.get_children():
		_collect_gameplay_hud_layers(child)


# ==============================================================================
# STATE TRANSITIONS
# ==============================================================================

func _enter_main_menu() -> void:
	_resolve_scene_refs()
	_refine_starship_bookmark()
	_state = MenuState.MAIN_MENU
	_set_gameplay_huds_visible(false)
	_set_player_captured(false)
	_snapshot_and_freeze_clock_for_menu()
	_ensure_vignette_camera()
	_vignette_timer = 0.0
	_vignette_fading = false
	_fade_overlay.modulate.a = 0.0
	_fade_overlay.visible = false
	_apply_vignette_bookmark(_vignette_idx)
	_refresh_continue_button()
	_show_only_screen(_main_menu_root)


func _enter_gameplay(restore_clock_snapshot: bool) -> void:
	_close_save_modal(false)
	_options_opened_from_menu = false
	_state = MenuState.IN_GAME
	_has_entered_gameplay_once = true
	_hide_all_screens()
	_fade_overlay.modulate.a = 0.0
	_fade_overlay.visible = false
	_restore_clock_after_menu(restore_clock_snapshot)
	_activate_player_camera()
	_set_gameplay_huds_visible(true)
	_set_player_captured(true)


func _finish_arrival_card() -> void:
	_state = MenuState.IN_GAME
	_has_entered_gameplay_once = true
	_hide_all_screens()
	if not _arrival_loaded_existing_save:
		_apply_starship_arrival_spawn()
	if _mars_clock != null and is_instance_valid(_mars_clock):
		_set_clock_paused_clean(_prior_pause_clock_paused)
	_activate_player_camera()
	_set_gameplay_huds_visible(true)
	_set_player_captured(true)


# ==============================================================================
# PROCESS & INPUT LOOP
# ==============================================================================

func _process(delta: float) -> void:
	if _toast_timer > 0.0 and _toast_box != null:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_box.visible = false
		elif _toast_timer < 0.55:
			_toast_box.modulate.a = clampf(_toast_timer / 0.55, 0.0, 1.0)

	# Keep mouse visible while Main Menu or Pause Menu is active, especially when Options closes
	if _options_opened_from_menu and _walk_player != null and is_instance_valid(_walk_player):
		var still_open := bool(_walk_player.get("_settings_open")) if "_settings_open" in _walk_player else false
		if not still_open:
			_options_opened_from_menu = false
			if _state != MenuState.IN_GAME:
				_set_player_captured(false)

	match _state:
		MenuState.SPLASH:
			_splash_elapsed += delta
			if _splash_elapsed < SPLASH_FADE_IN_S:
				_splash_root.modulate.a = clampf(_splash_elapsed / SPLASH_FADE_IN_S, 0.0, 1.0)
			elif _splash_elapsed > SPLASH_DURATION_S - SPLASH_FADE_OUT_S:
				var rem := SPLASH_DURATION_S - _splash_elapsed
				_splash_root.modulate.a = clampf(rem / SPLASH_FADE_OUT_S, 0.0, 1.0)
			else:
				_splash_root.modulate.a = 1.0
			if _splash_elapsed >= SPLASH_DURATION_S:
				_splash_root.modulate.a = 1.0
				_enter_main_menu()

		MenuState.ARRIVAL_CARD:
			_arrival_elapsed += delta
			if _arrival_elapsed > ARRIVAL_DURATION_S - ARRIVAL_FADE_OUT_S:
				var rem_a := ARRIVAL_DURATION_S - _arrival_elapsed
				_arrival_root.modulate.a = clampf(rem_a / ARRIVAL_FADE_OUT_S, 0.0, 1.0)
			else:
				_arrival_root.modulate.a = 1.0
			if _arrival_elapsed >= ARRIVAL_DURATION_S:
				_arrival_root.modulate.a = 1.0
				_finish_arrival_card()

		MenuState.MAIN_MENU:
			_vignette_timer += delta
			_update_vignette_camera_pose(_vignette_timer)
			if not _vignette_fading and _vignette_timer >= VIGNETTE_CYCLE_S:
				_start_vignette_transition(_vignette_idx + 1)

			if _vignette_fading:
				_vignette_fade_t += delta
				_fade_overlay.visible = true
				if _vignette_fade_t < VIGNETTE_FADE_HALF_S:
					_fade_overlay.modulate.a = clampf(_vignette_fade_t / VIGNETTE_FADE_HALF_S, 0.0, 1.0)
				else:
					if not _vignette_swapped:
						_vignette_swapped = true
						_vignette_timer = 0.0
						_apply_vignette_bookmark(_vignette_next_idx)
					var out_t := (_vignette_fade_t - VIGNETTE_FADE_HALF_S) / VIGNETTE_FADE_HALF_S
					_fade_overlay.modulate.a = clampf(1.0 - out_t, 0.0, 1.0)
					if out_t >= 1.0:
						_vignette_fading = false
						_fade_overlay.modulate.a = 0.0
						_fade_overlay.visible = false


func _input(event: InputEvent) -> void:
	if _state == MenuState.IN_GAME:
		return

	# Let WalkCamera's SettingsPanel handle keys while Options is open on top of our menu
	if _options_opened_from_menu and _walk_player != null and is_instance_valid(_walk_player):
		if "_settings_open" in _walk_player and bool(_walk_player.get("_settings_open")):
			return

	if _state == MenuState.SPLASH:
		if event is InputEventMouseButton and event.pressed:
			get_viewport().set_input_as_handled()
			_enter_main_menu()
			return
		if event is InputEventKey and event.pressed and not event.echo:
			var kc := (event as InputEventKey).keycode
			if kc == KEY_ENTER or kc == KEY_KP_ENTER or kc == KEY_SPACE or kc == KEY_ESCAPE:
				get_viewport().set_input_as_handled()
				_enter_main_menu()
				return
		return

	if _state == MenuState.ARRIVAL_CARD:
		if (event is InputEventMouseButton and event.pressed) or (event is InputEventKey and event.pressed and not event.echo):
			get_viewport().set_input_as_handled()
			_finish_arrival_card()
		return

	if event is InputEventKey and event.pressed and not event.echo:
		var kc2 := (event as InputEventKey).keycode
		if kc2 == KEY_ESCAPE:
			if _overwrite_confirm_box != null and _overwrite_confirm_box.visible:
				get_viewport().set_input_as_handled()
				_hide_overwrite_confirm()
				return
			if _save_modal_root != null and _save_modal_root.visible:
				get_viewport().set_input_as_handled()
				_close_save_modal(true)
				return
			if _state == MenuState.PAUSE_MENU:
				get_viewport().set_input_as_handled()
				close_pause_menu()
				return


# ==============================================================================
# MENU ACTIONS
# ==============================================================================

func _on_continue_pressed() -> void:
	if _latest_save_entry.is_empty():
		return
	var slot := String(_latest_save_entry.get("file_slot_id", _latest_save_entry.get("slot_id", "")))
	if slot.is_empty():
		return
	_load_slot_and_enter_game(slot)


func _on_new_mission_pressed() -> void:
	if ResourceLoader.exists(EARTH_TUTORIAL_SCENE):
		SaveManagerScript.request_main_menu_boot()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().change_scene_to_file(EARTH_TUTORIAL_SCENE)
	else:
		_show_toast("Earth Tutorial not yet available — deploying directly to Mars Sol 1")
		_on_skip_to_mars_pressed()


func _on_skip_to_mars_pressed() -> void:
	if _has_entered_gameplay_once:
		# Reload main.tscn cleanly for a pristine Sol 1 arrival at the foot of Ship 4
		SaveManagerScript.request_mars_arrival(false, true)
		get_tree().change_scene_to_file(MARS_MAIN_SCENE)
	else:
		_enter_gameplay(true)
		_apply_starship_arrival_spawn()


func _on_options_pressed() -> void:
	_resolve_scene_refs()
	if _walk_player != null and is_instance_valid(_walk_player) and _walk_player.has_method("set_settings_open"):
		_options_opened_from_menu = true
		_walk_player.call("set_settings_open", true)
	else:
		_show_toast("Options panel unavailable in current scene")


func _on_quit_pressed() -> void:
	get_tree().quit()


func _on_quick_save_pressed() -> void:
	_resolve_scene_refs()
	var sol := 1
	if _mars_clock != null and is_instance_valid(_mars_clock):
		sol = maxi(1, int(_mars_clock.get("sol")))
	var label := "Quick Save (Sol %d)" % sol
	var res: Dictionary = SaveManagerScript.save_game(SaveManagerScript.QUICKSAVE_SLOT_ID, label, _scene_root, _save_dir)
	if bool(res.get("ok", false)):
		_show_toast("Saved: %s" % label)
		_refresh_continue_button()
	else:
		_show_toast("Quick Save failed: %s" % String(res.get("error", "Unknown error")))


func _load_slot_and_enter_game(slot_id: String) -> void:
	_resolve_scene_refs()
	var res: Dictionary = SaveManagerScript.load_game(slot_id, _scene_root, _save_dir)
	if not bool(res.get("ok", false)):
		var err := String(res.get("error", "Failed to load save"))
		if _modal_status_label != null and _save_modal_root.visible:
			_modal_status_label.text = err
			_modal_status_label.add_theme_color_override("font_color", Color(0.98, 0.58, 0.56))
		_show_toast("Cannot load: %s" % err)
		return

	var lbl := String(res.get("label", slot_id))
	var suffix := " (Migrated)" if bool(res.get("migrated", false)) else ""
	_has_clock_snapshot = false # Do NOT overwrite newly loaded MarsClock with old menu snapshot!
	if _state == MenuState.PAUSE_MENU:
		_close_save_modal(false)
		_state = MenuState.IN_GAME
		_hide_all_screens()
		_set_player_captured(true)
	else:
		_enter_gameplay(false)
	_show_toast("Loaded: %s%s" % [lbl, suffix])


func _request_save_named_slot(raw_name: String, explicit_slot_id: String = "") -> void:
	_resolve_scene_refs()
	var sol := 1
	if _mars_clock != null and is_instance_valid(_mars_clock):
		sol = maxi(1, int(_mars_clock.get("sol")))
	var clean_label := raw_name.strip_edges()
	if clean_label.is_empty():
		clean_label = "Sol %d — H2 Lab" % sol
	var target_slot: String = explicit_slot_id if not explicit_slot_id.is_empty() else SaveManagerScript.sanitize_slot_id(clean_label)

	if SaveManagerScript.save_exists(target_slot, _save_dir):
		_show_overwrite_confirm(target_slot, clean_label)
		return
	_commit_save_named_slot(target_slot, clean_label)


func _show_overwrite_confirm(target_slot: String, new_label: String) -> void:
	_pending_overwrite_slot = target_slot
	_pending_overwrite_label = new_label
	var existing_label := target_slot
	var sol_suffix := ""
	var existing_path: String = SaveManagerScript.get_save_path(target_slot, _save_dir)
	var read_res: Dictionary = SaveManagerScript.read_save_file(existing_path)
	if bool(read_res.get("ok", false)):
		var d: Dictionary = read_res.get("data", {})
		var lbl := String(d.get("label", target_slot)).strip_edges()
		if not lbl.is_empty():
			existing_label = lbl
		var sum_v: Variant = d.get("summary", {})
		if sum_v is Dictionary and (sum_v as Dictionary).has("sol"):
			sol_suffix = " (Sol %d)" % int((sum_v as Dictionary)["sol"])

	if _overwrite_confirm_label != null:
		_overwrite_confirm_label.text = "Overwrite existing save '%s'%s? Previous data in %s.json will be replaced." % [existing_label, sol_suffix, target_slot]
	if _overwrite_confirm_box != null:
		_overwrite_confirm_box.visible = true


func _hide_overwrite_confirm() -> void:
	_pending_overwrite_slot = ""
	_pending_overwrite_label = ""
	if _overwrite_confirm_box != null:
		_overwrite_confirm_box.visible = false


func _on_confirm_overwrite_pressed() -> void:
	var slot := _pending_overwrite_slot
	var label := _pending_overwrite_label
	_hide_overwrite_confirm()
	if not slot.is_empty():
		_commit_save_named_slot(slot, label)


func _commit_save_named_slot(target_slot: String, clean_label: String) -> void:
	_resolve_scene_refs()
	var res: Dictionary = SaveManagerScript.save_game(target_slot, clean_label, _scene_root, _save_dir)
	if bool(res.get("ok", false)):
		_show_toast("Saved: %s" % clean_label)
		_refresh_continue_button()
		_populate_save_modal_list()
		if _modal_status_label != null:
			_modal_status_label.text = "Saved '%s' (%s.json)" % [clean_label, String(res.get("slot_id", target_slot))]
			_modal_status_label.add_theme_color_override("font_color", Color(0.62, 0.95, 0.80))
	else:
		var err := String(res.get("error", "Save failed"))
		if _modal_status_label != null:
			_modal_status_label.text = err
			_modal_status_label.add_theme_color_override("font_color", Color(0.98, 0.58, 0.56))
		_show_toast(err)


# ==============================================================================
# SAVE / LOAD MODAL DRAWER
# ==============================================================================

func _open_save_modal(mode: String) -> void:
	_modal_mode = "save" if mode == "save" else "load"
	_modal_return_state = _state
	_confirm_delete_slot = ""
	_hide_overwrite_confirm()

	if _modal_title_label != null:
		_modal_title_label.text = "SAVE MISSION STATE" if _modal_mode == "save" else "LOAD MISSION SAVE"
	if _modal_save_bar != null:
		_modal_save_bar.visible = (_modal_mode == "save")
	if _modal_mode == "save" and _modal_name_input != null:
		var sol := 1
		if _mars_clock != null and is_instance_valid(_mars_clock):
			sol = maxi(1, int(_mars_clock.get("sol")))
		_modal_name_input.text = "Sol %d — H2 Lab" % sol
	if _modal_status_label != null:
		_modal_status_label.text = "Saves stored in %s · Versioned JSON (Schema v%d)" % [_save_dir, SaveManagerScript.SAVE_SCHEMA_VERSION]
		_modal_status_label.add_theme_color_override("font_color", COL_TEXT_SECONDARY)

	_populate_save_modal_list()
	_save_modal_root.visible = true


func _close_save_modal(restore_focus: bool) -> void:
	_confirm_delete_slot = ""
	_hide_overwrite_confirm()
	if _save_modal_root != null:
		_save_modal_root.visible = false
	if restore_focus:
		_refresh_continue_button()


func _populate_save_modal_list() -> void:
	if _modal_list_box == null:
		return
	for child in _modal_list_box.get_children():
		child.queue_free()

	var entries: Array[Dictionary] = SaveManagerScript.list_saves(_save_dir)
	if entries.is_empty():
		var empty_lbl := Label.new()
		empty_lbl.text = "No mission saves found in %s." % _save_dir
		empty_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		empty_lbl.custom_minimum_size = Vector2(0, 72)
		empty_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		empty_lbl.add_theme_font_size_override("font_size", 14)
		empty_lbl.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
		_modal_list_box.add_child(empty_lbl)
		return

	for entry: Dictionary in entries:
		_modal_list_box.add_child(_build_save_slot_card(entry))


func _build_save_slot_card(entry: Dictionary) -> Control:
	var card := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = COL_CARD_BG
	sb.border_color = COL_BORDER_SUBTLE
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(6)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	card.add_theme_stylebox_override("panel", sb)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 12)
	card.add_child(hbox)

	# Left info column
	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.add_theme_constant_override("separation", 3)
	hbox.add_child(info)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 8)
	info.add_child(top_row)

	var lbl := Label.new()
	lbl.text = String(entry.get("label", entry.get("slot_id", "Save")))
	lbl.add_theme_font_size_override("font_size", 15)
	lbl.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	top_row.add_child(lbl)

	var compat: Dictionary = entry.get("compat", {})
	var badge_pill := _build_compat_badge_pill(compat)
	top_row.add_child(badge_pill)

	# Summary telemetry line
	var sum: Dictionary = entry.get("summary", {})
	var sol := int(sum.get("sol", 1))
	var edate := String(sum.get("earth_date", ""))
	var living := int(sum.get("living_plants", 0))
	var racks := int(sum.get("racks", 0))
	var dwcs := int(sum.get("dwc_units", 0))
	var harv := float(sum.get("total_harvest_g", 0.0))

	var meta := Label.new()
	if not sum.is_empty():
		var date_part := (" · " + edate) if not edate.is_empty() else ""
		meta.text = "Sol %d%s  ·  %d Plants  ·  %d Racks  ·  %d DWC  ·  %.0fg Harvest" % [sol, date_part, living, racks, dwcs, harv]
	else:
		meta.text = String(compat.get("reason", "Unreadable save payload"))
	meta.add_theme_font_size_override("font_size", 12)
	meta.add_theme_color_override("font_color", COL_TEAL_MUTED if bool(entry.get("can_load", false)) else Color(0.92, 0.56, 0.54))
	info.add_child(meta)

	var ts := String(entry.get("saved_at_utc", "")).replace("T", " ").replace("Z", " UTC")
	var gver := String(entry.get("game_version", "unknown"))
	var file_slot := String(entry.get("file_slot_id", entry.get("slot_id", "")))
	var sub := Label.new()
	var sub_txt := "%s  ·  v%s  ·  %s.json" % [ts if not ts.is_empty() else "Unknown timestamp", gver, file_slot]
	var status_i := int(compat.get("status", SaveManagerScript.CompatStatus.CORRUPT))
	if status_i != SaveManagerScript.CompatStatus.COMPATIBLE:
		sub_txt += "  —  " + String(compat.get("reason", ""))
	sub.text = sub_txt
	sub.add_theme_font_size_override("font_size", 11)
	sub.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	info.add_child(sub)

	# Action buttons column
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override("separation", 8)
	actions.alignment = BoxContainer.ALIGNMENT_END
	actions.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hbox.add_child(actions)

	var can_load := bool(entry.get("can_load", false))
	var cur_label := String(entry.get("label", file_slot))

	if _modal_mode == "load":
		var load_btn := Button.new()
		load_btn.text = "Load"
		load_btn.disabled = not can_load
		load_btn.custom_minimum_size = Vector2(78, 32)
		_apply_button_style(load_btn, _sb_btn_primary if can_load else _sb_btn_normal, _sb_btn_primary_hover if can_load else _sb_btn_hover)
		load_btn.pressed.connect(func() -> void: _load_slot_and_enter_game(file_slot))
		actions.add_child(load_btn)
	else:
		var ov_btn := Button.new()
		ov_btn.text = "Overwrite"
		ov_btn.custom_minimum_size = Vector2(92, 32)
		_apply_button_style(ov_btn, _sb_btn_primary, _sb_btn_primary_hover)
		ov_btn.pressed.connect(func() -> void:
			var typed := _modal_name_input.text.strip_edges() if _modal_name_input != null else ""
			_request_save_named_slot(typed if not typed.is_empty() else cur_label, file_slot)
		)
		actions.add_child(ov_btn)

	var del_btn := Button.new()
	var is_confirming := (_confirm_delete_slot == file_slot)
	del_btn.text = "Confirm?" if is_confirming else "Delete"
	del_btn.custom_minimum_size = Vector2(78, 32)
	_apply_button_style(del_btn, _sb_btn_danger if is_confirming else _sb_btn_normal, _sb_btn_danger)
	del_btn.pressed.connect(func() -> void:
		if _confirm_delete_slot != file_slot:
			_confirm_delete_slot = file_slot
			_populate_save_modal_list()
		else:
			_confirm_delete_slot = ""
			if SaveManagerScript.delete_save(file_slot, _save_dir):
				_show_toast("Deleted save: %s" % file_slot)
				_refresh_continue_button()
			_populate_save_modal_list()
	)
	actions.add_child(del_btn)

	return card


func _build_compat_badge_pill(compat: Dictionary) -> PanelContainer:
	var status_i := int(compat.get("status", SaveManagerScript.CompatStatus.CORRUPT))
	var badge_txt := String(compat.get("badge", "CORRUPT"))

	var bg := Color(0.24, 0.09, 0.09, 0.95)
	var bdr := Color(0.82, 0.30, 0.28, 0.90)
	var fg := Color(0.98, 0.66, 0.64, 1.0)
	if status_i == SaveManagerScript.CompatStatus.COMPATIBLE:
		bg = Color(0.08, 0.22, 0.18, 0.95)
		bdr = Color(0.24, 0.74, 0.56, 0.85)
		fg = Color(0.62, 0.95, 0.80, 1.0)
	elif status_i == SaveManagerScript.CompatStatus.MIGRATABLE:
		bg = Color(0.24, 0.16, 0.07, 0.95)
		bdr = Color(0.88, 0.60, 0.26, 0.90)
		fg = Color(0.98, 0.82, 0.54, 1.0)

	var pill := PanelContainer.new()
	var psb := StyleBoxFlat.new()
	psb.bg_color = bg
	psb.border_color = bdr
	psb.set_border_width_all(1)
	psb.set_corner_radius_all(4)
	psb.content_margin_left = 7
	psb.content_margin_right = 7
	psb.content_margin_top = 2
	psb.content_margin_bottom = 2
	pill.add_theme_stylebox_override("panel", psb)
	pill.tooltip_text = String(compat.get("reason", ""))

	var lbl := Label.new()
	lbl.text = "[%s]" % badge_txt
	lbl.add_theme_font_size_override("font_size", 11)
	lbl.add_theme_color_override("font_color", fg)
	pill.add_child(lbl)
	return pill


func _refresh_continue_button() -> void:
	_latest_save_entry = SaveManagerScript.get_latest_compatible_save(_save_dir)
	if _continue_btn == null:
		return
	var has_save := not _latest_save_entry.is_empty()
	_continue_btn.visible = has_save
	if _continue_sub_label != null:
		_continue_sub_label.visible = has_save
	if has_save and _continue_sub_label != null:
		var sum: Dictionary = _latest_save_entry.get("summary", {})
		var sol := int(sum.get("sol", 1))
		var edate := String(sum.get("earth_date", "2037-12-17"))
		var plants := int(sum.get("living_plants", 0))
		_continue_sub_label.text = "Sol %d  ·  %s  ·  %d Plants" % [sol, edate, plants]


# ==============================================================================
# UI CONSTRUCTION
# ==============================================================================

func _build_styles() -> void:
	_sb_btn_normal = StyleBoxFlat.new()
	_sb_btn_normal.bg_color = Color(0.10, 0.125, 0.168, 0.84)
	_sb_btn_normal.border_color = Color(0.28, 0.34, 0.44, 0.65)
	_sb_btn_normal.border_width_left = 2
	_sb_btn_normal.border_width_top = 1
	_sb_btn_normal.border_width_right = 1
	_sb_btn_normal.border_width_bottom = 1
	_sb_btn_normal.set_corner_radius_all(4)
	_sb_btn_normal.content_margin_left = 16
	_sb_btn_normal.content_margin_right = 14
	_sb_btn_normal.content_margin_top = 10
	_sb_btn_normal.content_margin_bottom = 10

	_sb_btn_hover = StyleBoxFlat.new()
	_sb_btn_hover.bg_color = Color(0.145, 0.18, 0.24, 0.94)
	_sb_btn_hover.border_color = COL_AMBER
	_sb_btn_hover.border_width_left = 3
	_sb_btn_hover.border_width_top = 1
	_sb_btn_hover.border_width_right = 1
	_sb_btn_hover.border_width_bottom = 1
	_sb_btn_hover.set_corner_radius_all(4)
	_sb_btn_hover.content_margin_left = 15
	_sb_btn_hover.content_margin_right = 14
	_sb_btn_hover.content_margin_top = 10
	_sb_btn_hover.content_margin_bottom = 10

	_sb_btn_pressed = StyleBoxFlat.new()
	_sb_btn_pressed.bg_color = Color(0.22, 0.16, 0.11, 0.96)
	_sb_btn_pressed.border_color = COL_AMBER_TEXT
	_sb_btn_pressed.border_width_left = 3
	_sb_btn_pressed.border_width_top = 1
	_sb_btn_pressed.border_width_right = 1
	_sb_btn_pressed.border_width_bottom = 1
	_sb_btn_pressed.set_corner_radius_all(4)
	_sb_btn_pressed.content_margin_left = 15
	_sb_btn_pressed.content_margin_right = 14
	_sb_btn_pressed.content_margin_top = 10
	_sb_btn_pressed.content_margin_bottom = 10

	_sb_btn_primary = StyleBoxFlat.new()
	_sb_btn_primary.bg_color = Color(0.28, 0.17, 0.10, 0.92)
	_sb_btn_primary.border_color = COL_AMBER
	_sb_btn_primary.border_width_left = 3
	_sb_btn_primary.border_width_top = 1
	_sb_btn_primary.border_width_right = 1
	_sb_btn_primary.border_width_bottom = 1
	_sb_btn_primary.set_corner_radius_all(4)
	_sb_btn_primary.content_margin_left = 15
	_sb_btn_primary.content_margin_right = 14
	_sb_btn_primary.content_margin_top = 10
	_sb_btn_primary.content_margin_bottom = 10

	_sb_btn_primary_hover = StyleBoxFlat.new()
	_sb_btn_primary_hover.bg_color = Color(0.38, 0.22, 0.12, 0.96)
	_sb_btn_primary_hover.border_color = Color(0.95, 0.66, 0.40, 1.0)
	_sb_btn_primary_hover.border_width_left = 3
	_sb_btn_primary_hover.border_width_top = 1
	_sb_btn_primary_hover.border_width_right = 1
	_sb_btn_primary_hover.border_width_bottom = 1
	_sb_btn_primary_hover.set_corner_radius_all(4)
	_sb_btn_primary_hover.content_margin_left = 15
	_sb_btn_primary_hover.content_margin_right = 14
	_sb_btn_primary_hover.content_margin_top = 10
	_sb_btn_primary_hover.content_margin_bottom = 10

	_sb_btn_subtle = StyleBoxFlat.new()
	_sb_btn_subtle.bg_color = Color(0.06, 0.08, 0.11, 0.45)
	_sb_btn_subtle.border_color = Color(0.28, 0.34, 0.44, 0.35)
	_sb_btn_subtle.set_border_width_all(1)
	_sb_btn_subtle.set_corner_radius_all(4)
	_sb_btn_subtle.content_margin_left = 14
	_sb_btn_subtle.content_margin_right = 12
	_sb_btn_subtle.content_margin_top = 6
	_sb_btn_subtle.content_margin_bottom = 6

	_sb_btn_subtle_hover = StyleBoxFlat.new()
	_sb_btn_subtle_hover.bg_color = Color(0.11, 0.14, 0.19, 0.85)
	_sb_btn_subtle_hover.border_color = COL_TEAL
	_sb_btn_subtle_hover.set_border_width_all(1)
	_sb_btn_subtle_hover.set_corner_radius_all(4)
	_sb_btn_subtle_hover.content_margin_left = 14
	_sb_btn_subtle_hover.content_margin_right = 12
	_sb_btn_subtle_hover.content_margin_top = 6
	_sb_btn_subtle_hover.content_margin_bottom = 6

	_sb_btn_danger = StyleBoxFlat.new()
	_sb_btn_danger.bg_color = Color(0.36, 0.12, 0.12, 0.94)
	_sb_btn_danger.border_color = Color(0.90, 0.34, 0.32, 0.95)
	_sb_btn_danger.set_border_width_all(1)
	_sb_btn_danger.set_corner_radius_all(4)
	_sb_btn_danger.content_margin_left = 10
	_sb_btn_danger.content_margin_right = 10
	_sb_btn_danger.content_margin_top = 6
	_sb_btn_danger.content_margin_bottom = 6


func _apply_button_style(btn: Button, normal: StyleBoxFlat, hover: StyleBoxFlat) -> void:
	btn.add_theme_stylebox_override("normal", normal)
	btn.add_theme_stylebox_override("hover", hover)
	btn.add_theme_stylebox_override("pressed", _sb_btn_pressed)
	btn.add_theme_stylebox_override("focus", hover)
	btn.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	btn.add_theme_color_override("font_hover_color", Color(1.0, 0.98, 0.94))
	btn.add_theme_color_override("font_pressed_color", COL_AMBER_TEXT)


func _build_all_ui() -> void:
	# Cross-fade overlay behind menu chrome (for smooth Option C vignette transitions)
	_fade_overlay = ColorRect.new()
	_fade_overlay.name = "VignetteFadeOverlay"
	_fade_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade_overlay.color = COL_BG_CHARCOAL
	_fade_overlay.modulate.a = 0.0
	_fade_overlay.visible = false
	_fade_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade_overlay)

	_build_splash_ui()
	_build_arrival_card_ui()
	_build_main_menu_ui()
	_build_pause_menu_ui()
	_build_save_modal_ui()
	_build_toast_ui()


func _build_splash_ui() -> void:
	_splash_root = ColorRect.new()
	_splash_root.name = "SplashScreen"
	_splash_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_splash_root.color = COL_BG_CHARCOAL
	_splash_root.visible = false
	add_child(_splash_root)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_splash_root.add_child(center)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 10)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(vbox)

	var title := Label.new()
	title.text = "WATNEY PROTOCOL"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 46)
	title.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	vbox.add_child(title)

	var motif := _SproutHorizonMotif.new()
	motif.custom_minimum_size = Vector2(540, 48)
	motif.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(motif)

	var sub := Label.new()
	sub.text = "ARCADIA PLANITIA  ·  39.8° N, 202.1° E  ·  TIST CEA MISSION OPS"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_size_override("font_size", 13)
	sub.add_theme_color_override("font_color", COL_TEAL_MUTED)
	vbox.add_child(sub)

	var ver := Label.new()
	ver.text = "v%s  ·  Save Schema v%d" % [SaveManagerScript.GAME_VERSION, SaveManagerScript.SAVE_SCHEMA_VERSION]
	ver.anchor_left = 1.0
	ver.anchor_top = 1.0
	ver.anchor_right = 1.0
	ver.anchor_bottom = 1.0
	ver.offset_left = -280
	ver.offset_top = -36
	ver.offset_right = -24
	ver.offset_bottom = -14
	ver.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	ver.add_theme_font_size_override("font_size", 12)
	ver.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	_splash_root.add_child(ver)


func _build_arrival_card_ui() -> void:
	_arrival_root = ColorRect.new()
	_arrival_root.name = "Ship4ArrivalCard"
	_arrival_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_arrival_root.color = COL_BG_CHARCOAL
	_arrival_root.visible = false
	add_child(_arrival_root)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_arrival_root.add_child(center)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 12)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(vbox)

	var eyebrow := Label.new()
	eyebrow.text = "TIST DEEP SPACE TRANSPORT  ·  TOUCHDOWN CONFIRMED"
	eyebrow.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	eyebrow.add_theme_font_size_override("font_size", 12)
	eyebrow.add_theme_color_override("font_color", COL_AMBER_TEXT)
	vbox.add_child(eyebrow)

	var headline := Label.new()
	headline.text = "SHIP 4 LANDED  ·  ARCADIA PLANITIA"
	headline.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	headline.add_theme_font_size_override("font_size", 36)
	headline.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	vbox.add_child(headline)

	var motif := _SproutHorizonMotif.new()
	motif.custom_minimum_size = Vector2(560, 46)
	motif.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(motif)

	var telem := Label.new()
	telem.text = "2037-12-17  ·  SOL 1  ·  -60 °C  ·  ICON PROJECT OLYMPUS PAD"
	telem.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	telem.add_theme_font_size_override("font_size", 15)
	telem.add_theme_color_override("font_color", COL_TEAL)
	vbox.add_child(telem)

	var hint := Label.new()
	hint.text = "Press any key or click to step off Ship 4's crew lift onto Mars"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.add_theme_font_size_override("font_size", 12)
	hint.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	vbox.add_child(hint)


func _build_main_menu_ui() -> void:
	_main_menu_root = Control.new()
	_main_menu_root.name = "MainMenu"
	_main_menu_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_main_menu_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_main_menu_root.visible = false
	add_child(_main_menu_root)

	# Minimalist translucent left-rail panel (leaves >70% viewport completely unobstructed!)
	var rail := PanelContainer.new()
	rail.name = "LeftRail"
	rail.anchor_left = 0.0
	rail.anchor_top = 0.0
	rail.anchor_right = 0.0
	rail.anchor_bottom = 1.0
	rail.offset_left = 0
	rail.offset_top = 0
	rail.offset_right = 388
	rail.offset_bottom = 0
	var rsb := StyleBoxFlat.new()
	rsb.bg_color = COL_RAIL_BG
	rsb.border_color = Color(COL_AMBER_SOFT.r, COL_AMBER_SOFT.g, COL_AMBER_SOFT.b, 0.45)
	rsb.border_width_right = 1
	rsb.content_margin_left = 36
	rsb.content_margin_right = 32
	rsb.content_margin_top = 48
	rsb.content_margin_bottom = 28
	rail.add_theme_stylebox_override("panel", rsb)
	_main_menu_root.add_child(rail)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 10)
	rail.add_child(vbox)

	var eyebrow := Label.new()
	eyebrow.text = "TIST CEA MISSION OPS"
	eyebrow.add_theme_font_size_override("font_size", 11)
	eyebrow.add_theme_color_override("font_color", COL_TEAL)
	vbox.add_child(eyebrow)

	var title := Label.new()
	title.text = "WATNEY PROTOCOL"
	title.add_theme_font_size_override("font_size", 28)
	title.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	vbox.add_child(title)

	var coords := Label.new()
	coords.text = "ARCADIA PLANITIA  ·  39.8° N, 202.1° E"
	coords.add_theme_font_size_override("font_size", 11)
	coords.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	vbox.add_child(coords)

	var amber_rule := ColorRect.new()
	amber_rule.custom_minimum_size = Vector2(0, 2)
	amber_rule.color = Color(COL_AMBER.r, COL_AMBER.g, COL_AMBER.b, 0.72)
	vbox.add_child(amber_rule)

	var top_spacer := Control.new()
	top_spacer.custom_minimum_size = Vector2(0, 18)
	vbox.add_child(top_spacer)

	# 1. Continue (shown dynamically when a compatible save exists)
	_continue_btn = Button.new()
	_continue_btn.text = "Continue Mission"
	_continue_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_continue_btn.add_theme_font_size_override("font_size", 16)
	_apply_button_style(_continue_btn, _sb_btn_primary, _sb_btn_primary_hover)
	_continue_btn.pressed.connect(_on_continue_pressed)
	_continue_btn.visible = false
	vbox.add_child(_continue_btn)

	_continue_sub_label = Label.new()
	_continue_sub_label.text = ""
	_continue_sub_label.add_theme_font_size_override("font_size", 11)
	_continue_sub_label.add_theme_color_override("font_color", COL_AMBER_TEXT)
	_continue_sub_label.visible = false
	vbox.add_child(_continue_sub_label)

	# 2. New Mission (defaults to Earth TIST Big-Lab Tutorial)
	var new_btn := Button.new()
	new_btn.text = "New Mission"
	new_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	new_btn.add_theme_font_size_override("font_size", 16)
	_apply_button_style(new_btn, _sb_btn_normal, _sb_btn_hover)
	new_btn.pressed.connect(_on_new_mission_pressed)
	vbox.add_child(new_btn)

	# Subtle smaller secondary link right underneath New Mission
	var skip_mars_btn := Button.new()
	skip_mars_btn.text = "↳  New Mission (Skip to Mars Sol 1)"
	skip_mars_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	skip_mars_btn.add_theme_font_size_override("font_size", 12)
	_apply_button_style(skip_mars_btn, _sb_btn_subtle, _sb_btn_subtle_hover)
	skip_mars_btn.add_theme_color_override("font_color", COL_TEAL_MUTED)
	skip_mars_btn.pressed.connect(_on_skip_to_mars_pressed)
	vbox.add_child(skip_mars_btn)

	# 3. Load Save
	var load_btn := Button.new()
	load_btn.text = "Load Save"
	load_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	load_btn.add_theme_font_size_override("font_size", 16)
	_apply_button_style(load_btn, _sb_btn_normal, _sb_btn_hover)
	load_btn.pressed.connect(func() -> void: _open_save_modal("load"))
	vbox.add_child(load_btn)

	# 4. Options
	var opt_btn := Button.new()
	opt_btn.text = "Options"
	opt_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	opt_btn.add_theme_font_size_override("font_size", 16)
	_apply_button_style(opt_btn, _sb_btn_normal, _sb_btn_hover)
	opt_btn.pressed.connect(_on_options_pressed)
	vbox.add_child(opt_btn)

	# 5. Quit
	var quit_btn := Button.new()
	quit_btn.text = "Quit"
	quit_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	quit_btn.add_theme_font_size_override("font_size", 16)
	_apply_button_style(quit_btn, _sb_btn_normal, _sb_btn_hover)
	quit_btn.pressed.connect(_on_quit_pressed)
	vbox.add_child(quit_btn)

	# Push version footer cleanly to bottom of rail
	var flex := Control.new()
	flex.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(flex)

	var footer_sep := HSeparator.new()
	vbox.add_child(footer_sep)

	var footer := Label.new()
	footer.text = "v%s  ·  Save Schema v%d\nForward+ Telemetry Renderer" % [SaveManagerScript.GAME_VERSION, SaveManagerScript.SAVE_SCHEMA_VERSION]
	footer.add_theme_font_size_override("font_size", 11)
	footer.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	vbox.add_child(footer)

	# Bottom-right live vignette telemetry tag (clickable to cycle bookmark!)
	var cam_pill := PanelContainer.new()
	cam_pill.anchor_left = 1.0
	cam_pill.anchor_top = 1.0
	cam_pill.anchor_right = 1.0
	cam_pill.anchor_bottom = 1.0
	cam_pill.offset_left = -490
	cam_pill.offset_top = -52
	cam_pill.offset_right = -20
	cam_pill.offset_bottom = -18
	var cpsb := StyleBoxFlat.new()
	cpsb.bg_color = Color(0.05, 0.068, 0.094, 0.78)
	cpsb.border_color = Color(0.40, 0.78, 0.88, 0.42)
	cpsb.set_border_width_all(1)
	cpsb.set_corner_radius_all(5)
	cpsb.content_margin_left = 12
	cpsb.content_margin_right = 10
	cpsb.content_margin_top = 5
	cpsb.content_margin_bottom = 5
	cam_pill.add_theme_stylebox_override("panel", cpsb)
	_main_menu_root.add_child(cam_pill)

	var cam_row := HBoxContainer.new()
	cam_row.add_theme_constant_override("separation", 10)
	cam_pill.add_child(cam_row)

	_vignette_tag_label = Label.new()
	_vignette_tag_label.text = "CAM 01/03  ·  ARCADIA PLANITIA · FULL FACILITY ORBIT"
	_vignette_tag_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_vignette_tag_label.add_theme_font_size_override("font_size", 11)
	_vignette_tag_label.add_theme_color_override("font_color", COL_TEAL_MUTED)
	cam_row.add_child(_vignette_tag_label)

	var next_cam_btn := Button.new()
	next_cam_btn.text = "Next ▸"
	next_cam_btn.add_theme_font_size_override("font_size", 11)
	_apply_button_style(next_cam_btn, _sb_btn_subtle, _sb_btn_subtle_hover)
	next_cam_btn.pressed.connect(func() -> void: _start_vignette_transition(_vignette_idx + 1))
	cam_row.add_child(next_cam_btn)


func _build_pause_menu_ui() -> void:
	_pause_menu_root = ColorRect.new()
	_pause_menu_root.name = "PauseMenu"
	_pause_menu_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pause_menu_root.color = Color(0.03, 0.04, 0.06, 0.56)
	_pause_menu_root.visible = false
	add_child(_pause_menu_root)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pause_menu_root.add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(360, 0)
	var psb := StyleBoxFlat.new()
	psb.bg_color = COL_PANEL_BG
	psb.border_color = COL_AMBER_SOFT
	psb.set_border_width_all(2)
	psb.set_corner_radius_all(8)
	psb.content_margin_left = 26
	psb.content_margin_right = 26
	psb.content_margin_top = 22
	psb.content_margin_bottom = 22
	panel.add_theme_stylebox_override("panel", psb)
	center.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 9)
	panel.add_child(vbox)

	var eyebrow := Label.new()
	eyebrow.text = "SIMULATION PAUSED  ·  H2 LAB OPS"
	eyebrow.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	eyebrow.add_theme_font_size_override("font_size", 11)
	eyebrow.add_theme_color_override("font_color", COL_TEAL)
	vbox.add_child(eyebrow)

	var title := Label.new()
	title.text = "MISSION PAUSE"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	vbox.add_child(title)

	var sep := HSeparator.new()
	vbox.add_child(sep)

	var resume_btn := _make_pause_button("Resume", true)
	resume_btn.pressed.connect(close_pause_menu)
	vbox.add_child(resume_btn)

	var qsave_btn := _make_pause_button("Quick Save", false)
	qsave_btn.pressed.connect(_on_quick_save_pressed)
	vbox.add_child(qsave_btn)

	var save_btn := _make_pause_button("Save Game...", false)
	save_btn.pressed.connect(func() -> void: _open_save_modal("save"))
	vbox.add_child(save_btn)

	var load_btn := _make_pause_button("Load Game...", false)
	load_btn.pressed.connect(func() -> void: _open_save_modal("load"))
	vbox.add_child(load_btn)

	var opt_btn := _make_pause_button("Options", false)
	opt_btn.pressed.connect(_on_options_pressed)
	vbox.add_child(opt_btn)

	var sep2 := HSeparator.new()
	vbox.add_child(sep2)

	var mm_btn := _make_pause_button("Return to Main Menu", false)
	mm_btn.pressed.connect(return_to_main_menu)
	vbox.add_child(mm_btn)

	var quit_btn := _make_pause_button("Quit to Desktop", false)
	quit_btn.pressed.connect(_on_quit_pressed)
	vbox.add_child(quit_btn)

	var hint := Label.new()
	hint.text = "Esc to resume  ·  v%s" % SaveManagerScript.GAME_VERSION
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.add_theme_font_size_override("font_size", 11)
	hint.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	vbox.add_child(hint)


func _make_pause_button(text: String, primary: bool) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.add_theme_font_size_override("font_size", 15)
	_apply_button_style(btn, _sb_btn_primary if primary else _sb_btn_normal, _sb_btn_primary_hover if primary else _sb_btn_hover)
	return btn


func _build_save_modal_ui() -> void:
	_save_modal_root = ColorRect.new()
	_save_modal_root.name = "SaveLoadModal"
	_save_modal_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_save_modal_root.color = Color(0.02, 0.03, 0.05, 0.72)
	_save_modal_root.visible = false
	add_child(_save_modal_root)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_save_modal_root.add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(760, 520)
	var psb := StyleBoxFlat.new()
	psb.bg_color = COL_PANEL_BG
	psb.border_color = COL_AMBER_SOFT
	psb.set_border_width_all(2)
	psb.set_corner_radius_all(8)
	psb.content_margin_left = 22
	psb.content_margin_right = 22
	psb.content_margin_top = 18
	psb.content_margin_bottom = 18
	panel.add_theme_stylebox_override("panel", psb)
	center.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 10)
	panel.add_child(vbox)

	# Title bar
	var header := HBoxContainer.new()
	vbox.add_child(header)

	_modal_title_label = Label.new()
	_modal_title_label.text = "LOAD MISSION SAVE"
	_modal_title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_title_label.add_theme_font_size_override("font_size", 18)
	_modal_title_label.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	header.add_child(_modal_title_label)

	var close_btn := Button.new()
	close_btn.text = "Close (Esc)"
	_apply_button_style(close_btn, _sb_btn_subtle, _sb_btn_subtle_hover)
	close_btn.pressed.connect(func() -> void: _close_save_modal(true))
	header.add_child(close_btn)

	# Save-mode named slot input bar
	_modal_save_bar = HBoxContainer.new()
	_modal_save_bar.add_theme_constant_override("separation", 8)
	_modal_save_bar.visible = false
	vbox.add_child(_modal_save_bar)

	_modal_name_input = LineEdit.new()
	_modal_name_input.placeholder_text = "Enter mission save name (e.g. Sol 4 — First Harvest)"
	_modal_name_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_name_input.text_submitted.connect(func(txt: String) -> void: _request_save_named_slot(txt))
	_modal_save_bar.add_child(_modal_name_input)

	var save_now_btn := Button.new()
	save_now_btn.text = "Save New Slot"
	save_now_btn.custom_minimum_size = Vector2(130, 34)
	_apply_button_style(save_now_btn, _sb_btn_primary, _sb_btn_primary_hover)
	save_now_btn.pressed.connect(func() -> void: _request_save_named_slot(_modal_name_input.text))
	_modal_save_bar.add_child(save_now_btn)

	# Crisp amber overwrite confirmation warning panel (shown whenever target slot already exists)
	_overwrite_confirm_box = PanelContainer.new()
	_overwrite_confirm_box.name = "OverwriteConfirmPanel"
	_overwrite_confirm_box.visible = false
	var ow_sb := StyleBoxFlat.new()
	ow_sb.bg_color = Color(0.24, 0.14, 0.06, 0.96)
	ow_sb.border_color = Color(0.95, 0.64, 0.30, 0.95)
	ow_sb.set_border_width_all(2)
	ow_sb.set_corner_radius_all(6)
	ow_sb.content_margin_left = 14
	ow_sb.content_margin_right = 14
	ow_sb.content_margin_top = 10
	ow_sb.content_margin_bottom = 10
	_overwrite_confirm_box.add_theme_stylebox_override("panel", ow_sb)
	vbox.add_child(_overwrite_confirm_box)

	var ow_row := HBoxContainer.new()
	ow_row.add_theme_constant_override("separation", 10)
	_overwrite_confirm_box.add_child(ow_row)

	_overwrite_confirm_label = Label.new()
	_overwrite_confirm_label.text = "Overwrite existing save?"
	_overwrite_confirm_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_overwrite_confirm_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_overwrite_confirm_label.add_theme_font_size_override("font_size", 13)
	_overwrite_confirm_label.add_theme_color_override("font_color", Color(1.0, 0.90, 0.72))
	ow_row.add_child(_overwrite_confirm_label)

	var ow_confirm_btn := Button.new()
	ow_confirm_btn.text = "Confirm Overwrite"
	ow_confirm_btn.custom_minimum_size = Vector2(142, 32)
	_apply_button_style(ow_confirm_btn, _sb_btn_primary, _sb_btn_primary_hover)
	ow_confirm_btn.pressed.connect(_on_confirm_overwrite_pressed)
	ow_row.add_child(ow_confirm_btn)

	var ow_cancel_btn := Button.new()
	ow_cancel_btn.text = "Cancel"
	ow_cancel_btn.custom_minimum_size = Vector2(82, 32)
	_apply_button_style(ow_cancel_btn, _sb_btn_normal, _sb_btn_hover)
	ow_cancel_btn.pressed.connect(_hide_overwrite_confirm)
	ow_row.add_child(ow_cancel_btn)

	var sep := HSeparator.new()
	vbox.add_child(sep)

	# Scrollable list of save slots
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	vbox.add_child(scroll)

	_modal_list_box = VBoxContainer.new()
	_modal_list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_list_box.add_theme_constant_override("separation", 8)
	scroll.add_child(_modal_list_box)

	var sep_bot := HSeparator.new()
	vbox.add_child(sep_bot)

	_modal_status_label = Label.new()
	_modal_status_label.text = ""
	_modal_status_label.add_theme_font_size_override("font_size", 12)
	_modal_status_label.add_theme_color_override("font_color", COL_TEXT_SECONDARY)
	vbox.add_child(_modal_status_label)


func _build_toast_ui() -> void:
	_toast_box = PanelContainer.new()
	_toast_box.name = "MenuToast"
	_toast_box.anchor_left = 0.5
	_toast_box.anchor_top = 0.0
	_toast_box.anchor_right = 0.5
	_toast_box.anchor_bottom = 0.0
	_toast_box.offset_left = -240
	_toast_box.offset_top = 18
	_toast_box.offset_right = 240
	_toast_box.offset_bottom = 52
	_toast_box.visible = false
	_toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tsb := StyleBoxFlat.new()
	tsb.bg_color = Color(0.068, 0.084, 0.114, 0.94)
	tsb.border_color = COL_AMBER
	tsb.set_border_width_all(1)
	tsb.set_corner_radius_all(6)
	tsb.content_margin_left = 14
	tsb.content_margin_right = 14
	tsb.content_margin_top = 6
	tsb.content_margin_bottom = 6
	_toast_box.add_theme_stylebox_override("panel", tsb)
	add_child(_toast_box)

	_toast_label = Label.new()
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_font_size_override("font_size", 13)
	_toast_label.add_theme_color_override("font_color", COL_TEXT_PRIMARY)
	_toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_box.add_child(_toast_label)


func _show_toast(msg: String) -> void:
	if _toast_box == null or _toast_label == null:
		return
	_toast_label.text = msg
	_toast_box.visible = true
	_toast_box.modulate.a = 1.0
	_toast_timer = 2.8


func _hide_all_screens() -> void:
	if _splash_root != null:
		_splash_root.visible = false
	if _arrival_root != null:
		_arrival_root.visible = false
	if _main_menu_root != null:
		_main_menu_root.visible = false
	if _pause_menu_root != null:
		_pause_menu_root.visible = false
	if _save_modal_root != null:
		_save_modal_root.visible = false


func _show_only_screen(target: Control) -> void:
	_hide_all_screens()
	if target != null:
		target.visible = true
