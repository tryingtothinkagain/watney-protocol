extends Node
## Authoritative simulation stub. Expand via tickets A2/B*.
## A4: export_ledger / export_save / import_save roundtrip surface.

const LEDGER_SCHEMA := "watney.ledger.v0"
const SAVE_SCHEMA := "watney.save.v0"

var time_h: float = 0.0
var paused: bool = false
var time_scale: float = 1.0
## account.id -> number|bool|string
var accounts: Dictionary = {}
var meta: Dictionary = {
	"crop_ids": [],
	"system_ids": [],
	"plant_ids": [],
}


func advance_time(hours: float) -> Dictionary:
	if hours < 0.0:
		return {"ok": false, "time_h": time_h, "steps": 0, "interrupts": []}
	time_h += hours
	return {"ok": true, "time_h": time_h, "steps": 1, "interrupts": []}


func get_observation(path: String) -> Variant:
	if path == "clock":
		return {"time_h": time_h, "paused": paused, "time_scale": time_scale}
	return null


func apply_command(command: String, args: Dictionary = {}) -> Dictionary:
	match command:
		"pause_set":
			if not args.has("paused"):
				return _cmd_fail(command, "invalid_args")
			paused = bool(args["paused"])
			return _cmd_ok(command, {"paused": paused})
		"time_scale_set":
			if not args.has("scale") or float(args["scale"]) <= 0.0:
				return _cmd_fail(command, "invalid_args")
			time_scale = float(args["scale"])
			return _cmd_ok(command, {"scale": time_scale})
		_:
			return _cmd_fail(command, "not_implemented")


func export_ledger() -> Dictionary:
	return {
		"schema": LEDGER_SCHEMA,
		"time_h": time_h,
		"accounts": accounts.duplicate(true),
		"meta": meta.duplicate(true),
	}


func export_save(presentation: Dictionary = {}) -> Dictionary:
	return {
		"schema": SAVE_SCHEMA,
		"sim": export_ledger(),
		"clock": {
			"paused": paused,
			"time_scale": time_scale,
		},
		"presentation": presentation.duplicate(true),
	}


func import_save(blob: Dictionary) -> Dictionary:
	if blob.is_empty():
		return {"ok": false, "error": "invalid_args", "data": {}}
	if str(blob.get("schema", "")) != SAVE_SCHEMA:
		return {"ok": false, "error": "unknown_schema", "data": {}}
	if not blob.has("sim") or typeof(blob["sim"]) != TYPE_DICTIONARY:
		return {"ok": false, "error": "invalid_ledger", "data": {}}
	if not blob.has("clock") or typeof(blob["clock"]) != TYPE_DICTIONARY:
		return {"ok": false, "error": "invalid_args", "data": {}}

	var sim: Dictionary = blob["sim"]
	if str(sim.get("schema", "")) != LEDGER_SCHEMA:
		return {"ok": false, "error": "invalid_ledger", "data": {}}
	if not sim.has("time_h") or not sim.has("accounts") or not sim.has("meta"):
		return {"ok": false, "error": "invalid_ledger", "data": {}}
	if typeof(sim["accounts"]) != TYPE_DICTIONARY or typeof(sim["meta"]) != TYPE_DICTIONARY:
		return {"ok": false, "error": "invalid_ledger", "data": {}}

	var clock: Dictionary = blob["clock"]
	if not clock.has("paused") or not clock.has("time_scale"):
		return {"ok": false, "error": "invalid_args", "data": {}}
	var scale := float(clock["time_scale"])
	if scale <= 0.0:
		return {"ok": false, "error": "invalid_args", "data": {}}

	time_h = float(sim["time_h"])
	accounts = (sim["accounts"] as Dictionary).duplicate(true)
	meta = (sim["meta"] as Dictionary).duplicate(true)
	paused = bool(clock["paused"])
	time_scale = scale
	# presentation is intentionally not applied to sim truth
	return {"ok": true, "error": null, "data": {"time_h": time_h}}


func _cmd_ok(command: String, data: Dictionary) -> Dictionary:
	return {"ok": true, "command": command, "error": null, "data": data}


func _cmd_fail(command: String, error: String) -> Dictionary:
	return {"ok": false, "command": command, "error": error, "data": {}}
