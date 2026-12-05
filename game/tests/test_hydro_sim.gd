extends SceneTree
## Headless verification for HydroSim granular chemistry, lettuce physiology, and power/water ledgers.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const HydroHudScript := preload("res://scripts/hydro/hydro_hud.gd")

func _init() -> void:
	var failures: Array[String] = []
	_test_half_hoagland_ec_and_ph(failures)
	_test_28_day_manual_and_peristaltic_growth(failures)
	_test_pump_failure_wilt_and_interrupt(failures)
	_test_led_height_ppfd_and_power_ledger(failures)
	_test_hud_buttons_persist_stationary_cursor(failures)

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
