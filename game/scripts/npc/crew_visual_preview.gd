extends Node3D
## Standalone inspection studio for CrewVisualRig (Dr. Tessa Lindholm).
## Interactive controls:
##   1-7 : Switch states (idle, sleep, wake_groggy, walk_groggy, walk, shower, brush_teeth)
##   O   : Cycle outfits (sleepwear -> duty_jumpsuit -> shower_wrap -> shower)
##   Drag LMB : Orbit camera | Mouse Wheel : Zoom | R : Reset camera
##
## CLI capture flags (pass after `--` to godot):
##   --capture-preview=<abs_path.png>   Captures the hero front/3-quarter showcase image and quits.
##   --capture-audit=<abs_dir>          Captures multi-outfit & multi-pose verification PNGs and quits.

const CrewVisualRigScene := preload("res://scenes/npc/crew_visual_rig.tscn")

const STATES := [
	"idle",
	"sleep",
	"wake_groggy",
	"walk_groggy",
	"walk",
	"shower",
	"brush_teeth",
]

const OUTFITS := [
	"sleepwear",
	"duty_jumpsuit",
	"shower_wrap",
	"shower",
]

var _rig: Node3D = null
var _cam_pivot: Node3D = null
var _camera: Camera3D = null
var _hud: CanvasLayer = null
var _info_label: Label = null
var _bed_prop: Node3D = null

var _yaw_deg: float = -24.0
var _pitch_deg: float = -6.0
var _dist: float = 2.35
var _target_y: float = 0.96
var _dragging: bool = false
var _outfit_idx: int = 0


func _ready() -> void:
	_setup_environment()
	_setup_studio_floor_and_gauge()
	_setup_camera()
	_spawn_rig()
	_build_hud()
	_update_camera()
	_refresh_info()

	# Handle automated CLI screenshot verification if requested
	var args := OS.get_cmdline_user_args()
	for arg in args:
		if arg.begins_with("--capture-preview="):
			var out_path := arg.substr("--capture-preview=".length())
			call_deferred("_run_capture_preview", out_path)
			return
		elif arg.begins_with("--capture-audit="):
			var out_dir := arg.substr("--capture-audit=".length())
			call_deferred("_run_capture_audit", out_dir)
			return


func _setup_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.11, 0.125, 0.145)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.76, 0.80, 0.86)
	env.ambient_light_energy = 0.48
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.96
	env.ssao_enabled = true
	env.ssao_radius = 0.35
	env.ssao_intensity = 0.8

	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	# Warm Mars-hab residential key light (front-right-above, balanced so skin tones stay rich)
	var key := DirectionalLight3D.new()
	key.name = "KeyLight"
	key.light_color = Color(1.0, 0.94, 0.87)
	key.light_energy = 1.25
	key.shadow_enabled = true
	key.shadow_bias = 0.015
	key.directional_shadow_max_distance = 12.0
	key.look_at_from_position(Vector3(2.4, 3.2, -2.5), Vector3(0.0, 1.0, 0.0), Vector3.UP)
	add_child(key)

	# Cool fill light from front-left (softening facial shadows like hab corridor bounce)
	var fill := OmniLight3D.new()
	fill.name = "FillLight"
	fill.light_color = Color(0.78, 0.87, 1.0)
	fill.light_energy = 0.65
	fill.omni_range = 8.0
	fill.position = Vector3(-2.4, 1.7, -2.0)
	add_child(fill)

	# Subtle warm rim light from behind-left for hair & shoulder silhouette separation
	var rim := OmniLight3D.new()
	rim.name = "RimLight"
	rim.light_color = Color(1.0, 0.88, 0.76)
	rim.light_energy = 1.15
	rim.omni_range = 7.0
	rim.position = Vector3(-1.3, 2.2, 2.2)
	add_child(rim)


