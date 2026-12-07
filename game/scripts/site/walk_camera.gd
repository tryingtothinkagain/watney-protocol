extends CharacterBody3D
## First-person walk review & agronomy lab camera.
## WASD · mouse · Q/E or ←/→ turn · Shift sprint · C crouch · Space jump · Click/F interact · Esc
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
const BASE_LOOK_SENS := 0.0012
const DEFAULT_SENS_SCALE := 0.75
const MIN_SENS_SCALE := 0.05
const MAX_SENS_SCALE := 2.00

@onready var _pivot: Node3D = $Pivot
@onready var _camera: Camera3D = $Pivot/Camera3D
@onready var _collision: CollisionShape3D = $CollisionShape3D

var _yaw: float = 0.0
var _pitch: float = 0.0
var _captured: bool = true
var _crouching: bool = false
var _hovered_target: Object = null
var _reticle: ColorRect = null
var _prompt_label: Label = null
var _prompt_box: PanelContainer = null
var _hover_glow_mat: StandardMaterial3D = null
var _glow_target: Object = null
var _glow_meshes: Array[MeshInstance3D] = []
var _hydro_mgr: Node = null

var _sens_scale: float = DEFAULT_SENS_SCALE
var _settings_open: bool = false
var _settings_panel: PanelContainer = null
var _sens_slider: HSlider = null
var _sens_value_label: Label = null
var _toast_box: PanelContainer = null
var _toast_label: Label = null
var _toast_timer: float = 0.0

const STAND_HEIGHT := 1.7
const CROUCH_HEIGHT := 1.15
const CAM_STAND_Y := 1.55
const CAM_CROUCH_Y := 1.05
const SPAWN_LIVING := Vector3(0.0, 0.4, 2.8)
const SPAWN_BASEMENT := Vector3(0.0, -2.5, 0.2)
const SPAWN_STAIR_TOP := Vector3(-1.55, 0.45, 1.35)
const SPAWN_PLAYER_LAB := Vector3(8.36, -2.55, -1.65)
const INTERACT_RANGE := 3.6


func _ready() -> void:
	_camera.current = true
	floor_snap_length = 0.35
	floor_max_angle = deg_to_rad(70.0)
	floor_constant_speed = true
	floor_block_on_wall = true
	safe_margin = 0.01
	_load_settings()
	_build_interact_hud()
	_build_settings_ui()
	_spawn_player_lab()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	call_deferred("_bind_hydro_manager")
	print("WalkCamera ready in H2 Player Lab at ", global_position)


func _bind_hydro_manager() -> void:
	_hydro_mgr = get_parent().get_node_or_null("HydroLabManager")
	if _hydro_mgr != null and _hydro_mgr.get("hud") != null:
		var h: Object = _hydro_mgr.get("hud")
		if h.has_signal("modal_changed"):
			h.connect("modal_changed", _on_hydro_modal_changed)


func _on_hydro_modal_changed(is_open: bool) -> void:
	if is_open:
		_captured = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_clear_hover_glow()
		if _prompt_box != null:
			_prompt_box.visible = false
	else:
		_captured = true
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _is_modal_open() -> bool:
	var hydro_open := _hydro_mgr != null and _hydro_mgr.has_method("is_modal_open") and bool(_hydro_mgr.call("is_modal_open"))
	return hydro_open or _settings_open


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		_sens_scale = clampf(float(cfg.get_value("controls", "mouse_sensitivity", DEFAULT_SENS_SCALE)), MIN_SENS_SCALE, MAX_SENS_SCALE)
	else:
		_sens_scale = DEFAULT_SENS_SCALE
	look_sens = BASE_LOOK_SENS * _sens_scale


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)
	cfg.set_value("controls", "mouse_sensitivity", snappedf(_sens_scale, 0.01))
	cfg.save(SETTINGS_PATH)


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
	else:
		var hydro_open := _hydro_mgr != null and _hydro_mgr.has_method("is_modal_open") and bool(_hydro_mgr.call("is_modal_open"))
		if not hydro_open:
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
	_settings_panel.offset_left = -220
	_settings_panel.offset_top = -125
	_settings_panel.offset_right = 220
	_settings_panel.offset_bottom = 125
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
	vbox.add_theme_constant_override("separation", 12)
	_settings_panel.add_child(vbox)

	var title_row := HBoxContainer.new()
	vbox.add_child(title_row)
	var title := Label.new()
	title.text = "CONTROLS & CAMERA SETTINGS"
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
	_sens_slider.custom_minimum_size = Vector2(360, 24)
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
	hint.text = "Quick hotkeys anytime: [ slower  ·  ] faster  ·  Saved automatically"
	hint.add_theme_font_size_override("font_size", 12)
	hint.add_theme_color_override("font_color", Color(0.72, 0.74, 0.78))
	vbox.add_child(hint)


