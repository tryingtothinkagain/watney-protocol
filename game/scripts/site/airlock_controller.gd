extends Node3D
## Functional pressurized EVA airlock controller with strict dual-hatch interlock,
## smooth motorized sliding pressure hatches, live kPa pressure cycle, and dynamic status lighting.

signal openness_changed()
signal depressurize_blocked(reason: String)

const AirlockButtonScript := preload("res://scripts/site/airlock_button.gd")

enum State {
	HAB_PRESSURE,
	DEPRESSURIZING,
	MARS_AMBIENT,
	PRESSURIZING,
}

const HAB_KPA := 101.3
const MARS_KPA := 0.6
const DOOR_SECONDS := 0.72
const CYCLE_SECONDS := 1.85
const AUTO_CLOSE_SECONDS := 6.0

const CHAMBER_HALF_W := 1.72
const CHAMBER_Z_MIN := 5.75
const CHAMBER_Z_MAX := 8.45
const CHAMBER_Y_MIN := -0.10
const CHAMBER_Y_MAX := 2.50
const PLSS_DOCK_POS := Vector3(-1.55, 1.25, 7.00)
const PLSS_DOCK_HIT_SIZE := Vector3(0.42, 1.50, 1.60)
const INTERLOCK_BLOCK_MSG := "INTERLOCK BLOCKED — Don xEMU Suit at PLSS Dock [G] before depressurizing!"

var state: int = State.HAB_PRESSURE
var pressure_kpa: float = HAB_KPA

var _inner_door: Node3D = null
var _inner_closed_pos: Vector3 = Vector3.ZERO
var _inner_open_pos: Vector3 = Vector3.ZERO
var _inner_t: float = 0.0
var _inner_target: float = 0.0

var _outer_door: Node3D = null
var _outer_closed_pos: Vector3 = Vector3.ZERO
var _outer_open_pos: Vector3 = Vector3.ZERO
var _outer_t: float = 0.0
var _outer_target: float = 0.0

var _chamber_light: OmniLight3D = null
var _chamber_tube_mat: StandardMaterial3D = null
var _inner_led_mat: StandardMaterial3D = null
var _outer_led_mat: StandardMaterial3D = null
var _chamber_readout: Label3D = null
var _hab_readout: Label3D = null
var _mars_readout: Label3D = null
var _pulse_time: float = 0.0
var _pending_open_after_cycle: bool = false
var _auto_close_timer: float = 0.0

const COL_HAB_LIGHT := Color(0.95, 0.98, 1.0)
const COL_CYCLE_LIGHT := Color(1.0, 0.58, 0.16)
const COL_MARS_LIGHT := Color(0.76, 0.88, 1.0)

const LED_GREEN := Color(0.28, 0.95, 0.52)
const LED_AMBER := Color(1.0, 0.65, 0.16)
const LED_RED := Color(0.92, 0.24, 0.18)

func _ready() -> void:
	if not is_in_group("eva_airlock_controllers"):
		add_to_group("eva_airlock_controllers")

func setup(
	inner_door: Node3D,
	inner_travel: Vector3,
	outer_door: Node3D,
	outer_travel: Vector3,
	chamber_light: OmniLight3D,
	chamber_tube_mat: StandardMaterial3D,
	inner_led_mat: StandardMaterial3D,
	outer_led_mat: StandardMaterial3D,
	chamber_readout: Label3D,
	hab_readout: Label3D,
	mars_readout: Label3D
) -> void:
	if not is_in_group("eva_airlock_controllers"):
		add_to_group("eva_airlock_controllers")
	_inner_door = inner_door
	_inner_closed_pos = inner_door.position
	_inner_open_pos = _inner_closed_pos + inner_travel
	_outer_door = outer_door
	_outer_closed_pos = outer_door.position
	_outer_open_pos = _outer_closed_pos + outer_travel
	_chamber_light = chamber_light
	_chamber_tube_mat = chamber_tube_mat
	_inner_led_mat = inner_led_mat
	_outer_led_mat = outer_led_mat
	_chamber_readout = chamber_readout
	_hab_readout = hab_readout
	_mars_readout = mars_readout
	_ensure_plss_dock_button()
	_refresh_visuals()
	set_physics_process(false)

func _ensure_plss_dock_button() -> void:
	if get_node_or_null("AirlockBtn_plss_dock") != null:
		return
	var btn := AirlockButtonScript.new()
	btn.name = "AirlockBtn_plss_dock"
	btn.position = PLSS_DOCK_POS
	add_child(btn)
	btn.call("setup", self, "plss_dock")
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = PLSS_DOCK_HIT_SIZE
	cs.shape = box
	btn.add_child(cs)

func get_hab_id() -> String:
	var cur: Node = get_parent()
	while cur != null:
		var nm := String(cur.name)
		if nm in ["H1", "H2_PLAYER", "H3", "H4", "H5", "H6"]:
			return nm
		cur = cur.get_parent()
	return "UNKNOWN"

