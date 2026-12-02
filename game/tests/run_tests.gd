extends SceneTree
## Headless test entrypoint. Run via HOW_TO_RUN.md (Windows Godot --headless -s).
## B2 conservation + C5 gated instrument observations.

const SimScript = preload("res://scripts/sim/sim.gd")
const Instruments = preload("res://scripts/instruments/m1_instruments.gd")
const UnitsScript = preload("res://scripts/sim/units.gd")
const EPS: float = 1e-9 ## provenance: assumed (SIM_API §5)

var _passed: int = 0
var _failed: int = 0


func assert_true(cond: bool, msg: String) -> void:
	if cond:
		_passed += 1
		print("  PASS: ", msg)
	else:
		_failed += 1
		push_error("  FAIL: %s" % msg)


func assert_near(actual: float, expected: float, msg: String, eps: float = EPS) -> void:
	assert_true(absf(actual - expected) <= eps, "%s (got %s expected %s)" % [msg, actual, expected])


func _initialize() -> void:
	print("Watney Protocol tests — start")
	_run_smoke()
	_run_b2_water_conservation()
	_run_b2_npk_conservation()
	_run_b2_no_silent_deletion()
	_run_b2_insufficient_rejects()
	_run_c5_observation_gating()
	_run_c5_instrument_payloads()
	_run_c5_no_omniscient_debug()
	print("Watney Protocol tests — %d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _run_smoke() -> void:
	assert_true(true, "harness smoke")
	assert_true(Engine.get_version_info().has("major"), "engine version readable")


func _new_sim() -> Node:
	return SimScript.new()


func _run_b2_water_conservation() -> void:
	print("B2 water conservation")
	var sim: Node = _new_sim()
	var w0: float = sim.water_total_kg()
	assert_near(w0, 0.0, "fresh ledger water total is zero")

	assert_true(sim.seed_tutorial_water(100.0)["ok"], "seed tutorial water")
	assert_near(sim.water_total_kg(), 100.0, "seed credits source.tutorial_kg")

	var r: Dictionary = sim.apply_command("inventory_add_water", {"kg": 40.0})
	assert_true(r["ok"], "inventory_add_water")
	assert_near(sim.water_total_kg(), 100.0, "add_water conserves (source→inv)")

	r = sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	assert_true(r["ok"], "system_create")
	r = sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 25.0})
	assert_true(r["ok"], "fill_system_water")
	assert_near(sim.water_total_kg(), 100.0, "fill conserves (inv→sys)")

	r = sim.apply_command("plant_sow", {
		"plant_id": "p1",
		"system_id": "lab_nft_a",
		"crop_id": "lettuce",
	})
	assert_true(r["ok"], "plant_sow")
	r = sim.post_tissue_water("p1", 2.0)
	assert_true(r["ok"], "post_tissue_water")
	assert_near(sim.water_total_kg(), 100.0, "tissue water conserves (sys→plant)")

	r = sim.post_transpiration("lab_nft_a", 3.0)
	assert_true(r["ok"], "post_transpiration")
	assert_near(sim.water_total_kg(), 100.0, "transpiration conserves (sys→condensate)")

	r = sim.apply_command("return_condensate", {"kg": 1.5})
	assert_true(r["ok"], "return_condensate")
	assert_near(sim.water_total_kg(), 100.0, "return_condensate conserves")

	r = sim.post_water_fixed_into_structure("sys.lab_nft_a.water_kg", 0.25)
	assert_true(r["ok"], "post_water_fixed_into_structure")
	assert_near(sim.water_total_kg(), 100.0, "structure-fixed water stays in conservation class")

	r = sim.apply_command("plant_harvest", {"plant_id": "p1"})
	assert_true(r["ok"], "plant_harvest")
	assert_near(sim.water_total_kg(), 100.0, "harvest conserves tissue→inv.biomass_water")

	r = sim.apply_command("dump_system", {"system_id": "lab_nft_a"})
	assert_true(r["ok"], "dump_system")
	assert_near(sim.water_total_kg(), 100.0, "dump conserves sys→sink.waste_water")

	var led: Dictionary = sim.export_ledger()
	assert_true(led["schema"] == "watney.ledger.v0", "export_ledger schema")
	assert_true(led["accounts"].has("inv.water_kg"), "export has inv.water_kg")
	assert_true(led["meta"].has("water_fixed_into_structure_kg"), "meta tracks fixed water")
	sim.free()


