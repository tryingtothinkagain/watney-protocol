extends Node3D
## Pipeline B — Live First-Person Unskinned Skeleton & Behavior Review Sandbox.
##
## Features:
##   - Walkable 6'0" (1.71 m eye height) first-person camera + Tab/Alt cursor toggle for HUD
##   - Calibrated 1 m floor grid + 1.81 m / 1.695 m height backdrop + Mars Hab 56.2 deg ship
##     stair mockup, 0.95 x 2.08 m sliding doorframe, and 0.88 m NFT lab bench silhouette
##   - Unskinned 53-bone SkeletonReviewRig + optional side-by-side skinned Dr. Harlan Reeves
##   - Shared AnimationLibrary clip browser (1-9 / clickable buttons), Space pause, [/] speed,
##     timeline scrub slider, [L] look-at toggle, [M] live amble waypoint loop, [V] view mode

const SPEEDS := [0.1, 0.25, 0.5, 1.0, 1.5]
const VIEW_SIDE_BY_SIDE := 0
const VIEW_SKELETON_ONLY := 1
const VIEW_SKINNED_ONLY := 2
const AMBLE_SPEED_MPS := 0.98
const PLAYER_EYE_HEIGHT_M := 1.71

var _skel_rig: Node3D = null
var _harlan_rig: Node3D = null
var _actor_pivot: Node3D = null

var _cam_pivot: Node3D = null
var _cam: Camera3D = null
var _yaw: float = 0.0
var _pitch: float = -0.06
var _mouse_captured: bool = false

var _clips: PackedStringArray = PackedStringArray()
var _active_clip_idx: int = 0
var _speed_idx: int = 3  # 1.0x
var _paused: bool = false
var _look_at_enabled: bool = true
var _view_mode: int = VIEW_SIDE_BY_SIDE
var _amble_active: bool = false
var _amble_started_walk: bool = false
var _amble_phase: float = 0.0
var _dragging_scrub: bool = false

# HUD widgets
var _hud_layer: CanvasLayer = null
var _lbl_status: Label = null
var _lbl_time: Label = null
var _scrub_slider: HSlider = null
var _clip_buttons: Array[Button] = []
var _btn_pause: Button = null
var _btn_speed: Button = null
var _btn_look: Button = null
var _btn_amble: Button = null
var _btn_view: Button = null


func _ready() -> void:
	_build_lighting_and_arena()
	_build_player_camera()
	_spawn_review_actors()
	_build_hud()
	_apply_view_mode(VIEW_SIDE_BY_SIDE)
	_select_clip_by_name("idle_standing")


func _process(delta: float) -> void:
	_update_camera_movement(delta)
	_update_amble_loop(delta)
	_refresh_hud_live()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and _mouse_captured:
		var mm := event as InputEventMouseMotion
		_yaw -= mm.relative.x * 0.0024
		_pitch = clampf(_pitch - mm.relative.y * 0.0024, -1.35, 1.35)
		_apply_camera_angles()
	elif event is InputEventKey and event.pressed and not event.echo:
		var ke := event as InputEventKey
		match ke.keycode:
			KEY_ESCAPE:
				if _mouse_captured:
					_set_mouse_captured(false)
				else:
					get_tree().quit(0)
			KEY_TAB, KEY_ALT:
				_set_mouse_captured(not _mouse_captured)
			KEY_SPACE:
				_toggle_pause()
			KEY_BRACKETLEFT:
				_step_speed(-1)
			KEY_BRACKETRIGHT:
				_step_speed(1)
			KEY_L:
				_toggle_look_at()
			KEY_M:
				_toggle_amble_mode()
			KEY_V:
				_cycle_view_mode()
			KEY_R:
				if _skel_rig != null and _skel_rig.has_method("set_height_ruler_visible"):
					var cur_v := bool(_skel_rig.get("show_height_ruler"))
					_skel_rig.call("set_height_ruler_visible", not cur_v)
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9:
				var idx := int(ke.keycode) - int(KEY_1)
				if idx >= 0 and idx < _clips.size():
					_select_clip(idx)


