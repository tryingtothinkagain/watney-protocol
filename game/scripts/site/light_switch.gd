extends StaticBody3D
## Interactive physical wall rocker switch linked 1:1 to a single habitat light fixture.
## Lives on collision_layer = 2 so player capsule never snags while camera raycast hits it.

signal toggled(is_on: bool)

var switch_name: String = "Light"
var target_lights: Array[Light3D] = []
var target_diffusers: Array[MeshInstance3D] = []
var _is_on: bool = true
var _rocker: Node3D = null
var _led_mat: StandardMaterial3D = null

const LED_ON_COL := Color(0.45, 0.95, 0.55)
const LED_OFF_COL := Color(0.85, 0.25, 0.18)

func setup(
	label_text: String,
	lights: Array[Light3D],
	diffusers: Array[MeshInstance3D],
	rocker_pivot: Node3D,
	led_mat: StandardMaterial3D,
	start_on: bool = true
) -> void:
	switch_name = label_text
	target_lights = lights
	target_diffusers = diffusers
	_rocker = rocker_pivot
	_led_mat = led_mat
	_is_on = start_on
	collision_layer = 2
	collision_mask = 0
	_apply_state()

func toggle() -> void:
	_is_on = not _is_on
	_apply_state()
	toggled.emit(_is_on)

func get_prompt() -> String:
	return "[Click / F] %s: %s" % [switch_name, ("ON" if _is_on else "OFF")]

func _apply_state() -> void:
	for l in target_lights:
		if l != null:
			l.visible = _is_on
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
