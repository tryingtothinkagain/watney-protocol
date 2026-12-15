extends SceneTree
## Headless verification for:
## 1. Zero-cost polished aerospace stainless-steel vanity mirrors across all 6 hygiene rooms
##    (ZERO SubViewports, ZERO Camera3Ds, _process/_physics_process disabled, metallic >= 0.9, roughness <= 0.1).
## 2. Restored hygiene room ambient lighting across all 6 hygiene pods (H1/H2/H3 hygiene_w & hygiene_e):
##    - Clean fractional ambient spill from lit hallway when lights are OFF and door opens.
##    - Full bright illumination + ambient ReflectionProbe + non-shadow soft bounce fill when VANITY turns ON.
##    - On-screen ReflectionProbe atlas priming guard (never permanently drops unprimed off-screen probes).

const PlanarMirrorScript := preload("res://scripts/site/planar_mirror.gd")

var _failures := 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _find_mirrors(n: Node, out: Array[Node3D]) -> void:
	if n.get_script() == PlanarMirrorScript:
		out.append(n as Node3D)
	for c in n.get_children():
		_find_mirrors(c, out)


func _count_type_in_subtree(n: Node, type_name: String) -> int:
	var c := 1 if n.is_class(type_name) else 0
	for ch in n.get_children():
		c += _count_type_in_subtree(ch, type_name)
	return c


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame
		await process_frame

	var player := scene.get_node("WalkPlayer") as CharacterBody3D
	if player != null:
		player.set_physics_process(false)
		player.set_process(false)
		player.set_process_input(false)
		player.set_process_unhandled_input(false)
		player.global_position = Vector3(0.0, 20.0, 0.0)

	print("[Test 1] Zero-cost polished stainless-steel vanity mirror audit across all 6 hygiene pods...")
	var mirrors: Array[Node3D] = []
	_find_mirrors(scene, mirrors)
	_assert(mirrors.size() == 6, "Found all 6 hab hygiene vanity mirrors (got %d)" % mirrors.size())

	for m: Node3D in mirrors:
		var mpath := String(m.get_path())
		var sv_cnt := _count_type_in_subtree(m, "SubViewport")
		var cam_cnt := _count_type_in_subtree(m, "Camera3D")
		var glass := m.get_node_or_null("MirrorGlass") as MeshInstance3D
		var mat := glass.material_override as StandardMaterial3D if glass != null else null
		_assert(sv_cnt == 0 and cam_cnt == 0, "%s has 0 SubViewports & 0 Camera3Ds (sv=%d, cam=%d)" % [mpath, sv_cnt, cam_cnt])
		_assert(not m.is_processing() and not m.is_physics_processing(), "%s has _process & _physics_process disabled (0.00 ms CPU)" % m.name)
		_assert(
			mat != null and mat.metallic >= 0.90 and mat.roughness <= 0.10,
			"%s uses polished metallic StandardMaterial3D (metallic=%.2f, roughness=%.2f)" % [
				m.name,
				mat.metallic if mat != null else -1.0,
				mat.roughness if mat != null else -1.0,
			]
		)

	print("[Test 2] Hygiene room ambient spill (OFF + door open) & bright illumination (VANITY ON) across H1/H2/H3...")
	var mars_clock: Node = scene.get("mars_clock") as Node
	if mars_clock != null:
		mars_clock.call("set_time", 1, 738.0) # Mars solar noon -> 100% daytime baseline

	var hab_doors: Dictionary = scene.get("_hab_doors") as Dictionary
	for hab: String in ["H1", "H2_PLAYER", "H3"]:
		var hdoors: Dictionary = hab_doors.get(hab, {}) as Dictionary
		for side_cfg: Array in [["hygiene_w", "SwitchPanel_HYGIENE_W"], ["hygiene_e", "SwitchPanel_HYGIENE_E"]]:
			var zid: String = String(side_cfg[0])
			var panel_name: String = String(side_cfg[1])
			var z: Dictionary = scene.call("get_ambient_zone", hab, zid) as Dictionary
			var rp: ReflectionProbe = z["probes"][0] as ReflectionProbe
			var door: Node = hdoors.get(zid, null) as Node
			_assert(rp != null and door != null, "%s.%s has ReflectionProbe & sliding door" % [hab, zid])
			if rp == null or door == null:
				continue

			# 2a. Lights OFF + door closed -> 0.0 ambient
			door.call("set_openness", 0.0)
			scene.call("_update_ambient_zones", true)
			_assert(is_equal_approx(rp.ambient_color_energy, 0.0), "%s.%s dark (0.0) when OFF & door closed" % [hab, zid])

			# 2b. Lights OFF + door OPEN -> inherits fractional ambient spill from lit hallway (> 0.08)
			door.call("set_openness", 1.0)
			scene.call("_update_ambient_zones", true)
			_assert(
				rp.ambient_color_energy > 0.08,
				"%s.%s inherits hallway ambient spill when OFF & door open (energy=%.3f)" % [hab, zid, rp.ambient_color_energy]
			)
			# Verify unprimed probe was queued for on-screen priming (not abandoned!)
			var primed := bool(rp.get_meta("_primed", false))
			var q: Array = scene.get("_probe_prime_queue") as Array
			var cur_p: Variant = scene.get("_priming_probe")
			_assert(
				primed or q.has(rp) or cur_p == rp,
				"%s.%s ReflectionProbe guaranteed primed or queued for on-screen atlas prime" % [hab, zid]
			)

			# 2c. VANITY switch ON + door closed -> full bright light + ambient probe + non-shadow soft bounce fill!
			door.call("set_openness", 0.0)
			var panel := scene.get_node_or_null("%s/InteriorLightsUpstairs/%s" % [hab, panel_name])
			var vanity_sw: StaticBody3D = null
			if panel != null:
				for ch in panel.get_children():
					if ch is StaticBody3D and ch.has_method("toggle") and str(ch.get("switch_name")) == "VANITY":
						vanity_sw = ch as StaticBody3D
						break
			_assert(vanity_sw != null, "%s.%s VANITY switch found" % [hab, zid])
			if vanity_sw != null:
				vanity_sw.call("toggle")
				var van_lt: Light3D = vanity_sw.get("target_light") as Light3D
				var fill_lt := van_lt.get_node_or_null("HygieneSoftBounceFill") as OmniLight3D if van_lt != null else null
				_assert(
					van_lt != null and van_lt.visible and van_lt.light_energy > 0.8 and rp.ambient_color_energy > 0.12,
					"%s.%s VANITY ON lights room & ambient probe brightly (light=%.2f, amb=%.3f)" % [
						hab, zid,
						van_lt.light_energy if van_lt != null else 0.0,
						rp.ambient_color_energy,
					]
				)
				_assert(
					fill_lt != null and not fill_lt.shadow_enabled and fill_lt.omni_range <= 1.06 and fill_lt.light_energy > 0.20,
					"%s.%s non-shadow HygieneSoftBounceFill active (shadow=%s, range=%.2f, energy=%.2f)" % [
						hab, zid,
						str(fill_lt.shadow_enabled) if fill_lt != null else "nil",
						fill_lt.omni_range if fill_lt != null else -1.0,
						fill_lt.light_energy if fill_lt != null else -1.0,
					]
				)
				# Restore OFF cleanly
				vanity_sw.call("toggle")

	if _failures == 0:
		print("PASS: all zero-cost stainless mirror and hygiene ambient lighting checks succeeded across H1/H2/H3.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)
