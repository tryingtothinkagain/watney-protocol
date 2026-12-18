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
	_test_l1_shadow_budget_and_culling(scene)
	_test_h1_rev21_interior(scene)
	_test_d034_living_rooms(scene)
	await _test_block2_empty_habs_and_tunnels(scene)

	if _failures == 0:
		print("PASS: all default light states, 50% night dimming, L1 shadow budget/culling, basement switch, airlock auto-close, NW lounge, H1 Rev 2.1, and Block 2 empty habs checks succeeded across H1-H6.")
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
	# D-032: All bedrooms, hygiene pods, and NPC labs (including H2/H3 N-01) start OFF by default;
	# H2_PLAYER's unified double-width B-03+B-04 Agronomy Executive Suite (lab_c + player_lab) starts ON!
	# H1's MED M-01 Trauma Medbay starts ON.
	var always_off_zones := ["berth1", "berth2", "berth3", "berth4", "hygiene_w", "hygiene_e", "lab_a", "lab_b"]
	var always_on_zones := ["common", "hall_w", "hall_e", "basement_spine", "basement_storage", "storm_haven"]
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
		# Unified B-03+B-04 Executive Suite (lab_c + player_lab): BOTH halves start ON in H2_PLAYER, OFF in H1 & H3
		for suite_zid: String in ["lab_c", "player_lab"]:
			var z_pl: Dictionary = scene.call("get_ambient_zone", hab, suite_zid)
			var pl_l: Light3D = z_pl["lights"][0][0] as Light3D
			var pl_l2: Light3D = z_pl["lights"][1][0] as Light3D
			var pl_rp: ReflectionProbe = z_pl["probes"][0] as ReflectionProbe
			if hab == "H2_PLAYER":
				_assert(
					pl_l.visible and pl_l2.visible and pl_l.light_energy > 0.5 and pl_l2.light_energy > 0.5 and pl_rp.ambient_color_energy > 0.15,
					"H2_PLAYER.%s starts ON by default across full Executive Suite (e1=%.3f, e2=%.3f, probe=%.3f)" % [suite_zid, pl_l.light_energy, pl_l2.light_energy, pl_rp.ambient_color_energy]
				)
			else:
				_assert(
					not pl_l.visible and not pl_l2.visible and is_equal_approx(pl_l.light_energy, 0.0) and is_equal_approx(pl_rp.ambient_color_energy, 0.0),
					"%s.%s starts OFF by default (e=%.3f, probe=%.3f)" % [hab, suite_zid, pl_l.light_energy, pl_rp.ambient_color_energy]
				)
		# N-01 (medical zone_id): ON in H1 (Trauma Medbay M-01), OFF in H2 (Kwame Petrology) & H3 (Elena Human Factors)
		var z_n01: Dictionary = scene.call("get_ambient_zone", hab, "medical")
		var n01_l: Light3D = z_n01["lights"][0][0] as Light3D
		var n01_rp: ReflectionProbe = z_n01["probes"][0] as ReflectionProbe
		if hab == "H1":
			_assert(
				n01_l.visible and n01_l.light_energy > 0.3 and n01_rp.ambient_color_energy > 0.10,
				"H1.medical (MED M-01) starts ON by default (e=%.3f, probe=%.3f)" % [n01_l.light_energy, n01_rp.ambient_color_energy]
			)
		else:
			_assert(
				not n01_l.visible and is_equal_approx(n01_l.light_energy, 0.0) and is_equal_approx(n01_rp.ambient_color_energy, 0.0),
				"%s.medical (N-01 NPC Lab) starts OFF by default (e=%.3f, probe=%.3f)" % [hab, n01_l.light_energy, n01_rp.ambient_color_energy]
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

	# Verify dual linked switches in H2_PLAYER unified Executive Suite toggle BOTH halves cleanly
	var h2_plw_panel := scene.get_node_or_null("H2_PLAYER/InteriorLightsBasement/SwitchPanel_PLAYER_LAB_W")
	var h2_plw_sw: StaticBody3D = null
	if h2_plw_panel != null:
		for ch in h2_plw_panel.get_children():
			if ch is StaticBody3D and ch.has_method("toggle"):
				h2_plw_sw = ch as StaticBody3D
				break
	_assert(h2_plw_sw != null and bool(h2_plw_sw.get("_is_on")), "H2_PLAYER PLAYER LAB W physical switch starts ON")
	if h2_pl_sw != null and h2_plw_sw != null:
		h2_plw_sw.call("toggle")
		_assert(not bool(h2_plw_sw.get("_is_on")) and not bool(h2_pl_sw.get("_is_on")), "Toggling West Executive Suite switch turns OFF both halves")
		h2_pl_sw.call("toggle")
		_assert(bool(h2_plw_sw.get("_is_on")) and bool(h2_pl_sw.get("_is_on")), "Toggling East Executive Suite switch restores ON on both halves")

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
		_assert(west_gap >= 0.04 and west_gap <= 0.14, "Hab %.0f west furniture snugly clears SHELL_W (gap=%.3fm in [0.04..0.14])" % [hab_x, west_gap])
		_assert(north_gap >= 0.04 and north_gap <= 0.14, "Hab %.0f north couch snugly clears SHELL_N (gap=%.3fm in [0.04..0.14])" % [hab_x, north_gap])
		_assert(cove_clips == 0, "Hab %.0f zero sofa colliders clip the NW r=0.15 corner cove" % hab_x)
		_assert(max_east_x <= -7.05, "Hab %.0f lounge east edge (%.3f) opens central walkway east of x=-7.05" % [hab_x, max_east_x])
		if absf(hab_x - (-30.0)) < 1.0:
			var h1_tv := lr.find_child("H1_WestWall_TV", true, false) as Node3D
			_assert(h1_tv != null, "H1 90-deg rotated West-wall TV (H1_WestWall_TV) mounted on SHELL_W")
		else:
			var std_tv := lr.find_child("WestWall_TV", true, false) as Node3D
			_assert(std_tv != null, "Hab %.0f standardized 90-deg rotated West-wall TV (WestWall_TV) mounted on SHELL_W" % hab_x)
		# Verify ZERO upstairs teleops acoustic half-partitions (width > 3.5 m at z ≈ 2.38) remain!
		var teleops_parts := 0
		for c_t: CollisionShape3D in cols:
			var bs_t := c_t.shape as BoxShape3D
			if bs_t == null:
				continue
			var gp_t := c_t.global_position
			if gp_t.y > 0.25 and gp_t.y < 1.50 and absf(gp_t.z - 2.38) < 0.08 and bs_t.size.x > 3.5:
				teleops_parts += 1
		_assert(teleops_parts == 0, "Hab %.0f has ZERO retired upstairs teleops half-partitions" % hab_x)

	# Verify BerthDoorCoatRack exists in all 12 berths on the door wall with NOTHING underneath it!
	var coat_racks: Array[Node] = []
	_collect_by_name(scene, "BerthDoorCoatRack", coat_racks)
	_assert(coat_racks.size() == 12, "All 12 berths have BerthDoorCoatRack on the door wall (got %d)" % coat_racks.size())
	var under_coat_obstructions := 0
	for lr_b: Node in living_roots:
		var hx_b := _hab_origin_x(lr_b)
		var cols_b: Array[CollisionShape3D] = []
		_collect_colliders(lr_b, cols_b)
		for c_b: CollisionShape3D in cols_b:
			var bs_b := c_b.shape as BoxShape3D
			if bs_b == null:
				continue
			var gp_b := c_b.global_position
			var lx_b := gp_b.x - hx_b
			if gp_b.y > 0.20 and gp_b.y < 1.40 and absf(lx_b) >= 4.76 and absf(lx_b) <= 5.20:
				# Coat racks sit at z = in_z0 + 0.46 -> -4.64 (B1/B3) and -1.865 (B2/B4)
				if absf(gp_b.z - (-4.64)) < 0.30 or absf(gp_b.z - (-1.865)) < 0.30:
					under_coat_obstructions += 1
	_assert(under_coat_obstructions == 0, "Zero benches/caddies/obstructions underneath BerthDoorCoatRack across all 12 berths (found %d)" % under_coat_obstructions)


func _test_l1_shadow_budget_and_culling(scene: Node) -> void:
	print("[Test 4] L1 shadow-fade invariants, ReflectionProbe efficiency & spatial light culling...")
	# 4a. Every OmniLight3D must have distance_fade_shadow >= distance_fade_begin + distance_fade_length
	#     and shadow_normal_bias <= 0.20 so shadows never drop early or skip 30 cm printed walls.
	var omnis: Array[OmniLight3D] = []
	_collect_omnis(scene, omnis)
	_assert(omnis.size() >= 60, "Found all habitat & tunnel OmniLight3D fixtures (%d)" % omnis.size())
	var bad_fade := 0
	var bad_bias := 0
	for ol: OmniLight3D in omnis:
		if ol.distance_fade_enabled:
			if ol.distance_fade_shadow < ol.distance_fade_begin + ol.distance_fade_length - 0.001:
				bad_fade += 1
				print("    BAD FADE: %s begin=%.1f len=%.1f shadow=%.1f" % [ol.get_path(), ol.distance_fade_begin, ol.distance_fade_length, ol.distance_fade_shadow])
		if ol.shadow_enabled and ol.shadow_normal_bias > 0.201:
			bad_bias += 1
			print("    BAD BIAS: %s shadow_normal_bias=%.2f" % [ol.get_path(), ol.shadow_normal_bias])
	_assert(bad_fade == 0, "Zero OmniLight3Ds drop shadows before light fade reaches 0 (bad=%d)" % bad_fade)
	_assert(bad_bias == 0, "Zero shadow-casting OmniLight3Ds exceed 0.20 m shadow_normal_bias (bad=%d)" % bad_bias)

	# 4b. Every Amb_* ReflectionProbe uses AMBIENT_COLOR, enable_shadows=false, empty cull_mask (1<<19), <=1 UPDATE_ALWAYS
	var probes: Array[ReflectionProbe] = []
	_collect_probes(scene, probes)
	_assert(probes.size() >= 59, "Found all room & tunnel ReflectionProbes (%d)" % probes.size())
	var bad_probe := 0
	var always_count := 0
	for rp: ReflectionProbe in probes:
		if rp.ambient_mode != ReflectionProbe.AMBIENT_COLOR or rp.enable_shadows or rp.cull_mask != (1 << 19):
			bad_probe += 1
		if rp.update_mode == ReflectionProbe.UPDATE_ALWAYS:
			always_count += 1
	_assert(bad_probe == 0, "All ReflectionProbes use zero-cost AMBIENT_COLOR + no shadows + empty cull layer (bad=%d)" % bad_probe)
	_assert(always_count <= 1, "At most 1 ReflectionProbe primes per frame (UPDATE_ALWAYS count=%d <= 1)" % always_count)

	# 4c. Spatial light culling keeps active SHADOW_CUBE OmniLight3D count well inside atlas budget
	var cam := Camera3D.new()
	scene.add_child(cam)
	cam.make_current()

	# Outdoors (North pad, sweep view, and standing on top of H2 roof): all 3 hab interiors + basements culled!
	for out_pos: Vector3 in [Vector3(0.0, 1.8, 22.0), Vector3(-10.0, 4.0, 38.0), Vector3(0.0, 4.4, 2.0)]:
		cam.global_position = out_pos
		scene.call("_update_hab_light_culling", true)
		var active_out := _count_active_shadow_omnis(omnis)
		_assert(
			active_out <= 4,
			"Outdoors/roof at %s culls all interior & basement lights (active_shadow_omnis=%d <= 4)" % [str(out_pos), active_out]
		)

	# Inside H2_PLAYER (Player Lab & far West/East ends of basement spine): BOTH H2 floors stay enabled
	# (zero stairwell pop-in!), while H1 & H3 stay culled (active_shadow_omnis <= 24 vs 58 unculled).
	var h2_up := scene.get_node("H2_PLAYER/InteriorLightsUpstairs/UpstairsLightsCullGroup") as Node3D
	var h2_dn := scene.get_node("H2_PLAYER/InteriorLightsBasement/BasementLightsCullGroup") as Node3D
	var h1_up := scene.get_node("H1/InteriorLightsUpstairs/UpstairsLightsCullGroup") as Node3D
	var h1_dn := scene.get_node("H1/InteriorLightsBasement/BasementLightsCullGroup") as Node3D
	var h3_up := scene.get_node("H3/InteriorLightsUpstairs/UpstairsLightsCullGroup") as Node3D
	var h3_dn := scene.get_node("H3/InteriorLightsBasement/BasementLightsCullGroup") as Node3D
	for spine_pos: Vector3 in [Vector3(8.36, -1.1, -2.5), Vector3(8.0, -1.2, 0.0), Vector3(-8.0, -1.2, 0.0)]:
		cam.global_position = spine_pos
		scene.call("_update_hab_light_culling", true)
		var active_in := _count_active_shadow_omnis(omnis)
		_assert(
			h2_up.visible and h2_dn.visible and not h1_up.visible and not h1_dn.visible and not h3_up.visible and not h3_dn.visible and active_in <= 24,
			"Inside H2 at %s keeps BOTH H2 floors active (zero stairwell pop-in) & culls H1/H3 (active_shadow_omnis=%d <= 24)" % [str(spine_pos), active_in]
		)

	# Inside H2_PLAYER Airlock: H2 upstairs active for inner porthole, H1 & H3 culled
	cam.global_position = Vector3(0.0, 1.74, 7.10) # inside H2 airlock looking through inner hatch porthole
	scene.call("_update_hab_light_culling", true)
	var active_air := _count_active_shadow_omnis(omnis)
	_assert(
		h2_up.visible and not h1_up.visible and active_air <= 16,
		"Inside H2 airlock activates H2 living lights for inner porthole with zero pop (active_shadow_omnis=%d <= 16)" % active_air
	)

	# 4d. Directional shadow cascade optimization (2-split CSM on sky fills <=120 m, tight normal bias <=0.10 + sealed indoor/underground cull)
	var ext_dir := scene.get_node_or_null("ExteriorDirectionalLights") as Node3D
	var sun := ext_dir.get_node_or_null("MarsSun") as DirectionalLight3D if ext_dir != null else null
	var fill1 := ext_dir.get_node_or_null("MarsSkyFillSE") as DirectionalLight3D if ext_dir != null else null
	var fill2 := ext_dir.get_node_or_null("MarsSkyFillWSW") as DirectionalLight3D if ext_dir != null else null
	_assert(sun != null and fill1 != null and fill2 != null, "ExteriorDirectionalLights holds MarsSun + MarsSkyFillSE + MarsSkyFillWSW")
	if sun != null and fill1 != null and fill2 != null:
		_assert(
			sun.directional_shadow_max_distance <= 220.0 and sun.shadow_normal_bias <= 0.10
			and fill1.directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS and fill1.directional_shadow_max_distance <= 120.0 and fill1.shadow_normal_bias <= 0.10
			and fill2.directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS and fill2.directional_shadow_max_distance <= 120.0 and fill2.shadow_normal_bias <= 0.10,
			"Directional sky fills use 2-split CSM (<=120 m) & tight normal bias <=0.10 (sun=%.0f/%.2f, fill=%.0f/%.2f)" % [sun.directional_shadow_max_distance, sun.shadow_normal_bias, fill1.directional_shadow_max_distance, fill1.shadow_normal_bias]
		)
		cam.global_position = Vector3(8.36, -1.1, -2.5)
		scene.call("_update_hab_light_culling", true)
		_assert(not ext_dir.visible, "Underground H2 Player Lab culls ExteriorDirectionalLights (0 directional shadow passes in basement)")
		cam.global_position = Vector3(0.0, -1.5, 0.0)
		scene.call("_update_hab_light_culling", true)
		_assert(not ext_dir.visible, "Underground H2 basement spine (0,-1.5,0) culls ExteriorDirectionalLights")
		cam.global_position = Vector3(15.0, -1.5, 0.0)
		scene.call("_update_hab_light_culling", true)
		_assert(not ext_dir.visible, "Underground Tunnel_H2_H3 (15,-1.5,0) culls ExteriorDirectionalLights")
		cam.global_position = Vector3(-15.0, -1.5, 0.0)
		scene.call("_update_hab_light_culling", true)
		_assert(not ext_dir.visible, "Underground Tunnel_H1_H2 (-15,-1.5,0) culls ExteriorDirectionalLights")
		cam.global_position = Vector3(0.0, 1.5, 2.0)
		scene.call("_update_hab_light_culling", true)
		_assert(not ext_dir.visible, "Sealed living-deck camera culls ExteriorDirectionalLights (zero pop on stairs & 0 indoor CSM passes)")
		cam.global_position = Vector3(0.0, 1.8, 22.0)
		scene.call("_update_hab_light_culling", true)
		_assert(ext_dir.visible, "Surface camera enables ExteriorDirectionalLights cleanly")
		# Outdoor low-elevation Martian craters MUST keep ExteriorDirectionalLights visible (never turn terrain black!)
		for crater_pos: Vector3 in [Vector3(-717.6, -48.5, -1189.9), Vector3(120.0, -9.5, 85.0), Vector3(0.0, -60.0, 40.0)]:
			cam.global_position = crater_pos
			scene.call("_update_hab_light_culling", true)
			_assert(ext_dir.visible, "Outdoor low-elevation Martian crater at %s keeps ExteriorDirectionalLights ENABLED" % str(crater_pos))

	cam.queue_free()


func _test_h1_rev21_interior(scene: Node) -> void:
	print("[Test 5] Hab 1 Rev 2.1 merged NOC/SOC, Medbay M-01, ISS Fold-Away Gym, Countdown Board & <=24 shadow omnis...")
	var h1 := scene.get_node_or_null("H1") as Node3D
	_assert(h1 != null, "H1 root node exists")
	if h1 == null:
		return

	# 5a. D-032 Standardized Floorplan: ALL 3 habs (H1, H2_PLAYER, H3) omit x=+5.575 South-row divider
	#     while preserving x=0.0 B-02|B-03 divider (verified via real physics raycast)
	var space: PhysicsDirectSpaceState3D = h1.get_world_3d().direct_space_state
	for entry: Array in [["H1", -30.0], ["H2_PLAYER", 0.0], ["H3", 30.0]]:
		var hname: String = entry[0]
		var hx: float = float(entry[1])
		var q_open := PhysicsRayQueryParameters3D.create(
			Vector3(hx + 4.5, -1.4, -2.2),
			Vector3(hx + 6.6, -1.4, -2.2),
			1
		)
		var hit_open: Dictionary = space.intersect_ray(q_open)
		var has_5575 := not hit_open.is_empty() and absf((hit_open["position"] as Vector3).x - (hx + 5.575)) < 0.35
		_assert(
			not has_5575,
			"%s x=+5.575 South-row divider omitted for unified B-03+B-04 Executive Suite (hit=%s)" % [hname, str(hit_open.get("position", "none"))]
		)
		var q_mid := PhysicsRayQueryParameters3D.create(
			Vector3(hx - 1.0, -0.45, -2.2),
			Vector3(hx + 1.0, -0.45, -2.2),
			1
		)
		var hit_mid: Dictionary = space.intersect_ray(q_mid)
		var has_0 := not hit_mid.is_empty() and absf((hit_mid["position"] as Vector3).x - hx) < 0.35
		_assert(
			has_0,
			"%s x=0.0 B-02|B-03 divider wall preserved cleanly (hit=%s)" % [hname, str(hit_mid.get("position", "none"))]
		)

	# 5b. Named telemetry / countdown boards & groups
	var noc_boards := get_nodes_in_group("h1_noc_status_board")
	var noc_lbl := h1.find_child("H1_NOC_StatusLabel", true, false) as Label3D
	_assert(noc_lbl != null and noc_boards.has(noc_lbl), "H1_NOC_StatusLabel exists inside group 'h1_noc_status_board'")

	var cd_boards := get_nodes_in_group("h1_countdown_board")
	var cd_lbl := h1.find_child("H1_CountdownLabel", true, false) as Label3D
	_assert(cd_lbl != null and cd_boards.has(cd_lbl), "H1_CountdownLabel exists inside group 'h1_countdown_board'")

	# 5c. NOC teleop rigs + MED M-01 positive-pressure glass bulkhead
	_assert(h1.find_child("TeleopRig_1", true, false) != null, "H1 NOC TeleopRig_1 exists")
	_assert(h1.find_child("TeleopRig_2", true, false) != null, "H1 NOC TeleopRig_2 exists")
	_assert(h1.find_child("H1_MedGlassBulkhead", true, false) != null, "H1 MED M-01 positive-pressure glass bulkhead exists")

	# 5d. ISS-inspired fold-away gym units + dynamic deploy/stow API + non-batched pivot meshes
	var tm_piv := h1.find_child("H1_Gym_TreadmillPivot", true, false) as Node3D
	var bk_piv := h1.find_child("H1_Gym_BikePivot", true, false) as Node3D
	var rr_rack := h1.find_child("H1_Gym_ResistiveRack", true, false) as Node3D
	_assert(tm_piv != null and bk_piv != null and rr_rack != null, "H1 ISS Gym nodes (TreadmillPivot, BikePivot, ResistiveRack) exist")
	if tm_piv != null and bk_piv != null:
		_assert(tm_piv.get_child_count() >= 5 and bk_piv.get_child_count() >= 5, "Gym pivot meshes preserved unbatched for live folding animation")
		_assert(scene.is_in_group("h1_gym_controller"), "SiteBuilder registered in group 'h1_gym_controller'")
		_assert(absf(tm_piv.rotation_degrees.x - 86.0) < 0.5 and absf(bk_piv.rotation_degrees.x - 82.0) < 0.5, "H1 Gym starts stowed flush against North wall (tm=%.1f, bk=%.1f)" % [tm_piv.rotation_degrees.x, bk_piv.rotation_degrees.x])
		scene.call("set_h1_gym_state", true, true, true)
		_assert(absf(tm_piv.rotation_degrees.x) < 0.5 and absf(bk_piv.rotation_degrees.x) < 0.5, "set_h1_gym_state(true, true) deploys treadmill & bike flat to 0 deg (tm=%.1f, bk=%.1f)" % [tm_piv.rotation_degrees.x, bk_piv.rotation_degrees.x])
		scene.call("set_h1_gym_state", false, false, true)
		_assert(absf(tm_piv.rotation_degrees.x - 86.0) < 0.5 and absf(bk_piv.rotation_degrees.x - 82.0) < 0.5, "set_h1_gym_state(false, false) stows treadmill & bike back to wall (tm=%.1f, bk=%.1f)" % [tm_piv.rotation_degrees.x, bk_piv.rotation_degrees.x])

	# 5e. Active shadow-casting OmniLight3D budget strictly <= 24 inside Hab 1
	var omnis: Array[OmniLight3D] = []
	_collect_omnis(scene, omnis)
	var cam := Camera3D.new()
	scene.add_child(cam)
	cam.make_current()
	for h1_pos: Vector3 in [Vector3(-25.0, -1.4, -2.5), Vector3(-21.0, -1.4, 4.0), Vector3(-30.0, 1.5, 2.5)]:
		cam.global_position = h1_pos
		scene.call("_update_hab_light_culling", true)
		var active_h1 := _count_active_shadow_omnis(omnis)
		_assert(active_h1 <= 24, "Inside Hab 1 at %s keeps active shadow omnis <= 24 (got %d)" % [str(h1_pos), active_h1])
	cam.queue_free()


func _test_block2_empty_habs_and_tunnels(scene: Node) -> void:
	print("[Test 6] D-033 Block 2 empty carbon-copy H4/H5/H6 (South-facing airlocks, staged reveal, zero personal effects & full tunnel walkthrough)...")
	# 6a. Pure-math get_block2_hab_info works BEFORE spawning and reports South-facing airlocks
	for hi in range(3):
		var info: Dictionary = scene.call("get_block2_hab_info", hi)
		var orig: Vector3 = info.get("origin", Vector3.ZERO)
		var a_out: Vector3 = info.get("airlock_outer", Vector3.ZERO)
		var a_toe: Vector3 = info.get("airlock_ramp_toe", Vector3.ZERO)
		var frooms: Dictionary = info.get("furniture_rooms", {})
		_assert(absf(orig.z - 30.0) < 0.01 and absf(float(info.get("rotation_y", 0.0)) - PI) < 0.01, "get_block2_hab_info(%d) origin z=30.0 & rot_y=PI" % hi)
		_assert(a_out.z < 24.35 and a_toe.z < 20.0, "get_block2_hab_info(%d) airlock faces WORLD SOUTH (outer_z=%.2f, toe_z=%.2f)" % [hi, a_out.z, a_toe.z])
		_assert(frooms.size() == 8, "get_block2_hab_info(%d) exposes all 8 room-by-room furniture waypoints (got %d)" % [hi, frooms.size()])

	# Confirm H4/H5/H6 are lazily unspawned at Sol 1 startup
	_assert(scene.get_node_or_null("H4") == null and scene.get_node_or_null("H5") == null and scene.get_node_or_null("H6") == null, "Block 2 habs stay lazily unspawned at Sol 1 startup")

	# 6b. Staged reveal: unpowered bare shell first -> zero light energy & zero furniture
	scene.call("ensure_block2_habs_and_tunnels")
	var h4 := scene.get_node_or_null("H4") as Node3D
	var h5 := scene.get_node_or_null("H5") as Node3D
	var h6 := scene.get_node_or_null("H6") as Node3D
	_assert(h4 != null and h5 != null and h6 != null, "ensure_block2_habs_and_tunnels() spawns H4, H5, H6")
	if h4 == null or h5 == null or h6 == null:
		return
	_assert(not h4.visible and not h5.visible and not h6.visible, "H4/H5/H6 initialize hidden until staged reveal")

	scene.call("apply_block2_hab_state", 1, true, true, true, false, 0)
	_assert(h5.visible, "apply_block2_hab_state(H5, shell=true) reveals H5")
	var h5_omnis: Array[OmniLight3D] = []
	_collect_omnis(h5, h5_omnis)
	var unpowered_lit := 0
	for ol: OmniLight3D in h5_omnis:
		if ol.light_energy > 0.001:
			unpowered_lit += 1
	_assert(unpowered_lit == 0, "Unpowered Block 2 hab H5 has 0 energized lights (got %d)" % unpowered_lit)

	# Partial furniture reveal (4/8 stages) & partial curved CHAPEA vaulted roof panel reveal (5/12 West->East)
	var roof_mat: Material = scene.call("get_roof_print_material") as Material
	_assert(roof_mat != null, "get_roof_print_material() returns shared CHAPEA lavacrete ShaderMaterial")
	var panel0_mesh: ArrayMesh = scene.call("build_curved_roof_panel_mesh", 0) as ArrayMesh
	var panel6_mesh: ArrayMesh = scene.call("build_curved_roof_panel_mesh", 6) as ArrayMesh
	_assert(panel0_mesh != null and panel0_mesh.get_surface_count() > 0, "build_curved_roof_panel_mesh(0) returns valid non-empty ArrayMesh")
	if panel0_mesh != null and panel0_mesh.get_surface_count() > 0:
		var a0 := panel0_mesh.get_aabb()
		var c0 := a0.get_center()
		_assert(a0.size.y > 0.60, "Curved roof panel 0 has real vaulted arch height > 0.60 m (got %.2f m)" % a0.size.y)
		_assert(absf(a0.position.y) < 0.02 and absf(c0.x) < 0.05 and absf(c0.z) < 0.05, "Curved roof panel 0 centered at x=0, z=0, y_min=0 (pos=%s, center=%s)" % [str(a0.position), str(c0)])
	if panel6_mesh != null and panel6_mesh.get_surface_count() > 0:
		var a6 := panel6_mesh.get_aabb()
		_assert(a6.size.y > 1.20, "Center curved roof panel 6 has tall stepped vault crown > 1.20 m (got %.2f m)" % a6.size.y)
	var wx0_p: float = float(scene.call("get_block2_roof_panel_world_x", 1, 0))
	var wx11_p: float = float(scene.call("get_block2_roof_panel_world_x", 1, 11))
	_assert(wx0_p < -9.5 and wx11_p > 9.5, "get_block2_roof_panel_world_x(H5, 0..11) runs World West -> World East (%.2f -> %.2f)" % [wx0_p, wx11_p])

	scene.call("apply_block2_hab_state", 1, true, true, true, false, 0, 5)
	var h5_roof_root := h5.get_node_or_null("RoofShell/H2_Roof") as Node3D
	_assert(h5_roof_root != null, "H5 has RoofShell/H2_Roof container")
	if h5_roof_root != null:
		var rp_total := 0
		var rp_vis := 0
		var rp_col_ok := true
		for pi in range(12):
			var rp_n := h5_roof_root.get_node_or_null("RoofPanel_%02d" % pi) as Node3D
			if rp_n != null:
				rp_total += 1
				if rp_n.visible:
					rp_vis += 1
				var p_cols: Array[CollisionShape3D] = []
				_collect_colliders(rp_n, p_cols)
				var want_en := (pi < 5)
				for cs: CollisionShape3D in p_cols:
					if cs.disabled == want_en:
						rp_col_ok = false
		_assert(rp_total == 12, "H5 RoofShell sliced into 12 sequential RoofPanel_00..11 nodes (got %d)" % rp_total)
		_assert(rp_vis == 5, "apply_block2_hab_state(..., roof_panels_installed=5) reveals exactly 5/12 curved roof panels (got %d)" % rp_vis)
		_assert(rp_col_ok, "Partial roof reveal enables collision strictly on installed 0..4 and disables 5..11")
		# Verify MarsSun remains ENABLED inside partially roofed H5 living deck (5/12 panels open!)
		var ext_dir_partial := scene.get_node_or_null("ExteriorDirectionalLights") as Node3D
		var pcam := Camera3D.new()
		scene.add_child(pcam)
		pcam.make_current()
		pcam.global_position = Vector3(0.0, 1.5, 28.0)
		scene.call("_update_hab_light_culling", true)
		_assert(ext_dir_partial != null and ext_dir_partial.visible, "Partially roofed H5 (5/12 panels) keeps ExteriorDirectionalLights ENABLED so sunlight shines inside")
		pcam.queue_free()

	scene.call("apply_block2_hab_state", 1, true, true, true, true, 4)
	var h5_furn := h5.get_node_or_null("FurnitureStages") as Node3D
	_assert(h5_furn != null and h5_furn.get_child_count() == 8, "H5 has 8 sequential FurnitureStages groups")
	if h5_furn != null:
		var vis_count := 0
		for ch in h5_furn.get_children():
			if ch is Node3D and (ch as Node3D).visible:
				vis_count += 1
		_assert(vis_count == 4, "installed_furniture_count=4 shows exactly 4/8 furniture stages (got %d)" % vis_count)

	# 6c. Full reveal of H4, H5, H6 + all Block 2 tunnels & deferred CSG bake
	for hi in range(3):
		scene.call("apply_block2_hab_state", hi, true, true, true, true, 8)
	scene.call("set_block2_tunnels_open", true, true)
	for _i in range(4):
		await physics_frame

	# Verify orientation, South-facing airlocks, zero personal props/GLBs, and unassigned plaques
	for pair: Array in [[h4, -30.0, "H4"], [h5, 0.0, "H5"], [h6, 30.0, "H6"]]:
		var hr: Node3D = pair[0] as Node3D
		var ex: float = float(pair[1])
		var hn: String = str(pair[2])
		_assert(hr.position.distance_to(Vector3(ex, 0.0, 30.0)) < 0.01 and absf(hr.rotation.y - PI) < 0.01, "%s placed at (%.0f, 0, 30) rotated PI" % [hn, ex])
		var air_ctrls: Array[Node] = []
		_collect_by_name(hr, "AirlockController", air_ctrls)
		_assert(air_ctrls.size() == 1, "%s has 1 working AirlockController" % hn)
		if air_ctrls.size() == 1:
			var ac := air_ctrls[0] as Node3D
			var inner_d := ac.get("_inner_door") as Node3D
			var outer_d := ac.get("_outer_door") as Node3D
			_assert(inner_d != null and outer_d != null, "%s AirlockController exposes _inner_door & _outer_door" % hn)
			if inner_d != null and outer_d != null:
				_assert(outer_d.global_position.z < inner_d.global_position.z and outer_d.global_position.z < 23.0, "%s EVA airlock faces WORLD SOUTH (outer_z=%.2f < inner_z=%.2f)" % [hn, outer_d.global_position.z, inner_d.global_position.z])
		# Zero personal effects / berth GLBs / custom NPC lab fitouts / H1-H3 living fitouts
		var personal: Array[Node] = []
		_collect_by_name(hr, "BerthPersonalProps", personal)
		_collect_by_name(hr, "PlayerLabFitout", personal)
		_collect_by_name(hr, "H1_BasementFitout", personal)
		_collect_by_name(hr, "H1_LivingFitout", personal)
		_collect_by_name(hr, "H2_LivingFitout", personal)
		_collect_by_name(hr, "H3_LivingFitout", personal)
		_assert(personal.is_empty(), "%s contains ZERO personal effects or custom NPC fitouts (found %d)" % [hn, personal.size()])
		_assert(hr.find_child("WestWall_TV", true, false) != null, "%s standardized 90-deg rotated WestWall_TV mounted on SHELL_W" % hn)

	# 6d. Interactive wall light switch works inside H5
	var b1_panel := h5.find_child("SwitchPanel_BERTH_1", true, false)
	_assert(b1_panel != null, "H5 has interactive SwitchPanel_BERTH_1")
	if b1_panel != null:
		var sw: Node = null
		for ch in b1_panel.get_children():
			if ch.has_method("toggle"):
				sw = ch
				break
		_assert(sw != null, "H5 BERTH 1 switch has toggle()")
		if sw != null:
			var tl: Light3D = sw.get("target_light") as Light3D
			_assert(tl != null and tl.light_energy <= 0.001, "H5 BERTH 1 starts OFF")
			sw.call("toggle")
			_assert(tl != null and tl.light_energy > 0.5, "H5 BERTH 1 switch toggles ON cleanly (e=%.3f)" % (tl.light_energy if tl != null else 0.0))
			sw.call("toggle")
			_assert(tl != null and tl.light_energy <= 0.001, "H5 BERTH 1 switch toggles back OFF cleanly")

	# 6e. Shadow budget & MarsSun suppression across Block 2 habs & tunnels
	var all_omnis: Array[OmniLight3D] = []
	_collect_omnis(scene, all_omnis)
	var ext_dir := scene.get_node_or_null("ExteriorDirectionalLights") as Node3D
	var cam := Camera3D.new()
	scene.add_child(cam)
	cam.make_current()

	for in_b2: Vector3 in [Vector3(0.0, 1.5, 28.0), Vector3(0.0, -1.4, 30.0)]:
		cam.global_position = in_b2
		scene.call("_update_hab_light_culling", true)
		var active_b2 := _count_active_shadow_omnis(all_omnis)
		_assert(active_b2 <= 24, "Inside H5 at %s keeps active shadow omnis <= 24 (got %d)" % [str(in_b2), active_b2])
		_assert(ext_dir != null and not ext_dir.visible, "Inside sealed H5 at %s suppresses ExteriorDirectionalLights" % str(in_b2))

	for tun_p: Vector3 in [Vector3(-15.0, -1.5, 30.0), Vector3(15.0, -1.5, 30.0), Vector3(45.0, -1.5, 15.0), Vector3(45.0, -1.5, 30.0)]:
		cam.global_position = tun_p
		scene.call("_update_hab_light_culling", true)
		_assert(ext_dir != null and not ext_dir.visible, "Inside Block 2 underground tunnel at %s suppresses ExteriorDirectionalLights" % str(tun_p))

	cam.global_position = Vector3(0.0, 1.8, 15.0) # Outdoors on North Street between Block 1 & Block 2
	scene.call("_update_hab_light_culling", true)
	var out_omnis := _count_active_shadow_omnis(all_omnis)
	_assert(out_omnis <= 8, "Outdoors on North Street culls all 6 hab interiors cleanly (active_shadow_omnis=%d <= 8)" % out_omnis)
	_assert(ext_dir != null and ext_dir.visible, "Outdoors on North Street keeps ExteriorDirectionalLights ENABLED")
	cam.queue_free()

	# 6f. Full continuous underground walkthrough physics raycast:
	#     H3 (+30,0) -> Tunnel_H3_EastStub (+45,0) -> Tunnel_NS_45 (+45,+30) -> H6 (+30,+30) -> H5 (0,+30) -> H4 (-30,+30)
	# First snap all tunnel hatch doors open so raycasts test true architectural & bulkhead clearance!
	var hab_doors_map: Dictionary = scene.get("_hab_doors") as Dictionary
	for hk in ["H3", "H4", "H5", "H6"]:
		var dmap: Dictionary = hab_doors_map.get(hk, {}) as Dictionary
		for dk in ["tunnel_w", "tunnel_e"]:
			var dn = dmap.get(dk, null)
			if dn is Node and is_instance_valid(dn) and dn.has_method("set_openness"):
				dn.call("set_openness", 1.0)
	for _i in range(2):
		await physics_frame

	var space: PhysicsDirectSpaceState3D = h5.get_world_3d().direct_space_state
	var legs: Array = [
		["H3 -> Tunnel_H3_EastStub", Vector3(38.0, -1.5, 0.0), Vector3(45.0, -1.5, 0.0)],
		["Tunnel_H3_EastStub -> Tunnel_NS_45 -> Tunnel_H6_EastStub", Vector3(45.0, -1.5, 0.0), Vector3(45.0, -1.5, 30.0)],
		["Tunnel_H6_EastStub -> H6 spine", Vector3(45.0, -1.5, 30.0), Vector3(30.0, -1.5, 30.0)],
		["H6 spine -> Tunnel_H5_H6 -> H5 spine", Vector3(30.0, -1.5, 30.0), Vector3(0.0, -1.5, 30.0)],
		["H5 spine -> Tunnel_H4_H5 -> H4 spine", Vector3(0.0, -1.5, 30.0), Vector3(-30.0, -1.5, 30.0)],
	]
	for leg: Array in legs:
		var q := PhysicsRayQueryParameters3D.create(leg[1] as Vector3, leg[2] as Vector3, 1)
		var hit: Dictionary = space.intersect_ray(q)
		_assert(hit.is_empty(), "Clear underground tunnel walkthrough: %s (hit=%s)" % [str(leg[0]), str(hit.get("position", "none"))])

	# Verify H5 unified B-03+B-04 Executive Suite has omitted divider at local x=+5.575 (world x=-5.575, z=32.2)
	var q_suite := PhysicsRayQueryParameters3D.create(Vector3(-4.5, -1.4, 32.2), Vector3(-6.6, -1.4, 32.2), 1)
	var hit_suite: Dictionary = space.intersect_ray(q_suite)
	_assert(hit_suite.is_empty(), "H5 unified B-03+B-04 Executive Suite omits divider cleanly under rot_y=PI (hit=%s)" % str(hit_suite.get("position", "none")))


func _collect_omnis(n: Node, out: Array[OmniLight3D]) -> void:
	if n is OmniLight3D:
		out.append(n as OmniLight3D)
	for ch in n.get_children():
		_collect_omnis(ch, out)


func _collect_probes(n: Node, out: Array[ReflectionProbe]) -> void:
	if n is ReflectionProbe:
		out.append(n as ReflectionProbe)
	for ch in n.get_children():
		_collect_probes(ch, out)


func _count_active_shadow_omnis(omnis: Array[OmniLight3D]) -> int:
	var c := 0
	for ol: OmniLight3D in omnis:
		if ol.is_visible_in_tree() and ol.shadow_enabled and ol.light_energy > 0.001:
			c += 1
	return c


func _step_ctrl(ctrl: Node, seconds: float) -> void:
	var dt := 0.05
	var steps := int(roundi(seconds / dt))
	for _i in range(steps):
		if ctrl.is_physics_processing():
			ctrl.call("_physics_process", dt)


func _test_d034_living_rooms(scene: Node) -> void:
	print("[Test 7] D-034 Living Room Customizations (H1 Safety Board, H2 Live Dry-Erase Produce Whiteboard, H3 Game/Ceramics)...")
	var h1 := scene.get_node_or_null("H1") as Node3D
	var h2 := scene.get_node_or_null("H2_PLAYER") as Node3D
	var h3 := scene.get_node_or_null("H3") as Node3D
	_assert(h1 != null and h2 != null and h3 != null, "H1, H2_PLAYER, and H3 roots exist")
	if h1 == null or h2 == null or h3 == null:
		return

	# 7a. Hab 1 — Pioneer Clubhouse customizations & exact Director safety board text
	_assert(h1.find_child("H1_ArcadiaMapAndSafetyBoard", true, false) != null, "H1 Arcadia Construction Map & Safety Board exists")
	_assert(h1.find_child("H1_SamiraTeaFirstAidShelf", true, false) != null, "H1 Dr. Samira Tea & First-Aid Shelf exists")
	var saf_hdr := h1.find_child("H1_SafetyHeaderLabel", true, false) as Label3D
	_assert(saf_hdr != null, "H1_SafetyHeaderLabel exists")
	if saf_hdr != null:
		var flat_hdr := saf_hdr.text.replace("\n", " ")
		_assert(flat_hdr.find("SOLS SINCE LAST INCIDENT REQUIRING EVA") >= 0, "H1 Safety Board reads exact 'SOLS SINCE LAST INCIDENT REQUIRING EVA' (got '%s')" % flat_hdr)
		_assert(flat_hdr.find("LOST-TIME") < 0, "H1 Safety Board does NOT use deprecated 'LOST-TIME' wording")
	var saf_sol := h1.find_child("H1_SafetyBoardLabel", true, false) as Label3D
	_assert(saf_sol != null and saf_sol.text.find("047") >= 0, "H1_SafetyBoardLabel initializes at 047 on Sol 1")

	# 7b. Hab 2 — Wet-Lab Community Kitchen & LIVE Dry-Erase Produce Price Whiteboard wired to MartianEconomy
	var h2_fit := h2.find_child("H2_LivingFitout", true, false) as Node3D
	_assert(h2_fit != null, "H2_LivingFitout exists")
	_assert(h2.find_child("H2_TessaCoffeeCorner", true, false) != null, "H2 Tessa Nordic Coffee & Sourdough Corner exists")
	_assert(h2.find_child("H2_SourdoughMotherLabel", true, false) != null, "H2 'SOL 1 MOTHER' sourdough jar label exists")
	_assert(h2.find_child("H2_KeikoMossCredenza", true, false) != null, "H2 Keiko Illuminated Bryum Moss Credenza exists")
	_assert(h2.find_child("H2_KwameCoreShelf", true, false) != null, "H2 Kwame Arcadia Core Display Shelf exists")
	_assert(h2.find_child("H2_ReadingNook", true, false) != null, "H2 Warm Reading Nook Chair & Floor Lamp exists")
	var wb_lbl := h2.find_child("H2_ProduceWhiteboardLabel", true, false) as Label3D
	var joke_lbl := h2.find_child("H2_WhiteboardCoffeeJoke", true, false) as Label3D
	_assert(wb_lbl != null, "H2_ProduceWhiteboardLabel exists")
	_assert(joke_lbl != null and joke_lbl.text.find("$200,000") >= 0 and joke_lbl.text.find("COFFEE") >= 0, "H2 dry-erase whiteboard includes $200,000 Earth coffee joke line")
	if wb_lbl != null:
		_assert(wb_lbl.text.find("Butterhead Lettuce") >= 0 and wb_lbl.text.find("$8,500/kg") >= 0, "H2 whiteboard shows live default Butterhead Lettuce price ($8,500/kg)")
		# Verify LIVE MartianEconomy updates push instantaneously to the dry-erase whiteboard!
		var hydro_mgr := scene.get_node_or_null("HydroLabManager")
		var econ: Object = null
		if hydro_mgr != null and "sim" in hydro_mgr:
			var sim_v: Variant = hydro_mgr.get("sim")
			if sim_v != null and "economy" in sim_v:
				econ = sim_v.get("economy") as Object
		_assert(econ != null, "HydroLabManager exposes live MartianEconomy instance")
		if econ != null:
			econ.call("set_crop_price", "lettuce", 12345.0)
			var inv: Variant = econ.get("inventory")
			if inv is Dictionary and (inv as Dictionary).get("lettuce") is Dictionary:
				((inv as Dictionary)["lettuce"] as Dictionary)["A"] = 2.75
				econ.emit_signal("economy_changed")
			_assert(wb_lbl.text.find("$12,345/kg") >= 0 and wb_lbl.text.find("2.75 kg") >= 0, "H2 dry-erase whiteboard live-updates from MartianEconomy (text='%s')" % wb_lbl.text.replace("\n", " | "))
			# Restore default economy state cleanly
			econ.call("set_crop_price", "lettuce", 8500.0)
			if inv is Dictionary and (inv as Dictionary).get("lettuce") is Dictionary:
				((inv as Dictionary)["lettuce"] as Dictionary)["A"] = 0.0
				econ.emit_signal("economy_changed")

	# 7c. Hab 3 — Game Night, Cinema & Ceramics Hub customizations
	_assert(h3.find_child("H3_LivingFitout", true, false) != null, "H3_LivingFitout exists")
	var gt_node := h3.find_child("H3_ElenaGameTable", true, false) as Node3D
	_assert(gt_node != null, "H3 Elena 4-Seat Euro Board-Game Table exists")
	var gt_col := h3.find_child("ElenaGameTableCollider", true, false) as StaticBody3D
	if gt_col != null and gt_col.get_child_count() > 0:
		var cs := gt_col.get_child(0) as CollisionShape3D
		var bs := cs.shape as BoxShape3D
		var gx0 := cs.position.x - bs.size.x * 0.5
		var gx1 := cs.position.x + bs.size.x * 0.5
		var gz0 := cs.position.z - bs.size.z * 0.5
		var gz1 := cs.position.z + bs.size.z * 0.5
		_assert(gx0 >= -6.30 and gx1 <= -4.20, "H3 Elena Game Table sits cleanly behind couch & West of airlock path (X=[%.2f..%.2f])" % [gx0, gx1])
		_assert(gz0 >= 3.10 and gz1 <= 4.75, "H3 Elena Game Table sits cleanly in open behind-couch zone (Z=[%.2f..%.2f])" % [gz0, gz1])
	var lb_lbl := h3.find_child("H3_LeaderboardLabel", true, false) as Label3D
	_assert(lb_lbl != null and lb_lbl.text.find("LEADERBOARD") >= 0, "H3 Crew Polaroid & Game-Night Leaderboard Corkboard exists")
	_assert(h3.find_child("H3_OllieHiFiStack", true, false) != null and h3.find_child("H3_ArcadiaNasLabel", true, false) != null, "H3 Ollie Hi-Fi Speaker Stack & ARCADIA-NAS media client exist")
	_assert(h3.find_child("H3_MeiBasaltCeramics", true, false) != null, "H3 Mei Fired Martian Basalt-Ceramic Display Shelf exists")
	var sh_lbl := h3.find_child("H3_SharadGlacierLabel", true, false) as Label3D
	_assert(sh_lbl != null and sh_lbl.text.find("SHARAD") >= 0, "H3 Astrophotography Gallery & Lukas SHARAD Glacier Panorama exist")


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