func is_point_inside_chamber(world_pos: Vector3) -> bool:
	if not is_inside_tree() or not is_visible_in_tree():
		return false
	var lp := to_local(world_pos)
	return (
		absf(lp.x) <= CHAMBER_HALF_W
		and lp.z >= CHAMBER_Z_MIN
		and lp.z <= CHAMBER_Z_MAX
		and lp.y >= CHAMBER_Y_MIN
		and lp.y <= CHAMBER_Y_MAX
	)

func _find_eva_suit_controller() -> Node:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null:
		return null
	return tree.get_first_node_in_group("eva_suit_controller")

func _find_walk_player() -> Node3D:
	var eva := _find_eva_suit_controller()
	if eva != null and eva.get_parent() is Node3D:
		return eva.get_parent() as Node3D
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null or tree.root == null:
		return null
	return tree.root.find_child("WalkPlayer", true, false) as Node3D

func _is_unsuited_player_inside_chamber() -> bool:
	var eva := _find_eva_suit_controller()
	if eva == null or not is_instance_valid(eva):
		return false
	if "enabled" in eva and not bool(eva.get("enabled")):
		return false
	if "suit_donned" in eva and bool(eva.get("suit_donned")):
		return false
	var player := _find_walk_player()
	if player == null or not is_instance_valid(player):
		return false
	return is_point_inside_chamber(player.global_position)

func _resolve_martian_economy() -> Object:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null or tree.root == null:
		return null
	for grp in tree.get_nodes_in_group("martian_economy"):
		if grp != null and is_instance_valid(grp) and not grp.is_queued_for_deletion():
			return grp
	var econ_node := tree.root.find_child("MartianEconomy", true, false)
	if econ_node != null and is_instance_valid(econ_node) and not econ_node.is_queued_for_deletion():
		return econ_node
	var hydro_mgr := tree.root.find_child("HydroLabManager", true, false)
	if hydro_mgr != null and "sim" in hydro_mgr:
		var sim_v: Variant = hydro_mgr.get("sim")
		if sim_v is Object and "economy" in (sim_v as Object):
			var econ_v: Variant = (sim_v as Object).get("economy")
			if econ_v is Object:
				return econ_v as Object
	return null

func _notify_economy_airlock_cycle_gas_loss() -> void:
	var econ := _resolve_martian_economy()
	if econ != null and econ.has_method("record_airlock_cycle_gas_loss"):
		econ.call("record_airlock_cycle_gas_loss", get_hab_id())

func get_inner_openness() -> float:
	return _inner_t

func get_outer_openness() -> float:
	return _outer_t

func get_chamber_light() -> OmniLight3D:
	return _chamber_light

func reset_inactivity_timer() -> void:
	if (state == State.HAB_PRESSURE and _inner_target > 0.5) or (state == State.MARS_AMBIENT and _outer_target > 0.5):
		_auto_close_timer = AUTO_CLOSE_SECONDS
		set_physics_process(true)

func trigger_action(action: String) -> void:
	if action == "plss_dock":
		var eva := _find_eva_suit_controller()
		if eva != null and eva.has_method("toggle_suit_at_airlock"):
			eva.call("toggle_suit_at_airlock")
		return
	# Ignore new commands while actively venting/filling pressure
	if state == State.DEPRESSURIZING or state == State.PRESSURIZING:
		return
	match action:
		"hab_side":
			if state == State.HAB_PRESSURE:
				_inner_target = 0.0 if _inner_target > 0.5 else 1.0
				_outer_target = 0.0
			else:
				_start_pressurize(true)
		"mars_side":
			if state == State.MARS_AMBIENT:
				_outer_target = 0.0 if _outer_target > 0.5 else 1.0
				_inner_target = 0.0
			else:
				if _is_unsuited_player_inside_chamber():
					_handle_interlock_block()
					return
				_start_depressurize(true)
		"to_eva":
			if state == State.HAB_PRESSURE:
				if _is_unsuited_player_inside_chamber():
					_handle_interlock_block()
					return
				_start_depressurize(true)
			elif state == State.MARS_AMBIENT:
				_outer_target = 0.0 if _outer_target > 0.5 else 1.0
				_inner_target = 0.0
		"to_hab":
			if state == State.MARS_AMBIENT:
				_start_pressurize(true)
			elif state == State.HAB_PRESSURE:
				_inner_target = 0.0 if _inner_target > 0.5 else 1.0
				_outer_target = 0.0
		"keep_open":
			reset_inactivity_timer()
			return
	if (state == State.HAB_PRESSURE and _inner_target > 0.5) or (state == State.MARS_AMBIENT and _outer_target > 0.5):
		_auto_close_timer = AUTO_CLOSE_SECONDS
	else:
		_auto_close_timer = 0.0
	set_physics_process(true)
	_refresh_visuals()

