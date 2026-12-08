extends SceneTree
## Verifies across H1 (-30), H2 (0), and H3 (+30):
## 1. Basement SPINE LIGHTS switch-to-light monotonic West-to-East world-X ordering.
## 2. Airlock inner & outer hatch 6.0 s inactivity auto-close, timer reset, manual close cancel, and interlocks.
## 3. Lounge NW corner couch placement (snug wall clearance, zero cove/wall clipping, open central walkway).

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


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	_test_default_room_switches_and_night_dimming(scene)
	_test_basement_switch_order(scene)
	_test_airlock_auto_close(scene)
	_test_lounge_nw_corner(scene)

	if _failures == 0:
		print("PASS: all default light states, 50% night dimming, basement switch, airlock auto-close, and NW lounge checks succeeded across H1/H2/H3.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)


func _test_default_room_switches_and_night_dimming(scene: Node) -> void:
	print("[Test 0] Default room switch states (H1/H2/H3) & automatic 50% Mars night dimming...")
	var mars_clock: Node = scene.get("mars_clock") as Node
	_assert(mars_clock != null, "MarsClock node exists on SiteBuilder")
	if mars_clock == null:
		return

	# 0a. Verify default startup switch states across H1, H2_PLAYER, and H3
	var always_off_zones := ["berth1", "berth2", "berth3", "berth4", "hygiene_w", "hygiene_e", "lab_a", "lab_b", "lab_c"]
	var always_on_zones := ["common", "hall_w", "hall_e", "basement_spine", "basement_storage", "medical", "storm_haven"]
	for hab: String in ["H1", "H2_PLAYER", "H3"]:
		for zid: String in always_off_zones:
			var z: Dictionary = scene.call("get_ambient_zone", hab, zid)
			var rp: ReflectionProbe = z["probes"][0] as ReflectionProbe
			var any_lit := false
			var max_e := 0.0
			for pair: Array in z["lights"]:
				var l: Light3D = pair[0] as Light3D
				if l != null:
					if l.visible or l.light_energy > 0.001:
						any_lit = true
					max_e = maxf(max_e, l.light_energy)
			_assert(
				not any_lit and is_equal_approx(max_e, 0.0) and is_equal_approx(rp.ambient_color_energy, 0.0),
				"%s.%s starts strictly OFF (max_e=%.3f, probe=%.3f)" % [hab, zid, max_e, rp.ambient_color_energy]
			)
		# Player Lab starts ON only in H2_PLAYER, OFF in H1 & H3
		var z_pl: Dictionary = scene.call("get_ambient_zone", hab, "player_lab")
		var pl_l: Light3D = z_pl["lights"][0][0] as Light3D
		var pl_rp: ReflectionProbe = z_pl["probes"][0] as ReflectionProbe
		if hab == "H2_PLAYER":
			_assert(
				pl_l.visible and pl_l.light_energy > 0.5 and pl_rp.ambient_color_energy > 0.15,
				"H2_PLAYER.player_lab starts ON by default (e=%.3f, probe=%.3f)" % [pl_l.light_energy, pl_rp.ambient_color_energy]
			)
		else:
			_assert(
				not pl_l.visible and is_equal_approx(pl_l.light_energy, 0.0) and is_equal_approx(pl_rp.ambient_color_energy, 0.0),
				"%s.player_lab starts OFF by default (e=%.3f, probe=%.3f)" % [hab, pl_l.light_energy, pl_rp.ambient_color_energy]
			)
		for zid: String in always_on_zones:
			var z_on: Dictionary = scene.call("get_ambient_zone", hab, zid)
			var rp_on: ReflectionProbe = z_on["probes"][0] as ReflectionProbe
			var first_l: Light3D = z_on["lights"][0][0] as Light3D
			_assert(
				first_l.visible and first_l.light_energy > 0.3 and rp_on.ambient_color_energy > 0.10,
				"%s.%s starts ON by default (e=%.3f, probe=%.3f)" % [hab, zid, first_l.light_energy, rp_on.ambient_color_energy]
			)

	# Verify physical rocker switch _is_on matches OFF defaults (H2 BERTH 1 & H1 PLAYER LAB OFF, H2 PLAYER LAB ON)
	var h2_b1_panel := scene.get_node_or_null("H2_PLAYER/InteriorLightsUpstairs/SwitchPanel_BERTH_1")
	var h2_b1_sw: StaticBody3D = null
	if h2_b1_panel != null:
		for ch in h2_b1_panel.get_children():
			if ch is StaticBody3D and ch.has_method("toggle"):
				h2_b1_sw = ch as StaticBody3D
				break
	_assert(h2_b1_sw != null and not bool(h2_b1_sw.get("_is_on")), "H2_PLAYER BERTH 1 physical switch starts OFF")

	var h2_pl_panel := scene.get_node_or_null("H2_PLAYER/InteriorLightsBasement/SwitchPanel_PLAYER_LAB")
	var h2_pl_sw: StaticBody3D = null
	if h2_pl_panel != null:
		for ch in h2_pl_panel.get_children():
			if ch is StaticBody3D and ch.has_method("toggle"):
				h2_pl_sw = ch as StaticBody3D
				break
	_assert(h2_pl_sw != null and bool(h2_pl_sw.get("_is_on")), "H2_PLAYER PLAYER LAB physical switch starts ON")

	# 0b. Automatic 50% night dimming across noon -> civil twilight -> midnight -> switch toggle -> noon
	mars_clock.call("set_time", 1, 738.0) # Mars solar noon (sun_elev > 15 deg)
	var noon_elev: float = float(mars_clock.get("sun_elevation_deg"))
	var noon_dim: float = float(scene.call("get_night_dim_factor"))
	_assert(noon_elev > 15.0 and is_equal_approx(noon_dim, 1.0), "Mars solar noon gives 100%% brightness (elev=%.1f deg, dim=%.3f)" % [noon_elev, noon_dim])

	var z_h2_pl: Dictionary = scene.call("get_ambient_zone", "H2_PLAYER", "player_lab")
	var z_h2_com: Dictionary = scene.call("get_ambient_zone", "H2_PLAYER", "common")
	var z_h2_sp: Dictionary = scene.call("get_ambient_zone", "H2_PLAYER", "basement_spine")
	var z_h2_b1: Dictionary = scene.call("get_ambient_zone", "H2_PLAYER", "berth1")
	var pl_light: Light3D = z_h2_pl["lights"][0][0] as Light3D
	var com_light: Light3D = z_h2_com["lights"][0][0] as Light3D
	var sp_light: Light3D = z_h2_sp["lights"][0][0] as Light3D
	var pl_noon_e := pl_light.light_energy
	var com_noon_e := com_light.light_energy
	var sp_noon_e := sp_light.light_energy
	var pl_noon_amb := (z_h2_pl["probes"][0] as ReflectionProbe).ambient_color_energy
	var com_noon_amb := (z_h2_com["probes"][0] as ReflectionProbe).ambient_color_energy

	# Verify smooth intermediate dimming across civil twilight (-6 deg .. +4 deg)
	var found_twilight := false
	var twi_dim := 1.0
	var twi_elev := 0.0
	for m_step in range(0, 1477, 10):
		mars_clock.call("set_time", 1, float(m_step))
		var ev: float = float(mars_clock.get("sun_elevation_deg"))
		if ev > -5.0 and ev < 3.0:
			found_twilight = true
			twi_elev = ev
			twi_dim = float(scene.call("get_night_dim_factor"))
			break
	_assert(
		found_twilight and twi_dim > 0.51 and twi_dim < 0.99,
		"Civil twilight smoothly interpolates dimming (elev=%.2f deg, dim=%.3f in (0.51..0.99))" % [twi_elev, twi_dim]
	)

	# Mars midnight (00:00, sun_elev < -10 deg) -> exact 50% dimming on all active lights & probes
	mars_clock.call("set_time", 1, 0.0)
	var mid_elev: float = float(mars_clock.get("sun_elevation_deg"))
	var mid_dim: float = float(scene.call("get_night_dim_factor"))
	_assert(mid_elev < -10.0 and is_equal_approx(mid_dim, 0.50), "Mars midnight dims to 50%% (elev=%.1f deg, dim=%.3f)" % [mid_elev, mid_dim])
	_assert(
		absf(pl_light.light_energy / pl_noon_e - 0.50) < 0.02,
		"H2 Player Lab light dims to 50%% at midnight (%.3f / %.3f = %.3f)" % [pl_light.light_energy, pl_noon_e, pl_light.light_energy / pl_noon_e]
	)
	_assert(
		absf(com_light.light_energy / com_noon_e - 0.50) < 0.02 and absf(sp_light.light_energy / sp_noon_e - 0.50) < 0.02,
		"H2 Common & Basement Spine lights dim to 50%% at midnight (com=%.3f, spine=%.3f)" % [com_light.light_energy / com_noon_e, sp_light.light_energy / sp_noon_e]
	)
	var pl_mid_amb := (z_h2_pl["probes"][0] as ReflectionProbe).ambient_color_energy
	var com_mid_amb := (z_h2_com["probes"][0] as ReflectionProbe).ambient_color_energy
	_assert(
		absf(pl_mid_amb / pl_noon_amb - 0.50) < 0.02 and absf(com_mid_amb / com_noon_amb - 0.50) < 0.02,
		"Ambient ReflectionProbes dim to 50%% at midnight (pl=%.3f, com=%.3f)" % [pl_mid_amb / pl_noon_amb, com_mid_amb / com_noon_amb]
	)

	# Toggling an OFF switch ON at midnight sets it to 50% (not 100%), then dawn/noon raises it to 100%
	var b1_light: Light3D = z_h2_b1["lights"][0][0] as Light3D
	var b1_rp: ReflectionProbe = z_h2_b1["probes"][0] as ReflectionProbe
	_assert(not b1_light.visible and is_equal_approx(b1_light.light_energy, 0.0), "OFF berth light stays 0.0 at midnight")
	h2_b1_sw.call("toggle") # turn ON at midnight
	var b1_mid_e := b1_light.light_energy
	var b1_mid_amb := b1_rp.ambient_color_energy
	_assert(b1_light.visible and b1_mid_e > 0.2 and absf(b1_mid_amb - 0.12) < 0.005, "Toggling BERTH 1 ON at midnight activates at 50%% (e=%.3f, amb=%.3f)" % [b1_mid_e, b1_mid_amb])

	mars_clock.call("set_time", 1, 738.0) # return to Mars solar noon
	var b1_noon_e := b1_light.light_energy
	var b1_noon_amb := b1_rp.ambient_color_energy
	_assert(
		absf(b1_mid_e / b1_noon_e - 0.50) < 0.02 and absf(b1_noon_amb - 0.24) < 0.005,
		"BERTH 1 toggled ON at midnight brightens smoothly to 100%% at noon (mid/noon=%.3f, amb=%.3f)" % [b1_mid_e / b1_noon_e, b1_noon_amb]
	)
	_assert(
		absf(pl_light.light_energy - pl_noon_e) < 0.005 and absf(com_light.light_energy - com_noon_e) < 0.005,
		"Active hab lights restore to 100%% at Mars noon"
	)

	# Cleanly restore BERTH 1 OFF and Mars clock to default 09:00
	h2_b1_sw.call("toggle")
	mars_clock.call("set_time", 1, 540.0)


func _test_basement_switch_order(scene: Node) -> void:
	print("[Test 1] Basement SPINE LIGHTS West-to-East switch ordering across H1, H2, H3...")
	var panels: Array[Node] = []
	_collect_by_name(scene, "SwitchPanel_SPINE_LIGHTS", panels)
	_assert(panels.size() == 3, "Found 3 SwitchPanel_SPINE_LIGHTS panels (H1/H2/H3), got %d" % panels.size())

	panels.sort_custom(func(a: Node, b: Node) -> bool:
		return (a as Node3D).global_position.x < (b as Node3D).global_position.x
	)

	var expected_labels := ["SPINE W1", "SPINE W2", "SPINE E1", "SPINE E2"]
	for p: Node in panels:
		var hab_x := _hab_origin_x(p)
		var switches: Array[Node3D] = []
		for ch in p.get_children():
			if ch is StaticBody3D and ch.has_method("toggle"):
				switches.append(ch as Node3D)
		_assert(switches.size() == 4, "Hab %.0f SPINE LIGHTS has 4 switches (got %d)" % [hab_x, switches.size()])
		switches.sort_custom(func(a: Node3D, b: Node3D) -> bool:
			return a.global_position.x < b.global_position.x
		)

		var prev_sw_x := -1e9
		var prev_lt_x := -1e9
		var mapping_str := ""
		for idx in range(switches.size()):
			var sw := switches[idx]
			var sw_x := sw.global_position.x
			var lbl: String = str(sw.get("switch_name"))
			var lt: Light3D = sw.get("target_light") as Light3D
			_assert(lt != null, "Hab %.0f switch '%s' has bound target_light" % [hab_x, lbl])
			if lt == null:
				continue
			var lt_x := lt.global_position.x
			mapping_str += " [%s sw_x=%.3f -> lt_x=%.2f]" % [lbl, sw_x, lt_x]
			_assert(lbl == expected_labels[idx], "Hab %.0f switch #%d west->east is '%s' (got '%s')" % [hab_x, idx, expected_labels[idx], lbl])
			_assert(sw_x > prev_sw_x, "Hab %.0f switch #%d world X strictly increases (%.3f > %.3f)" % [hab_x, idx, sw_x, prev_sw_x])
			_assert(lt_x > prev_lt_x, "Hab %.0f light #%d world X strictly increases (%.2f > %.2f)" % [hab_x, idx, lt_x, prev_lt_x])
			prev_sw_x = sw_x
			prev_lt_x = lt_x
		print("  Hab %.0f W->E mapping:%s" % [hab_x, mapping_str])

		# Verify toggling westernmost switch toggles westernmost light
		var west_sw := switches[0]
		var west_lt: Light3D = west_sw.get("target_light") as Light3D
		var was_on := west_lt.visible
		west_sw.call("toggle")
		_assert(west_lt.visible == (not was_on), "Hab %.0f westernmost switch toggles westernmost light (x=%.2f)" % [hab_x, west_lt.global_position.x])
		west_sw.call("toggle")


func _test_airlock_auto_close(scene: Node) -> void:
	print("[Test 2] Airlock 6.0s auto-close, timer reset, manual cancel & interlock across H1, H2, H3...")
	var ctrls: Array[Node] = []
	_collect_by_name(scene, "AirlockController", ctrls)
	_assert(ctrls.size() == 3, "Found 3 AirlockController nodes (H1/H2/H3), got %d" % ctrls.size())

	ctrls.sort_custom(func(a: Node, b: Node) -> bool:
		return (a as Node3D).global_position.x < (b as Node3D).global_position.x
	)

	for ctrl: Node in ctrls:
		var hab_x := _hab_origin_x(ctrl)
		# Disable scene-tree automatic ticking so our explicit _physics_process steps are exact
		ctrl.set_physics_process(false)

		# 2a. Open inner hatch -> stays open at 5.5s -> reset timer -> stays open another 5.0s -> auto-closes after 6.0s
		ctrl.call("trigger_action", "hab_side")
		_assert(is_equal_approx(float(ctrl.get("_inner_target")), 1.0), "Hab %.0f inner hatch opens on hab_side" % hab_x)
		_step_ctrl(ctrl, 5.5)
		_assert(
			is_equal_approx(float(ctrl.get("_inner_target")), 1.0) and float(ctrl.get("_inner_t")) >= 0.999,
			"Hab %.0f inner hatch stays open before 6.0s (at 5.5s, t=%.3f)" % [hab_x, float(ctrl.get("_inner_t"))]
		)

		# Re-interact to reset 6.0s timer while open
		ctrl.call("trigger_action", "keep_open")
		_step_ctrl(ctrl, 5.0)
		_assert(
			is_equal_approx(float(ctrl.get("_inner_target")), 1.0) and float(ctrl.get("_inner_t")) >= 0.999,
			"Hab %.0f inner hatch stays open 5.0s after timer reset" % hab_x
		)

		# Advance past 6.0s of inactivity since reset -> begins closing and seals cleanly
		_step_ctrl(ctrl, 1.2)
		_assert(
			float(ctrl.get("_inner_target")) < 0.5 and float(ctrl.get("_inner_t")) < 0.99,
			"Hab %.0f inner hatch begins auto-closing after 6.0s inactivity (target=%.1f, t=%.3f)" % [hab_x, float(ctrl.get("_inner_target")), float(ctrl.get("_inner_t"))]
		)
		_step_ctrl(ctrl, 1.0)
		_assert(
			float(ctrl.get("_inner_t")) <= 0.001 and not ctrl.is_physics_processing(),
			"Hab %.0f inner hatch fully closed & physics idle after auto-close" % hab_x
		)

		# 2b. Manual close cancels timer cleanly
		ctrl.call("trigger_action", "hab_side")
		_step_ctrl(ctrl, 2.0)
		ctrl.call("trigger_action", "hab_side")
		_assert(
			float(ctrl.get("_inner_target")) < 0.5 and is_equal_approx(float(ctrl.get("_auto_close_timer")), 0.0),
			"Hab %.0f manual close cancels inactivity timer cleanly" % hab_x
		)
		_step_ctrl(ctrl, 1.0)
		_assert(float(ctrl.get("_inner_t")) <= 0.001 and not ctrl.is_physics_processing(), "Hab %.0f manual close seals & idles" % hab_x)

		# 2c. Full EVA cycle -> outer hatch opens with interlock held -> stays open at 5.5s -> auto-closes after 6.0s
		ctrl.call("trigger_action", "to_eva")
		_step_ctrl(ctrl, 2.0) # 1.85s depressurize cycle completes and triggers outer_target = 1.0
		_assert(
			int(ctrl.get("state")) == 2 and float(ctrl.get("_inner_t")) <= 0.001 and is_equal_approx(float(ctrl.get("_outer_target")), 1.0),
			"Hab %.0f EVA cycle completed with inner sealed & outer opening" % hab_x
		)
		_step_ctrl(ctrl, 5.4)
		_assert(
			is_equal_approx(float(ctrl.get("_outer_target")), 1.0) and float(ctrl.get("_outer_t")) >= 0.999 and float(ctrl.get("_inner_t")) <= 0.001,
			"Hab %.0f outer hatch stays open before 6.0s with interlock held" % hab_x
		)
		_step_ctrl(ctrl, 1.6)
		_assert(
			float(ctrl.get("_outer_target")) < 0.5 and float(ctrl.get("_outer_t")) <= 0.001 and not ctrl.is_physics_processing(),
			"Hab %.0f outer hatch auto-closed completely after 6.0s & idled" % hab_x
		)


func _test_lounge_nw_corner(scene: Node) -> void:
	print("[Test 3] Lounge NW corner couch clearances & walkway across H1, H2, H3...")
	var living_roots: Array[Node] = []
	_collect_by_name(scene, "H2_Living", living_roots)
	_assert(living_roots.size() == 3, "Found 3 H2_Living roots (H1/H2/H3), got %d" % living_roots.size())

	for lr: Node in living_roots:
		var hab_x := _hab_origin_x(lr)
		var cols: Array[CollisionShape3D] = []
		_collect_colliders(lr, cols)

		var min_west_x := 999.0
		var max_north_z := -999.0
		var max_east_x := -999.0
		var cove_clips := 0
		var lounge_count := 0

		for c: CollisionShape3D in cols:
			var bs := c.shape as BoxShape3D
			if bs == null:
				continue
			var gp := c.global_position
			var lx := gp.x - hab_x
			var ly := gp.y
			var lz := gp.z
			var half := bs.size * 0.5
			# Select lounge furniture colliders strictly in the NW lounge bay (above floor, north of teleops partition z=2.45)
			if ly > 0.20 and ly < 1.20 and lx < -5.50 and lz > 2.60 and lz < 5.49:
				lounge_count += 1
				var x0 := lx - half.x
				var x1 := lx + half.x
				var z0 := lz - half.z
				var z1 := lz + half.z
				min_west_x = minf(min_west_x, x0)
				max_north_z = maxf(max_north_z, z1)
				max_east_x = maxf(max_east_x, x1)
				# Check NW wall & r=0.15 corner cove clearance (cove circle centered at (-10.85, 5.35), r=0.15)
				if x0 < -10.85 and z1 > 5.35:
					var dx := x0 - (-10.85)
					var dz := z1 - 5.35
					if sqrt(dx * dx + dz * dz) >= 0.145:
						cove_clips += 1

		var west_gap := min_west_x - (-11.00)
		var north_gap := 5.50 - max_north_z
		print("  Hab %.0f lounge colliders=%d west_x=%.3f (gap=%.3fm) north_z=%.3f (gap=%.3fm) east_x=%.3f" % [hab_x, lounge_count, min_west_x, west_gap, max_north_z, north_gap, max_east_x])
		_assert(lounge_count >= 5, "Hab %.0f found lounge furniture colliders (%d)" % [hab_x, lounge_count])
		_assert(west_gap >= 0.04 and west_gap <= 0.14, "Hab %.0f west couch snugly clears SHELL_W (gap=%.3fm in [0.04..0.14])" % [hab_x, west_gap])
		_assert(north_gap >= 0.04 and north_gap <= 0.14, "Hab %.0f north couch snugly clears SHELL_N (gap=%.3fm in [0.04..0.14])" % [hab_x, north_gap])
		_assert(cove_clips == 0, "Hab %.0f zero sofa colliders clip the NW r=0.15 corner cove" % hab_x)
		_assert(max_east_x <= -7.05, "Hab %.0f lounge east edge (%.3f) opens central walkway east of x=-7.05" % [hab_x, max_east_x])


func _step_ctrl(ctrl: Node, seconds: float) -> void:
	var dt := 0.05
	var steps := int(roundi(seconds / dt))
	for _i in range(steps):
		if ctrl.is_physics_processing():
			ctrl.call("_physics_process", dt)


func _collect_by_name(n: Node, target: String, out: Array[Node]) -> void:
	if n.name == target:
		out.append(n)
	for ch in n.get_children():
		_collect_by_name(ch, target, out)


func _collect_colliders(n: Node, out: Array[CollisionShape3D]) -> void:
	if n is CollisionShape3D:
		out.append(n as CollisionShape3D)
	for ch in n.get_children():
		_collect_colliders(ch, out)


func _hab_origin_x(n: Node) -> float:
	var cur := n
	while cur != null:
		if cur is Node3D and absf((cur as Node3D).position.x) > 10.0:
			return (cur as Node3D).position.x
		cur = cur.get_parent()
	return 0.0