# ---------------------------------------------------------------------------
# Public Control Helpers (Also Used by Automated Tests & QA Captures)
# ---------------------------------------------------------------------------
func get_skeleton_rig() -> Node3D:
	return _skel_rig


func get_harlan_rig() -> Node3D:
	return _harlan_rig


func get_available_clips() -> PackedStringArray:
	return _clips


func set_view_mode(mode: int) -> void:
	_apply_view_mode(mode)


func select_clip_name(clip_name: String) -> void:
	_select_clip_by_name(clip_name)


# ---------------------------------------------------------------------------
# Arena Construction (Calibrated 1m Grid + Architectural Reference Mockups)
# ---------------------------------------------------------------------------
func _build_lighting_and_arena() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.11, 0.13, 0.16)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.84, 0.89, 0.96)
	env.ambient_light_energy = 0.52
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.ssao_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.96, 0.91)
	key.light_energy = 1.45
	key.shadow_enabled = true
	key.look_at_from_position(Vector3(3.5, 5.2, -4.5), Vector3(0.0, 1.0, 0.0), Vector3.UP)
	add_child(key)

	var fill := OmniLight3D.new()
	fill.light_color = Color(0.80, 0.89, 1.0)
	fill.light_energy = 0.85
	fill.omni_range = 18.0
	fill.position = Vector3(-4.0, 3.2, -3.5)
	add_child(fill)

	var rim := OmniLight3D.new()
	rim.light_color = Color(1.0, 0.90, 0.78)
	rim.light_energy = 1.05
	rim.omni_range = 16.0
	rim.position = Vector3(0.5, 3.0, 4.2)
	add_child(rim)

	# 1. Calibrated 20m x 20m 1-Meter Grid Floor (strictly flush at y = 0.000 m!)
	var floor_mi := MeshInstance3D.new()
	floor_mi.name = "CalibratedGridFloor"
	var fm := PlaneMesh.new()
	fm.size = Vector2(20.0, 20.0)
	floor_mi.mesh = fm
	floor_mi.material_override = _make_grid_floor_material()
	add_child(floor_mi)

	# 2. Height Gauge Backdrop Wall (at z = +1.35 m behind actors)
	_build_height_gauge_backdrop(Vector3(0.0, 0.0, 1.35))

	# 3. Mars Hab 56.2 deg Ship Stair Mockup (left-back at x = -3.6, z = 1.4)
	_build_ship_stair_mockup(Vector3(-3.6, 0.0, 1.4))

	# 4. Sliding Hab Doorframe Mockup (right-back at x = +3.4, z = 1.1)
	_build_doorframe_mockup(Vector3(3.4, 0.0, 1.1))

	# 5. NFT Hydroponic Lab Bench Silhouette (right-front at x = +3.5, z = -2.2)
	_build_lab_bench_mockup(Vector3(3.5, 0.0, -2.2))


func _make_grid_floor_material() -> StandardMaterial3D:
	# Generate a crisp procedural 256x256 1m calibrated tile texture (major 1m + minor 0.25m lines)
	var sz := 256
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var base := Color(0.19, 0.21, 0.24, 1.0)
	var minor := Color(0.26, 0.29, 0.33, 1.0)
	var major := Color(0.38, 0.46, 0.54, 1.0)
	img.fill(base)
	for i in range(sz):
		var is_major := (i < 3 or i >= sz - 2)
		var is_minor := (i % 64 < 2)
		if is_major or is_minor:
			var col := major if is_major else minor
			for j in range(sz):
				img.set_pixel(i, j, col)
				img.set_pixel(j, i, col)
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = tex
	mat.uv1_scale = Vector3(20.0, 20.0, 1.0)
	mat.roughness = 0.78
	mat.metallic = 0.05
	return mat


