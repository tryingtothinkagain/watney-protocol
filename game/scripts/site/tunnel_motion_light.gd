extends Node3D
## Switchless motion-activated lighting controller for underground inter-hab tunnels.
## Starts OFF; ignites immediately the instant a player/NPC CharacterBody3D crosses past
## the tunnel doorframe (staying strictly OFF in the basement spine), ramps snappily to full
## brightness, stays ON while occupied, and fades OFF smoothly after EMPTY_OFF_DELAY.
## Disables physics processing whenever steadily dark/empty or steadily lit/occupied (zero idle CPU).

signal state_changed(is_lit: bool, level: float)

const EMPTY_OFF_DELAY := 5.5
const FADE_ON_SECONDS := 0.20
const INITIAL_IGNITION_LEVEL := 0.15
const FADE_OFF_SECONDS := 0.55

var _trigger_x0: float = 0.0
var _trigger_x1: float = 0.0
var _fixtures: Array[Dictionary] = []
var _ambient_probe: ReflectionProbe = null
var _max_ambient_energy: float = 0.24

var _occupants: Array[Node3D] = []
var _target_on: bool = false
var _level: float = 0.0
var _empty_timer: float = 0.0


func setup(
	trigger_x0: float,
	trigger_x1: float,
	y_min: float,
	y_max: float,
	half_width_z: float,
	fixtures: Array,
	ambient_probe: ReflectionProbe = null,
	max_ambient_energy: float = 0.24
) -> void:
	_trigger_x0 = minf(trigger_x0, trigger_x1)
	_trigger_x1 = maxf(trigger_x0, trigger_x1)
	_ambient_probe = ambient_probe
	_max_ambient_energy = max_ambient_energy
	_fixtures.clear()

	for fx in fixtures:
		if not (fx is Dictionary):
			continue
		var light: Light3D = fx.get("light", null) as Light3D
		var base_energy: float = light.light_energy if light != null else 0.0
		var diff_entries: Array[Dictionary] = []
		for mi in fx.get("diffusers", []):
			if mi is MeshInstance3D and (mi as MeshInstance3D).material_override is StandardMaterial3D:
				var mat := (mi as MeshInstance3D).material_override as StandardMaterial3D
				diff_entries.append({
					"mat": mat,
					"base_emission": mat.emission_energy_multiplier,
				})
		_fixtures.append({
			"light": light,
			"base_energy": base_energy,
			"diffusers": diff_entries,
		})

	var area := Area3D.new()
	area.name = "MotionTrigger"
	area.collision_layer = 0
	area.collision_mask = 15 # catches WalkPlayer (layer 2) and any NPC CharacterBody3D (layers 1..4)
	area.monitoring = true
	area.monitorable = false
	area.position = Vector3((_trigger_x0 + _trigger_x1) * 0.5, (y_min + y_max) * 0.5, 0.0)
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(maxf(0.2, _trigger_x1 - _trigger_x0), maxf(0.5, y_max - y_min), maxf(0.5, half_width_z * 2.0))
	cs.shape = box
	area.add_child(cs)
	area.body_entered.connect(_on_body_entered)
	area.body_exited.connect(_on_body_exited)
	add_child(area)

	# Default tunnel lights strictly OFF at startup
	_target_on = false
	_level = 0.0
	_empty_timer = 0.0
	_apply_level()
	set_physics_process(false)


func is_lit() -> bool:
	return _level > 0.001


func get_level() -> float:
	return _level


func get_occupant_count() -> int:
	_prune_occupants()
	return _occupants.size()


func get_trigger_x_range() -> Vector2:
	return Vector2(_trigger_x0, _trigger_x1)


func _on_body_entered(body: Node3D) -> void:
	if not (body is CharacterBody3D):
		return
	_prune_occupants()
	if not _occupants.has(body):
		_occupants.append(body)
	_empty_timer = 0.0
	_target_on = true
	if _level < INITIAL_IGNITION_LEVEL:
		_level = INITIAL_IGNITION_LEVEL
		_apply_level()
		state_changed.emit(_level > 0.001, _level)
	set_physics_process(true)


func _on_body_exited(body: Node3D) -> void:
	if not (body is CharacterBody3D):
		return
	_occupants.erase(body)
	_prune_occupants()
	if _occupants.is_empty() and (_target_on or _level > 0.001):
		_empty_timer = EMPTY_OFF_DELAY
		set_physics_process(true)


func _prune_occupants() -> void:
	for i in range(_occupants.size() - 1, -1, -1):
		if not is_instance_valid(_occupants[i]):
			_occupants.remove_at(i)


func _physics_process(delta: float) -> void:
	_prune_occupants()
	if _occupants.is_empty():
		if _target_on:
			_empty_timer = maxf(0.0, _empty_timer - delta)
			if _empty_timer <= 0.0:
				_target_on = false
	else:
		_empty_timer = 0.0
		_target_on = true

	var target := 1.0 if _target_on else 0.0
	var prev_level := _level
	if _level < target:
		_level = minf(target, _level + delta / maxf(0.05, FADE_ON_SECONDS))
	elif _level > target:
		_level = maxf(target, _level - delta / maxf(0.05, FADE_OFF_SECONDS))

	if _level != prev_level:
		_apply_level()
		state_changed.emit(_level > 0.001, _level)

	# Zero idle CPU: sleep when fully dark & empty, or fully lit & still occupied
	var steady := is_equal_approx(_level, target)
	var countdown_active := _occupants.is_empty() and _target_on and _empty_timer > 0.0
	if steady and not countdown_active:
		set_physics_process(false)


func _apply_level() -> void:
	var on := _level > 0.001
	for fx: Dictionary in _fixtures:
		var light: Light3D = fx["light"] as Light3D
		if light != null:
			light.visible = on
			light.light_energy = float(fx["base_energy"]) * _level
		for d: Dictionary in fx["diffusers"]:
			var mat: StandardMaterial3D = d["mat"] as StandardMaterial3D
			if mat != null:
				mat.emission_enabled = on
				mat.emission_energy_multiplier = float(d["base_emission"]) * _level
	if _ambient_probe != null:
		_ambient_probe.ambient_color_energy = _max_ambient_energy * _level
