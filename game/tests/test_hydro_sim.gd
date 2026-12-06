extends SceneTree
## Headless verification for HydroSim granular chemistry, lettuce physiology, and power/water ledgers.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const HydroHudScript := preload("res://scripts/hydro/hydro_hud.gd")
const HydroLabManagerScript := preload("res://scripts/hydro/hydro_lab_manager.gd")
const MarsClockScript := preload("res://scripts/world/mars_clock.gd")

func _init() -> void:
	var failures: Array[String] = []
	_test_half_hoagland_ec_and_ph(failures)
	_test_28_day_manual_and_peristaltic_growth(failures)
	_test_pump_failure_wilt_and_interrupt(failures)
	_test_led_height_ppfd_and_power_ledger(failures)
	_test_hud_buttons_persist_stationary_cursor(failures)
	_test_modal_navigation_history_and_back(failures)
	_test_mars_clock_drives_hydro_sim_automatically(failures)
	_test_no_magic_info_and_manual_snapshots(failures)
	_test_linear_bar_ppfd_uniformity_and_falloff(failures)
	_test_3_channel_hex_packing_layout(failures)
	_test_mini_dwc_germination_bath_and_transplant(failures)
	_test_peristaltic_solution_b_and_live_dt_regression(failures)

	if failures.is_empty():
		print("PASS: all HydroSim verification checks succeeded.")
		quit(0)
	else:
		for f in failures:
			push_error("FAIL: " + f)
		quit(1)


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if not cond:
		failures.append(msg)
	else:
		print("  OK: " + msg)


