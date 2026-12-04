extends CharacterBody3D
## First-person walk review camera.
## WASD · mouse · Shift sprint · C crouch · Space jump · Esc
## F1 living · F2 basement (hides living cutaway)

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

const STAND_HEIGHT := 1.7
const CROUCH_HEIGHT := 1.15
const CAM_STAND_Y := 1.55
const CAM_CROUCH_Y := 1.05
const SPAWN_LIVING := Vector3(0.0, 0.4, 2.8)
const SPAWN_BASEMENT := Vector3(0.0, -2.5, 0.2)
const SPAWN_STAIR_TOP := Vector3(-1.55, 0.45, 1.35)

func _ready() -> void:
	_camera.current = true
	# Stair climb: snap + allow steep ship's-stair ramp contact
	floor_snap_length = 0.35
	floor_max_angle = deg_to_rad(70.0)
	floor_constant_speed = true
	floor_block_on_wall = true
	safe_margin = 0.01
	_spawn_living()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	print("WalkCamera ready at ", global_position)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				_captured = not _captured
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _captured else Input.MOUSE_MODE_VISIBLE
			KEY_F1, KEY_R:
				_spawn_living()
			KEY_F2:
				_spawn_basement()
			KEY_F3:
				_spawn_stair_top()
			KEY_F4:
				for n in get_tree().get_nodes_in_group("review_roof"):
					n.visible = not n.visible
			KEY_C:
				_crouching = not _crouching
				_apply_crouch()
	elif event is InputEventMouseMotion and _captured:
		_yaw -= event.relative.x * look_sens
		_pitch = clampf(_pitch - event.relative.y * look_sens, -1.35, 1.35)
		_pivot.rotation = Vector3(_pitch, _yaw, 0.0)

func _physics_process(delta: float) -> void:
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
		n.visible = false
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
	_yaw = -PI * 0.5 # face down the stair (+X, east)
	_pitch = 0.0
	_pivot.rotation = Vector3(0.0, _yaw, 0.0)
	_crouching = false
	_apply_crouch()
	print("WalkCamera stair-top spawn ", global_position)
