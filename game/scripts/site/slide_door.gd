extends Node3D
## Proximity slide door — opens when the walk camera or a crew NPC is near, closes after leave.
## Also supports explicit privacy lock (e.g. shower stall) and programmatic open requests.

signal body_triggered(body: Node3D)
signal opened
signal closed

@export var open_offset: Vector3 = Vector3(1.0, 0.0, 0.0)
@export var open_seconds: float = 0.35
@export var close_delay: float = 0.45

const PLAYER_LAYER_MASK := 2
const NPC_LAYER_MASK := 4

var _panel: Node3D
var _closed_pos: Vector3
var _open_pos: Vector3
var _near_bodies: Array[Node3D] = []
var _open_t: float = 0.0
var _leave_timer: float = 0.0
var _want_open: bool = false
var _privacy_locked: bool = false
var _forced_open: bool = false
var _manual_control: bool = false
var _manual_npc_open: bool = false
var _was_open_emitted: bool = false
var _was_closed_emitted: bool = true

func setup(panel: Node3D, open_dir: Vector3, travel: float, trigger_size: Vector3 = Vector3.ZERO) -> void:
	_panel = panel
	_closed_pos = panel.position
	_open_pos = _closed_pos + open_dir.normalized() * travel
	if not is_in_group("slide_door"):
		add_to_group("slide_door")
	# Trigger volume slightly larger than the doorway
	var area := Area3D.new()
	area.collision_layer = 0
	area.collision_mask = PLAYER_LAYER_MASK | NPC_LAYER_MASK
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

func _is_trigger_body(body: Node3D) -> bool:
	return body is CharacterBody3D or body.is_in_group("crew_npc")

func _prune_near_bodies() -> void:
	for i in range(_near_bodies.size() - 1, -1, -1):
		if not is_instance_valid(_near_bodies[i]):
			_near_bodies.remove_at(i)

func _on_enter(body: Node3D) -> void:
	if not _is_trigger_body(body):
		return
	_prune_near_bodies()
	if not _near_bodies.has(body):
		_near_bodies.append(body)
	body_triggered.emit(body)
	if _privacy_locked or _manual_control:
		return
	if _manual_npc_open and body.is_in_group("crew_npc"):
		return
	_want_open = true
	_leave_timer = 0.0
	set_process(true)

func _on_exit(body: Node3D) -> void:
	if not _is_trigger_body(body):
		return
	_near_bodies.erase(body)
	_prune_near_bodies()
	if _manual_control:
		return
	var has_auto_body := _has_auto_trigger_body()
	if not has_auto_body and not _forced_open and not _privacy_locked:
		_leave_timer = close_delay
		set_process(true)

func _has_auto_trigger_body() -> bool:
	for b in _near_bodies:
		if not is_instance_valid(b):
			continue
		if _manual_npc_open and b.is_in_group("crew_npc"):
			continue
		return true
	return false

func set_manual_npc_open(enabled: bool) -> void:
	_manual_npc_open = enabled
	set_process(true)

func is_manual_npc_open() -> bool:
	return _manual_npc_open

func set_manual_control(enabled: bool) -> void:
	_manual_control = enabled
	if not _manual_control:
		set_process(true)

func set_open_fraction_direct(frac: float) -> void:
	var clamped := clampf(frac, 0.0, 1.0)
	_open_t = clamped
	if _panel != null:
		_panel.position = _closed_pos.lerp(_open_pos, _open_t)
	if _open_t >= 0.99 and not _was_open_emitted:
		_was_open_emitted = true
		_was_closed_emitted = false
		opened.emit()
	elif _open_t <= 0.01 and not _was_closed_emitted:
		_was_closed_emitted = true
		_was_open_emitted = false
		closed.emit()

func set_privacy_closed(is_closed_lock: bool) -> void:
	_manual_control = false
	_privacy_locked = is_closed_lock
	if _privacy_locked:
		_forced_open = false
		_want_open = false
		_leave_timer = 0.0
	else:
		_prune_near_bodies()
		if _forced_open or _has_auto_trigger_body():
			_want_open = true
			_leave_timer = 0.0
	set_process(true)

func request_open(hold: bool = true) -> void:
	_manual_control = false
	_privacy_locked = false
	_forced_open = hold
	_want_open = true
	_leave_timer = 0.0
	set_process(true)

func release_open() -> void:
	_manual_control = false
	_forced_open = false
	_prune_near_bodies()
	if not _privacy_locked and not _has_auto_trigger_body():
		_leave_timer = close_delay
		set_process(true)

func reset_door() -> void:
	_manual_control = false
	_privacy_locked = false
	_forced_open = false
	_prune_near_bodies()
	_want_open = _has_auto_trigger_body()
	_leave_timer = 0.0
	set_process(true)

func is_open(threshold: float = 0.85) -> bool:
	return _open_t >= threshold

func is_closed(threshold: float = 0.08) -> bool:
	return _open_t <= threshold

func get_open_fraction() -> float:
	return _open_t

func is_privacy_locked() -> bool:
	return _privacy_locked

func get_near_body_count() -> int:
	_prune_near_bodies()
	return _near_bodies.size()

func _process(delta: float) -> void:
	if _panel == null or _manual_control:
		set_process(false)
		return
	_prune_near_bodies()
	if _privacy_locked:
		_want_open = false
		_leave_timer = 0.0
	elif _forced_open or _has_auto_trigger_body():
		_want_open = true
		_leave_timer = 0.0
	elif _leave_timer > 0.0:
		_leave_timer -= delta
		if _leave_timer <= 0.0:
			_want_open = false
	var target := 1.0 if _want_open else 0.0
	var prev_t := _open_t
	var step := delta / maxf(open_seconds, 0.05)
	if _open_t < target:
		_open_t = minf(_open_t + step, target)
	elif _open_t > target:
		_open_t = maxf(_open_t - step, target)
	if _open_t != prev_t:
		_panel.position = _closed_pos.lerp(_open_pos, _open_t)
		if _open_t >= 0.99 and not _was_open_emitted:
			_was_open_emitted = true
			_was_closed_emitted = false
			opened.emit()
		elif _open_t <= 0.01 and not _was_closed_emitted:
			_was_closed_emitted = true
			_was_open_emitted = false
			closed.emit()
	elif _leave_timer <= 0.0 and is_equal_approx(_open_t, target):
		set_process(false)