func _run_b2_npk_conservation() -> void:
	print("B2 N/P/K conservation")
	var sim: Node = _new_sim()
	# Seed enough shared tutorial mol for N+P+K adds (SIM_API source.tutorial_mol).
	assert_true(sim.seed_tutorial_nutrient_mol(30.0)["ok"], "seed tutorial mol")

	var before: Dictionary = {
		"N": sim.element_total_mol("N"),
		"P": sim.element_total_mol("P"),
		"K": sim.element_total_mol("K"),
	}

	for e in ["N", "P", "K"]:
		var add: Dictionary = sim.apply_command("inventory_add_nutrient", {"E": e, "mol": 5.0})
		assert_true(add["ok"], "inventory_add_nutrient %s" % e)

	# After leaving source, play totals should hold under closed transfers.
	var play_n0: float = sim.element_total_mol("N")
	var play_p0: float = sim.element_total_mol("P")
	var play_k0: float = sim.element_total_mol("K")
	assert_near(play_n0, before["N"] + 5.0, "N play total after add")
	assert_near(play_p0, before["P"] + 5.0, "P play total after add")
	assert_near(play_k0, before["K"] + 5.0, "K play total after add")

	assert_true(sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})["ok"], "system for dose")
	for e in ["N", "P", "K"]:
		var dose: Dictionary = sim.apply_command("dose_system", {
			"system_id": "lab_nft_a",
			"E": e,
			"mol": 2.0,
		})
		assert_true(dose["ok"], "dose_system %s" % e)

	assert_near(sim.element_total_mol("N"), play_n0, "N conserved after dose")
	assert_near(sim.element_total_mol("P"), play_p0, "P conserved after dose")
	assert_near(sim.element_total_mol("K"), play_k0, "K conserved after dose")

	assert_true(sim.apply_command("plant_sow", {
		"plant_id": "p1",
		"system_id": "lab_nft_a",
		"crop_id": "lettuce",
	})["ok"], "sow for uptake")

	for e in ["N", "P", "K"]:
		var up: Dictionary = sim.post_uptake("p1", e, 0.5)
		assert_true(up["ok"], "post_uptake %s" % e)

	assert_near(sim.element_total_mol("N"), play_n0, "N conserved after uptake")
	assert_near(sim.element_total_mol("P"), play_p0, "P conserved after uptake")
	assert_near(sim.element_total_mol("K"), play_k0, "K conserved after uptake")

	assert_true(sim.apply_command("plant_discard", {"plant_id": "p1"})["ok"], "plant_discard")
	assert_near(sim.element_total_mol("N"), play_n0, "N conserved after discard")
	assert_near(sim.element_total_mol("P"), play_p0, "P conserved after discard")
	assert_near(sim.element_total_mol("K"), play_k0, "K conserved after discard")

	assert_true(sim.apply_command("dump_system", {"system_id": "lab_nft_a"})["ok"], "dump nutrients")
	assert_near(sim.element_total_mol("N"), play_n0, "N conserved after dump")
	assert_near(sim.element_total_mol("P"), play_p0, "P conserved after dump")
	assert_near(sim.element_total_mol("K"), play_k0, "K conserved after dump")
	sim.free()


func _run_b2_no_silent_deletion() -> void:
	print("B2 no silent deletion")
	var sim: Node = _new_sim()
	sim.seed_tutorial_water(10.0)
	sim.apply_command("inventory_add_water", {"kg": 10.0})
	sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 10.0})
	var before: float = sim.water_total_kg()
	sim.advance_time(24.0) ## no crop model yet — must not invent water loss
	assert_near(sim.water_total_kg(), before, "advance_time without crop does not delete water")
	var led: Dictionary = sim.export_ledger()
	assert_near(float(led["accounts"]["sys.lab_nft_a.water_kg"]), 10.0, "sys water still present")
	sim.free()


func _run_b2_insufficient_rejects() -> void:
	print("B2 insufficient / unknown rejects")
	var sim: Node = _new_sim()
	var r: Dictionary = sim.apply_command("inventory_add_water", {"kg": 1.0})
	assert_true(not r["ok"] and r["error"] == "insufficient", "add_water without source → insufficient")
	r = sim.apply_command("fill_system_water", {"system_id": "missing", "kg": 1.0})
	assert_true(not r["ok"] and r["error"] == "not_found", "fill missing system → not_found")
	r = sim.apply_command("dose_system", {"system_id": "x", "E": "N", "mol": 1.0})
	assert_true(not r["ok"], "dose missing system fails")
	r = sim.apply_command("nope", {})
	assert_true(not r["ok"] and r["error"] == "unknown_command", "unknown_command")
	sim.free()


