extends Node
## Authoritative simulation stub. Expand via tickets A2/B*.

func advance_time(hours: float) -> void:
	pass

func get_observation(path: String) -> Variant:
	return null

func apply_command(command: String, args: Dictionary = {}) -> Dictionary:
	return {"ok": false, "error": "not_implemented", "command": command}