func _handle_interlock_block() -> void:
	depressurize_blocked.emit(INTERLOCK_BLOCK_MSG)
	var eva := _find_eva_suit_controller()
	if eva != null and eva.has_method("notify_interlock_blocked"):
		eva.call("notify_interlock_blocked", get_hab_id())

func get_prompt_for(action: String) -> String:
	if action == "plss_dock":
		if state != State.HAB_PRESSURE:
			return "xEMU PLSS Suit Dock Locked — Pressurize Airlock First"
		var eva := _find_eva_suit_controller()
		if eva != null and "suit_donned" in eva and bool(eva.get("suit_donned")):
			return "[Click / F / G] Doff xEMU EVA Suit & Refill PLSS"
		return "[Click / F / G] Don xEMU EVA Suit & Refill PLSS"
	if state == State.DEPRESSURIZING:
		return "DEPRESSURIZING AIRLOCK (%.1f kPa)..." % pressure_kpa
	if state == State.PRESSURIZING:
		return "PRESSURIZING AIRLOCK (%.1f kPa)..." % pressure_kpa
	match action:
		"hab_side":
			if state == State.HAB_PRESSURE:
				return "[Click / F] %s Inner Airlock Hatch" % ("Close" if _inner_target > 0.5 else "Open")
			return "[Click / F] Pressurize Airlock & Open Inner Hatch"
		"mars_side":
			if state == State.MARS_AMBIENT:
				return "[Click / F] %s Exterior Mars Hatch" % ("Close" if _outer_target > 0.5 else "Open")
			return "[Click / F] Depressurize Airlock & Open Exterior Hatch"
		"to_eva":
			if state == State.HAB_PRESSURE:
				if _is_unsuited_player_inside_chamber():
					return "[INTERLOCK] Don xEMU Suit at PLSS Dock [G] before depressurizing"
				return "[Click / F] Cycle to MARS EVA (Depressurize & Open Outer Hatch)"
			return "[Click / F] %s Exterior Mars Hatch" % ("Close" if _outer_target > 0.5 else "Open")
		"to_hab":
			if state == State.MARS_AMBIENT:
				return "[Click / F] Cycle to HAB (Pressurize & Open Inner Hatch)"
			return "[Click / F] %s Inner Hab Hatch" % ("Close" if _inner_target > 0.5 else "Open")
	return "[Click / F] Airlock Control"

func _start_depressurize(open_outer_after: bool) -> void:
	state = State.DEPRESSURIZING
	_inner_target = 0.0
	_outer_target = 0.0
	_auto_close_timer = 0.0
	_pending_open_after_cycle = open_outer_after
	_pulse_time = 0.0
	_notify_economy_airlock_cycle_gas_loss()

func _start_pressurize(open_inner_after: bool) -> void:
	state = State.PRESSURIZING
	_inner_target = 0.0
	_outer_target = 0.0
	_auto_close_timer = 0.0
	_pending_open_after_cycle = open_inner_after
	_pulse_time = 0.0

func _physics_process(delta: float) -> void:
	var moved := false
	var step := delta / maxf(DOOR_SECONDS, 0.1)
	var prev_inner_t := _inner_t
	var prev_outer_t := _outer_t

	if not is_equal_approx(_inner_t, _inner_target):
		_inner_t = move_toward(_inner_t, _inner_target, step)
		if _inner_door != null:
			_inner_door.position = _inner_closed_pos.lerp(_inner_open_pos, _smooth(_inner_t))
		moved = true

	if not is_equal_approx(_outer_t, _outer_target):
		_outer_t = move_toward(_outer_t, _outer_target, step)
		if _outer_door != null:
			_outer_door.position = _outer_closed_pos.lerp(_outer_open_pos, _smooth(_outer_t))
		moved = true

	if not is_equal_approx(_inner_t, prev_inner_t) or not is_equal_approx(_outer_t, prev_outer_t):
		openness_changed.emit()

	var cycling := false
	if state == State.DEPRESSURIZING:
		cycling = true
		_pulse_time += delta
		# Wait until inner hatch is fully sealed before venting pressure
		if _inner_t <= 0.001 and _outer_t <= 0.001:
			var rate := (HAB_KPA - MARS_KPA) / maxf(CYCLE_SECONDS, 0.2)
			pressure_kpa = maxf(MARS_KPA, pressure_kpa - rate * delta)
			if pressure_kpa <= MARS_KPA + 0.01:
				pressure_kpa = MARS_KPA
				state = State.MARS_AMBIENT
				if _pending_open_after_cycle:
					_outer_target = 1.0
					_auto_close_timer = AUTO_CLOSE_SECONDS
					_pending_open_after_cycle = false
	elif state == State.PRESSURIZING:
		cycling = true
		_pulse_time += delta
		# Wait until outer hatch is fully sealed before pressurizing
		if _outer_t <= 0.001 and _inner_t <= 0.001:
			var rate := (HAB_KPA - MARS_KPA) / maxf(CYCLE_SECONDS, 0.2)
			pressure_kpa = minf(HAB_KPA, pressure_kpa + rate * delta)
			if pressure_kpa >= HAB_KPA - 0.01:
				pressure_kpa = HAB_KPA
				state = State.HAB_PRESSURE
				if _pending_open_after_cycle:
					_inner_target = 1.0
					_auto_close_timer = AUTO_CLOSE_SECONDS
					_pending_open_after_cycle = false
	else:
		var hatch_open := (state == State.HAB_PRESSURE and _inner_target > 0.5) or (state == State.MARS_AMBIENT and _outer_target > 0.5)
		if hatch_open:
			if _auto_close_timer > 0.0:
				_auto_close_timer = maxf(0.0, _auto_close_timer - delta)
				if _auto_close_timer <= 0.0:
					_inner_target = 0.0
					_outer_target = 0.0
					moved = true
		else:
			_auto_close_timer = 0.0

	_refresh_visuals()
	if not moved and not cycling and _auto_close_timer <= 0.0:
		set_physics_process(false)

