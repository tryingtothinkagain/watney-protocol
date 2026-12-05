class_name HydroInteractable
extends StaticBody3D
## Interactive collider for hydroponics hardware, water tap, jugs, LED bars, and plant sites.
## Lives on collision_layer = 2 (raycast only) or 3 (solid + raycast) so WalkCamera hits it cleanly.

var kind: String = ""
var target_id: String = ""
var aux_index: int = -1
var prompt_cb: Callable
var interact_cb: Callable


func setup(
	p_kind: String,
	p_target_id: String,
	p_prompt_cb: Callable,
	p_interact_cb: Callable,
	p_aux_index: int = -1,
	solid: bool = false
) -> void:
	kind = p_kind
	target_id = p_target_id
	aux_index = p_aux_index
	prompt_cb = p_prompt_cb
	interact_cb = p_interact_cb
	collision_layer = 3 if solid else 2
	collision_mask = 0


func get_prompt() -> String:
	if prompt_cb.is_valid():
		return String(prompt_cb.call(kind, target_id, aux_index))
	return "[Click / F] Inspect %s" % kind


func interact() -> void:
	if interact_cb.is_valid():
		interact_cb.call(kind, target_id, aux_index)
