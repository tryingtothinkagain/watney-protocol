extends StaticBody3D
## Interactive physical wall rocker switch linked 1:1 to a single habitat light fixture.
## Lives on collision_layer = 2 so player capsule never snags while camera raycast hits it.

signal toggled(is_on: bool)

var switch_name: String = "Light"
var target_light: Light3D = null
var target_diffusers: Array[MeshInstance3D] = []
var _is_on: bool = true
var _manual_on: bool = true
var _npc_lit: bool = false
var _manual_override_off: bool = false
var _rocker: Node3D = null
var _led_mat: StandardMaterial3D = null

const LED_ON_COL := Color(0.45, 0.95, 0.55)
const LED_OFF_COL := Color(0.85, 0.25, 0.18)

func setup(
	label_text: String,
	light: Light3D,
	diffusers: Array[MeshInstance3D],
	rocker_pivot: Node3D,
	led_mat: StandardMaterial3D,
	start_on: bool = true
) -> void:
	switch_name = label_text
	target_light = light
	target_diffusers = diffusers
	_rocker = rocker_pivot
	_led_mat = led_mat
	_manual_on = start_on
	_npc_lit = false
	_manual_override_off = false
	_is_on = start_on
	collision_layer = 2
	collision_mask = 0
	_apply_state()

func toggle() -> void:
	var eff := is_effectively_on()
	if eff:
		_manual_on = false
		_manual_override_off = _npc_lit
	else:
		_manual_on = true
		_manual_override_off = false
	_apply_state()
	toggled.emit(_is_on)

func set_manual_on(on: bool) -> void:
	_manual_on = on
	if on:
		_manual_override_off = false
	_apply_state()

func get_manual_on() -> bool:
	return _manual_on

func set_npc_lit(lit: bool) -> bool:
	## Updates occupancy-driven virtual->rendered light state without clobbering manual switch state.
	## Returns true if the effective rendered light state changed.
	if not lit:
		_manual_override_off = false
	var prev_eff := _is_on
	_npc_lit = lit
	var next_eff := is_effectively_on()
	if next_eff == prev_eff:
		return false
	_apply_state()
	return true

func is_effectively_on() -> bool:
	return _manual_on or (_npc_lit and not _manual_override_off)

func get_prompt() -> String:
	return "[Click / F] %s: %s" % [switch_name, ("ON" if _is_on else "OFF")]

func _apply_state() -> void:
	_is_on = is_effectively_on()
	if target_light != null:
		target_light.visible = _is_on
	for mi in target_diffusers:
		if mi != null and mi.material_override is StandardMaterial3D:
			var m := mi.material_override as StandardMaterial3D
			m.emission_enabled = _is_on
	if _rocker != null:
		_rocker.rotation_degrees.x = -14.0 if _is_on else 14.0
	if _led_mat != null:
		var c := LED_ON_COL if _is_on else LED_OFF_COL
		_led_mat.albedo_color = c
		_led_mat.emission = c
		_led_mat.emission_energy_multiplier = 1.6 if _is_on else 0.75