func _smooth(t: float) -> float:
	return t * t * (3.0 - 2.0 * t)

func _set_emissive(mat: StandardMaterial3D, col: Color, energy: float) -> void:
	if mat == null:
		return
	mat.albedo_color = col.lerp(Color.WHITE, 0.25)
	mat.emission = col
	mat.emission_energy_multiplier = energy

func _refresh_visuals() -> void:
	var pulse := 0.55 + 0.45 * sin(_pulse_time * 8.5)
	if state == State.HAB_PRESSURE:
		if _chamber_light != null:
			_chamber_light.light_color = COL_HAB_LIGHT
			_chamber_light.light_energy = 1.15
		_set_emissive(_chamber_tube_mat, COL_HAB_LIGHT, 1.75)
		_set_emissive(_inner_led_mat, LED_GREEN, 1.65)
		_set_emissive(_outer_led_mat, LED_RED, 1.35)
		if _chamber_readout != null:
			_chamber_readout.text = "101.3 kPa\nHAB PRESS\nINNER READY"
			_chamber_readout.modulate = LED_GREEN
		if _hab_readout != null:
			_hab_readout.text = "101.3 kPa · READY"
			_hab_readout.modulate = LED_GREEN
		if _mars_readout != null:
			_mars_readout.text = "HAB PRESS · CYCLE"
			_mars_readout.modulate = LED_AMBER
	elif state == State.MARS_AMBIENT:
		if _chamber_light != null:
			_chamber_light.light_color = COL_MARS_LIGHT
			_chamber_light.light_energy = 1.05
		_set_emissive(_chamber_tube_mat, COL_MARS_LIGHT, 1.65)
		_set_emissive(_inner_led_mat, LED_RED, 1.35)
		_set_emissive(_outer_led_mat, LED_GREEN, 1.65)
		if _chamber_readout != null:
			_chamber_readout.text = "0.6 kPa\nMARS EVA\nOUTER READY"
			_chamber_readout.modulate = Color(0.45, 0.85, 1.0)
		if _hab_readout != null:
			_hab_readout.text = "VACUUM · CYCLE"
			_hab_readout.modulate = LED_AMBER
		if _mars_readout != null:
			_mars_readout.text = "0.6 kPa · READY"
			_mars_readout.modulate = LED_GREEN
	else:
		var verb := "DEPRESSURIZING" if state == State.DEPRESSURIZING else "PRESSURIZING"
		if _chamber_light != null:
			_chamber_light.light_color = COL_CYCLE_LIGHT
			_chamber_light.light_energy = 0.70 + 0.65 * pulse
		_set_emissive(_chamber_tube_mat, COL_CYCLE_LIGHT, 1.1 + 1.1 * pulse)
		_set_emissive(_inner_led_mat, LED_AMBER, 1.1 + 0.9 * pulse)
		_set_emissive(_outer_led_mat, LED_AMBER, 1.1 + 0.9 * pulse)
		if _chamber_readout != null:
			_chamber_readout.text = "%.1f kPa\n%s\nHATCHES LOCKED" % [pressure_kpa, verb]
			_chamber_readout.modulate = LED_AMBER
		if _hab_readout != null:
			_hab_readout.text = "%s %.0f kPa" % [verb, pressure_kpa]
			_hab_readout.modulate = LED_AMBER
		if _mars_readout != null:
			_mars_readout.text = "%s %.0f kPa" % [verb, pressure_kpa]
			_mars_readout.modulate = LED_AMBER
