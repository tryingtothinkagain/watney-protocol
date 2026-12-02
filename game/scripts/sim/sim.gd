extends Node
## Authoritative simulation (SIM_API).
## B2 ledger + B1 time hooks + D6 dry-tank alert interrupt on bunk/advance.
## Wilt interrupt deferred until B5 crop stress model lands.

const LedgerScript = preload("res://scripts/sim/ledger.gd")

## Stub NFT canopy draw while pump runs with living plants (kg water / habitat hour).
## provenance: placeholder — replace with B5 transpiration when available.
const STUB_TRANSPIRATION_KG_PER_H: float = 1.0
const DRY_ALERT_KIND := "alert"
const DRY_ALERT_ID_PREFIX := "alert.dry_tank."

var _ledger: RefCounted = LedgerScript.new()
var time_h: float = 0.0
var paused: bool = false
var time_scale: float = 1.0
var _observe_grants: Dictionary = {} ## path -> instrument_id

## Sleep reservation stub (B1; UX polish director-gated).
var sleep_reservation: Dictionary = _empty_sleep()

## Pending interrupts (manual schedule + ledger-derived dry-tank).
## Each: { "id": String, "at_h": float, "kind": String, "payload": Dictionary }
var _interrupts: Array = []


func advance_time(hours: float) -> Dictionary:
	if hours < 0.0:
		return {"ok": false, "time_h": time_h, "steps": 0, "interrupts": [], "error": "invalid_args"}
	return _advance_with_alerts(hours)


func tick_walk(delta_s: float) -> Dictionary:
	## Walk-scale clock (B1): honors pause + time_scale.
	if paused:
		return {"ok": true, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "paused"}
	if delta_s < 0.0:
		return {"ok": false, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "invalid_args"}
	var hours: float = (delta_s / 3600.0) * time_scale
	if hours <= 0.0:
		return {"ok": true, "advanced": false, "time_h": time_h, "hours": 0.0, "reason": "noop"}
	var result: Dictionary = _advance_with_alerts(hours)
	result["advanced"] = bool(result.get("ok", false))
	result["hours"] = float(result.get("time_h", time_h)) ## caller uses data; keep hours key as requested span hint
	result["requested_h"] = hours
	result["reason"] = "walk"
	return result


func get_observation(path: String) -> Variant:
	if path == "clock":
		return {"time_h": time_h, "paused": paused, "time_scale": time_scale}
	if path == "sleep":
		return sleep_reservation.duplicate(true)
	if path == "limits":
		return {
			"limitations": "Alpha ledger tracks water kg and elemental moles; EC unavailable; crop rates are B5; D6 dry-tank uses placeholder transpiration."
		}
	if path == "debug/ledger":
		return export_ledger()
	if path.begins_with("debug/"):
		return null
	if _observe_grants.has(path):
		return _observation_payload(path)
	return null


func apply_command(command: String, args: Dictionary = {}) -> Dictionary:
	match command:
		"pause_set":
			return _cmd_pause_set(args)
		"time_scale_set":
			return _cmd_time_scale_set(args)
		"bunk_skip":
			return _cmd_bunk_skip(args)
		"sleep_reserve":
			return _cmd_sleep_reserve(args)
		"sleep_clear":
			sleep_reservation = _empty_sleep()
			return _ok(command, {"sleep": sleep_reservation.duplicate(true)})
		"system_create":
			return _cmd_system_create(args)
		"system_set_pump":
			return _cmd_system_set_flag(args, "pump_on")
		"system_set_light":
			return _cmd_system_set_flag(args, "light_on")
		"inventory_add_water":
			return _cmd_inventory_add_water(args)
		"inventory_add_nutrient":
			return _cmd_inventory_add_nutrient(args)
		"fill_system_water":
			return _cmd_fill_system_water(args)
		"dose_system":
			return _cmd_dose_system(args)
		"return_condensate":
			return _cmd_return_condensate(args)
		"dump_system":
			return _cmd_dump_system(args)
		"plant_sow":
			return _cmd_plant_sow(args)
		"plant_harvest":
			return _cmd_plant_harvest(args)
		"plant_discard":
			return _cmd_plant_discard(args)
		"observe_grant":
			return _cmd_observe_grant(args)
		_:
			return _fail(command, "unknown_command")


func export_ledger() -> Dictionary:
	return {
		"schema": _ledger.SCHEMA,
		"time_h": time_h,
		"accounts": _ledger.export_accounts(),
		"meta": _ledger.snapshot_meta(),
	}


