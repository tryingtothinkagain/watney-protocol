extends Node
## Authoritative simulation. B5 wires lettuce crop stepper; B2 owns full conservation suite.
## Does not own docs/SIM_API.md (A2). Implements stub surface behind those names.

const LETTUCE_PATH := "res://data/cultivars/lettuce.json"
const DEFAULT_PAR_MOL_M2_S := 3.0e-4 ## ~300 µmol m⁻² s⁻¹ BPC
const DEFAULT_TEMP_C := 23.0
const DEFAULT_RH := 0.70
const DEFAULT_CO2_PPM := 1100.0
const DEFAULT_DO_MG_L := 8.0
const STEP_H := 1.0

var time_h: float = 0.0
var paused: bool = false
var time_scale: float = 1.0

var _cultivars: Dictionary = {} ## crop_id -> Cultivar
var _systems: Dictionary = {} ## system_id -> Dictionary
var _plants: Dictionary = {} ## plant_id -> Dictionary
var _accounts: Dictionary = {} ## ledger scalars
var _observe_grants: Dictionary = {} ## path -> instrument_id
var _headless_debug: bool = true ## tests / debug builds; ship play should gate later


func _ready() -> void:
	_ensure_global_accounts()
	_load_cultivar_lettuce()


func _ensure_global_accounts() -> void:
	_accounts["atm.co2_mol"] = 5.0
	_accounts["atm.o2_mol"] = 400.0
	_accounts["atm.condensate_kg"] = 0.0
	_accounts["inv.water_kg"] = 0.0
	_accounts["inv.biomass_structural_kg"] = 0.0
	_accounts["inv.biomass_water_kg"] = 0.0
	_accounts["sink.waste_structural_kg"] = 0.0
	_accounts["sink.waste_water_kg"] = 0.0
	for e in WatneyUnits.ELEMENTS:
		_accounts["inv.nutrient_%s_mol" % e] = 0.0
		_accounts["inv.biomass.%s_mol" % e] = 0.0
		_accounts["sink.waste.%s_mol" % e] = 0.0
		_accounts["source.tutorial_mol"] = 0.0
	_accounts["source.tutorial_kg"] = 0.0


func _load_cultivar_lettuce() -> void:
	var c := Cultivar.load_from_path(LETTUCE_PATH)
	if c.id == "":
		push_error("Sim: failed to load lettuce cultivar")
		return
	_cultivars["lettuce"] = c


func advance_time(hours: float) -> Dictionary:
	if hours < 0.0:
		return {"ok": false, "time_h": time_h, "steps": 0, "interrupts": [], "error": "invalid_args"}
	var remaining := hours
	var steps := 0
	while remaining > 1e-12:
		var dt := minf(STEP_H, remaining)
		_step_dt(dt)
		time_h += dt
		remaining -= dt
		steps += 1
	return {"ok": true, "time_h": time_h, "steps": steps, "interrupts": []}


func get_observation(path: String) -> Variant:
	if path == "clock":
		return {"time_h": time_h, "paused": paused, "time_scale": time_scale}
	if path == "limits":
		return {
			"limitations": "Lettuce v0 uses intercepted-PAR RUE from E1; structural kg is CH2O-equivalent, not oven-dry market yield."
		}
	if path.begins_with("debug/"):
		if not _headless_debug:
			return null
		if path == "debug/ledger":
			return export_ledger()
		if path.begins_with("debug/plant/"):
			var pid := path.substr("debug/plant/".length())
			if not _plants.has(pid):
				return null
			return _plants[pid].duplicate(true)
	if path.begins_with("plant/"):
		var pid2 := path.substr("plant/".length())
		if not _plants.has(pid2):
			return null
		if not _headless_debug and not _observe_grants.has(path):
			return null
		return _plant_observation(pid2)
	return null


