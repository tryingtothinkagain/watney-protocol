class_name WatneyLedger
extends RefCounted
## Named-account ledger (SIM_API §4). No silent mass/mole deletion.

## Alpha element set (SIM_API §4.4). B2 conservation tests cover N/P/K first.
const ELEMENTS: Array[String] = ["N", "P", "K", "Ca", "Mg", "S", "Fe"]
const CONSERVED_ELEMENTS: Array[String] = ["N", "P", "K"]

## Absolute epsilon for hour-step conservation (SIM_API §5). provenance: assumed
const EPS: float = 1e-9

## Dilute NFT solution density for L↔kg display helpers. provenance: assumed (SIM_API §2)
const DENSITY_KG_PER_L: float = 1.0

const SCHEMA: String = "watney.ledger.v0"

var accounts: Dictionary = {} ## account.id -> number|bool|string
## Water mass fixed into CH₂O structure (SIM_API §4.5 / §5). Explicit, not silent loss.
var water_fixed_into_structure_kg: float = 0.0

var system_ids: Array[String] = []
var plant_ids: Array[String] = []


func _init() -> void:
	_ensure_globals()


func _ensure_globals() -> void:
	_set_num("atm.co2_mol", 0.0)
	_set_num("atm.o2_mol", 0.0)
	_set_num("atm.condensate_kg", 0.0)
	_set_num("inv.water_kg", 0.0)
	_set_num("inv.biomass_structural_kg", 0.0)
	_set_num("inv.biomass_water_kg", 0.0)
	_set_num("sink.waste_structural_kg", 0.0)
	_set_num("sink.waste_water_kg", 0.0)
	_set_num("source.tutorial_kg", 0.0)
	_set_num("source.tutorial_mol", 0.0)
	for e in ELEMENTS:
		_set_num("inv.nutrient_%s_mol" % e, 0.0)
		_set_num("inv.biomass.%s_mol" % e, 0.0)
		_set_num("sink.waste.%s_mol" % e, 0.0)


func has_account(id: String) -> bool:
	return accounts.has(id)


func get_num(id: String) -> float:
	if not accounts.has(id):
		push_error("WatneyLedger: unknown account '%s'" % id)
		return 0.0
	var v: Variant = accounts[id]
	if typeof(v) == TYPE_FLOAT or typeof(v) == TYPE_INT:
		return float(v)
	push_error("WatneyLedger: account '%s' is not numeric" % id)
	return 0.0


func get_variant(id: String) -> Variant:
	if not accounts.has(id):
		return null
	return accounts[id]


func _set_num(id: String, value: float) -> void:
	accounts[id] = value


func _set_state(id: String, value: Variant) -> void:
	accounts[id] = value


## Explicit transfer between named numeric accounts. Rejects unknowns and overdrafts.
func transfer(from_id: String, to_id: String, amount: float) -> Dictionary:
	if amount < 0.0:
		return {"ok": false, "error": "invalid_args"}
	if amount == 0.0:
		return {"ok": true, "error": null}
	if not accounts.has(from_id) or not accounts.has(to_id):
		return {"ok": false, "error": "not_found"}
	if typeof(accounts[from_id]) != TYPE_FLOAT and typeof(accounts[from_id]) != TYPE_INT:
		return {"ok": false, "error": "illegal_state"}
	if typeof(accounts[to_id]) != TYPE_FLOAT and typeof(accounts[to_id]) != TYPE_INT:
		return {"ok": false, "error": "illegal_state"}
	var from_bal: float = float(accounts[from_id])
	if from_bal + EPS < amount:
		return {"ok": false, "error": "insufficient"}
	accounts[from_id] = from_bal - amount
	accounts[to_id] = float(accounts[to_id]) + amount
	return {"ok": true, "error": null}


## Credit water into CH₂O structure bookkeeping (leaves H₂O play pools).
func fix_water_into_structure(from_water_account: String, kg: float) -> Dictionary:
	if kg < 0.0:
		return {"ok": false, "error": "invalid_args"}
	if kg == 0.0:
		return {"ok": true, "error": null}
	if not accounts.has(from_water_account):
		return {"ok": false, "error": "not_found"}
	var bal: float = get_num(from_water_account)
	if bal + EPS < kg:
		return {"ok": false, "error": "insufficient"}
	accounts[from_water_account] = bal - kg
	water_fixed_into_structure_kg += kg
	return {"ok": true, "error": null}