func _process(delta: float) -> void:
	if _toast_timer > 0.0 and _toast_box != null:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_box.visible = false
		elif _toast_timer < 0.55:
			_toast_box.modulate.a = clampf(_toast_timer / 0.55, 0.0, 1.0)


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

	# Subtle translucent cyan-white ghost overlay material for hovered clickable meshes
	_hover_glow_mat = StandardMaterial3D.new()
	_hover_glow_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_hover_glow_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_hover_glow_mat.albedo_color = Color(0.76, 0.95, 1.0, 0.16)
	_hover_glow_mat.emission_enabled = true
	_hover_glow_mat.emission = Color(0.55, 0.90, 1.0)
	_hover_glow_mat.emission_energy_multiplier = 0.55
	_hover_glow_mat.cull_mode = BaseMaterial3D.CULL_BACK
	_hover_glow_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if _settings_open:
			if event.keycode == KEY_ESCAPE or event.keycode == KEY_O:
				set_settings_open(false)
				return
			return
		if _is_modal_open():
			var h: Object = _hydro_mgr.get("hud")
			if event.keycode == KEY_ESCAPE or event.keycode == KEY_TAB:
				if h != null and h.has_method("close_modal"):
					h.call("close_modal")
				return
			if event.keycode == KEY_B and h != null and h.has_method("is_build_catalog_open") and bool(h.call("is_build_catalog_open")):
				h.call("close_modal")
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

		if _hydro_mgr != null and _hydro_mgr.has_method("handle_build_key"):
			if bool(_hydro_mgr.call("handle_build_key", event.keycode)):
				return

		match event.keycode:
			KEY_ESCAPE:
				_captured = not _captured
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _captured else Input.MOUSE_MODE_VISIBLE
			KEY_F1:
				_spawn_living()
			KEY_F2:
				_spawn_basement()
			KEY_F3:
				_spawn_stair_top()
			KEY_F6:
				_spawn_player_lab()
			KEY_F4:
				for n in get_tree().get_nodes_in_group("review_roof"):
					n.visible = not n.visible
			KEY_F5:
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
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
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
		if _hydro_mgr != null and bool(_hydro_mgr.get("build_mode")):
			_hydro_mgr.call("try_build_action")
			return
		_try_interact()
	elif event is InputEventMouseMotion and _captured and not _is_modal_open():
		_yaw -= event.relative.x * look_sens
		_pitch = clampf(_pitch - event.relative.y * look_sens, -1.35, 1.35)
		_pivot.rotation = Vector3(_pitch, _yaw, 0.0)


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
		for xi in [0.0, 1.0]:
			for yi in [0.0, 1.0]:
				for zi in [0.0, 1.0]:
					var corner := xf * (aabb.position + Vector3(aabb.size.x * xi, aabb.size.y * yi, aabb.size.z * zi))
					min_p = min_p.min(corner)
					max_p = max_p.max(corner)
					has_bounds = true
	if has_bounds:
		return Vector3((min_p.x + max_p.x) * 0.5, max_p.y + 0.08, (min_p.z + max_p.z) * 0.5)
	if target is Node3D and (target as Node3D).is_inside_tree():
		return (target as Node3D).global_position + Vector3(0.0, 0.22, 0.0)
	return fallback_pos + Vector3(0.0, 0.16, 0.0)