func apply_command(command: String, args: Dictionary = {}) -> Dictionary:
	match command:
		"pause_set":
			if not args.has("paused"):
				return _err(command, "invalid_args")
			paused = bool(args["paused"])
			return _ok(command, {"paused": paused})
		"time_scale_set":
			var scale := float(args.get("scale", 0.0))
			if scale <= 0.0:
				return _err(command, "invalid_args")
			time_scale = scale
			return _ok(command, {"time_scale": time_scale})
		"system_create":
			return _cmd_system_create(command, args)
		"system_set_pump":
			return _cmd_system_flag(command, args, "pump_on")
		"system_set_light":
			return _cmd_system_flag(command, args, "light_on")
		"inventory_add_water":
			var kg := float(args.get("kg", 0.0))
			if kg < 0.0:
				return _err(command, "invalid_args")
			_accounts["source.tutorial_kg"] = float(_accounts["source.tutorial_kg"]) + kg
			_accounts["inv.water_kg"] = float(_accounts["inv.water_kg"]) + kg
			return _ok(command, {"inv.water_kg": _accounts["inv.water_kg"]})
		"inventory_add_nutrient":
			var e := str(args.get("E", ""))
			var mol := float(args.get("mol", 0.0))
			if not WatneyUnits.ELEMENTS.has(e) or mol < 0.0:
				return _err(command, "invalid_args")
			_accounts["source.tutorial_mol"] = float(_accounts.get("source.tutorial_mol", 0.0)) + mol
			var key := "inv.nutrient_%s_mol" % e
			_accounts[key] = float(_accounts[key]) + mol
			return _ok(command, {key: _accounts[key]})
		"fill_system_water":
			return _cmd_fill_water(command, args)
		"dose_system":
			return _cmd_dose(command, args)
		"plant_sow":
			return _cmd_plant_sow(command, args)
		"plant_harvest":
			return _cmd_plant_move(command, args, true)
		"plant_discard":
			return _cmd_plant_move(command, args, false)
		"observe_grant":
			var p := str(args.get("path", ""))
			var inst := str(args.get("instrument_id", ""))
			if p == "" or inst == "":
				return _err(command, "invalid_args")
			_observe_grants[p] = inst
			return _ok(command, {"path": p})
		"bunk_skip":
			var h := float(args.get("hours", 0.0))
			if h < 0.0:
				return _err(command, "invalid_args")
			var adv: Dictionary = advance_time(h)
			return _ok(command, adv)
		_:
			return _err(command, "unknown_command")


func export_ledger() -> Dictionary:
	var accounts := _accounts.duplicate(true)
	for sid in _systems.keys():
		var sys: Dictionary = _systems[sid]
		accounts["sys.%s.water_kg" % sid] = sys["water_kg"]
		accounts["sys.%s.ph" % sid] = sys["ph"]
		accounts["sys.%s.pump_on" % sid] = sys["pump_on"]
		accounts["sys.%s.light_on" % sid] = sys["light_on"]
		accounts["sys.%s.temp_C" % sid] = sys["temp_C"]
		accounts["sys.%s.air_volume_m3" % sid] = sys["air_volume_m3"]
		accounts["sys.%s.pressure_Pa" % sid] = sys["pressure_Pa"]
		for e in WatneyUnits.ELEMENTS:
			accounts["sys.%s.%s_mol" % [sid, e]] = sys["nutrients"][e]
	for pid in _plants.keys():
		var pl: Dictionary = _plants[pid]
		accounts["plant.%s.structural_kg" % pid] = pl["structural_kg"]
		accounts["plant.%s.tissue_water_kg" % pid] = pl["tissue_water_kg"]
		accounts["plant.%s.alive" % pid] = pl["alive"]
		accounts["plant.%s.stage" % pid] = pl["stage"]
		accounts["plant.%s.system_id" % pid] = pl["system_id"]
		accounts["plant.%s.crop_id" % pid] = pl["crop_id"]
		accounts["plant.%s.stress_hours" % pid] = pl["stress_hours"]
		for e in WatneyUnits.ELEMENTS:
			accounts["plant.%s.%s_mol" % [pid, e]] = pl["%s_mol" % e]
	return {
		"schema": "watney.ledger.v0",
		"time_h": time_h,
		"accounts": accounts,
		"meta": {
			"crop_ids": _cultivars.keys(),
			"system_ids": _systems.keys(),
			"plant_ids": _plants.keys(),
		},
	}


func import_save(_blob: Dictionary) -> Dictionary:
	return {"ok": false, "error": "not_implemented"}


func _ok(command: String, data: Dictionary = {}) -> Dictionary:
	return {"ok": true, "command": command, "error": null, "data": data}


func _err(command: String, code: String) -> Dictionary:
	return {"ok": false, "command": command, "error": code, "data": {}}


