extends SceneTree
## Headless test entrypoint. Run via HOW_TO_RUN.md (Windows Godot --headless -s).
## B5 adds lettuce crop response cases; keep exit 0 only when every assert passes.

var _passed: int = 0
var _failed: int = 0


func assert_true(cond: bool, msg: String) -> void:
	if cond:
		_passed += 1
		print("  PASS: ", msg)
	else:
		_failed += 1
		push_error("  FAIL: %s" % msg)


func assert_eq_f(a: float, b: float, eps: float, msg: String) -> void:
	assert_true(absf(a - b) <= eps, "%s (got %s expected %s)" % [msg, str(a), str(b)])


func _initialize() -> void:
	print("Watney Protocol tests — start")
	_run_smoke()
	_run_b5_crop()
	print("Watney Protocol tests — %d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _run_smoke() -> void:
	assert_true(true, "harness smoke")
	assert_true(Engine.get_version_info().has("major"), "engine version readable")


func _make_sim() -> Node:
	var script: Script = load("res://scripts/sim/sim.gd")
	assert_true(script != null, "sim.gd loads")
	if script == null:
		return null
	var sim: Node = script.new() as Node
	assert_true(sim != null, "sim instantiates")
	if sim == null:
		return null
	sim.call("_ready")
	return sim


func _stock_bench(sim: Node, system_id: String = "lab_nft_a") -> bool:
	if not bool(sim.apply_command("system_create", {"system_id": system_id, "kind": "nft"})["ok"]):
		assert_true(false, "system_create %s" % system_id)
		return false
	sim.apply_command("inventory_add_water", {"kg": 20.0})
	sim.apply_command("fill_system_water", {"system_id": system_id, "kg": 10.0})
	for e in ["N", "P", "K", "Ca", "Mg", "S", "Fe"]:
		var mol := 5.0
		if e == "Fe":
			mol = 0.05
		sim.apply_command("inventory_add_nutrient", {"E": e, "mol": mol})
		sim.apply_command("dose_system", {"system_id": system_id, "E": e, "mol": mol})
	return true


func _run_b5_crop() -> void:
	print("B5 crop model cases")
	_test_cultivar_loads()
	_test_grows_under_bpc_light()
	_test_dark_grows_less()
	_test_dry_tank_stresses()
	_test_nutrient_starvation_slows()
	_test_reaches_harvestable_thermal()


func _test_cultivar_loads() -> void:
	var c: Cultivar = Cultivar.load_from_path("res://data/cultivars/lettuce.json")
	assert_true(c.id == "lettuce", "cultivar id lettuce")
	assert_true(c.get_f("rue_kg_structural_per_mol_par") > 0.0, "RUE present")
	assert_eq_f(c.get_f("rue_kg_structural_per_mol_par"), 0.00046, 1e-12, "E1 RUE unchanged")
	assert_eq_f(c.get_f("harvestable_deg_h"), 13200.0, 1e-6, "harvestable deg-h")


func _test_grows_under_bpc_light() -> void:
	var sim := _make_sim()
	if sim == null:
		return
	assert_true(_stock_bench(sim), "lit bench stocked")
	assert_true(sim.apply_command("plant_sow", {
		"plant_id": "L1", "system_id": "lab_nft_a", "crop_id": "lettuce"
	})["ok"], "sow L1")
	var before: Dictionary = sim.get_observation("debug/plant/L1")
	var mass0 := float(before["structural_kg"])
	sim.advance_time(24.0 * 15.0)
	var after: Dictionary = sim.get_observation("debug/plant/L1")
	assert_true(bool(after["alive"]), "alive after 15d lit")
	assert_true(
		float(after["structural_kg"]) > mass0 * 10.0,
		"structural grows under light (start=%s end=%s)" % [str(mass0), str(after["structural_kg"])]
	)
	assert_true(str(after["stage"]) != "germinating", "emerged by day 15")
	sim.free()


func _test_dark_grows_less() -> void:
	var lit := _make_sim()
	if lit == null:
		return
	_stock_bench(lit, "s_lit")
	lit.apply_command("plant_sow", {"plant_id": "A", "system_id": "s_lit", "crop_id": "lettuce"})
	lit.apply_command("system_set_light", {"system_id": "s_lit", "on": true})
	lit.advance_time(24.0 * 15.0)
	var mass_lit := float(lit.get_observation("debug/plant/A")["structural_kg"])

	var dark := _make_sim()
	if dark == null:
		lit.free()
		return
	_stock_bench(dark, "s_dark")
	dark.apply_command("plant_sow", {"plant_id": "B", "system_id": "s_dark", "crop_id": "lettuce"})
	dark.apply_command("system_set_light", {"system_id": "s_dark", "on": false})
	dark.advance_time(24.0 * 15.0)
	var mass_dark := float(dark.get_observation("debug/plant/B")["structural_kg"])

	assert_true(mass_lit > mass_dark * 5.0, "light >> dark structural after 15d (lit=%s dark=%s)" % [str(mass_lit), str(mass_dark)])
	lit.free()
	dark.free()


func _test_dry_tank_stresses() -> void:
	var sim := _make_sim()
	if sim == null:
		return
	assert_true(sim.apply_command("system_create", {"system_id": "dry", "kind": "nft"})["ok"], "dry system")
	for e in ["N", "P", "K"]:
		sim.apply_command("inventory_add_nutrient", {"E": e, "mol": 2.0})
		sim.apply_command("dose_system", {"system_id": "dry", "E": e, "mol": 2.0})
	sim.apply_command("plant_sow", {"plant_id": "D1", "system_id": "dry", "crop_id": "lettuce"})
	sim.apply_command("inventory_add_water", {"kg": 0.001})
	sim.apply_command("fill_system_water", {"system_id": "dry", "kg": 0.001})
	sim.advance_time(24.0 * 15.0)
	var mass_dry := float(sim.get_observation("debug/plant/D1")["structural_kg"])

	var wet := _make_sim()
	if wet == null:
		sim.free()
		return
	_stock_bench(wet, "wet")
	wet.apply_command("plant_sow", {"plant_id": "W1", "system_id": "wet", "crop_id": "lettuce"})
	wet.advance_time(24.0 * 15.0)
	var mass_wet := float(wet.get_observation("debug/plant/W1")["structural_kg"])
	assert_true(mass_wet > mass_dry * 2.0, "watered plant outgrows dry tank (wet=%s dry=%s)" % [str(mass_wet), str(mass_dry)])
	sim.free()
	wet.free()


func _test_nutrient_starvation_slows() -> void:
	var fed := _make_sim()
	if fed == null:
		return
	_stock_bench(fed, "fed")
	fed.apply_command("plant_sow", {"plant_id": "F1", "system_id": "fed", "crop_id": "lettuce"})
	fed.advance_time(24.0 * 20.0)
	var mass_fed := float(fed.get_observation("debug/plant/F1")["structural_kg"])

	var starved := _make_sim()
	if starved == null:
		fed.free()
		return
	assert_true(starved.apply_command("system_create", {"system_id": "starve", "kind": "nft"})["ok"], "starve system")
	starved.apply_command("inventory_add_water", {"kg": 10.0})
	starved.apply_command("fill_system_water", {"system_id": "starve", "kg": 10.0})
	starved.apply_command("plant_sow", {"plant_id": "S1", "system_id": "starve", "crop_id": "lettuce"})
	starved.advance_time(24.0 * 20.0)
	var mass_starved := float(starved.get_observation("debug/plant/S1")["structural_kg"])

	assert_true(mass_fed > mass_starved * 2.0, "nutrients raise structural vs starvation (fed=%s starved=%s)" % [str(mass_fed), str(mass_starved)])
	fed.free()
	starved.free()


func _test_reaches_harvestable_thermal() -> void:
	var sim := _make_sim()
	if sim == null:
		return
	_stock_bench(sim, "bench")
	sim.apply_command("plant_sow", {"plant_id": "H1", "system_id": "bench", "crop_id": "lettuce"})
	sim.advance_time(24.0 * 29.0)
	var pl: Dictionary = sim.get_observation("debug/plant/H1")
	assert_true(str(pl["stage"]) == "harvestable" or str(pl["stage"]) == "senescent", "harvestable by day 29")
	assert_true(bool(pl["alive"]), "alive at harvest window")
	var obs: Variant = sim.get_observation("plant/H1")
	assert_true(typeof(obs) == TYPE_DICTIONARY and str(obs["stage_display"]) != "", "plant observation present")
	sim.free()