func _test_half_hoagland_ec_and_ph(failures: Array[String]) -> void:
	print("[Test 1] Modified 1/2-Hoagland 3-jug chemistry & EC/pH...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)

	sim.draw_utility_water(10.0)
	var poured: float = sim.pour_carboy_into_reservoir(res, 10.0)
	_assert(absf(poured - 10.0) < 0.01, "Poured 10.0 L into 10 L carboy", failures)

	var ph_tap: float = sim.reservoirs[res]["ph"]
	_assert(ph_tap > 6.4 and ph_tap < 7.2, "Reclaimed utility water enters near pH 6.8 (got %.2f)" % ph_tap, failures)

	# 10 mL/L Part A + 10 mL/L Part B => 100 mL each into 10 L
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	var ec: float = sim.reservoirs[res]["ec_ds_m"]
	_assert(ec >= 1.15 and ec <= 1.35, "1/2-Hoagland EC lands near NASA BPC 1.2 dS/m (got %.2f)" % ec, failures)

	# Dose 0.4 M HNO3 pH-down to bring pH into 5.6..6.0
	var n_before: float = sim.reservoirs[res]["ions_mol"]["N"]
	sim.dose_reservoir_from_jug(res, "ph_down", 3.0)
	var ph_after: float = sim.reservoirs[res]["ph"]
	var n_after: float = sim.reservoirs[res]["ions_mol"]["N"]
	_assert(ph_after >= 5.5 and ph_after <= 6.1, "0.4M HNO3 titrates pH into 5.5–6.1 band (got %.2f)" % ph_after, failures)
	_assert(n_after > n_before + 0.0011, "HNO3 realistically adds nitrate N (delta=%.4f mol)" % (n_after - n_before), failures)


func _test_28_day_manual_and_peristaltic_growth(failures: Array[String]) -> void:
	print("[Test 2] 28-day butterhead lettuce run with peristaltic auto-doser & strict nutrient conservation...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 6)
	var _led: String = sim.add_light(rk, 0)

	# Fill 30 L (3 trips with 10 L carboy)
	for _t in range(3):
		sim.draw_utility_water(10.0)
		sim.pour_carboy_into_reservoir(res, 10.0)
	sim.dose_reservoir_from_jug(res, "part_a", 300.0)
	sim.dose_reservoir_from_jug(res, "part_b", 300.0)
	sim.dose_reservoir_from_jug(res, "ph_down", 8.0)
	sim.set_pump_on(res, true)
	sim.install_peristaltic(res, true)
	sim.configure_peristaltic(res, true, 1.20, 5.80)
	sim.seed_all_empty(ch)

	# Run 28 days (672 hours)
	for _h in range(672):
		sim.step_hour(1.0)
		# Top off water if below 15 L
		if sim.reservoirs[res]["water_l"] < 15.0:
			sim.draw_utility_water(10.0)
			sim.pour_carboy_into_reservoir(res, 10.0)

	var pid: String = sim.channels[ch]["site_plants"][2]
	var p: Dictionary = sim.plants[pid]
	var fresh_g: float = (p["dry_kg"] + p["tissue_water_kg"]) * 1000.0
	var dry_g: float = p["dry_kg"] * 1000.0
	print("  28-day center head: fresh=%.1fg dry=%.2fg stage=%s EC=%.2f pH=%.2f transp=%.2fL kWh=%.2f" % [
		fresh_g, dry_g, p["stage"], sim.reservoirs[res]["ec_ds_m"], sim.reservoirs[res]["ph"],
		sim.total_transpired_l, sim.total_energy_kwh
	])
	_assert(bool(p["alive"]), "Plant survived 28-day run", failures)
	_assert(fresh_g >= 80.0 and fresh_g <= 320.0, "28-day butterhead fresh mass in realistic 80–320 g range (got %.1f g)" % fresh_g, failures)
	_assert(p["stage"] == "harvestable", "Plant reached harvestable stage (got %s)" % p["stage"], failures)
	_assert(sim.reservoirs[res]["ph"] >= 5.4 and sim.reservoirs[res]["ph"] <= 6.2, "Peristaltic held pH in band (got %.2f)" % sim.reservoirs[res]["ph"], failures)
	_assert(sim.total_transpired_l > 2.0, "Transpiration realistically pulled water from sump (%.2f L)" % sim.total_transpired_l, failures)


func _test_pump_failure_wilt_and_interrupt(failures: Array[String]) -> void:
	print("[Test 3] NFT pump-off wilt & bunk-skip alert interrupt...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)
	sim.add_light(rk, 0, 90.0)

	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	sim.set_pump_on(res, true)
	sim.seed_all_empty(ch)
	sim.bunk_skip(120.0) # 5 days healthy growth

	# Now stop pump and bunk-skip 24h -> should interrupt quickly with dry-roots alert!
	sim.set_pump_on(res, false)
	var skip_res: Dictionary = sim.bunk_skip(24.0)
	_assert(bool(skip_res["interrupted"]), "Bunk skip interrupted on NFT pump-off dry roots", failures)
	_assert(float(skip_res["elapsed_h"]) <= 6.0, "Interrupt fired rapidly within 6h (got %.1fh)" % float(skip_res["elapsed_h"]), failures)


func _test_led_height_ppfd_and_power_ledger(failures: Array[String]) -> void:
	print("[Test 4] LED lamp height -> PPFD optics & accurate kWh ledger...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 6)
	var led: String = sim.add_light(rk, 0, 100.0)

	sim.set_light_params(led, true, 0.22, 80.0, 16.0)
	var ppfd_low: float = sim.compute_site_ppfd(sim.channels[ch], 2, true)
	sim.set_light_params(led, true, 0.58, 80.0, 16.0)
	var ppfd_high: float = sim.compute_site_ppfd(sim.channels[ch], 2, true)
	_assert(ppfd_low > ppfd_high * 1.4, "Lowering LED increases canopy PPFD (low=%.0f vs high=%.0f)" % [ppfd_low, ppfd_high], failures)

	# 80 W for 16h/day over 24h = exactly 1.28 kWh (pump is OFF)
	for _h in range(24):
		sim.step_hour(1.0)
	_assert(absf(sim.total_energy_kwh - 1.28) < 0.005, "24h energy ledger exact: expected 1.28 kWh, got %.4f kWh" % sim.total_energy_kwh, failures)


func _collect_buttons(node: Node, out: Array[Button]) -> void:
	if node is Button:
		out.append(node as Button)
	for c in node.get_children():
		_collect_buttons(c, out)


func _find_btn(btns: Array[Button], label_substr: String) -> Button:
	for b in btns:
		if b.text.find(label_substr) >= 0:
			return b
	return null


func _test_hud_buttons_persist_stationary_cursor(failures: Array[String]) -> void:
	print("[Test 5] Stationary-cursor HUD button persistence across refresh ticks & clicks...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 6)
	var led: String = sim.add_light(rk, 0)

	var hud = HydroHudScript.new()
	root.add_child(hud)
	hud.setup(sim)

	# 1. Water Tap modal: +2 L clicked twice across refresh ticks without recreating button
	hud.open_station("water_tap", "utility_tap")
	var btns: Array[Button] = []
	_collect_buttons(hud._modal_body, btns)
	var btn_2l := _find_btn(btns, "+2 L")
	_assert(btn_2l != null, "Water Tap modal has '+2 L' button", failures)
	var id_2l := btn_2l.get_instance_id()
	hud._process(0.25)
	hud._process(0.25)
	btn_2l.pressed.emit()
	hud._process(0.25)
	btn_2l.pressed.emit()
	_assert(is_instance_valid(btn_2l) and not btn_2l.is_queued_for_deletion(), "Water Tap '+2 L' button never destroyed across ticks/clicks", failures)
	var btns_after: Array[Button] = []
	_collect_buttons(hud._modal_body, btns_after)
	_assert(_find_btn(btns_after, "+2 L").get_instance_id() == id_2l, "Water Tap '+2 L' kept exact same Button instance", failures)
	_assert(absf(sim.carboy_water_l - 4.0) < 0.01, "Two stationary clicks on '+2 L' drew 4.0 L (got %.2f L)" % sim.carboy_water_l, failures)

	# 2. Reservoir modal: Pour +2 L and +10 mL keep exact same Button instances
	hud.open_station("reservoir", res)
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_pour := _find_btn(btns, "Pour +2 L")
	var btn_dose := _find_btn(btns, "+10 mL")
	var id_pour := btn_pour.get_instance_id()
	var id_dose := btn_dose.get_instance_id()
	btn_pour.pressed.emit()
	hud._process(0.25)
	btn_pour.pressed.emit()
	btn_dose.pressed.emit()
	hud._process(0.25)
	btn_dose.pressed.emit()
	_assert(is_instance_valid(btn_pour) and btn_pour.get_instance_id() == id_pour, "Reservoir 'Pour +2 L' button persisted across clicks/ticks", failures)
	_assert(is_instance_valid(btn_dose) and btn_dose.get_instance_id() == id_dose, "Reservoir '+10 mL' button persisted across clicks/ticks", failures)
	_assert(absf(sim.reservoirs[res]["water_l"] - 4.0) < 0.01, "Two stationary clicks on 'Pour +2 L' poured 4.0 L (got %.2f L)" % sim.reservoirs[res]["water_l"], failures)

	# 3. Lab Control modal: +6 Hours persists across 0.2s ticks and repeated clicks
	hud.open_station("lab_control")
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_6h := _find_btn(btns, "+6 Hours")
	var id_6h := btn_6h.get_instance_id()
	hud._process(0.25)
	btn_6h.pressed.emit()
	hud._process(0.25)
	btn_6h.pressed.emit()
	_assert(is_instance_valid(btn_6h) and btn_6h.get_instance_id() == id_6h, "Lab Control '+6 Hours' button persisted across ticks/clicks", failures)
	_assert(absf(sim.sim_hours - 12.0) < 0.05, "Two stationary clicks on '+6 Hours' advanced 12.0 h (got %.2f h)" % sim.sim_hours, failures)

	# 4. Site & Light modals open and survive refresh ticks cleanly
	hud.open_station("site", ch, 0)
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_seed := _find_btn(btns, "Transplant Rooted Plugs")
	var id_seed := btn_seed.get_instance_id()
	btn_seed.pressed.emit()
	hud._process(0.25)
	_assert(is_instance_valid(btn_seed) and btn_seed.get_instance_id() == id_seed, "Site modal button persisted across click & tick", failures)

	hud.open_station("light", led)
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_pwr := _find_btn(btns, "Power:")
	var id_pwr := btn_pwr.get_instance_id()
	btn_pwr.pressed.emit()
	hud._process(0.25)
	_assert(is_instance_valid(btn_pwr) and btn_pwr.get_instance_id() == id_pwr, "Light modal power button persisted across click & tick", failures)

	hud.queue_free()


func _test_modal_navigation_history_and_back(failures: Array[String]) -> void:
	print("[Test 6] Multi-level modal navigation stack & Back return...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 6)
	var led: String = sim.add_light(rk, 0)

	var hud = HydroHudScript.new()
	root.add_child(hud)
	hud.setup(sim)

	var back_btn: Button = hud._back_btn
	_assert(back_btn != null, "Modal header creates persistent Back button", failures)
	var back_btn_id := back_btn.get_instance_id()

	# 1. Fresh root open on NFT Rack: Back is hidden & history depth == 0
	hud.open_station("rack", rk)
	_assert(hud.is_modal_open(), "Rack modal opened", failures)
	_assert(not back_btn.visible and hud.get_nav_history_depth() == 0, "Back button hidden at rack stack root", failures)

	# 2. Drill down: NFT Rack -> Inspect NFT Channel T1 #1
	var btns: Array[Button] = []
	_collect_buttons(hud._modal_body, btns)
	var inspect_ch_btn := _find_btn(btns, "Inspect " + String(sim.channels[ch]["label"]))
	_assert(inspect_ch_btn != null, "Rack modal has 'Inspect NFT Channel' button", failures)
	inspect_ch_btn.pressed.emit()

	_assert(hud._modal_kind == "site" and hud._modal_target_id == ch, "Drilled into exact NFT channel modal", failures)
	_assert(back_btn.visible and hud.get_nav_history_depth() == 1, "Back button visible at depth 1", failures)
	_assert(back_btn.text.find(String(sim.racks[rk]["label"])) >= 0, "Back button labels parent rack ('%s')" % back_btn.text, failures)

	# Switch to Site #3 and drill down another level into Plumbed Reservoir
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var site3_btn := _find_btn(btns, "#3")
	_assert(site3_btn != null, "Channel modal has site #3 selector", failures)
	site3_btn.pressed.emit()
	_assert(hud._modal_aux_idx == 2 and hud.get_nav_history_depth() == 1, "Site tab switch preserves depth 1 history", failures)

	var inspect_res_btn := _find_btn(btns, "Inspect " + String(sim.reservoirs[res]["label"]))
	_assert(inspect_res_btn != null, "Channel modal has 'Inspect <Reservoir>' drill-down", failures)
	inspect_res_btn.pressed.emit()
	_assert(hud._modal_kind == "reservoir" and hud._modal_target_id == res, "Drilled into plumbed reservoir modal", failures)
	_assert(back_btn.visible and hud.get_nav_history_depth() == 2, "Back button visible at depth 2", failures)

	# Simulate periodic HUD ticks while nested; Back button must never be recreated
	hud._process(0.25)
	hud._process(0.25)
	_assert(is_instance_valid(back_btn) and back_btn.get_instance_id() == back_btn_id, "Back button persisted across refresh ticks", failures)

	# 3. Pop back once -> returns to NFT Channel at Site #3, Back still visible for Rack
	back_btn.pressed.emit()
	_assert(hud._modal_kind == "site" and hud._modal_target_id == ch and hud._modal_aux_idx == 2, "First Back returned to exact NFT channel & site #3", failures)
	_assert(back_btn.visible and hud.get_nav_history_depth() == 1, "Back remains visible at depth 1 after first pop", failures)

	# 4. Pop back again -> returns to exact NFT Rack modal, Back disappears at root
	back_btn.pressed.emit()
	_assert(hud._modal_kind == "rack" and hud._modal_target_id == rk, "Second Back returned to exact NFT rack modal", failures)
	_assert(not back_btn.visible and hud.get_nav_history_depth() == 0, "Back button disappears at stack root", failures)
	_assert(is_instance_valid(back_btn) and back_btn.get_instance_id() == back_btn_id, "Back button kept exact instance across navigation", failures)

	# 5. Also verify Rack -> Adjust LED -> Back returns to Rack
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var adj_led_btn := _find_btn(btns, "Adjust " + String(sim.lights[led]["label"]))
	_assert(adj_led_btn != null, "Rack modal has 'Adjust LED' button", failures)
	adj_led_btn.pressed.emit()
	_assert(hud._modal_kind == "light" and hud._modal_target_id == led and back_btn.visible, "Rack -> Adjust LED pushed history", failures)
	back_btn.pressed.emit()
	_assert(hud._modal_kind == "rack" and hud._modal_target_id == rk and not back_btn.visible, "Back from LED returned to Rack root", failures)

	# 6. Verify Lab Control -> Reservoir -> close_modal() clears stack cleanly
	hud.open_station("lab_control")
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var res_jump_btn := _find_btn(btns, String(sim.reservoirs[res]["label"]))
	_assert(res_jump_btn != null, "Lab Control has Quick Jump reservoir button", failures)
	res_jump_btn.pressed.emit()
	_assert(hud._modal_kind == "reservoir" and back_btn.visible and hud.get_nav_history_depth() == 1, "Lab Control -> Reservoir pushed history", failures)

	hud.close_modal()
	_assert(not hud.is_modal_open() and not back_btn.visible and hud.get_nav_history_depth() == 0, "close_modal clears history stack and hides Back", failures)

	# 7. Fresh open_station while nested clears history cleanly
	hud.open_station("rack", rk)
	hud.navigate_to_station("site", ch, 0)
	_assert(hud.get_nav_history_depth() == 1 and back_btn.visible, "Nested before fresh world open", failures)
	hud.open_station("water_tap", "utility_tap")
	_assert(hud._modal_kind == "water_tap" and not back_btn.visible and hud.get_nav_history_depth() == 0, "Fresh open_station clears history stack and hides Back", failures)

	hud.queue_free()


func _test_mars_clock_drives_hydro_sim_automatically(failures: Array[String]) -> void:
	print("[Test 7] 0 starter racks, 66% MarsClock (3.3 m/s) skybox/sun/hydro lockstep & bunk-skip...")
	var holder := Node3D.new()
	root.add_child(holder)

	var sky_mat := ShaderMaterial.new()
	var clock = MarsClockScript.new()
	clock.name = "MarsClock"
	holder.add_child(clock)
	clock.setup(null, null, null, sky_mat, null, 1, MarsClockScript.DEFAULT_START_MINUTES)

	_assert(absf(clock.time_scale_min_per_sec - 3.3) < 0.001, "MarsClock default speed slowed to 66%% (3.3 in-game min/s, got %.2f)" % clock.time_scale_min_per_sec, failures)
	var hour_angle_before: float = float(sky_mat.get_shader_parameter("hour_angle"))

	var mgr = HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()

	_assert(mgr.sim.racks.is_empty() and mgr.sim.reservoirs.is_empty() and mgr.sim.channels.is_empty(), "Fresh lab starts with 0 pre-placed starter growth shelves", failures)
	_assert(mgr.mars_clock == clock, "HydroLabManager auto-bound sibling MarsClock", failures)
	_assert(mgr.sim.mars_clock_linked, "HydroSim flagged mars_clock_linked", failures)
	_assert(mgr.sim.format_clock() == "Sol 1 · 09:00", "HydroSim clock matches MarsClock Sol 1 09:00 (got '%s')" % mgr.sim.format_clock(), failures)

	# Manually place a 2-tier NFT rack (100% manual player workflow)
	var rk_id: String = mgr.sim.add_rack("rack_2tier", Vector3(10.30, mgr.FLOOR_Y, -3.10), -PI * 0.5)
	var res_id: String = mgr.sim.add_reservoir("sump_30l", rk_id, Vector3.ZERO, 0.0)
	var cids: Array[String] = mgr.sim.add_tier_channels(rk_id, 0, res_id)
	mgr.sim.add_light(rk_id, 0, 220.0, 2)
	mgr.rebuild_all_hardware_visuals()
	var ch_id: String = cids[0]

	for _trip in range(2):
		mgr.sim.draw_utility_water(10.0)
		mgr.sim.pour_carboy_into_reservoir(res_id, 10.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "part_a", 200.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "part_b", 200.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "ph_down", 5.0)
	mgr.sim.set_pump_on(res_id, true)
	mgr.sim.seed_all_empty(ch_id)

	var pid: String = mgr.sim.channels[ch_id]["site_plants"][2]
	var dry_before: float = float(mgr.sim.plants[pid]["dry_kg"])
	var water_before: float = float(mgr.sim.reservoirs[res_id]["water_l"])

	# Advance ONLY MarsClock._process (60 real seconds at 3.3 min/s = 198 min = 3.30 Martian hours)
	for _s in range(60):
		clock._process(1.0)

	var hour_angle_after: float = float(sky_mat.get_shader_parameter("hour_angle"))
	var dry_after: float = float(mgr.sim.plants[pid]["dry_kg"])
	var water_after: float = float(mgr.sim.reservoirs[res_id]["water_l"])
	_assert(absf(mgr.sim.sim_hours - 3.3) < 0.05, "MarsClock auto-advanced HydroSim by ~3.30h at 66%% speed (got %.3fh)" % mgr.sim.sim_hours, failures)
	_assert(absf(clock.minutes_in_sol - 738.0) < 0.01 and mgr.sim.format_clock() == clock.get_formatted_time().replace("  ", " · "), "HydroSim clock stayed in exact lockstep with MarsClock (got '%s' vs '%s')" % [mgr.sim.format_clock(), clock.get_formatted_time()], failures)
	_assert(absf((hour_angle_after - hour_angle_before) - (198.0 / 1477.0) * TAU) < 0.01, "Skybox shader hour_angle rotated in exact lockstep with MarsClock", failures)
	_assert(dry_after > dry_before, "Plant dry mass grew automatically from MarsClock (%.6f -> %.6f kg)" % [dry_before, dry_after], failures)
	_assert(mgr.sim.total_transpired_l > 0.0 and water_after < water_before, "Water uptake reduced reservoir automatically (%.4f -> %.4f L)" % [water_before, water_after], failures)
	_assert(mgr.sim.total_energy_kwh > 0.2, "Power kWh ledger accumulated automatically (%.3f kWh)" % mgr.sim.total_energy_kwh, failures)

	# Pausing MarsClock pauses automatic hydro progression
	var h_before_pause: float = mgr.sim.sim_hours
	clock.paused = true
	clock._process(2.0)
	_assert(absf(mgr.sim.sim_hours - h_before_pause) < 0.001, "Paused MarsClock halts automatic HydroSim stepping", failures)
	clock.paused = false

	# Synced bunk skip advances BOTH HydroSim and MarsClock together without double-stepping
	var clock_min_before: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var h_before_skip: float = mgr.sim.sim_hours
	mgr.bunk_skip_synced(6.0)
	var clock_min_after: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	_assert(absf((mgr.sim.sim_hours - h_before_skip) - 6.0) < 0.01, "bunk_skip_synced advanced HydroSim exactly +6.0h (got %.3fh)" % (mgr.sim.sim_hours - h_before_skip), failures)
	_assert(absf((clock_min_after - clock_min_before) - 360.0) < 0.5, "bunk_skip_synced advanced MarsClock exactly +360 min (got %.1f min)" % (clock_min_after - clock_min_before), failures)

	# Lab Control HUD button 'Live (3.3m/s)' and '+6 Hours' keep MarsClock + HydroSim in lockstep
	mgr.hud.open_station("lab_control")
	var btns: Array[Button] = []
	_collect_buttons(mgr.hud._modal_body, btns)
	var live_btn := _find_btn(btns, "Live (3.3m/s)")
	var btn_6h := _find_btn(btns, "+6 Hours")
	_assert(live_btn != null and btn_6h != null, "Lab Control shows MarsClock Live (3.3m/s) and +6 Hours controls", failures)
	var min_pre_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var h_pre_hud: float = mgr.sim.sim_hours
	btn_6h.pressed.emit()
	var min_post_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	_assert(absf((mgr.sim.sim_hours - h_pre_hud) - 6.0) < 0.01, "HUD '+6 Hours' advanced HydroSim +6.0h", failures)
	_assert(absf((min_post_hud - min_pre_hud) - 360.0) < 0.5, "HUD '+6 Hours' advanced MarsClock +360 min in lockstep", failures)

	root.remove_child(holder)
	holder.free()


func _collect_labels(node: Node, out: Array[Label]) -> void:
	if node is Label:
		out.append(node as Label)
	for c in node.get_children():
		_collect_labels(c, out)


func _count_label3d(node: Node) -> int:
	var n := 1 if node is Label3D else 0
	for c in node.get_children():
		n += _count_label3d(c)
	return n


func _modal_all_text(modal_body: Node) -> String:
	var parts: PackedStringArray = []
	var lbls: Array[Label] = []
	_collect_labels(modal_body, lbls)
	for l in lbls:
		parts.append(l.text)
	var btns: Array[Button] = []
	_collect_buttons(modal_body, btns)
	for b in btns:
		parts.append(b.text)
	return "\n".join(parts)


func _test_no_magic_info_and_manual_snapshots(failures: Array[String]) -> void:
	print("[Test 8] No-Magic rules: zero Label3D, zero top alerts, frozen manual EC/pH snapshots, no growing plant mass...")
	var holder := Node3D.new()
	root.add_child(holder)

	var mgr = HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()

	# 1. Zero Label3D anywhere in the entire hydro scene tree
	var label3d_count := _count_label3d(mgr)
	_assert(label3d_count == 0, "Zero floating Label3D nodes anywhere in HydroLabManager (got %d)" % label3d_count, failures)

	# 2. Zero top-of-screen alert banners or top-anchored magic telemetry boxes in HydroHud
	var top_panels := 0
	for c in mgr.hud.get_children():
		if c is PanelContainer and c != mgr.hud._modal_bg:
			var pc := c as PanelContainer
			if pc.anchor_top < 0.2:
				top_panels += 1
	_assert(top_panels == 0, "Zero top-of-screen alert/telemetry panels in HydroHud (got %d)" % top_panels, failures)

	# 3. Unmeasured reservoir hides live EC / pH / Temp until manually hand-measured
	var rk_id: String = mgr.sim.add_rack("rack_2tier", Vector3(10.30, mgr.FLOOR_Y, -3.10), -PI * 0.5)
	var res_id: String = mgr.sim.add_reservoir("sump_30l", rk_id, Vector3.ZERO, 0.0)
	var cids: Array[String] = mgr.sim.add_tier_channels(rk_id, 0, res_id)
	mgr.sim.add_light(rk_id, 0, 220.0, 2)
	mgr.rebuild_all_hardware_visuals()
	var ch_id: String = cids[0]
	for _t in range(2):
		mgr.sim.draw_utility_water(10.0)
		mgr.sim.pour_carboy_into_reservoir(res_id, 10.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "part_a", 200.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "part_b", 200.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "ph_down", 5.0)
	mgr.sim.set_pump_on(res_id, true)

	var live_ec_str := "%.2f" % float(mgr.sim.reservoirs[res_id]["ec_ds_m"])
	var live_ph_str := "%.2f" % float(mgr.sim.reservoirs[res_id]["ph"])

	mgr.hud.open_station("reservoir", res_id)
	var unmeasured_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(unmeasured_txt.find("Unmeasured") >= 0, "Unmeasured reservoir modal explicitly states Unmeasured", failures)
	_assert(unmeasured_txt.find("EC: " + live_ec_str) < 0 and unmeasured_txt.find("pH: " + live_ph_str) < 0, "Unmeasured reservoir modal hides live EC/pH values", failures)

	mgr.hud.open_station("lab_control")
	var lab_unmeasured_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(lab_unmeasured_txt.find("Unmeasured") >= 0 and lab_unmeasured_txt.find("EC " + live_ec_str) < 0, "Lab Control shows Unmeasured instead of live reservoir EC", failures)

	# 4. Hand-Measure captures frozen timestamped snapshot that does NOT drift when sim chemistry changes
	mgr.hud.open_station("reservoir", res_id)
	var btns: Array[Button] = []
	_collect_buttons(mgr.hud._modal_body, btns)
	var measure_btn := _find_btn(btns, "Hand-Measure (EC / pH / Temp)")
	_assert(measure_btn != null, "Reservoir modal exposes 'Hand-Measure (EC / pH / Temp)' button", failures)
	measure_btn.pressed.emit()

	var snap1_ec := float(mgr.sim.reservoirs[res_id]["last_measured_ec"])
	var snap1_ph := float(mgr.sim.reservoirs[res_id]["last_measured_ph"])
	var snap1_clock := String(mgr.sim.reservoirs[res_id]["last_measured_clock"])
	var snap1_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(bool(mgr.sim.reservoirs[res_id]["has_manual_reading"]), "Manual measurement flag set", failures)
	_assert(snap1_txt.find("EC: %.2f" % snap1_ec) >= 0 and snap1_txt.find(snap1_clock) >= 0, "Reservoir modal displays captured snapshot + timestamp", failures)

	# Mutate chemistry heavily and advance time without re-measuring
	mgr.sim.dose_reservoir_from_jug(res_id, "part_a", 150.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "part_b", 150.0)
	mgr.sim.dose_reservoir_from_jug(res_id, "ph_down", 6.0)
	for _h in range(12):
		mgr.sim.step_hour(1.0)
	mgr.hud._process(0.25)

	var live_ec_after := float(mgr.sim.reservoirs[res_id]["ec_ds_m"])
	_assert(absf(live_ec_after - snap1_ec) > 0.35, "Internal sim EC drifted significantly (%.2f -> %.2f)" % [snap1_ec, live_ec_after], failures)
	_assert(absf(float(mgr.sim.reservoirs[res_id]["last_measured_ec"]) - snap1_ec) < 0.001, "Stored last_measured_ec remained frozen during drift", failures)
	_assert(absf(float(mgr.sim.reservoirs[res_id]["last_measured_ph"]) - snap1_ph) < 0.001, "Stored last_measured_ph remained frozen during drift", failures)
	var frozen_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(frozen_txt.find("EC: %.2f" % snap1_ec) >= 0 and frozen_txt.find("EC: %.2f" % live_ec_after) < 0, "UI stays strictly frozen at old reading until re-measured", failures)

	# Re-measure updates snapshot to current values & new timestamp
	measure_btn.pressed.emit()
	var snap2_ec := float(mgr.sim.reservoirs[res_id]["last_measured_ec"])
	var snap2_clock := String(mgr.sim.reservoirs[res_id]["last_measured_clock"])
	_assert(absf(snap2_ec - live_ec_after) < 0.01 and snap2_clock != snap1_clock, "Second Hand-Measure updated snapshot EC (%.2f) and timestamp ('%s')" % [snap2_ec, snap2_clock], failures)

	# 5. Growing plant modal exposes ONLY observable traits (no grams/dry mass/stress %); harvest reveals weighed fresh mass
	mgr.sim.seed_site(ch_id, 0)
	for _h in range(360): # 15 days -> mid-size rosette
		mgr.sim.step_hour(1.0)
		if mgr.sim.reservoirs[res_id]["water_l"] < 12.0:
			mgr.sim.draw_utility_water(10.0)
			mgr.sim.pour_carboy_into_reservoir(res_id, 10.0)

	mgr.hud.open_station("site", ch_id, 0)
	var grow_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(grow_txt.find("Fresh Mass") < 0 and grow_txt.find("Dry Mass") < 0, "Growing plant modal hides Fresh Mass and Dry Mass", failures)
	_assert(grow_txt.find("Chlorosis:") < 0 and grow_txt.find("PPFD") < 0 and grow_txt.find("DLI") < 0, "Growing plant modal hides hidden stress %, PPFD, and DLI", failures)
	_assert(grow_txt.find("Visual Stage:") >= 0 and grow_txt.find("Foliage & Turgor:") >= 0, "Growing plant modal shows observable visual stage & foliage cues", failures)

	btns.clear()
	_collect_buttons(mgr.hud._modal_body, btns)
	var harvest_btn := _find_btn(btns, "Harvest & Weigh")
	_assert(harvest_btn != null, "Channel modal exposes Harvest & Weigh button", failures)
	harvest_btn.pressed.emit()
	var post_harvest_txt := _modal_all_text(mgr.hud._modal_body)
	_assert(post_harvest_txt.find("Weighed Harvest") >= 0 and post_harvest_txt.find("g fresh") >= 0, "Harvesting reveals actual weighed fresh mass in grams", failures)

	root.remove_child(holder)
	holder.free()


func _test_linear_bar_ppfd_uniformity_and_falloff(failures: Array[String]) -> void:
	print("[Test 9] Linear 3D line-segment LED bar PPFD uniformity vs point source & height/lateral falloff...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var led_id: String = sim.add_light(rk, 0, 220.0, 2)
	sim.set_light_params(led_id, true, 0.35, 80.0, 16.0)
	var led: Dictionary = sim.lights[led_id]
	var bar_len := float(led["bar_length_m"])
	var h := float(led["height_above_tray_m"])

	var ppfd_q1: float = sim.compute_point_ppfd(led, -bar_len * 0.25, 0.0, true)
	var ppfd_mid: float = sim.compute_point_ppfd(led, 0.0, 0.0, true)
	var ppfd_q3: float = sim.compute_point_ppfd(led, bar_len * 0.25, 0.0, true)
	var uniformity := ppfd_q1 / maxf(ppfd_mid, 1e-6)

	# Compare against an equivalent single point source at x = 0 with the same cosine lobe m = LINEAR_LED_BEAM_M
	var dx_q := bar_len * 0.25
	var m := float(HydroSimScript.LINEAR_LED_BEAM_M)
	var r_mid := h
	var r_q := sqrt(dx_q * dx_q + h * h)
	var point_source_ratio := pow(r_mid / r_q, m + 3.0)

	_assert(absf(ppfd_q1 - ppfd_q3) < 0.05, "Linear bar PPFD symmetric at 1/4 & 3/4 (%.1f vs %.1f)" % [ppfd_q1, ppfd_q3], failures)
	_assert(uniformity >= 0.85, "Linear bar 1/4-to-center PPFD uniformity >= 0.85 (got %.3f; point source would be %.3f)" % [uniformity, point_source_ratio], failures)
	_assert(uniformity > point_source_ratio + 0.30, "Linear bar is dramatically more uniform along length than a point source", failures)

	# Height falloff
	sim.set_light_params(led_id, true, 0.22, 80.0, 16.0)
	var ppfd_close: float = sim.compute_point_ppfd(led, 0.0, 0.0, true)
	sim.set_light_params(led_id, true, 0.58, 80.0, 16.0)
	var ppfd_far: float = sim.compute_point_ppfd(led, 0.0, 0.0, true)
	_assert(ppfd_close > ppfd_far * 1.5, "Linear bar PPFD falls off properly with height (close=%.0f vs far=%.0f)" % [ppfd_close, ppfd_far], failures)

	# Lateral coverage across all 3 hex lanes (z = -0.215, 0, +0.215) vs far outside rack (z = 0.55)
	sim.set_light_params(led_id, true, 0.35, 80.0, 16.0)
	var ppfd_lane_center: float = sim.compute_point_ppfd(led, 0.0, 0.0, true)
	var ppfd_lane_outer: float = sim.compute_point_ppfd(led, 0.0, HydroSimScript.HEX_LANE_SPACING_M, true)
	var ppfd_far_outside: float = sim.compute_point_ppfd(led, 0.0, 0.55, true)
	_assert(ppfd_lane_outer / ppfd_lane_center >= 0.78, "Dual linear bars illuminate outer hex channels evenly (outer/center = %.3f)" % (ppfd_lane_outer / ppfd_lane_center), failures)
	_assert(ppfd_far_outside < ppfd_lane_center * 0.40, "Linear bar PPFD falls off outside the shelf laterally (outside=%.0f vs center=%.0f)" % [ppfd_far_outside, ppfd_lane_center], failures)


func _test_3_channel_hex_packing_layout(failures: Array[String]) -> void:
	print("[Test 10] 3-channel-per-shelf optimal 2D hexagonal circle packing geometry...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var cids: Array[String] = sim.add_tier_channels(rk, 0, res)

	_assert(cids.size() == 3, "Tier holds 3 parallel NFT channels side-by-side (got %d)" % cids.size(), failures)

	var ch_rear: Dictionary = sim.channels[cids[0]]
	var ch_center: Dictionary = sim.channels[cids[1]]
	var ch_front: Dictionary = sim.channels[cids[2]]

	var dy := float(HydroSimScript.HEX_LANE_SPACING_M)
	var expected_pitch := (2.0 / sqrt(3.0)) * dy
	_assert(absf(float(ch_rear["lane_z_m"]) + dy) < 0.001 and absf(float(ch_center["lane_z_m"])) < 0.001 and absf(float(ch_front["lane_z_m"]) - dy) < 0.001, "Rear/Center/Front lanes spaced by d_y = %.3f m" % dy, failures)
	_assert(int(ch_rear["site_count"]) == 5 and int(ch_center["site_count"]) == 4 and int(ch_front["site_count"]) == 5, "Hex tier has 5 + 4 + 5 = 14 plant sites (got %d + %d + %d)" % [int(ch_rear["site_count"]), int(ch_center["site_count"]), int(ch_front["site_count"])], failures)

	# Verify exact half-pitch offset (s / 2) between Center channel and Rear/Front channels
	var x_rear0 := float(ch_rear["site_x_offsets"][0])
	var x_rear1 := float(ch_rear["site_x_offsets"][1])
	var x_ctr0 := float(ch_center["site_x_offsets"][0])
	var actual_pitch := x_rear1 - x_rear0
	var center_offset := x_ctr0 - x_rear0
	_assert(absf(actual_pitch - expected_pitch) < 0.001, "Along-channel pitch s = 2/sqrt(3) * d_y (expected %.4f m, got %.4f m)" % [expected_pitch, actual_pitch], failures)
	_assert(absf(center_offset - expected_pitch * 0.5) < 0.001, "Center channel offset by exact s/2 = %.4f m (got %.4f m)" % [expected_pitch * 0.5, center_offset], failures)

	# Collect all 14 2D site coordinates (x, z) and check minimum pairwise spacing across ALL neighbors
	var pts: Array[Vector2] = []
	for cid in cids:
		var ch: Dictionary = sim.channels[cid]
		var z := float(ch["lane_z_m"])
		for xo in ch["site_x_offsets"]:
			pts.append(Vector2(float(xo), z))

	var min_dist := 999.0
	for i in range(pts.size()):
		for j in range(i + 1, pts.size()):
			min_dist = minf(min_dist, pts[i].distance_to(pts[j]))
	_assert(absf(min_dist - expected_pitch) < 0.002, "Minimum 2D nearest-neighbor spacing across all 14 hex sites equals s = %.4f m (got %.4f m)" % [expected_pitch, min_dist], failures)


func _test_mini_dwc_germination_bath_and_transplant(failures: Array[String]) -> void:
	print("[Test 11] Mini-DWC germination bath progression (Dormant -> Sprouting -> Rooted) & NFT transplant...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res)
	sim.add_light(rk, 0, 220.0, 2)

	# 1. Attempting to transplant into NFT with 0 rooted plugs fails cleanly with clear guidance
	var early_res: Dictionary = sim.transplant_from_bath(ch, 0)
	_assert(not bool(early_res["ok"]) and String(early_res["reason"]).find("Mini-DWC") >= 0, "NFT transplant cleanly requires rooted plugs from Mini-DWC bath first", failures)

	# 2. Fill carboy at lab sink, top off bath, turn on aerator & propagation LED, sow 15 plugs
	sim.draw_utility_water(4.0)
	var poured: float = sim.pour_carboy_into_bath(1.4)
	_assert(poured > 0.5, "Carboy water poured into Mini-DWC bath (%.2f L)" % poured, failures)
	sim.set_bath_aerator(true)
	sim.set_bath_light(true)
	var sown: int = sim.sow_all_empty_bath_slots()
	_assert(sown == 15, "Sowed all 15 rockwool plugs in Mini-DWC bath", failures)
	_assert(int(sim.count_bath_stages()["dormant"]) == 15, "Newly sown plugs start in Dormant stage", failures)

	# 3. Advance 30 hours -> Sprouting (cotyledons)
	for _h in range(30):
		sim.step_hour(1.0)
	_assert(int(sim.count_bath_stages()["sprouting"]) == 15, "Plugs advance to Sprouting (cotyledons) after 30h", failures)

	# 4. Advance another 48 hours (78h total) -> Rooted (ready for NFT)
	for _h in range(48):
		sim.step_hour(1.0)
	_assert(sim.count_rooted_bath_plugs() == 15, "Plugs advance to Rooted (white root tips) after 78h", failures)

	# 5. Transplant into NFT pulls rooted plugs from Mini-DWC bath cleanly
	var tr1: Dictionary = sim.transplant_from_bath(ch, 0)
	_assert(bool(tr1["ok"]) and sim.count_rooted_bath_plugs() == 14, "Single transplant consumed 1 rooted plug (14 left) and seeded NFT site #1", failures)
	var tr_all: Dictionary = sim.transplant_all_from_bath(ch)
	_assert(bool(tr_all["ok"]) and int(tr_all["transplanted"]) == 4 and sim.count_rooted_bath_plugs() == 10, "Batch transplant filled remaining 4 sites on Rear lane (10 rooted plugs left)", failures)

	# 6. Bath HUD enforces No-Magic rules (unmeasured until manual dip)
	var hud = HydroHudScript.new()
	root.add_child(hud)
	hud.setup(sim)
	hud.open_station("germination_bath", "germination_bath")
	var bath_txt := _modal_all_text(hud._modal_body)
	_assert(bath_txt.find("Unmeasured") >= 0 and bath_txt.find("0.35") < 0, "Mini-DWC bath modal hides live EC until manually hand-measured", failures)
	var btns: Array[Button] = []
	_collect_buttons(hud._modal_body, btns)
	var mbtn := _find_btn(btns, "Hand-Measure Bath")
	_assert(mbtn != null, "Mini-DWC bath modal exposes manual Hand-Measure button", failures)
	mbtn.pressed.emit()
	var bath_measured := _modal_all_text(hud._modal_body)
	_assert(bath_measured.find("EC 0.35") >= 0, "Manual bath Hand-Measure displays frozen timestamped reading", failures)
	hud.queue_free()


func _test_peristaltic_solution_b_and_live_dt_regression(failures: Array[String]) -> void:
	print("[Test 12] Automated peristaltic doser: live dt_h=0.015h A+B ramp, no acid overshoot, Solution B catch-up, empty-jug interlock & rotor gating...")
	# A. Fresh-water commissioning at live MarsClock dt_h = 0.015 h (checks clampf min<=max & no acid-first overshoot)
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	for _t in range(3):
		sim.draw_utility_water(10.0)
		sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.install_peristaltic(res, true)
	sim.configure_peristaltic(res, true, 1.20, 5.80)

	# Step 800 live slices of dt_h = 0.015 h (12.0 Mars hours total)
	for _i in range(800):
		sim.step_hour(0.015)

	var r: Dictionary = sim.reservoirs[res]
	var a_dosed := float(r["peristaltic_dosed_a_ml"])
	var b_dosed := float(r["peristaltic_dosed_b_ml"])
	var ph_dosed := float(r["peristaltic_dosed_ph_ml"])
	var ec_end := float(r["ec_ds_m"])
	var ph_end := float(r["ph"])
	_assert(ec_end >= 1.17 and ec_end <= 1.26, "Live dt_h=0.015h ramp reached target EC ~1.20 without 1.14 stall (got %.3f)" % ec_end, failures)
	_assert(absf(a_dosed - b_dosed) < 5.0 and b_dosed > 240.0, "Live dt_h=0.015h dosed balanced Part A (%.1f mL) and Part B (%.1f mL)" % [a_dosed, b_dosed], failures)
	_assert(ph_dosed < 16.0 and ph_end >= 5.65 and ph_end <= 5.95, "Nutrients buffered tank before acid trim (HNO3=%.1f mL, pH=%.2f; no 29.7mL overshoot)" % [ph_dosed, ph_end], failures)

	# When settled at target EC & pH, no rotor head should be active!
	sim.step_hour(0.015)
	var idle_heads: Array = r["peristaltic_head_active"]
	_assert(not bool(idle_heads[0]) and not bool(idle_heads[1]) and not bool(idle_heads[2]), "Settled auto-doser keeps all 3 pump rotors idle", failures)

	# B. Solution B catch-up when Part A was manually dosed first (no EC lockout of Part B!)
	var sim2 = HydroSimScript.new()
	var rk2: String = sim2.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res2: String = sim2.add_reservoir("sump_30l", rk2, Vector3.ZERO)
	for _t in range(3):
		sim2.draw_utility_water(10.0)
		sim2.pour_carboy_into_reservoir(res2, 10.0)
	sim2.dose_reservoir_from_jug(res2, "part_a", 300.0) # Manual Part A only!
	sim2.set_pump_on(res2, true)
	sim2.install_peristaltic(res2, true)
	sim2.configure_peristaltic(res2, true, 1.20, 5.80)
	for _h in range(12):
		sim2.step_hour(1.0)
	var r2: Dictionary = sim2.reservoirs[res2]
	var k_mm := (float(r2["ions_mol"]["K"]) / float(r2["water_l"])) * 1000.0
	var p_mm := (float(r2["ions_mol"]["P"]) / float(r2["water_l"])) * 1000.0
	_assert(float(r2["peristaltic_dosed_b_ml"]) > 240.0 and float(r2["peristaltic_dosed_a_ml"]) < 20.0, "Part B head independently caught up after manual Part A (A=%.1f mL, B=%.1f mL)" % [float(r2["peristaltic_dosed_a_ml"]), float(r2["peristaltic_dosed_b_ml"])], failures)
	_assert(k_mm > 2.4 and p_mm > 0.4, "Part B nutrients K (%.2f mM) and P (%.2f mM) properly applied" % [k_mm, p_mm], failures)

	# C. Empty-jug safety interlock: dry Part B jug stops Part A from pumping unopposed & keeps rotors idle
	var sim3 = HydroSimScript.new()
	var rk3: String = sim3.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res3: String = sim3.add_reservoir("sump_30l", rk3, Vector3.ZERO)
	for _t in range(2):
		sim3.draw_utility_water(10.0)
		sim3.pour_carboy_into_reservoir(res3, 10.0)
	sim3.jugs["part_b"]["remaining_ml"] = 0.0
	sim3.set_pump_on(res3, true)
	sim3.install_peristaltic(res3, true)
	sim3.configure_peristaltic(res3, true, 1.20, 5.80)
	sim3.step_hour(0.015)
	var r3: Dictionary = sim3.reservoirs[res3]
	var dry_heads: Array = r3["peristaltic_head_active"]
	_assert(float(r3["peristaltic_dosed_a_ml"]) == 0.0 and float(r3["peristaltic_dosed_b_ml"]) == 0.0, "Dry Part B jug safely interlocks Part A (0 mL pumped)", failures)
	_assert(not bool(dry_heads[0]) and not bool(dry_heads[1]) and not bool(dry_heads[2]), "Empty-jug interlock keeps all 3 rotors stopped", failures)

	# Refilling Part B resumes balanced A+B pumping immediately (while Head C waits for nutrient buffering)
	sim3.refill_jug("part_b")
	sim3.step_hour(0.015)
	var active_heads: Array = r3["peristaltic_head_active"]
	_assert(float(r3["peristaltic_dosed_a_ml"]) > 0.4 and float(r3["peristaltic_dosed_b_ml"]) > 0.4, "Refilling Part B resumed balanced A+B dosing (A=%.2f, B=%.2f mL)" % [float(r3["peristaltic_dosed_a_ml"]), float(r3["peristaltic_dosed_b_ml"])], failures)
	_assert(bool(active_heads[0]) and bool(active_heads[1]) and not bool(active_heads[2]), "Per-head rotor flags spin only actively pumping Heads A & B while Head C waits", failures)


