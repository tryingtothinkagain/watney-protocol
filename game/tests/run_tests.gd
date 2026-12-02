extends SceneTree
## Headless test entrypoint. Run via HOW_TO_RUN.md (Windows Godot --headless -s).
## Future tickets add cases here; keep exit 0 only when every assert passes.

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
	_run_smoke()
	print("Watney Protocol tests — %d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _run_smoke() -> void:
	assert_true(true, "harness smoke")
	assert_true(Engine.get_version_info().has("major"), "engine version readable")