func _build_height_gauge_backdrop(pos: Vector3) -> void:
	var root_n := Node3D.new()
	root_n.name = "HeightGaugeBackdrop"
	root_n.position = pos
	add_child(root_n)

	var board := _add_box(root_n, Vector3(3.4, 2.25, 0.04), Vector3(0.0, 1.125, 0.0), Color(0.15, 0.17, 0.20), 0.85)
	board.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	for spec in [
		{"y": 2.000, "col": Color(0.55, 0.60, 0.68), "txt": "2.00 m"},
		{"y": 1.810, "col": Color(0.95, 0.84, 0.34), "txt": "1.81 m (HARLAN CROWN)"},
		{"y": 1.695, "col": Color(0.16, 0.90, 0.98), "txt": "1.695 m (EYE)"},
		{"y": 1.500, "col": Color(0.45, 0.50, 0.58), "txt": "1.50 m"},
		{"y": 1.000, "col": Color(0.48, 0.56, 0.64), "txt": "1.00 m"},
		{"y": 0.500, "col": Color(0.42, 0.47, 0.54), "txt": "0.50 m"},
	]:
		var yv: float = spec["y"]
		var col: Color = spec["col"]
		_add_box(root_n, Vector3(3.32, 0.008, 0.012), Vector3(0.0, yv, -0.025), col, 0.4, true)
		var lbl := Label3D.new()
		lbl.text = spec["txt"]
		lbl.font_size = 24
		lbl.pixel_size = 0.0024
		lbl.modulate = col
		lbl.position = Vector3(-1.35, yv + 0.032, -0.032)
		lbl.rotation_degrees = Vector3(0.0, 180.0, 0.0)
		root_n.add_child(lbl)

	var title := Label3D.new()
	title.text = "PIPELINE B · 53-BONE SKELETON & MOCAP REVIEW ARENA"
	title.font_size = 30
	title.pixel_size = 0.0028
	title.modulate = Color(0.86, 0.91, 0.98)
	title.position = Vector3(0.0, 2.13, -0.032)
	title.rotation_degrees = Vector3(0.0, 180.0, 0.0)
	root_n.add_child(title)


func _build_ship_stair_mockup(pos: Vector3) -> void:
	## Real Mars Hab 56.2 deg ship ladder-stair mockup (10 steps, rise 0.22 m, run 0.147 m)
	var root_n := Node3D.new()
	root_n.name = "MarsHab56DegStairMockup"
	root_n.position = pos
	root_n.rotation_degrees = Vector3(0.0, 28.0, 0.0)
	add_child(root_n)

	var steps := 10
	var rise := 0.22
	var run := 0.147  # atan(0.22 / 0.147) = 56.25 deg
	var width := 0.86
	for i in range(steps):
		_add_box(
			root_n,
			Vector3(width, 0.035, 0.21),
			Vector3(0.0, (i + 1) * rise - 0.018, i * run),
			Color(0.32, 0.36, 0.41),
			0.62
		)
	# Twin angled stringers & safety rails
	var total_h := steps * rise
	var total_d := steps * run
	var diag := sqrt(total_h * total_h + total_d * total_d)
	var angle_rad := atan2(total_h, total_d)
	for sx in [-width * 0.52, width * 0.52]:
		var rail := _add_box(root_n, Vector3(0.04, 0.06, diag), Vector3(sx, total_h * 0.5, total_d * 0.5), Color(0.25, 0.29, 0.34), 0.55)
		rail.rotation.x = -angle_rad
		var handrail := _add_box(root_n, Vector3(0.032, 0.032, diag), Vector3(sx, total_h * 0.5 + 0.88, total_d * 0.5), Color(0.86, 0.62, 0.18), 0.35)
		handrail.rotation.x = -angle_rad
		for frac in [0.05, 0.50, 0.95]:
			_add_box(root_n, Vector3(0.026, 0.88, 0.026), Vector3(sx, total_h * frac + 0.44, total_d * frac), Color(0.32, 0.36, 0.42), 0.55)
	var lbl := Label3D.new()
	lbl.text = "MARS HAB 56.2° SHIP STAIR"
	lbl.font_size = 24
	lbl.pixel_size = 0.0024
	lbl.modulate = Color(0.92, 0.72, 0.28)
	lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lbl.position = Vector3(0.0, total_h + 0.45, total_d * 0.5)
	root_n.add_child(lbl)