func import_save(_blob: Dictionary) -> Dictionary:
	return {"ok": false, "error": "not_implemented"}


func water_total_kg() -> float:
	return _ledger.total_water_kg()


func element_total_mol(element: String) -> float:
	return _ledger.play_element_mol(element)


func post_transpiration(system_id: String, kg: float) -> Dictionary:
	return _ledger.transfer("sys.%s.water_kg" % system_id, "atm.condensate_kg", kg)


func post_uptake(plant_id: String, element: String, mol: float) -> Dictionary:
	if not _ledger.ELEMENTS.has(element):
		return {"ok": false, "error": "invalid_args"}
	var sid: Variant = _ledger.get_variant("plant.%s.system_id" % plant_id)
	if sid == null:
		return {"ok": false, "error": "not_found"}
	return _ledger.transfer(
		"sys.%s.%s_mol" % [String(sid), element],
		"plant.%s.%s_mol" % [plant_id, element],
		mol
	)


func post_tissue_water(plant_id: String, kg: float) -> Dictionary:
	var sid: Variant = _ledger.get_variant("plant.%s.system_id" % plant_id)
	if sid == null:
		return {"ok": false, "error": "not_found"}
	return _ledger.transfer(
		"sys.%s.water_kg" % String(sid),
		"plant.%s.tissue_water_kg" % plant_id,
		kg
	)


func post_water_fixed_into_structure(from_account: String, kg: float) -> Dictionary:
	return _ledger.fix_water_into_structure(from_account, kg)


func seed_tutorial_water(kg: float) -> Dictionary:
	if kg < 0.0:
		return {"ok": false, "error": "invalid_args"}
	_ledger.accounts["source.tutorial_kg"] = _ledger.get_num("source.tutorial_kg") + kg
	return {"ok": true, "error": null}


func seed_tutorial_nutrient_mol(mol: float) -> Dictionary:
	if mol < 0.0:
		return {"ok": false, "error": "invalid_args"}
	_ledger.accounts["source.tutorial_mol"] = _ledger.get_num("source.tutorial_mol") + mol
	return {"ok": true, "error": null}


## Manual / test interrupt queue (B1 hook). D6 also auto-schedules dry-tank.
func schedule_interrupt(id: String, at_h: float, kind: String, payload: Dictionary = {}) -> Dictionary:
	if id.is_empty() or at_h < time_h or kind.is_empty():
		return {"ok": false, "error": "invalid_args"}
	_upsert_interrupt({
		"id": id,
		"at_h": at_h,
		"kind": kind,
		"payload": payload.duplicate(true),
	})
	return {"ok": true, "error": null, "data": {"count": _interrupts.size()}}


func clear_interrupts() -> void:
	_interrupts.clear()


## --- time / alerts ---

func _advance_with_alerts(hours: float) -> Dictionary:
	_schedule_dry_tank_alerts(hours)
	var target: float = time_h + hours
	var first: Variant = _first_interrupt_in_range(time_h, target)
	var span: float = hours
	var hit: Array = []
	if first != null:
		var interrupt: Dictionary = first
		span = maxf(0.0, float(interrupt["at_h"]) - time_h)
		_apply_stub_transpiration(span)
		time_h = float(interrupt["at_h"])
		hit.append(interrupt.duplicate(true))
		_interrupts = _interrupts.filter(func(i): return str(i["id"]) != str(interrupt["id"]))
		return {"ok": true, "time_h": time_h, "steps": 1, "interrupts": hit}
	_apply_stub_transpiration(span)
	time_h = target
	return {"ok": true, "time_h": time_h, "steps": 1 if hours > 0.0 else 0, "interrupts": []}


func _schedule_dry_tank_alerts(horizon_h: float) -> void:
	## Derive dry-tank wake times from ledger water + stub draw (real alert, not a free-floating timer).
	for sid in _ledger.system_ids:
		if not _system_drawing(String(sid)):
			continue
		var water: float = _ledger.get_num("sys.%s.water_kg" % sid)
		var alert_id: String = DRY_ALERT_ID_PREFIX + String(sid)
		var at_h: float
		if water <= _ledger.EPS:
			at_h = time_h ## already dry — wake immediately (zero advance)
		else:
			var hours_to_dry: float = water / STUB_TRANSPIRATION_KG_PER_H
			at_h = time_h + hours_to_dry
		if at_h > time_h + horizon_h + _ledger.EPS:
			continue
		_upsert_interrupt({
			"id": alert_id,
			"at_h": at_h,
			"kind": DRY_ALERT_KIND,
			"payload": {
				"code": "dry_tank",
				"system_id": String(sid),
				"water_kg": water,
				"draw_kg_per_h": STUB_TRANSPIRATION_KG_PER_H,
				"draw_provenance": "placeholder",
			},
		})


