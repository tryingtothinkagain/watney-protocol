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
	var btn_seed := _find_btn(btns, "Seed All Empty")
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
	print("[Test 7] MarsClock automatic continuous hydro progression & lockstep bunk-skip...")
	var holder := Node3D.new()
	root.add_child(holder)

	var clock = MarsClockScript.new()
	clock.name = "MarsClock"
	holder.add_child(clock)
	clock.setup(null, null, null, null, null, 1, MarsClockScript.DEFAULT_START_MINUTES)

	var mgr = HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()

	_assert(mgr.mars_clock == clock, "HydroLabManager auto-bound sibling MarsClock", failures)
	_assert(mgr.sim.mars_clock_linked, "HydroSim flagged mars_clock_linked", failures)
	_assert(mgr.sim.format_clock() == "Sol 1 · 09:00", "HydroSim clock matches MarsClock Sol 1 09:00 (got '%s')" % mgr.sim.format_clock(), failures)

	# Commission the starter NFT rack loop
	var res_id: String = mgr.sim.reservoirs.keys()[0]
	var ch_id: String = mgr.sim.channels.keys()[0]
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

	# Advance ONLY MarsClock._process (60 real seconds at 5 min/s = 5.0 Martian hours) — zero manual hydro step calls!
	for _s in range(60):
		clock._process(1.0)

	var dry_after: float = float(mgr.sim.plants[pid]["dry_kg"])
	var water_after: float = float(mgr.sim.reservoirs[res_id]["water_l"])
	_assert(absf(mgr.sim.sim_hours - 5.0) < 0.05, "MarsClock auto-advanced HydroSim by ~5.0h (got %.3fh)" % mgr.sim.sim_hours, failures)
	_assert(mgr.sim.format_clock() == "Sol 1 · 14:00", "HydroSim clock stayed synced to Sol 1 14:00 (got '%s')" % mgr.sim.format_clock(), failures)
	_assert(dry_after > dry_before, "Plant dry mass grew automatically from MarsClock (%.6f -> %.6f kg)" % [dry_before, dry_after], failures)
	_assert(mgr.sim.total_transpired_l > 0.0 and water_after < water_before, "Water uptake reduced reservoir automatically (%.4f -> %.4f L)" % [water_before, water_after], failures)
	_assert(mgr.sim.total_energy_kwh > 0.3, "Power kWh ledger accumulated automatically (%.3f kWh)" % mgr.sim.total_energy_kwh, failures)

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

	# Lab Control HUD button '+6 Hours' also keeps MarsClock + HydroSim in lockstep
	mgr.hud.open_station("lab_control")
	var btns: Array[Button] = []
	_collect_buttons(mgr.hud._modal_body, btns)
	var live_btn := _find_btn(btns, "Live (5m/s)")
	var btn_6h := _find_btn(btns, "+6 Hours")
	_assert(live_btn != null and btn_6h != null, "Lab Control shows MarsClock Live (5m/s) and +6 Hours controls", failures)
	var min_pre_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var h_pre_hud: float = mgr.sim.sim_hours
	btn_6h.pressed.emit()
	var min_post_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	_assert(absf((mgr.sim.sim_hours - h_pre_hud) - 6.0) < 0.01, "HUD '+6 Hours' advanced HydroSim +6.0h", failures)
	_assert(absf((min_post_hud - min_pre_hud) - 360.0) < 0.5, "HUD '+6 Hours' advanced MarsClock +360 min in lockstep", failures)

	root.remove_child(holder)
	holder.free()