func _cmd_system_create(command: String, args: Dictionary) -> Dictionary:
	var sid := str(args.get("system_id", ""))
	if sid == "":
		return _err(command, "invalid_args")
	if _systems.has(sid):
		return _err(command, "illegal_state")
	var nuts := {}
	for e in WatneyUnits.ELEMENTS:
		nuts[e] = 0.0
	_systems[sid] = {
		"system_id": sid,
		"kind": str(args.get("kind", "nft")),
		"water_kg": 0.0,
		"nutrients": nuts,
		"ph": float(args.get("ph", 5.8)),
		"pump_on": true,
		"light_on": true,
		"temp_C": float(args.get("temp_C", DEFAULT_TEMP_C)),
		"air_volume_m3": float(args.get("air_volume_m3", 50.0)),
		"pressure_Pa": float(args.get("pressure_Pa", 101325.0)),
		"relative_humidity": float(args.get("relative_humidity", DEFAULT_RH)),
		"par_mol_m2_s": float(args.get("par_mol_m2_s", DEFAULT_PAR_MOL_M2_S)),
		"do_mg_L": float(args.get("do_mg_L", DEFAULT_DO_MG_L)),
		"co2_ppm": float(args.get("co2_ppm", DEFAULT_CO2_PPM)),
	}
	return _ok(command, {"system_id": sid})


func _cmd_system_flag(command: String, args: Dictionary, flag: String) -> Dictionary:
	var sid := str(args.get("system_id", ""))
	if sid == "" or not args.has("on"):
		return _err(command, "invalid_args")
	if not _systems.has(sid):
		return _err(command, "not_found")
	_systems[sid][flag] = bool(args["on"])
	return _ok(command, {"system_id": sid, flag: _systems[sid][flag]})


func _cmd_fill_water(command: String, args: Dictionary) -> Dictionary:
	var sid := str(args.get("system_id", ""))
	var kg := float(args.get("kg", 0.0))
	if not _systems.has(sid) or kg < 0.0:
		return _err(command, "not_found" if not _systems.has(sid) else "invalid_args")
	if float(_accounts["inv.water_kg"]) + 1e-12 < kg:
		return _err(command, "insufficient")
	_accounts["inv.water_kg"] = float(_accounts["inv.water_kg"]) - kg
	_systems[sid]["water_kg"] = float(_systems[sid]["water_kg"]) + kg
	return _ok(command, {"sys_water_kg": _systems[sid]["water_kg"]})


func _cmd_dose(command: String, args: Dictionary) -> Dictionary:
	var sid := str(args.get("system_id", ""))
	var e := str(args.get("E", ""))
	var mol := float(args.get("mol", 0.0))
	if not _systems.has(sid) or not WatneyUnits.ELEMENTS.has(e) or mol < 0.0:
		return _err(command, "invalid_args" if sid == "" or not WatneyUnits.ELEMENTS.has(e) else "not_found")
	var inv_key := "inv.nutrient_%s_mol" % e
	if float(_accounts[inv_key]) + 1e-12 < mol:
		return _err(command, "insufficient")
	_accounts[inv_key] = float(_accounts[inv_key]) - mol
	_systems[sid]["nutrients"][e] = float(_systems[sid]["nutrients"][e]) + mol
	return _ok(command, {"E": e, "sys_mol": _systems[sid]["nutrients"][e]})


func _cmd_plant_sow(command: String, args: Dictionary) -> Dictionary:
	var pid := str(args.get("plant_id", ""))
	var sid := str(args.get("system_id", ""))
	var crop_id := str(args.get("crop_id", "lettuce"))
	if pid == "" or sid == "":
		return _err(command, "invalid_args")
	if _plants.has(pid):
		return _err(command, "illegal_state")
	if not _systems.has(sid):
		return _err(command, "not_found")
	if not _cultivars.has(crop_id):
		return _err(command, "invalid_args")
	var cultivar: Cultivar = _cultivars[crop_id]
	var plant: Dictionary = CropStep.make_plant(pid, sid, crop_id, cultivar)
	# Seed tissue nutrients are an explicit scenario endowment (not silent mid-run creation).
	var endowed := 0.0
	for e in WatneyUnits.ELEMENTS:
		endowed += float(plant["%s_mol" % e])
	_accounts["source.tutorial_mol"] = float(_accounts.get("source.tutorial_mol", 0.0)) + endowed
	_plants[pid] = plant
	return _ok(command, {"plant_id": pid, "crop_id": crop_id})