func _system_drawing(system_id: String) -> bool:
	if not bool(_ledger.get_variant("sys.%s.pump_on" % system_id)):
		return false
	for pid in _ledger.plant_ids:
		if String(_ledger.get_variant("plant.%s.system_id" % pid)) != system_id:
			continue
		if bool(_ledger.get_variant("plant.%s.alive" % pid)):
			return true
	return false


func _apply_stub_transpiration(hours: float) -> void:
	if hours <= 0.0:
		return
	for sid in _ledger.system_ids:
		var system_id: String = String(sid)
		if not _system_drawing(system_id):
			continue
		var available: float = _ledger.get_num("sys.%s.water_kg" % system_id)
		var want: float = STUB_TRANSPIRATION_KG_PER_H * hours
		var take: float = minf(available, want)
		if take > _ledger.EPS:
			post_transpiration(system_id, take)


func _first_interrupt_in_range(from_h: float, to_h: float) -> Variant:
	for item in _interrupts:
		var at_h: float = float(item["at_h"])
		if at_h + _ledger.EPS < from_h:
			continue
		if at_h <= to_h + _ledger.EPS:
			return item
	return null


func _upsert_interrupt(interrupt: Dictionary) -> void:
	var id: String = str(interrupt["id"])
	_interrupts = _interrupts.filter(func(i): return str(i["id"]) != id)
	_interrupts.append(interrupt)
	_interrupts.sort_custom(func(a, b): return float(a["at_h"]) < float(b["at_h"]))


func _empty_sleep() -> Dictionary:
	return {
		"active": false,
		"hours": 0.0,
		"reason": "",
		"reserved_at_h": 0.0,
	}


## --- commands ---

func _ok(command: String, data: Dictionary = {}) -> Dictionary:
	return {"ok": true, "command": command, "error": null, "data": data}


func _fail(command: String, error: String, data: Dictionary = {}) -> Dictionary:
	return {"ok": false, "command": command, "error": error, "data": data}


func _cmd_pause_set(args: Dictionary) -> Dictionary:
	if not args.has("paused"):
		return _fail("pause_set", "invalid_args")
	paused = bool(args["paused"])
	return _ok("pause_set", {"paused": paused})


func _cmd_time_scale_set(args: Dictionary) -> Dictionary:
	if not args.has("scale") or float(args["scale"]) <= 0.0:
		return _fail("time_scale_set", "invalid_args")
	time_scale = float(args["scale"])
	return _ok("time_scale_set", {"scale": time_scale})


func _cmd_bunk_skip(args: Dictionary) -> Dictionary:
	var hours := -1.0
	if args.has("hours"):
		hours = float(args["hours"])
	elif bool(sleep_reservation.get("active", false)):
		hours = float(sleep_reservation.get("hours", -1.0))
	if hours < 0.0:
		return _fail("bunk_skip", "invalid_args")
	var before: float = time_h
	var water_before: float = water_total_kg()
	var adv: Dictionary = _advance_with_alerts(hours)
	var interrupted: bool = not (adv.get("interrupts", []) as Array).is_empty()
	if bool(adv.get("ok", false)):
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
			"water_total_kg": water_total_kg(),
			"water_conserved": absf(water_total_kg() - water_before) <= _ledger.EPS,
		},
	}


func _cmd_sleep_reserve(args: Dictionary) -> Dictionary:
	if not args.has("hours") or float(args["hours"]) < 0.0:
		return _fail("sleep_reserve", "invalid_args")
	sleep_reservation = {
		"active": true,
		"hours": float(args["hours"]),
		"reason": str(args.get("reason", "bunk")),
		"reserved_at_h": time_h,
	}
	return _ok("sleep_reserve", {"sleep": sleep_reservation.duplicate(true)})


func _cmd_system_create(args: Dictionary) -> Dictionary:
	if not args.has("system_id"):
		return _fail("system_create", "invalid_args")
	var kind: String = String(args.get("kind", "nft"))
	if kind != "nft":
		return _fail("system_create", "invalid_args")
	var r: Dictionary = _ledger.create_system(String(args["system_id"]))
	if not r["ok"]:
		return _fail("system_create", String(r["error"]))
	return _ok("system_create", {"system_id": String(args["system_id"])})


