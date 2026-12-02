extends Node
## Authoritative simulation (SIM_API). B2: water + N/P/K ledger; crop step is B5.

const LedgerScript = preload("res://scripts/sim/ledger.gd")

var _ledger: RefCounted = LedgerScript.new()
var time_h: float = 0.0
var paused: bool = false
var time_scale: float = 1.0
var _observe_grants: Dictionary = {} ## path -> instrument_id


func advance_time(hours: float) -> Dictionary:
	if hours < 0.0:
		return {"ok": false, "time_h": time_h, "steps": 0, "interrupts": [], "error": "invalid_args"}
	# Crop / alert stepping lands in B5 / D6. Clock still advances.
	time_h += hours
	return {"ok": true, "time_h": time_h, "steps": 1 if hours > 0.0 else 0, "interrupts": []}


func get_observation(path: String) -> Variant:
	if path == "clock":
		return {"time_h": time_h, "paused": paused, "time_scale": time_scale}
	if path == "limits":
		return {
			"limitations": "Alpha ledger tracks water kg and elemental moles; EC unavailable; crop rates are B5."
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


## --- Conservation snapshots (for tests / B5) ---

func water_total_kg() -> float:
	return _ledger.total_water_kg()


func element_total_mol(element: String) -> float:
	return _ledger.play_element_mol(element)


## Physics posts used by crop model (B5) and conservation tests. Not player commands.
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


## Seed tutorial source pools (explicit; SIM_API §6.2). Call from new-game / tests.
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
	if not args.has("hours") or float(args["hours"]) < 0.0:
		return _fail("bunk_skip", "invalid_args")
	var result: Dictionary = advance_time(float(args["hours"]))
	return _ok("bunk_skip", result)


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
	# Minimal payloads for granted paths; instruments (C5) enrich later.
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