func _build_doorframe_mockup(pos: Vector3) -> void:
	## Mars Hab sliding bulkhead doorframe (0.95 m clear width x 2.08 m clear height)
	var root_n := Node3D.new()
	root_n.name = "SlidingDoorframeMockup"
	root_n.position = pos
	root_n.rotation_degrees = Vector3(0.0, -24.0, 0.0)
	add_child(root_n)

	var jamb_col := Color(0.30, 0.35, 0.42)
	_add_box(root_n, Vector3(0.14, 2.22, 0.16), Vector3(-0.545, 1.11, 0.0), jamb_col, 0.58)
	_add_box(root_n, Vector3(0.14, 2.22, 0.16), Vector3(0.545, 1.11, 0.0), jamb_col, 0.58)
	_add_box(root_n, Vector3(1.23, 0.16, 0.16), Vector3(0.0, 2.16, 0.0), jamb_col, 0.58)
	# Half-open sliding door leaf silhouette
	_add_box(root_n, Vector3(0.45, 2.06, 0.05), Vector3(0.32, 1.03, 0.0), Color(0.22, 0.42, 0.54), 0.45)
	var lbl := Label3D.new()
	lbl.text = "HAB DOORFRAME (0.95×2.08 m)"
	lbl.font_size = 22
	lbl.pixel_size = 0.0024
	lbl.modulate = Color(0.45, 0.82, 0.96)
	lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lbl.position = Vector3(0.0, 2.42, 0.0)
	root_n.add_child(lbl)


func _build_lab_bench_mockup(pos: Vector3) -> void:
	## Hydroponic NFT / Prep Lab Bench Silhouette (0.88 m work surface + 1.85 m LED bar)
	var root_n := Node3D.new()
	root_n.name = "NftLabBenchMockup"
	root_n.position = pos
	root_n.rotation_degrees = Vector3(0.0, -52.0, 0.0)
	add_child(root_n)

	_add_box(root_n, Vector3(1.85, 0.06, 0.78), Vector3(0.0, 0.88, 0.0), Color(0.46, 0.50, 0.54), 0.55)
	for lx in [-0.85, 0.85]:
		for lz in [-0.34, 0.34]:
			_add_box(root_n, Vector3(0.05, 0.86, 0.05), Vector3(lx, 0.43, lz), Color(0.28, 0.31, 0.36), 0.6)
	_add_box(root_n, Vector3(0.05, 1.02, 0.05), Vector3(-0.85, 1.38, 0.34), Color(0.28, 0.31, 0.36), 0.6)
	_add_box(root_n, Vector3(0.05, 1.02, 0.05), Vector3(0.85, 1.38, 0.34), Color(0.28, 0.31, 0.36), 0.6)
	_add_box(root_n, Vector3(1.78, 0.05, 0.24), Vector3(0.0, 1.86, 0.0), Color(0.75, 0.88, 0.96), 0.3, true)
	var lbl := Label3D.new()
	lbl.text = "NFT BENCH (0.88 m DECK)"
	lbl.font_size = 22
	lbl.pixel_size = 0.0024
	lbl.modulate = Color(0.55, 0.92, 0.65)
	lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lbl.position = Vector3(0.0, 2.08, 0.0)
	root_n.add_child(lbl)


