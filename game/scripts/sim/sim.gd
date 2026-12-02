extends Node
## Authoritative simulation stub (A2 surface).
## B1: pause / walk-scale tick / bunk-skip + sleep-reservation hooks for D6.

var time_h: float = 0.0
var paused: bool = false
## Presentation hint for continuous play (1.0 = real-time lab feel).
var time_scale: float = 1.0

## Sleep reservation stub (UX polish is director-gated). Not sim mass truth.
## Shape: { "active": bool, "hours": float, "reason": String, "reserved_at_h": float }
var sleep_reservation: Dictionary = _empty_sleep()

## Pending interrupts for bunk-skip truncation (D6 fills with real alerts).
## Each: { "id": String, "at_h": float, "kind": String, "payload": Dictionary }
var _interrupts: Array = []


func advance_time(hours: float) -> Dictionary:
	## Raw advance for tests/tools. Prefer tick_walk (play) or bunk_skip (downtime).
	if hours < 0.0:
		return {"ok": false, "time_h": time_h, "steps": 0, "interrupts": []}
	return _advance_with_interrupts(hours)


func tick_walk(delta_s: float) -> Dictionary:
	## Walk-scale clock hook: presentation calls this while the player is awake/moving.
	## Honors pause + time_scale. Does not run when paused.
	if paused:
		return {"ok": true, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "paused"}
	if delta_s < 0.0:
		return {"ok": false, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "invalid_args"}
	var hours: float = (delta_s / 3600.0) * time_scale
	if hours <= 0.0:
		return {"ok": true, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "noop"}
	var result: Dictionary = _advance_with_interrupts(hours)
	result["advanced"] = bool(result.get("ok", false)) and float(result.get("time_h", time_h)) >= 0.0
	result["hours"] = hours
	result["reason"] = "walk"
	return result


func get_observation(path: String) -> Variant:
	match path:
		"clock":
			return {
				"time_h": time_h,
				"paused": paused,
				"time_scale": time_scale,
			}
		"sleep":
			return sleep_reservation.duplicate(true)
		_:
			return null


func apply_command(command: String, args: Dictionary = {}) -> Dictionary:
	match command:
		"pause_set":
			if not args.has("paused"):
				return _cmd_fail(command, "invalid_args")
			paused = bool(args["paused"])
			return _cmd_ok(command, {"paused": paused, "time_h": time_h})
		"time_scale_set":
			if not args.has("scale") or float(args["scale"]) <= 0.0:
				return _cmd_fail(command, "invalid_args")
			time_scale = float(args["scale"])
			return _cmd_ok(command, {"scale": time_scale})
		"bunk_skip":
			return _cmd_bunk_skip(args)
		"sleep_reserve":
			return _cmd_sleep_reserve(args)
		"sleep_clear":
			sleep_reservation = _empty_sleep()
			return _cmd_ok(command, {"sleep": sleep_reservation.duplicate(true)})
		_:
			return _cmd_fail(command, "not_implemented")


## D6 / tests: queue an interrupt that can truncate bunk_skip.
func schedule_interrupt(id: String, at_h: float, kind: String, payload: Dictionary = {}) -> Dictionary:
	if id.is_empty() or at_h < time_h or kind.is_empty():
		return {"ok": false, "error": "invalid_args"}
	_interrupts.append({
		"id": id,
		"at_h": at_h,
		"kind": kind,
		"payload": payload.duplicate(true),
	})
	_interrupts.sort_custom(func(a, b): return float(a["at_h"]) < float(b["at_h"]))
	return {"ok": true, "error": null, "data": {"count": _interrupts.size()}}


func clear_interrupts() -> void:
	_interrupts.clear()


func _cmd_bunk_skip(args: Dictionary) -> Dictionary:
	var hours := -1.0
	if args.has("hours"):
		hours = float(args["hours"])
	elif bool(sleep_reservation.get("active", false)):
		hours = float(sleep_reservation.get("hours", -1.0))
	if hours < 0.0:
		return _cmd_fail("bunk_skip", "invalid_args")

	## Bunk skip works while paused (explicit downtime path).
	var before := time_h
	var adv: Dictionary = _advance_with_interrupts(hours)
	var interrupted := not (adv.get("interrupts", []) as Array).is_empty()
	if bool(adv.get("ok", false)):
		## Consumed reservation whether full or truncated; D6 may re-reserve on wake UX later.
		sleep_reservation = _empty_sleep()
	return {
		"ok": bool(adv.get("ok", false)),
		"command": "bunk_skip",
		"error": null if bool(adv.get("ok", false)) else "illegal_state",
		"data": {
			"requested_h": hours,
			"advanced_h": time_h - before,
			"time_h": time_h,
			"interrupted": interrupted,
			"interrupts": adv.get("interrupts", []),
			"steps": adv.get("steps", 0),
		},
	}


func _cmd_sleep_reserve(args: Dictionary) -> Dictionary:
	## Stub only — no player-facing bunk UX metaphors locked here.
	if not args.has("hours") or float(args["hours"]) < 0.0:
		return _cmd_fail("sleep_reserve", "invalid_args")
	var hours := float(args["hours"])
	var reason := str(args.get("reason", "bunk"))
	sleep_reservation = {
		"active": true,
		"hours": hours,
		"reason": reason,
		"reserved_at_h": time_h,
	}
	return _cmd_ok("sleep_reserve", {"sleep": sleep_reservation.duplicate(true)})


func _advance_with_interrupts(hours: float) -> Dictionary:
	var target := time_h + hours
	var hit: Array = []
	var first: Variant = null
	for item in _interrupts:
		var at_h := float(item["at_h"])
		if at_h > time_h and at_h <= target:
			first = item
			break
	if first != null:
		var interrupt: Dictionary = first
		time_h = float(interrupt["at_h"])
		hit.append(interrupt.duplicate(true))
		## Consume fired interrupt so a repeat skip does not re-hit immediately.
		_interrupts = _interrupts.filter(func(i): return str(i["id"]) != str(interrupt["id"]))
		return {"ok": true, "time_h": time_h, "steps": 1, "interrupts": hit}
	time_h = target
	return {"ok": true, "time_h": time_h, "steps": 1, "interrupts": []}


func _empty_sleep() -> Dictionary:
	return {
		"active": false,
		"hours": 0.0,
		"reason": "",
		"reserved_at_h": 0.0,
	}


func _cmd_ok(command: String, data: Dictionary) -> Dictionary:
	return {"ok": true, "command": command, "error": null, "data": data}


func _cmd_fail(command: String, error: String) -> Dictionary:
	return {"ok": false, "command": command, "error": error, "data": {}}
