extends SceneTree
## Headless tests — B1 time / bunk-skip hooks. Exit 0 only when all asserts pass.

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
	_run_b1_time_hooks()
	print("Watney Protocol tests — %d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _run_b1_time_hooks() -> void:
	var sim: Node = SimScript.new()
	root.add_child(sim)

	# Pause + scale + clock observation
	var pause_res: Dictionary = sim.apply_command("pause_set", {"paused": true})
	assert_true(bool(pause_res.get("ok", false)), "pause_set ok")
	assert_true(sim.paused == true, "paused flag true")

	var scale_res: Dictionary = sim.apply_command("time_scale_set", {"scale": 8.0})
	assert_true(bool(scale_res.get("ok", false)), "time_scale_set ok")
	assert_true(is_equal_approx(sim.time_scale, 8.0), "time_scale 8")

	var bad_scale: Dictionary = sim.apply_command("time_scale_set", {"scale": 0.0})
	assert_true(not bool(bad_scale.get("ok", true)), "time_scale_set rejects <= 0")

	var clock: Variant = sim.get_observation("clock")
	assert_true(typeof(clock) == TYPE_DICTIONARY, "clock observation dict")
	assert_true(bool(clock["paused"]) == true and is_equal_approx(float(clock["time_scale"]), 8.0), "clock mirrors pause/scale")

	# Walk tick respects pause
	var t0: float = sim.time_h
	var walk_paused: Dictionary = sim.tick_walk(60.0)
	assert_true(bool(walk_paused.get("ok", false)), "tick_walk ok while paused")
	assert_true(not bool(walk_paused.get("advanced", true)), "tick_walk does not advance while paused")
	assert_true(is_equal_approx(sim.time_h, t0), "time_h unchanged while paused walk")

	sim.apply_command("pause_set", {"paused": false})
	sim.apply_command("time_scale_set", {"scale": 3600.0})  # 1 real second -> 1 habitat hour
	var walk: Dictionary = sim.tick_walk(1.0)
	assert_true(bool(walk.get("advanced", false)), "tick_walk advances when unpaused")
	assert_true(is_equal_approx(sim.time_h, t0 + 1.0), "walk scale applies time_scale")

	# Sleep reservation stub
	var reserve: Dictionary = sim.apply_command("sleep_reserve", {"hours": 6.0, "reason": "bunk"})
	assert_true(bool(reserve.get("ok", false)), "sleep_reserve ok")
	var sleep_obs: Variant = sim.get_observation("sleep")
	assert_true(typeof(sleep_obs) == TYPE_DICTIONARY and bool(sleep_obs["active"]), "sleep observation active")
	assert_true(is_equal_approx(float(sleep_obs["hours"]), 6.0), "sleep hours 6")

	# bunk_skip uses reservation hours when args omit hours
	var before_skip: float = sim.time_h
	var skip: Dictionary = sim.apply_command("bunk_skip", {})
	assert_true(bool(skip.get("ok", false)), "bunk_skip from reservation ok")
	assert_true(is_equal_approx(sim.time_h, before_skip + 6.0), "bunk_skip advanced 6h")
	assert_true(not bool(sim.get_observation("sleep")["active"]), "reservation cleared after skip")

	# bunk_skip works while paused (explicit downtime path)
	sim.apply_command("pause_set", {"paused": true})
	var mid: float = sim.time_h
	var skip_paused: Dictionary = sim.apply_command("bunk_skip", {"hours": 2.0})
	assert_true(bool(skip_paused.get("ok", false)), "bunk_skip while paused ok")
	assert_true(is_equal_approx(sim.time_h, mid + 2.0), "bunk_skip advances while paused")

	# Interrupt truncation hook (D6 will register real alerts)
	sim.clear_interrupts()
	var sched: Dictionary = sim.schedule_interrupt("alert.dry_tank", sim.time_h + 1.5, "alert", {"system_id": "lab_nft_a"})
	assert_true(bool(sched.get("ok", false)), "schedule_interrupt ok")
	var start: float = sim.time_h
	var truncated: Dictionary = sim.apply_command("bunk_skip", {"hours": 8.0})
	assert_true(bool(truncated.get("ok", false)), "truncated bunk_skip ok")
	assert_true(bool(truncated["data"].get("interrupted", false)), "bunk_skip reports interrupted")
	assert_true(is_equal_approx(sim.time_h, start + 1.5), "bunk_skip truncated to interrupt")
	var interrupts: Array = truncated["data"].get("interrupts", [])
	assert_true(interrupts.size() == 1 and str(interrupts[0]["id"]) == "alert.dry_tank", "interrupt payload returned")

	sim.queue_free()