func create_system(system_id: String) -> Dictionary:
	if system_id.is_empty():
		return {"ok": false, "error": "invalid_args"}
	var prefix: String = "sys.%s." % system_id
	if accounts.has(prefix + "water_kg"):
		return {"ok": false, "error": "illegal_state"}
	_set_num(prefix + "water_kg", 0.0)
	for e in ELEMENTS:
		_set_num(prefix + "%s_mol" % e, 0.0)
	_set_num(prefix + "ph", 6.0) ## provenance: placeholder (Alpha default; not a mass account)
	_set_state(prefix + "pump_on", false)
	_set_state(prefix + "light_on", false)
	_set_num(prefix + "air_volume_m3", 1.0) ## provenance: placeholder
	_set_num(prefix + "pressure_Pa", 101325.0) ## provenance: assumed (Earth-standard cabin)
	_set_num(prefix + "temp_C", 22.0) ## provenance: placeholder
	if not system_ids.has(system_id):
		system_ids.append(system_id)
	return {"ok": true, "error": null}


func create_plant(plant_id: String, system_id: String, crop_id: String) -> Dictionary:
	if plant_id.is_empty() or system_id.is_empty() or crop_id.is_empty():
		return {"ok": false, "error": "invalid_args"}
	if not system_ids.has(system_id):
		return {"ok": false, "error": "not_found"}
	var prefix: String = "plant.%s." % plant_id
	if accounts.has(prefix + "structural_kg"):
		return {"ok": false, "error": "illegal_state"}
	_set_num(prefix + "structural_kg", 0.0)
	_set_num(prefix + "tissue_water_kg", 0.0)
	for e in ELEMENTS:
		_set_num(prefix + "%s_mol" % e, 0.0)
	_set_state(prefix + "alive", true)
	_set_state(prefix + "stage", "germinating")
	_set_state(prefix + "system_id", system_id)
	_set_state(prefix + "crop_id", crop_id)
	_set_num(prefix + "stress_hours", 0.0)
	if not plant_ids.has(plant_id):
		plant_ids.append(plant_id)
	return {"ok": true, "error": null}


func remove_plant_accounts(plant_id: String) -> void:
	var prefix: String = "plant.%s." % plant_id
	var keys: Array = accounts.keys()
	for k in keys:
		if String(k).begins_with(prefix):
			accounts.erase(k)
	plant_ids.erase(plant_id)


## H₂O conservation class total (SIM_API §5.1), including structure-fixed water and sources.
func total_water_kg() -> float:
	var total: float = water_fixed_into_structure_kg
	total += get_num("atm.condensate_kg")
	total += get_num("inv.water_kg")
	total += get_num("inv.biomass_water_kg")
	total += get_num("sink.waste_water_kg")
	total += get_num("source.tutorial_kg")
	for sid in system_ids:
		total += get_num("sys.%s.water_kg" % sid)
	for pid in plant_ids:
		total += get_num("plant.%s.tissue_water_kg" % pid)
	return total


## Element E conservation class total (SIM_API §5.2), including tutorial source pool.
func total_element_mol(element: String) -> float:
	var total: float = 0.0
	total += get_num("inv.nutrient_%s_mol" % element)
	total += get_num("inv.biomass.%s_mol" % element)
	total += get_num("sink.waste.%s_mol" % element)
	# Tutorial nutrient credits share one source.tutorial_mol pool (SIM_API §6.2).
	# Per-element conservation of *play* accounts excludes that pool; callers that
	# seed via inventory_add_nutrient should snapshot before/after that command
	# using play_element_mol, or include the mol drawn from source in the check.
	for sid in system_ids:
		total += get_num("sys.%s.%s_mol" % [sid, element])
	for pid in plant_ids:
		total += get_num("plant.%s.%s_mol" % [pid, element])
	return total


## Play-side element moles only (no source.tutorial_mol). Constant under closed transfers.
func play_element_mol(element: String) -> float:
	return total_element_mol(element)


func export_accounts() -> Dictionary:
	return accounts.duplicate(true)


func snapshot_meta() -> Dictionary:
	return {
		"crop_ids": ["lettuce"],
		"system_ids": system_ids.duplicate(),
		"plant_ids": plant_ids.duplicate(),
		"water_fixed_into_structure_kg": water_fixed_into_structure_kg,
		"density_kg_per_L": DENSITY_KG_PER_L,
		"density_provenance": "assumed",
		"eps": EPS,
		"eps_provenance": "assumed",
	}
