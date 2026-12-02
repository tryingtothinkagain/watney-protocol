extends SceneTree
## Headless test entrypoint. Run via HOW_TO_RUN.md (Windows Godot --headless -s).
## A4: save format v0 roundtrip stub. Keep exit 0 only when every assert passes.

const SimScript = preload("res://scripts/sim/sim.gd")

var _passed: int = 0
var _failed: int = 0


func assert_true(cond: bool, msg: String) -> void:
	if cond:
		_passed += 1
		print("  PASS: ", msg)
	else:
		_failed += 1
		push_error("  FAIL: %s" % msg)


func _initialize() -> void:
	print("Watney Protocol tests — start")
	_run_save_roundtrip()
	print("Watney Protocol tests — %d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _run_save_roundtrip() -> void:
	var sim: Node = SimScript.new()
	root.add_child(sim)

	# Fixture: minimal conserved-looking accounts (full Alpha set is B2+).
	sim.time_h = 12.5
	sim.paused = true
	sim.time_scale = 2.0
	sim.accounts = {
		"inv.water_kg": 100.0,
		"atm.co2_mol": 40.0,
		"sys.lab_nft_a.water_kg": 12.0,
		"sys.lab_nft_a.N_mol": 0.5,
		"sys.lab_nft_a.pump_on": true,
		"plant.p1.structural_kg": 0.01,
		"plant.p1.alive": true,
		"plant.p1.stage": "vegetative",
		"plant.p1.system_id": "lab_nft_a",
		"plant.p1.crop_id": "lettuce",
	}
	sim.meta = {
		"crop_ids": ["lettuce"],
		"system_ids": ["lab_nft_a"],
		"plant_ids": ["p1"],
	}

	var blob: Dictionary = sim.export_save({"camera_yaw": 1.25})
	assert_true(str(blob.get("schema", "")) == "watney.save.v0", "export_save schema watney.save.v0")
	assert_true(blob.has("sim") and blob.has("clock"), "export_save has sim+clock")

	var ledger_before: Dictionary = (blob["sim"] as Dictionary).duplicate(true)

	# Mutate live state so import must actually restore.
	sim.time_h = 0.0
	sim.paused = false
	sim.time_scale = 1.0
	sim.accounts = {}
	sim.meta = {"crop_ids": [], "system_ids": [], "plant_ids": []}

	var result: Dictionary = sim.import_save(blob)
	assert_true(bool(result.get("ok", false)), "import_save ok")
	assert_true(result.get("error", "x") == null, "import_save error null")

	var ledger_after: Dictionary = sim.export_ledger()
	assert_true(_dict_equal(ledger_before, ledger_after), "export_ledger roundtrips after import_save")
	assert_true(sim.paused == true, "clock.paused restored")
	assert_true(is_equal_approx(sim.time_scale, 2.0), "clock.time_scale restored")

	# Reject unknown schema without corrupting state.
	var bad := {"schema": "watney.save.v999", "sim": ledger_before, "clock": {"paused": false, "time_scale": 1.0}}
	var reject: Dictionary = sim.import_save(bad)
	assert_true(not bool(reject.get("ok", true)), "unknown_schema rejected")
	assert_true(str(reject.get("error", "")) == "unknown_schema", "unknown_schema error code")
	assert_true(_dict_equal(ledger_before, sim.export_ledger()), "failed import leaves ledger intact")

	sim.queue_free()


func _dict_equal(a: Variant, b: Variant) -> bool:
	if typeof(a) != typeof(b):
		return false
	if typeof(a) == TYPE_DICTIONARY:
		var da: Dictionary = a
		var db: Dictionary = b
		if da.size() != db.size():
			return false
		for k in da.keys():
			if not db.has(k):
				return false
			if not _dict_equal(da[k], db[k]):
				return false
		return true
	if typeof(a) == TYPE_ARRAY:
		var aa: Array = a
		var ab: Array = b
		if aa.size() != ab.size():
			return false
		for i in aa.size():
			if not _dict_equal(aa[i], ab[i]):
				return false
		return true
	if typeof(a) == TYPE_FLOAT or typeof(b) == TYPE_FLOAT:
		return is_equal_approx(float(a), float(b))
	return a == b