func _setup_studio_floor_and_gauge() -> void:
	# Clean studio floor disk
	var floor_mesh := CylinderMesh.new()
	floor_mesh.top_radius = 4.5
	floor_mesh.bottom_radius = 4.5
	floor_mesh.height = 0.04
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.24, 0.255, 0.275)
	floor_mat.roughness = 0.78
	var floor_mi := MeshInstance3D.new()
	floor_mi.name = "StudioFloor"
	floor_mi.mesh = floor_mesh
	floor_mi.material_override = floor_mat
	floor_mi.position = Vector3(0.0, -0.02, 0.0)
	add_child(floor_mi)

	# Subtle 1.68 m / 1.56 m height gauge post behind character (+Z)
	var post_mat := StandardMaterial3D.new()
	post_mat.albedo_color = Color(0.38, 0.42, 0.46)
	post_mat.roughness = 0.5
	var post := MeshInstance3D.new()
	var pm := BoxMesh.new()
	pm.size = Vector3(0.025, 1.80, 0.025)
	post.mesh = pm
	post.material_override = post_mat
	post.position = Vector3(0.62, 0.90, 0.45)
	add_child(post)

	for h_val in [1.568, 1.68]:
		var tick := MeshInstance3D.new()
		var tm := BoxMesh.new()
		tm.size = Vector3(0.18, 0.008, 0.012)
		tick.mesh = tm
		var tmat := StandardMaterial3D.new()
		tmat.albedo_color = Color(0.75, 0.82, 0.88) if h_val > 1.6 else Color(0.86, 0.68, 0.40)
		tick.material_override = tmat
		tick.position = Vector3(0.54, h_val, 0.45)
		add_child(tick)

	# Simple mattress reference platform shown only during sleep/wake_groggy
	_bed_prop = Node3D.new()
	_bed_prop.name = "MattressRef"
	_bed_prop.visible = false
	add_child(_bed_prop)

	var mat_box := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.92, 0.16, 2.02)
	mat_box.mesh = bm
	var m_mat := StandardMaterial3D.new()
	m_mat.albedo_color = Color(0.68, 0.66, 0.62)
	m_mat.roughness = 0.92
	mat_box.material_override = m_mat
	mat_box.position = Vector3(0.0, -0.08, 0.0)
	_bed_prop.add_child(mat_box)

	var pillow := MeshInstance3D.new()
	var plm := BoxMesh.new()
	plm.size = Vector3(0.56, 0.09, 0.36)
	pillow.mesh = plm
	var p_mat := StandardMaterial3D.new()
	p_mat.albedo_color = Color(0.82, 0.80, 0.76)
	p_mat.roughness = 0.94
	pillow.material_override = p_mat
	pillow.position = Vector3(0.0, 0.025, 0.76)  # +Z North pillow end!
	_bed_prop.add_child(pillow)


func _setup_camera() -> void:
	_cam_pivot = Node3D.new()
	_cam_pivot.name = "CameraPivot"
	add_child(_cam_pivot)

	_camera = Camera3D.new()
	_camera.name = "PreviewCamera"
	_camera.fov = 36.0
	_camera.near = 0.05
	_camera.far = 50.0
	_cam_pivot.add_child(_camera)


func _spawn_rig() -> void:
	_rig = CrewVisualRigScene.instantiate()
	_rig.name = "TessaRig"
	add_child(_rig)
	_rig.call("set_outfit", OUTFITS[_outfit_idx])
	_rig.call("play_state", "idle", 0.0)


func _build_hud() -> void:
	_hud = CanvasLayer.new()
	_hud.name = "PreviewHUD"
	add_child(_hud)

	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	_hud.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	panel.add_child(vbox)

	var title := Label.new()
	title.text = "Watney Protocol — Dr. Tessa Lindholm (1.68 m)"
	vbox.add_child(title)

	_info_label = Label.new()
	vbox.add_child(_info_label)

	var state_row := HBoxContainer.new()
	vbox.add_child(state_row)
	for i in range(STATES.size()):
		var st: String = STATES[i]
		var btn := Button.new()
		btn.text = "%d:%s" % [i + 1, st]
		btn.pressed.connect(func() -> void: _select_state(st))
		state_row.add_child(btn)

	var outfit_row := HBoxContainer.new()
	vbox.add_child(outfit_row)
	for oi in range(OUTFITS.size()):
		var oid: String = OUTFITS[oi]
		var btn := Button.new()
		btn.text = oid
		btn.pressed.connect(func() -> void: _select_outfit(oi))
		outfit_row.add_child(btn)


func _select_state(st: String) -> void:
	if _rig == null:
		return
	_rig.call("play_state", st, 0.25)
	var on_bed := (st == "sleep")
	if _bed_prop != null:
		_bed_prop.visible = on_bed
	if on_bed:
		_rig.transform = _rig.call("get_bed_pose_offset")
		_target_y = 0.24
	else:
		_rig.transform = Transform3D.IDENTITY
		_target_y = 0.96
	_update_camera()
	_refresh_info()


func _select_outfit(idx: int) -> void:
	_outfit_idx = posmod(idx, OUTFITS.size())
	if _rig != null:
		_rig.call("set_outfit", OUTFITS[_outfit_idx])
	_refresh_info()


func _refresh_info() -> void:
	if _info_label == null or _rig == null:
		return
	var stats: Dictionary = _rig.call("get_mesh_stats")
	var st: String = _rig.call("get_current_state")
	var of: String = _rig.call("get_current_outfit")
	var eh: float = _rig.call("get_eye_height")
	_info_label.text = "State: %s | Outfit: %s | EyeH: %.3fm | Active: %d tris, %d draws, %d bones" % [
		st, of, eh,
		int(stats.get("active_tris", 0)),
		int(stats.get("active_draw_calls", 0)),
		int(stats.get("bone_count", 0)),
	]