func _cmd_system_set_flag(args: Dictionary, flag: String) -> Dictionary:
	var cmd: String = "system_set_pump" if flag == "pump_on" else "system_set_light"
	if not args.has("system_id") or not args.has("on"):
		return _fail(cmd, "invalid_args")
	var key: String = "sys.%s.%s" % [String(args["system_id"]), flag]
	if not _ledger.has_account(key):
		return _fail(cmd, "not_found")
	_ledger.accounts[key] = bool(args["on"])
	return _ok(cmd, {flag: bool(args["on"])})


func _cmd_inventory_add_water(args: Dictionary) -> Dictionary:
	if not args.has("kg") or float(args["kg"]) < 0.0:
		return _fail("inventory_add_water", "invalid_args")
	var kg: float = float(args["kg"])
	var r: Dictionary = _ledger.transfer("source.tutorial_kg", "inv.water_kg", kg)
	if not r["ok"]:
		return _fail("inventory_add_water", String(r["error"]))
	return _ok("inventory_add_water", {"kg": kg})


func _cmd_inventory_add_nutrient(args: Dictionary) -> Dictionary:
	if not args.has("E") or not args.has("mol"):
		return _fail("inventory_add_nutrient", "invalid_args")
	var element: String = String(args["E"])
	var mol: float = float(args["mol"])
	if mol < 0.0 or not _ledger.ELEMENTS.has(element):
		return _fail("inventory_add_nutrient", "invalid_args")
	var r: Dictionary = _ledger.transfer(
		"source.tutorial_mol",
		"inv.nutrient_%s_mol" % element,
		mol
	)
	if not r["ok"]:
		return _fail("inventory_add_nutrient", String(r["error"]))
	return _ok("inventory_add_nutrient", {"E": element, "mol": mol})


func _cmd_fill_system_water(args: Dictionary) -> Dictionary:
	if not args.has("system_id") or not args.has("kg"):
		return _fail("fill_system_water", "invalid_args")
	var kg: float = float(args["kg"])
	if kg < 0.0:
		return _fail("fill_system_water", "invalid_args")
	var sid: String = String(args["system_id"])
	var to_id: String = "sys.%s.water_kg" % sid
	if not _ledger.has_account(to_id):
		return _fail("fill_system_water", "not_found")
	var r: Dictionary = _ledger.transfer("inv.water_kg", to_id, kg)
	if not r["ok"]:
		return _fail("fill_system_water", String(r["error"]))
	return _ok("fill_system_water", {"system_id": sid, "kg": kg})


func _cmd_dose_system(args: Dictionary) -> Dictionary:
	if not args.has("system_id") or not args.has("E") or not args.has("mol"):
		return _fail("dose_system", "invalid_args")
	var element: String = String(args["E"])
	var mol: float = float(args["mol"])
	if mol < 0.0 or not _ledger.ELEMENTS.has(element):
		return _fail("dose_system", "invalid_args")
	var sid: String = String(args["system_id"])
	var to_id: String = "sys.%s.%s_mol" % [sid, element]
	if not _ledger.has_account(to_id):
		return _fail("dose_system", "not_found")
	var r: Dictionary = _ledger.transfer("inv.nutrient_%s_mol" % element, to_id, mol)
	if not r["ok"]:
		return _fail("dose_system", String(r["error"]))
	return _ok("dose_system", {"system_id": sid, "E": element, "mol": mol})


func _cmd_return_condensate(args: Dictionary) -> Dictionary:
	if not args.has("kg") or float(args["kg"]) < 0.0:
		return _fail("return_condensate", "invalid_args")
	var kg: float = float(args["kg"])
	var r: Dictionary = _ledger.transfer("atm.condensate_kg", "inv.water_kg", kg)
	if not r["ok"]:
		return _fail("return_condensate", String(r["error"]))
	return _ok("return_condensate", {"kg": kg})


func _cmd_dump_system(args: Dictionary) -> Dictionary:
	if not args.has("system_id"):
		return _fail("dump_system", "invalid_args")
	var sid: String = String(args["system_id"])
	var water_key: String = "sys.%s.water_kg" % sid
	if not _ledger.has_account(water_key):
		return _fail("dump_system", "not_found")
	var w: float = _ledger.get_num(water_key)
	var r: Dictionary = _ledger.transfer(water_key, "sink.waste_water_kg", w)
	if not r["ok"]:
		return _fail("dump_system", String(r["error"]))
	for e in _ledger.ELEMENTS:
		var ek: String = "sys.%s.%s_mol" % [sid, e]
		var mol: float = _ledger.get_num(ek)
		r = _ledger.transfer(ek, "sink.waste.%s_mol" % e, mol)
		if not r["ok"]:
			return _fail("dump_system", String(r["error"]))
	return _ok("dump_system", {"system_id": sid})


