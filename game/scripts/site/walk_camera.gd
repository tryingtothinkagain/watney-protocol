extends CharacterBody3D
## First-person walk review & agronomy lab camera.
## WASD · mouse · Q/E or ←/→ turn · Shift sprint · C crouch · Space jump · Click/F interact · Esc
## Tab lab controls · B build mode · T +24h bunk skip · F1 living · F2 basement · F3 stair top · F6 Player Lab · F11 fullscreen

@export var walk_speed: float = 4.2
@export var sprint_mult: float = 1.65
@export var crouch_mult: float = 0.55
@export var look_sens: float = 0.0024
@export var turn_speed: float = 2.2
@export var jump_velocity: float = 3.2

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
var _hydro_mgr: Node = null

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
	_build_interact_hud()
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
		_prompt_box.visible = false
	else:
		_captured = true
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _is_modal_open() -> bool:
	return _hydro_mgr != null and _hydro_mgr.has_method("is_modal_open") and bool(_hydro_mgr.call("is_modal_open"))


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

	_prompt_box = PanelContainer.new()
	_prompt_box.anchor_left = 0.5
	_prompt_box.anchor_top = 0.5
	_prompt_box.anchor_right = 0.5
	_prompt_box.anchor_bottom = 0.5
	_prompt_box.offset_left = -260
	_prompt_box.offset_top = 18
	_prompt_box.offset_right = 260
	_prompt_box.offset_bottom = 50
	_prompt_box.visible = false
	_prompt_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_prompt_box)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_font_size_override("font_size", 14)
	_prompt_box.add_child(_prompt_label)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if _is_modal_open():
			if event.keycode == KEY_ESCAPE or event.keycode == KEY_TAB:
				var h: Object = _hydro_mgr.get("hud")
				if h != null and h.has_method("close_modal"):
					h.call("close_modal")
				return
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
		if _prompt_label != null and _hovered_target.has_method("get_prompt"):
			_prompt_label.text = _hovered_target.call("get_prompt")


func _update_interact_hover() -> void:
	if _is_modal_open() or (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))):
		_hovered_target = null
		_prompt_box.visible = false
		_reticle.color = Color(0.40, 0.95, 0.65, 0.85) if (_hydro_mgr != null and bool(_hydro_mgr.get("build_mode"))) else Color(1.0, 1.0, 1.0, 0.35)
		return

	var space := get_world_3d().direct_space_state
	var origin := _camera.global_position
	var forward := -_camera.global_transform.basis.z
	var q := PhysicsRayQueryParameters3D.create(origin, origin + forward * INTERACT_RANGE, 2)
	var hit := space.intersect_ray(q)
	var found: Object = null
	if not hit.is_empty():
		var col: Object = hit.get("collider", null)
		if col != null and (col.has_method("interact") or col.has_method("toggle")):
			found = col
	_hovered_target = found
	if _hovered_target != null:
		_reticle.color = Color(0.55, 1.0, 0.65, 0.95)
		_prompt_label.text = _hovered_target.call("get_prompt")
		_prompt_box.visible = true
	else:
		_reticle.color = Color(1.0, 1.0, 1.0, 0.45)
		_prompt_box.visible = false


func _physics_process(delta: float) -> void:
	if _is_modal_open():
		velocity = Vector3.ZERO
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

	var grav: float = float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	if not is_on_floor():
		velocity.y -= grav * delta
	else:
		if Input.is_key_pressed(KEY_SPACE):
			velocity.y = jump_velocity
		elif velocity.y < 0.0:
			velocity.y = 0.0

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

	var speed := walk_speed
	if _crouching:
		speed *= crouch_mult
	elif Input.is_key_pressed(KEY_SHIFT):
		speed *= sprint_mult

	velocity.x = wish.x * speed
	velocity.z = wish.z * speed
	move_and_slide()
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