func _update_camera() -> void:
	if _cam_pivot == null or _camera == null:
		return
	# Character faces -Z, so camera looking from -Z toward origin sees her FRONT!
	var yaw := deg_to_rad(_yaw_deg)
	var pitch := deg_to_rad(_pitch_deg)
	var horiz := cos(pitch) * _dist
	var cam_pos := Vector3(
		sin(yaw) * horiz,
		_target_y - sin(pitch) * _dist,
		-cos(yaw) * horiz
	)
	_camera.look_at_from_position(cam_pos, Vector3(0.0, _target_y, 0.0), Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_dist = clampf(_dist - 0.18, 0.65, 5.0)
			_update_camera()
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_dist = clampf(_dist + 0.18, 0.65, 5.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		_yaw_deg -= mm.relative.x * 0.45
		_pitch_deg = clampf(_pitch_deg - mm.relative.y * 0.35, -65.0, 35.0)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		var ke := event as InputEventKey
		if ke.keycode >= KEY_1 and ke.keycode <= KEY_7:
			var idx := int(ke.keycode - KEY_1)
			if idx < STATES.size():
				_select_state(STATES[idx])
		elif ke.keycode == KEY_O:
			_select_outfit(_outfit_idx + 1)
		elif ke.keycode == KEY_R:
			_yaw_deg = -24.0
			_pitch_deg = -6.0
			_dist = 2.35
			_target_y = 0.96
			_update_camera()


# ---------------------------------------------------------------------------
# Automated Screenshot Verification Helpers (CLI)
# ---------------------------------------------------------------------------
func _wait_frames(count: int) -> void:
	for _i in range(count):
		await get_tree().process_frame


func _save_viewport(path: String) -> void:
	var dir := path.get_base_dir()
	if not dir.is_empty():
		DirAccess.make_dir_recursive_absolute(dir)
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(path)
	print("Saved screenshot: %s (err=%d, %dx%d)" % [path, err, img.get_width(), img.get_height()])


func _run_capture_preview(out_path: String) -> void:
	if _hud != null:
		_hud.visible = false
	# Clean full-body front/3-quarter showcase (head to toe, warm Mars-hab lighting)
	_rig.call("set_outfit", "sleepwear")
	_rig.call("play_state", "idle", 0.0)
	var ap := _rig.get("_anim_player") as AnimationPlayer
	if ap != null:
		ap.seek(0.25, true)
		ap.pause()
	_rig.transform = Transform3D.IDENTITY
	_yaw_deg = -22.0
	_pitch_deg = -3.0
	_dist = 2.82
	_target_y = 0.86
	_update_camera()
	await _wait_frames(8)
	_save_viewport(out_path)
	get_tree().quit(0)


func _run_capture_audit(out_dir: String) -> void:
	if _hud != null:
		_hud.visible = false

	var shots := [
		# [filename, outfit, state, seek_t, yaw, pitch, dist, target_y, on_bed]
		["01_sleepwear_3q.png", "sleepwear", "idle", 0.2, -22.0, -4.0, 2.55, 0.90, false],
		["02_face_closeup.png", "sleepwear", "idle", 0.2, -16.0, -2.0, 0.85, 1.54, false],
		["03_duty_jumpsuit.png", "duty_jumpsuit", "idle", 0.2, -24.0, -4.0, 2.55, 0.90, false],
		["04_shower_wrap.png", "shower_wrap", "idle", 0.2, -24.0, -4.0, 2.55, 0.90, false],
		["05_sleep_bed.png", "sleepwear", "sleep", 0.5, -52.0, -34.0, 2.35, 0.14, true],
		["06_wake_rub.png", "sleepwear", "wake_groggy", 2.75, -28.0, -10.0, 2.05, 0.80, false],
		["07_brush_teeth.png", "shower_wrap", "brush_teeth", 0.4, -30.0, -4.0, 1.65, 1.28, false],
		["08_walk_stride.png", "duty_jumpsuit", "walk", 0.15, -58.0, -6.0, 2.65, 0.90, false],
		["09_shower_wash.png", "shower_wrap", "shower", 0.25, -28.0, -4.0, 2.25, 1.05, false],
	]

	var ap := _rig.get("_anim_player") as AnimationPlayer
	for s in shots:
		var fname: String = s[0]
		var outfit: String = s[1]
		var st: String = s[2]
		var seek_t: float = s[3]
		_rig.call("set_outfit", outfit)
		_rig.call("play_state", st, 0.0)
		var on_bed: bool = s[8]
		if _bed_prop != null:
			_bed_prop.visible = on_bed
		_rig.transform = _rig.call("get_bed_pose_offset") if on_bed else Transform3D.IDENTITY
		if ap != null:
			ap.seek(seek_t, true)
			ap.pause()
		_yaw_deg = s[4]
		_pitch_deg = s[5]
		_dist = s[6]
		_target_y = s[7]
		_update_camera()
		await _wait_frames(5)
		_save_viewport(out_dir.path_join(fname))

	# Print exact stats for all 3 outfits
	for oid in OUTFITS:
		_rig.call("set_outfit", oid)
		await _wait_frames(2)
		var stats: Dictionary = _rig.call("get_mesh_stats")
		print("OUTFIT_STATS %s: %s" % [oid, JSON.stringify(stats)])

	get_tree().quit(0)
