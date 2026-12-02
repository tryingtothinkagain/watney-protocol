extends SceneTree
## Headless tests: A3 harness + B2 conservation + B1 time hooks + D6 dry-tank interrupt.

const SimScript = preload("res://scripts/sim/sim.gd")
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
	_run_b1_time_hooks()
	_run_d6_dry_tank_interrupt()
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
	assert_true(sim.seed_tutorial_nutrient_mol(30.0)["ok"], "seed tutorial mol")

	var before: Dictionary = {
		"N": sim.element_total_mol("N"),
		"P": sim.element_total_mol("P"),
		"K": sim.element_total_mol("K"),
	}

	for e in ["N", "P", "K"]:
		var add: Dictionary = sim.apply_command("inventory_add_nutrient", {"E": e, "mol": 5.0})
		assert_true(add["ok"], "inventory_add_nutrient %s" % e)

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
	## Pump off / no plants → D6 stub draw inactive; advance must not invent loss.
	var before: float = sim.water_total_kg()
	sim.advance_time(24.0)
	assert_near(sim.water_total_kg(), before, "advance_time without draw does not delete water")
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


func _run_b1_time_hooks() -> void:
	print("B1 time hooks")
	var sim: Node = _new_sim()
	assert_true(sim.apply_command("pause_set", {"paused": true})["ok"], "pause_set")
	var walk: Dictionary = sim.tick_walk(60.0)
	assert_true(not bool(walk.get("advanced", true)), "tick_walk paused")
	assert_true(sim.apply_command("pause_set", {"paused": false})["ok"], "unpause")
	assert_true(sim.apply_command("time_scale_set", {"scale": 3600.0})["ok"], "time_scale_set")
	var t0: float = sim.time_h
	walk = sim.tick_walk(1.0)
	assert_true(bool(walk.get("advanced", false)), "tick_walk advances")
	assert_near(sim.time_h, t0 + 1.0, "walk scale 1s→1h at scale 3600")
	assert_true(sim.apply_command("sleep_reserve", {"hours": 3.0})["ok"], "sleep_reserve")
	var before: float = sim.time_h
	var skip: Dictionary = sim.apply_command("bunk_skip", {})
	assert_true(skip["ok"], "bunk_skip from reservation")
	assert_near(sim.time_h, before + 3.0, "bunk_skip advanced 3h (idle system)")
	sim.free()


func _run_d6_dry_tank_interrupt() -> void:
	print("D6 dry-tank interrupt")
	var sim: Node = _new_sim()
	sim.seed_tutorial_water(50.0)
	sim.apply_command("inventory_add_water", {"kg": 50.0})
	sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 2.0})
	sim.apply_command("plant_sow", {"plant_id": "p1", "system_id": "lab_nft_a", "crop_id": "lettuce"})
	sim.apply_command("system_set_pump", {"system_id": "lab_nft_a", "on": true})

	var w0: float = sim.water_total_kg()
	var t0: float = sim.time_h
	## Stub draw 1 kg/h → dry at +2h; bunk 24h must truncate.
	var skip: Dictionary = sim.apply_command("bunk_skip", {"hours": 24.0})
	assert_true(skip["ok"], "bunk_skip ok")
	assert_true(bool(skip["data"]["interrupted"]), "dry_tank interrupted skip")
	assert_near(float(skip["data"]["advanced_h"]), 2.0, "truncated after 2h")
	assert_near(sim.time_h, t0 + 2.0, "clock at dry moment")
	var interrupts: Array = skip["data"]["interrupts"]
	assert_true(interrupts.size() == 1, "one interrupt")
	assert_true(str(interrupts[0]["payload"]["code"]) == "dry_tank", "payload code dry_tank")
	assert_true(str(interrupts[0]["payload"]["system_id"]) == "lab_nft_a", "payload system_id")
	assert_near(sim.water_total_kg(), w0, "dry-tank draw conserves water")
	var led: Dictionary = sim.export_ledger()
	assert_near(float(led["accounts"]["sys.lab_nft_a.water_kg"]), 0.0, "tank empty at wake")
	assert_true(float(led["accounts"]["atm.condensate_kg"]) >= 2.0 - EPS, "water moved to condensate")

	## Already dry + drawing → wake with zero advance.
	var t1: float = sim.time_h
	var again: Dictionary = sim.apply_command("bunk_skip", {"hours": 8.0})
	assert_true(again["ok"], "already-dry bunk_skip ok")
	assert_true(bool(again["data"]["interrupted"]), "already-dry interrupted")
	assert_near(float(again["data"]["advanced_h"]), 0.0, "already-dry advanced_h 0")
	assert_near(sim.time_h, t1, "clock unchanged when already dry")

	## Pump off → no dry-tank draw / no interrupt over long skip.
	sim.apply_command("system_set_pump", {"system_id": "lab_nft_a", "on": false})
	## Refill for idle skip check
	sim.seed_tutorial_water(5.0)
	sim.apply_command("inventory_add_water", {"kg": 5.0})
	sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 5.0})
	var idle_before: float = sim.time_h
	var idle_w: float = sim.water_total_kg()
	var idle: Dictionary = sim.apply_command("bunk_skip", {"hours": 10.0})
	assert_true(idle["ok"] and not bool(idle["data"]["interrupted"]), "pump-off skip uninterrupted")
	assert_near(sim.time_h, idle_before + 10.0, "full skip when not drawing")
	assert_near(sim.water_total_kg(), idle_w, "no invented water loss when pump off")
	sim.free()
