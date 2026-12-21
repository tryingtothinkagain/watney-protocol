extends Node3D
## Proximity slide door — opens when the walk camera is near, closes after leave.

signal openness_changed(open_t: float)

@export var open_offset: Vector3 = Vector3(1.0, 0.0, 0.0)
@export var open_seconds: float = 0.35
@export var close_delay: float = 0.45

var _panel: Node3D
var _closed_pos: Vector3
var _open_pos: Vector3
var _bodies_near: int = 0
var _npc_near_open: bool = false
var _open_t: float = 0.0
var _leave_timer: float = 0.0
var _want_open: bool = false

func setup(panel: Node3D, open_dir: Vector3, travel: float, trigger_size: Vector3 = Vector3.ZERO) -> void:
	_panel = panel
	_closed_pos = panel.position
	_open_pos = _closed_pos + open_dir.normalized() * travel
	if not is_in_group("slide_doors"):
		add_to_group("slide_doors")
	# Trigger volume slightly larger than the doorway
	var area := Area3D.new()
	area.collision_layer = 0
	area.collision_mask = 2 # WalkPlayer is on layer 2
	area.monitoring = true
	area.monitorable = false
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	if trigger_size != Vector3.ZERO:
		box.size = trigger_size
	else:
		box.size = Vector3(maxf(travel * 1.4, 1.6), 2.5, maxf(travel * 1.4, 1.6))
	shape.shape = box
	area.add_child(shape)
	area.body_entered.connect(_on_enter)
	area.body_exited.connect(_on_exit)
	add_child(area)
	set_process(false)

func _on_enter(body: Node3D) -> void:
	if body is CharacterBody3D:
		_bodies_near += 1
		_want_open = true
		_leave_timer = 0.0
		set_process(true)

func _on_exit(body: Node3D) -> void:
	if body is CharacterBody3D:
		_bodies_near = maxi(_bodies_near - 1, 0)
		if _bodies_near == 0 and not _npc_near_open:
			_leave_timer = close_delay
			set_process(true)

func set_npc_proximity_open(open: bool) -> void:
	if _npc_near_open == open:
		return
	_npc_near_open = open
	if open:
		_want_open = true
		_leave_timer = 0.0
		set_process(true)
	elif _bodies_near == 0:
		_leave_timer = close_delay
		set_process(true)

func is_npc_proximity_open() -> bool:
	return _npc_near_open

func get_door_world_center() -> Vector3:
	if _panel != null and is_instance_valid(_panel):
		var parent_3d := _panel.get_parent() as Node3D
		if parent_3d != null and parent_3d.is_inside_tree():
			return parent_3d.to_global(_closed_pos)
	return global_position

func get_openness() -> float:
	return _open_t

func set_openness(t: float) -> void:
	var clamped := clampf(t, 0.0, 1.0)
	_want_open = clamped > 0.5
	_leave_timer = 0.0
	if not is_equal_approx(_open_t, clamped):
		_open_t = clamped
		if _panel != null:
			_panel.position = _closed_pos.lerp(_open_pos, _open_t)
		openness_changed.emit(_open_t)

func _process(delta: float) -> void:
	if _panel == null:
		set_process(false)
		return
	if _bodies_near == 0 and not _npc_near_open and _leave_timer > 0.0:
		_leave_timer -= delta
		if _leave_timer <= 0.0:
			_want_open = false
	var target := 1.0 if (_want_open or _bodies_near > 0 or _npc_near_open) else 0.0
	var prev_t := _open_t
	var step := delta / maxf(open_seconds, 0.05)
	if _open_t < target:
		_open_t = minf(_open_t + step, target)
	elif _open_t > target:
		_open_t = maxf(_open_t - step, target)
	if _open_t != prev_t:
		_panel.position = _closed_pos.lerp(_open_pos, _open_t)
		openness_changed.emit(_open_t)
	elif _leave_timer <= 0.0 and is_equal_approx(_open_t, target):
		set_process(false)