func _cmd_plant_move(command: String, args: Dictionary, to_inventory: bool) -> Dictionary:
	var pid := str(args.get("plant_id", ""))
	if not _plants.has(pid):
		return _err(command, "not_found")
	var pl: Dictionary = _plants[pid]
	var s_kg: float = float(pl["structural_kg"])
	var w_kg: float = float(pl["tissue_water_kg"])
	if to_inventory:
		_accounts["inv.biomass_structural_kg"] = float(_accounts["inv.biomass_structural_kg"]) + s_kg
		_accounts["inv.biomass_water_kg"] = float(_accounts["inv.biomass_water_kg"]) + w_kg
		for e in WatneyUnits.ELEMENTS:
			var k := "inv.biomass.%s_mol" % e
			_accounts[k] = float(_accounts[k]) + float(pl["%s_mol" % e])
	else:
		_accounts["sink.waste_structural_kg"] = float(_accounts["sink.waste_structural_kg"]) + s_kg
		_accounts["sink.waste_water_kg"] = float(_accounts["sink.waste_water_kg"]) + w_kg
		for e in WatneyUnits.ELEMENTS:
			var k2 := "sink.waste.%s_mol" % e
			_accounts[k2] = float(_accounts[k2]) + float(pl["%s_mol" % e])
	_plants.erase(pid)
	return _ok(command, {"plant_id": pid})


func _plant_observation(pid: String) -> Dictionary:
	var pl: Dictionary = _plants[pid]
	var stage: String = str(pl["stage"])
	var display_map := {
		"germinating": "Sprouting",
		"vegetative": "Growing",
		"harvestable": "Ready to cut",
		"senescent": "Aging",
	}
	var display: String = str(display_map.get(stage, stage))
	if not bool(pl["alive"]):
		display = "Dead"
	return {
		"plant_id": pid,
		"crop_id": pl["crop_id"],
		"alive": pl["alive"],
		"stage_display": display,
		"fresh_g": WatneyUnits.fresh_g(float(pl["structural_kg"]), float(pl["tissue_water_kg"])),
		"stress_hours": pl["stress_hours"],
	}


func _step_dt(dt_h: float) -> void:
	# Snapshot system nutrient/water pools; apply plant deltas sequentially.
	for pid in _plants.keys():
		var pl: Dictionary = _plants[pid]
		var sid: String = str(pl["system_id"])
		if not _systems.has(sid):
			continue
		var sys: Dictionary = _systems[sid]
		var crop_id: String = str(pl["crop_id"])
		if not _cultivars.has(crop_id):
			continue
		var cultivar: Cultivar = _cultivars[crop_id]
		var env: Dictionary = {
			"par_mol_m2_s": float(sys["par_mol_m2_s"]),
			"temp_C": float(sys["temp_C"]),
			"relative_humidity": float(sys["relative_humidity"]),
			"co2_ppm": float(sys["co2_ppm"]),
			"do_mg_L": float(sys["do_mg_L"]),
			"light_on": bool(sys["light_on"]),
			"pump_on": bool(sys["pump_on"]),
			"sys_water_kg": float(sys["water_kg"]),
			"sys_nutrients": (sys["nutrients"] as Dictionary).duplicate(),
		}
		var deltas: Dictionary = CropStep.step(pl, cultivar, env, dt_h)
		sys["water_kg"] = float(sys["water_kg"]) + float(deltas["sys_water_kg"])
		_accounts["atm.condensate_kg"] = float(_accounts["atm.condensate_kg"]) + float(deltas["condensate_kg"])
		_accounts["atm.co2_mol"] = float(_accounts["atm.co2_mol"]) + float(deltas["co2_mol"])
		_accounts["atm.o2_mol"] = float(_accounts["atm.o2_mol"]) + float(deltas["o2_mol"])
		var nut_delta: Dictionary = deltas["nutrients"]
		for e in WatneyUnits.ELEMENTS:
			sys["nutrients"][e] = float(sys["nutrients"][e]) + float(nut_delta[e])
		_plants[pid] = pl
		_systems[sid] = sys