func _update_interact_hover() -> void:
	if _is_modal_open() or (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))):
		_hovered_target = null
		_clear_hover_glow()
		if _prompt_box != null:
			_prompt_box.visible = false
		_reticle.color = Color(0.40, 0.95, 0.65, 0.85) if (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))) else Color(1.0, 1.0, 1.0, 0.35)
		return

	var space := get_world_3d().direct_space_state
	var origin := _camera.global_position
	var forward := -_camera.global_transform.basis.z
	var q := PhysicsRayQueryParameters3D.create(origin, origin + forward * INTERACT_RANGE, 2)
	var hit := space.intersect_ray(q)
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
		_reticle.color = Color(0.55, 1.0, 0.65, 0.95)
		# Light switches get the faint ghost glow ONLY — NO floating name tag!
		if _is_light_switch(_hovered_target):
			_prompt_box.visible = false
			return
		var raw_name := String(_hovered_target.call("get_prompt")) if _hovered_target.has_method("get_prompt") else ""
		var clean_name := _clean_hover_name(raw_name)
		if clean_name == "":
			_prompt_box.visible = false
			return
		_prompt_label.text = clean_name
		var world_top := _compute_hover_world_top(_hovered_target, hit_pos)
		if _camera.is_position_behind(world_top):
			_prompt_box.visible = false
			return
		var screen_pt := _camera.unproject_position(world_top)
		var vp_sz := get_viewport().get_visible_rect().size
		_prompt_box.reset_size()
		var box_sz := _prompt_box.get_combined_minimum_size()
		var margin := 16.0
		var px := clampf(screen_pt.x - box_sz.x * 0.5, margin, maxf(margin, vp_sz.x - box_sz.x - margin))
		var py := clampf(screen_pt.y - box_sz.y - 8.0, margin, maxf(margin, vp_sz.y - box_sz.y - margin))
		_prompt_box.position = Vector2(px, py)
		_prompt_box.visible = true
	else:
		_reticle.color = Color(1.0, 1.0, 1.0, 0.45)
		_prompt_box.visible = false


func compute_horizontal_velocity(current: Vector2, wish_dir: Vector2, target_speed: float, on_floor: bool, delta: float) -> Vector2:
	if wish_dir == Vector2.ZERO or target_speed <= 0.0:
		var decel := ground_decel if on_floor else air_decel
		return current.move_toward(Vector2.ZERO, decel * delta)

	var wish_unit := wish_dir.normalized()
	var target := wish_unit * target_speed
	if not on_floor:
		return current.move_toward(target, air_accel * delta)

	var rate := ground_accel
	var cur_speed_sq := current.length_squared()
	if cur_speed_sq > 0.0001:
		var cur_speed := sqrt(cur_speed_sq)
		var align := (current / cur_speed).dot(wish_unit)
		if align < 0.99:
			var turn_t := clampf(1.0 - align, 0.0, 1.0)
			rate = lerpf(ground_accel, ground_turn_accel, turn_t)
			if cur_speed > target_speed:
				rate = maxf(rate, ground_decel)
		elif cur_speed > target_speed:
			rate = ground_decel

	return current.move_toward(target, rate * delta)


func step_locked_movement(delta: float) -> void:
	var grav: float = float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	if not is_on_floor():
		velocity.y -= grav * delta
	elif velocity.y < 0.0:
		velocity.y = 0.0
	velocity.x = 0.0
	velocity.z = 0.0
	if not is_on_floor():
		move_and_slide()


func step_movement(wish: Vector3, sprinting: bool, jumping: bool, delta: float) -> void:
	var grav: float = float(ProjectSettings.get_setting("physics/3d/default_gravity"))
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


func _physics_process(delta: float) -> void:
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

	step_movement(wish, Input.is_key_pressed(KEY_SHIFT), Input.is_key_pressed(KEY_SPACE), delta)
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