func _run_c5_observation_gating() -> void:
	print("C5 observation gating")
	var sim: Node = _new_sim()
	sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	assert_true(sim.get_observation("clock") != null, "clock always readable")
	assert_true(sim.get_observation("limits") != null, "limits always readable")
	assert_true(sim.get_observation("sys/lab_nft_a/tank") == null, "tank gated without instrument")
	assert_true(sim.get_observation("sys/lab_nft_a/atmosphere") == null, "atmosphere gated")
	assert_true(sim.get_observation("sys/lab_nft_a/condensate") == null, "condensate gated")
	assert_true(sim.get_observation("inv/summary") == null, "inventory gated")
	assert_true(sim.get_observation("plant/p1") == null, "plant gated")

	var act: Dictionary = Instruments.activate(sim, "tank_gauge", {"system_id": "lab_nft_a"})
	assert_true(act["ok"], "activate tank_gauge")
	var tank: Variant = sim.get_observation("sys/lab_nft_a/tank")
	assert_true(tank != null and typeof(tank) == TYPE_DICTIONARY, "tank readable after grant")
	assert_true(tank.has("water_L") and tank.has("ph"), "tank payload fields")
	assert_true(not tank.has("N_mol") and not tank.has("sys.lab_nft_a.N_mol"), "tank has no raw moles")
	sim.free()


func _run_c5_instrument_payloads() -> void:
	print("C5 instrument payloads")
	var sim: Node = _new_sim()
	sim.seed_tutorial_water(30.0)
	sim.seed_tutorial_nutrient_mol(5.0)
	sim.seed_cabin_co2_mol(1.0)
	sim.apply_command("inventory_add_water", {"kg": 20.0})
	sim.apply_command("inventory_add_nutrient", {"E": "N", "mol": 1.0})
	sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 10.0})
	sim.apply_command("plant_sow", {"plant_id": "p1", "system_id": "lab_nft_a", "crop_id": "lettuce"})
	sim.post_tissue_water("p1", 0.1)
	sim.post_transpiration("lab_nft_a", 1.0)

	assert_true(Instruments.activate(sim, "co2_meter", {"system_id": "lab_nft_a"})["ok"], "co2_meter")
	var atmo: Dictionary = sim.get_observation("sys/lab_nft_a/atmosphere")
	assert_true(atmo.has("co2_ppm") and not atmo.has("co2_mol"), "atmosphere exposes ppm not mol")
	var expect_ppm: float = UnitsScript.co2_ppm(1.0, 1.0, 101325.0, 22.0)
	assert_near(float(atmo["co2_ppm"]), expect_ppm, "co2_ppm matches units helper")

	assert_true(Instruments.activate(sim, "condensate_panel", {"system_id": "lab_nft_a"})["ok"], "condensate_panel")
	var cond: Dictionary = sim.get_observation("sys/lab_nft_a/condensate")
	assert_near(float(cond["condensate_L"]), 1.0, "condensate_L from atm.condensate_kg")

	assert_true(Instruments.activate(sim, "plant_inspector", {"plant_id": "p1"})["ok"], "plant_inspector")
	var plant: Dictionary = sim.get_observation("plant/p1")
	assert_true(plant["stage_display"] == "Sprouting", "stage_display mapping")
	assert_near(float(plant["fresh_g"]), 100.0, "fresh_g = tissue*1000 at zero structure")
	assert_true(not plant.has("N_mol"), "plant observation hides element moles")

	assert_true(Instruments.activate(sim, "inventory_panel", {})["ok"], "inventory_panel")
	var inv: Dictionary = sim.get_observation("inv/summary")
	assert_near(float(inv["water_kg"]), 10.0, "inv summary water")
	assert_near(float(inv["nutrient_N_mol"]), 1.0, "inv summary N")
	sim.free()


func _run_c5_no_omniscient_debug() -> void:
	print("C5 no omniscient debug in play mode")
	var sim: Node = _new_sim()
	assert_true(sim.get_observation("debug/ledger") == null, "debug/ledger gated by default")
	var bad: Dictionary = sim.apply_command("observe_grant", {
		"path": "debug/ledger",
		"instrument_id": "cheat",
	})
	assert_true(not bad["ok"] and bad["error"] == "gated", "cannot grant debug via instrument")
	sim.debug_observations_enabled = true
	var led: Variant = sim.get_observation("debug/ledger")
	assert_true(led != null and led.has("accounts"), "debug/ledger only when explicitly enabled")
	sim.free()