func _cmd_plant_sow(args: Dictionary) -> Dictionary:
	if not args.has("plant_id") or not args.has("system_id"):
		return _fail("plant_sow", "invalid_args")
	var crop_id: String = String(args.get("crop_id", "lettuce"))
	if crop_id != "lettuce":
		return _fail("plant_sow", "invalid_args")
	var r: Dictionary = _ledger.create_plant(
		String(args["plant_id"]),
		String(args["system_id"]),
		crop_id
	)
	if not r["ok"]:
		return _fail("plant_sow", String(r["error"]))
	return _ok("plant_sow", {"plant_id": String(args["plant_id"])})


func _move_plant_to(plant_id: String, structural_to: String, water_to: String, element_dest_kind: String) -> Dictionary:
	var prefix: String = "plant.%s." % plant_id
	if not _ledger.has_account(prefix + "structural_kg"):
		return {"ok": false, "error": "not_found"}
	var r: Dictionary = _ledger.transfer(
		prefix + "structural_kg",
		structural_to,
		_ledger.get_num(prefix + "structural_kg")
	)
	if not r["ok"]:
		return r
	r = _ledger.transfer(
		prefix + "tissue_water_kg",
		water_to,
		_ledger.get_num(prefix + "tissue_water_kg")
	)
	if not r["ok"]:
		return r
	for e in _ledger.ELEMENTS:
		var dest: String
		if element_dest_kind == "inv":
			dest = "inv.biomass.%s_mol" % e
		else:
			dest = "sink.waste.%s_mol" % e
		r = _ledger.transfer(prefix + "%s_mol" % e, dest, _ledger.get_num(prefix + "%s_mol" % e))
		if not r["ok"]:
			return r
	_ledger.remove_plant_accounts(plant_id)
	return {"ok": true, "error": null}


func _cmd_plant_harvest(args: Dictionary) -> Dictionary:
	if not args.has("plant_id"):
		return _fail("plant_harvest", "invalid_args")
	var pid: String = String(args["plant_id"])
	var r: Dictionary = _move_plant_to(
		pid,
		"inv.biomass_structural_kg",
		"inv.biomass_water_kg",
		"inv"
	)
	if not r["ok"]:
		return _fail("plant_harvest", String(r["error"]))
	return _ok("plant_harvest", {"plant_id": pid})


func _cmd_plant_discard(args: Dictionary) -> Dictionary:
	if not args.has("plant_id"):
		return _fail("plant_discard", "invalid_args")
	var pid: String = String(args["plant_id"])
	var r: Dictionary = _move_plant_to(
		pid,
		"sink.waste_structural_kg",
		"sink.waste_water_kg",
		"sink"
	)
	if not r["ok"]:
		return _fail("plant_discard", String(r["error"]))
	return _ok("plant_discard", {"plant_id": pid})


func _cmd_observe_grant(args: Dictionary) -> Dictionary:
	if not args.has("path") or not args.has("instrument_id"):
		return _fail("observe_grant", "invalid_args")
	_observe_grants[String(args["path"])] = String(args["instrument_id"])
	return _ok("observe_grant", {"path": String(args["path"])})


func _observation_payload(path: String) -> Variant:
	if path.begins_with("sys/") and path.ends_with("/tank"):
		var sid: String = path.split("/")[1]
		var dens: float = _ledger.DENSITY_KG_PER_L
		return {
			"water_L": _ledger.get_num("sys.%s.water_kg" % sid) / dens,
			"ph": _ledger.get_num("sys.%s.ph" % sid),
			"pump_on": bool(_ledger.get_variant("sys.%s.pump_on" % sid)),
			"light_on": bool(_ledger.get_variant("sys.%s.light_on" % sid)),
		}
	if path == "inv/summary":
		return {
			"water_kg": _ledger.get_num("inv.water_kg"),
			"nutrient_N_mol": _ledger.get_num("inv.nutrient_N_mol"),
			"nutrient_P_mol": _ledger.get_num("inv.nutrient_P_mol"),
			"nutrient_K_mol": _ledger.get_num("inv.nutrient_K_mol"),
		}
	return {}