func _add_box(parent_n: Node3D, sz: Vector3, pos: Vector3, col: Color, rough: float, emissive: bool = false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.position = pos
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness = rough
	if emissive:
		mat.emission_enabled = true
		mat.emission = col
		mat.emission_energy_multiplier = 0.45
	mi.material_override = mat
	parent_n.add_child(mi)
	return mi


# ---------------------------------------------------------------------------
# Camera & Review Actors
# ---------------------------------------------------------------------------
func _build_player_camera() -> void:
	_cam_pivot = Node3D.new()
	_cam_pivot.name = "ReviewerCameraPivot"
	_cam_pivot.position = Vector3(0.0, PLAYER_EYE_HEIGHT_M, -3.55)
	add_child(_cam_pivot)

	_cam = Camera3D.new()
	_cam.name = "ReviewerCamera"
	_cam.fov = 52.0
	_cam.near = 0.05
	_cam.far = 80.0
	_cam_pivot.add_child(_cam)
	_cam.current = true
	_yaw = PI  # Facing +Z toward the origin rigs (which face -Z toward the camera!)
	_pitch = -0.14
	_apply_camera_angles()


func _apply_camera_angles() -> void:
	if _cam_pivot != null:
		_cam_pivot.rotation = Vector3(0.0, _yaw, 0.0)
	if _cam != null:
		_cam.rotation = Vector3(_pitch, 0.0, 0.0)


func _update_camera_movement(delta: float) -> void:
	if _cam_pivot == null:
		return
	var dir := Vector3.ZERO
	var fwd := -_cam_pivot.global_transform.basis.z
	var right := _cam_pivot.global_transform.basis.x
	if Input.is_key_pressed(KEY_W):
		dir += fwd
	if Input.is_key_pressed(KEY_S):
		dir -= fwd
	if Input.is_key_pressed(KEY_D):
		dir += right
	if Input.is_key_pressed(KEY_A):
		dir -= right
	if Input.is_key_pressed(KEY_E):
		dir += Vector3.UP
	if Input.is_key_pressed(KEY_Q):
		dir -= Vector3.UP
	if dir.length_squared() > 0.0001:
		var spd := 4.4 if Input.is_key_pressed(KEY_SHIFT) else 2.2
		_cam_pivot.position += dir.normalized() * spd * delta
		_cam_pivot.position.y = clampf(_cam_pivot.position.y, 0.25, 4.5)


func _spawn_review_actors() -> void:
	_actor_pivot = Node3D.new()
	_actor_pivot.name = "ReviewActorsPivot"
	add_child(_actor_pivot)

	var skel_ps := ResourceLoader.load("res://scenes/npc/skeleton_review_rig.tscn") as PackedScene
	if skel_ps != null:
		_skel_rig = skel_ps.instantiate() as Node3D
		_skel_rig.name = "UnskinnedSkeleton"
		_actor_pivot.add_child(_skel_rig)

	var harlan_ps := ResourceLoader.load("res://scenes/npc/harlan_reeves_rig.tscn") as PackedScene
	if harlan_ps != null:
		_harlan_rig = harlan_ps.instantiate() as Node3D
		_harlan_rig.name = "SkinnedHarlan"
		_actor_pivot.add_child(_harlan_rig)

	if _skel_rig != null and _skel_rig.has_method("get_available_states"):
		_clips = _skel_rig.call("get_available_states")
	elif _harlan_rig != null and _harlan_rig.has_method("get_available_states"):
		_clips = _harlan_rig.call("get_available_states")


func _apply_view_mode(mode: int) -> void:
	_view_mode = mode % 3
	if _skel_rig != null:
		_skel_rig.visible = (_view_mode != VIEW_SKINNED_ONLY)
		_skel_rig.position = Vector3(-0.62, 0.0, 0.0) if _view_mode == VIEW_SIDE_BY_SIDE else Vector3.ZERO
	if _harlan_rig != null:
		_harlan_rig.visible = (_view_mode != VIEW_SKELETON_ONLY)
		_harlan_rig.position = Vector3(0.62, 0.0, 0.0) if _view_mode == VIEW_SIDE_BY_SIDE else Vector3.ZERO
	if _btn_view != null:
		var labels := ["[V] View: Side-by-Side", "[V] View: Skeleton Only", "[V] View: Skinned Harlan"]
		_btn_view.text = labels[_view_mode]


func _select_clip_by_name(clip_name: String) -> void:
	for i in range(_clips.size()):
		if _clips[i] == clip_name:
			_select_clip(i)
			return
	if _clips.size() > 0:
		_select_clip(0)


func _select_clip(idx: int) -> void:
	if idx < 0 or idx >= _clips.size():
		return
	_active_clip_idx = idx
	var cname := _clips[idx]
	if _amble_active and cname not in ["walk", "walk_start"]:
		_set_amble_mode(false)
	for rig in [_skel_rig, _harlan_rig]:
		if rig != null and rig.has_method("play_state"):
			rig.call("play_state", cname, 0.16)
	for bi in range(_clip_buttons.size()):
		_clip_buttons[bi].modulate = Color(0.55, 0.96, 1.0) if bi == idx else Color(0.90, 0.92, 0.95)


func _toggle_pause() -> void:
	_paused = not _paused
	for rig in [_skel_rig, _harlan_rig]:
		if rig != null and rig.has_method("set_paused"):
			rig.call("set_paused", _paused)
	if _btn_pause != null:
		_btn_pause.text = "[Space] Play" if _paused else "[Space] Pause"


func _step_speed(dir: int) -> void:
	_speed_idx = clampi(_speed_idx + dir, 0, SPEEDS.size() - 1)
	var spd: float = SPEEDS[_speed_idx]
	for rig in [_skel_rig, _harlan_rig]:
		if rig != null and rig.has_method("set_playback_speed"):
			rig.call("set_playback_speed", spd)
	if _btn_speed != null:
		_btn_speed.text = "[ / ] Speed: %.2gx" % spd


func _toggle_look_at() -> void:
	_look_at_enabled = not _look_at_enabled
	for rig in [_skel_rig, _harlan_rig]:
		if rig != null:
			rig.set("enable_look_at", _look_at_enabled)
	if _btn_look != null:
		_btn_look.text = "[L] Look-At: ON" if _look_at_enabled else "[L] Look-At: OFF"


func _toggle_amble_mode() -> void:
	_set_amble_mode(not _amble_active)


func _set_amble_mode(enabled: bool) -> void:
	_amble_active = enabled
	if _btn_amble != null:
		_btn_amble.text = "[M] Live Amble Loop: ON" if enabled else "[M] Live Amble Loop: OFF"
	if enabled:
		_amble_started_walk = false
		_amble_phase = 0.0
		for rig in [_skel_rig, _harlan_rig]:
			if rig != null and rig.has_method("play_state"):
				rig.call("play_state", "walk_start" if "walk_start" in _clips else "walk", 0.15)
	else:
		if _actor_pivot != null:
			_actor_pivot.position = Vector3.ZERO
			_actor_pivot.rotation = Vector3.ZERO
		_select_clip_by_name("idle_standing")


func _update_amble_loop(delta: float) -> void:
	if not _amble_active or _paused or _actor_pivot == null:
		return
	var spd_mult: float = SPEEDS[_speed_idx]
	# Figure-8 station loop on the calibrated review floor at real 0.98 m/s amble speed
	var rx := 2.2
	var rz := 1.4
	var dxdp := rx * cos(_amble_phase)
	var dzdp := 2.0 * rz * cos(2.0 * _amble_phase)
	var path_speed := maxf(sqrt(dxdp * dxdp + dzdp * dzdp), 0.1)
	_amble_phase += (AMBLE_SPEED_MPS * spd_mult * delta) / path_speed
	var next_pos := Vector3(rx * sin(_amble_phase), 0.0, rz * sin(2.0 * _amble_phase) - 0.8)
	var move_vec := next_pos - _actor_pivot.position
	move_vec.y = 0.0
	if move_vec.length_squared() > 0.00001:
		var target_yaw := atan2(-move_vec.x, -move_vec.z)
		_actor_pivot.rotation.y = lerp_angle(_actor_pivot.rotation.y, target_yaw, clampf(delta * 6.5, 0.0, 1.0))
	_actor_pivot.position = next_pos


func _cycle_view_mode() -> void:
	_apply_view_mode((_view_mode + 1) % 3)


func _set_mouse_captured(cap: bool) -> void:
	_mouse_captured = cap
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if cap else Input.MOUSE_MODE_VISIBLE


# ---------------------------------------------------------------------------
# Clean Review HUD
# ---------------------------------------------------------------------------
func _build_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.name = "SkeletonReviewHUD"
	add_child(_hud_layer)

	var panel := PanelContainer.new()
	panel.position = Vector2(14, 14)
	panel.custom_minimum_size = Vector2(310, 0)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.09, 0.12, 0.84)
	sb.border_color = Color(0.24, 0.54, 0.72, 0.75)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(6)
	sb.set_content_margin_all(10)
	panel.add_theme_stylebox_override("panel", sb)
	_hud_layer.add_child(panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	panel.add_child(vb)

	var title := Label.new()
	title.text = "SKELETON & MOCAP REVIEWER (Pipeline B)"
	title.add_theme_font_size_override("font_size", 14)
	title.modulate = Color(0.55, 0.90, 1.0)
	vb.add_child(title)

	var help := Label.new()
	help.text = "WASD+Q/E Move · Tab/Alt MouseLook · 1-9 Clips · Esc Quit"
	help.add_theme_font_size_override("font_size", 11)
	help.modulate = Color(0.76, 0.82, 0.88)
	vb.add_child(help)

	_lbl_status = Label.new()
	_lbl_status.add_theme_font_size_override("font_size", 12)
	vb.add_child(_lbl_status)

	# Timeline scrubber
	_lbl_time = Label.new()
	_lbl_time.add_theme_font_size_override("font_size", 11)
	_lbl_time.modulate = Color(0.84, 0.90, 0.94)
	vb.add_child(_lbl_time)

	_scrub_slider = HSlider.new()
	_scrub_slider.min_value = 0.0
	_scrub_slider.max_value = 1.0
	_scrub_slider.step = 0.002
	_scrub_slider.drag_started.connect(func(): _dragging_scrub = true)
	_scrub_slider.drag_ended.connect(func(_changed: bool): _dragging_scrub = false)
	_scrub_slider.value_changed.connect(_on_scrub_changed)
	vb.add_child(_scrub_slider)

	# Transport & toggle buttons
	var row1 := HBoxContainer.new()
	row1.add_theme_constant_override("separation", 6)
	vb.add_child(row1)
	_btn_pause = Button.new()
	_btn_pause.text = "[Space] Pause"
	_btn_pause.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_btn_pause.pressed.connect(_toggle_pause)
	row1.add_child(_btn_pause)

	_btn_speed = Button.new()
	_btn_speed.text = "[ / ] Speed: 1x"
	_btn_speed.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_btn_speed.pressed.connect(func(): _step_speed(1 if _speed_idx < SPEEDS.size() - 1 else -4))
	row1.add_child(_btn_speed)

	_btn_look = Button.new()
	_btn_look.text = "[L] Look-At: ON"
	_btn_look.pressed.connect(_toggle_look_at)
	vb.add_child(_btn_look)

	_btn_amble = Button.new()
	_btn_amble.text = "[M] Live Amble Loop: OFF"
	_btn_amble.pressed.connect(_toggle_amble_mode)
	vb.add_child(_btn_amble)

	_btn_view = Button.new()
	_btn_view.text = "[V] View: Side-by-Side"
	_btn_view.pressed.connect(_cycle_view_mode)
	vb.add_child(_btn_view)

	var sep := HSeparator.new()
	vb.add_child(sep)

	var clips_hdr := Label.new()
	clips_hdr.text = "Shared AnimationLibrary Clips (%d):" % _clips.size()
	clips_hdr.add_theme_font_size_override("font_size", 12)
	clips_hdr.modulate = Color(0.95, 0.85, 0.45)
	vb.add_child(clips_hdr)

	_clip_buttons.clear()
	for i in range(_clips.size()):
		var btn := Button.new()
		var key_prefix := "[%d] " % (i + 1) if i < 9 else ""
		btn.text = key_prefix + _clips[i]
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var cap_i := i
		btn.pressed.connect(func(): _select_clip(cap_i))
		vb.add_child(btn)
		_clip_buttons.append(btn)


func _on_scrub_changed(val: float) -> void:
	if not _dragging_scrub:
		return
	for rig in [_skel_rig, _harlan_rig]:
		if rig != null and rig.has_method("seek_normalized"):
			rig.call("seek_normalized", val)


func _refresh_hud_live() -> void:
	if _skel_rig == null or _lbl_status == null:
		return
	var cur_state := String(_skel_rig.call("get_current_state"))
	var dur := float(_skel_rig.call("get_current_duration"))
	var frac := float(_skel_rig.call("get_current_time_normalized"))
	var look_deg: Vector2 = _skel_rig.call("get_look_at_angles_deg")
	_lbl_status.text = "Clip: %s  |  Gaze: yaw %.1f° pitch %.1f°" % [cur_state, look_deg.x, look_deg.y]
	_lbl_time.text = "Time: %.2fs / %.2fs  (%.0f%%)" % [frac * dur, dur, frac * 100.0]
	if _scrub_slider != null and not _dragging_scrub:
		_scrub_slider.set_value_no_signal(frac)
