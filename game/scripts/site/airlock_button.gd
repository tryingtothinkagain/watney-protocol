extends StaticBody3D
## Interactive physical button on an EVA airlock console (collision_layer = 2 for WalkCamera raycast).

var controller: Node = null
var action: String = "hab_side"

func setup(airlock_ctrl: Node, btn_action: String) -> void:
	controller = airlock_ctrl
	action = btn_action
	collision_layer = 2
	collision_mask = 0

func toggle() -> void:
	if controller != null and controller.has_method("trigger_action"):
		controller.call("trigger_action", action)

func get_prompt() -> String:
	if controller != null and controller.has_method("get_prompt_for"):
		return str(controller.call("get_prompt_for", action))
	return "[Click / F] Airlock"
