extends SceneTree
## Headless verification for HydroSim granular chemistry, lettuce physiology, and power/water ledgers.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const HydroHudScript := preload("res://scripts/hydro/hydro_hud.gd")
const HydroLabManagerScript := preload("res://scripts/hydro/hydro_lab_manager.gd")
const HydroMeshFactoryScript := preload("res://scripts/hydro/hydro_mesh_factory.gd")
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
	_test_rule_based_peristaltic_controller(failures)
	_test_ab_concentrate_precipitation_and_recovery(failures)
	_test_vpd_transpiration_and_ca_tipburn(failures)
	_test_carbonate_ph_cliff_nh4_and_ph_up(failures)
	_test_ballast_salt_accumulation_and_dump_reset(failures)
	_test_root_zone_do_pythium_root_rot(failures)
	_test_mobile_vs_immobile_leaf_diagnostics(failures)
	_test_probe_drift_and_bench_calibration(failures)
	_test_performance_tick_budget_and_ppfd_cache(failures)
	_test_multi_tray_germination_and_manual_seeding_count(failures)
	_test_rockwool_consumable_accounting_and_restock(failures)
	_test_steam_autoclave_cycle_and_attrition_yield(failures)
	_test_peristaltic_ruleset_copy_paste(failures)
	_test_hydro_playability_dwc_crops_build_and_pc(failures)
	_test_wave2_pc_os_build_ux_nomagic_and_sops(failures)
	_test_sample_log_sop104_and_sol_skips(failures)
	_test_benchtop_ion_assay(failures)
	_test_2tier_sump_hydraulic_sizing(failures)
	_test_plant_circadian_breathing(failures)
	_test_plant_phenotype_variation_and_crop_rigs(failures)
	_test_rack_bulk_multi_harvest_tomato_and_sticky_notes(failures)
	_test_earth_showcase_mix_countdown_and_mars_cost(failures)
	_test_1tier_545_layout_and_eco_pump(failures)
	_test_hero_sprout_variance_first_mars_milestone_and_b03_b04_suite(failures)
	_test_phase2_crew_unlocks_basalt_compost_and_mars_weather(failures)
	_test_c6_mature_crops_and_stress_cues(failures)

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

	# Turn pump ON and mix Part A cleanly into circulating water before adding Part B (avoids CaSO4 precipitation!)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.18) # ~10 min circulation mixing
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	var ec: float = sim.reservoirs[res]["ec_ds_m"]
	_assert(ec >= 1.15 and ec <= 1.38, "1/2-Hoagland EC lands near NASA BPC 1.2 dS/m (got %.2f)" % ec, failures)
	_assert(float(sim.reservoirs[res]["precipitate_g"]) < 0.01 and float(sim.reservoirs[res]["turbidity"]) < 0.02, "Circulated A-then-B mix stays crystal clear with zero precipitate", failures)

	# Dose 0.4 M HNO3 pH-down to bring pH into 5.5..6.1
	var n_before: float = sim.reservoirs[res]["ions_mol"]["N"]
	sim.dose_reservoir_from_jug(res, "ph_down", 3.0)
	var ph_after: float = sim.reservoirs[res]["ph"]
	var n_after: float = sim.reservoirs[res]["ions_mol"]["N"]
	_assert(ph_after >= 5.5 and ph_after <= 6.1, "0.4M HNO3 titrates pH into 5.5–6.1 band (got %.2f)" % ph_after, failures)
	_assert(n_after > n_before + 0.0011, "HNO3 realistically adds nitrate N (delta=%.4f mol)" % (n_after - n_before), failures)


func _test_28_day_manual_and_peristaltic_growth(failures: Array[String]) -> void:
	print("[Test 2] 28-day butterhead lettuce run with staggered rule-based doser & realistic ~28d curve...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 6)
	var _led: String = sim.add_light(rk, 0)

	# Fill 30 L (3 trips with 10 L carboy), circulate between Part A & Part B
	for _t in range(3):
		sim.draw_utility_water(10.0)
		sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 300.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 300.0)
	sim.dose_reservoir_from_jug(res, "ph_down", 7.0)
	sim.install_peristaltic(res, true)
	sim.set_peristaltic_enabled(res, true)
	sim.seed_all_empty(ch)

	# Run 28 days (672 hours), topping off water & calibrating inline probes weekly like a real grower
	var day12_stage := ""
	var day12_fresh := 0.0
	for h in range(672):
		sim.step_hour(1.0)
		if h == 287:
			var p12: Dictionary = sim.plants[sim.channels[ch]["site_plants"][2]]
			day12_stage = String(p12["stage"])
			day12_fresh = (float(p12["dry_kg"]) + float(p12["tissue_water_kg"])) * 1000.0
		if h > 0 and (h % 168) == 0:
			sim.calibrate_inline_probes(res)
		if sim.reservoirs[res]["water_l"] < 15.0:
			sim.draw_utility_water(10.0)
			sim.pour_carboy_into_reservoir(res, 10.0)

	var pid: String = sim.channels[ch]["site_plants"][2]
	var p: Dictionary = sim.plants[pid]
	var fresh_g: float = (p["dry_kg"] + p["tissue_water_kg"]) * 1000.0
	var dry_g: float = p["dry_kg"] * 1000.0
	print("  Day 12: fresh=%.1fg stage=%s | Day 28: fresh=%.1fg dry=%.2fg stage=%s EC=%.2f pH=%.2f transp=%.2fL kWh=%.2f" % [
		day12_fresh, day12_stage, fresh_g, dry_g, p["stage"], sim.reservoirs[res]["ec_ds_m"], sim.reservoirs[res]["ph"],
		sim.total_transpired_l, sim.total_energy_kwh
	])
	_assert(day12_stage != "harvestable" and day12_fresh < 60.0, "No unphysical Day-12 harvest (Day 12=%.1fg stage=%s)" % [day12_fresh, day12_stage], failures)
	_assert(bool(p["alive"]), "Plant survived 28-day run", failures)
	_assert(fresh_g >= 100.0 and fresh_g <= 280.0, "28-day butterhead fresh mass in realistic 100–280 g range (got %.1f g)" % fresh_g, failures)
	_assert(p["stage"] == "harvestable", "Plant reached harvestable stage around Day 28 (got %s)" % p["stage"], failures)
	_assert(sim.reservoirs[res]["ph"] >= 5.45 and sim.reservoirs[res]["ph"] <= 6.25, "Rule-based peristaltic held pH in band (got %.2f)" % sim.reservoirs[res]["ph"], failures)
	_assert(sim.total_transpired_l > 2.5, "Transpiration realistically pulled water from sump (%.2f L)" % sim.total_transpired_l, failures)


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

	# 2. Reservoir modal: direct '+5 L' and '+10 mL' keep exact same Button instances
	hud.open_station("reservoir", res)
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_pour := _find_btn(btns, "+5 L")
	var btn_dose := _find_btn(btns, "+10 mL")
	var id_pour := btn_pour.get_instance_id()
	var id_dose := btn_dose.get_instance_id()
	btn_pour.pressed.emit()
	hud._process(0.25)
	btn_pour.pressed.emit()
	btn_dose.pressed.emit()
	hud._process(0.25)
	btn_dose.pressed.emit()
	_assert(is_instance_valid(btn_pour) and btn_pour.get_instance_id() == id_pour, "Reservoir '+5 L' button persisted across clicks/ticks", failures)
	_assert(is_instance_valid(btn_dose) and btn_dose.get_instance_id() == id_dose, "Reservoir '+10 mL' button persisted across clicks/ticks", failures)
	_assert(absf(sim.reservoirs[res]["water_l"] - 10.0) < 0.01, "Two stationary clicks on '+5 L' filled 10.0 L (got %.2f L)" % sim.reservoirs[res]["water_l"], failures)

	# 3. Lab Control modal: +¼ Sol persists across 0.2s ticks and repeated clicks
	hud.open_station("lab_control")
	btns.clear()
	_collect_buttons(hud._modal_body, btns)
	var btn_qsol := _find_btn(btns, "+¼ Sol")
	_assert(btn_qsol != null, "Lab Control modal has '+¼ Sol' button", failures)
	var id_qsol := btn_qsol.get_instance_id()
	hud._process(0.25)
	btn_qsol.pressed.emit()
	hud._process(0.25)
	btn_qsol.pressed.emit()
	_assert(is_instance_valid(btn_qsol) and btn_qsol.get_instance_id() == id_qsol, "Lab Control '+¼ Sol' button persisted across ticks/clicks", failures)
	var exp_half_sol_h := 0.5 * HydroSimScript.MARS_SOL_HOURS
	_assert(absf(sim.sim_hours - exp_half_sol_h) < 0.05, "Two stationary clicks on '+¼ Sol' advanced %.3f h (got %.3f h)" % [exp_half_sol_h, sim.sim_hours], failures)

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

	# Lab Control HUD button 'Live (3.3m/s)' and '+¼ Sol' keep MarsClock + HydroSim in lockstep
	mgr.hud.open_station("lab_control")
	var btns: Array[Button] = []
	_collect_buttons(mgr.hud._modal_body, btns)
	var live_btn := _find_btn(btns, "Live (3.3m/s)")
	var btn_qsol := _find_btn(btns, "+¼ Sol")
	_assert(live_btn != null and btn_qsol != null, "Lab Control shows MarsClock Live (3.3m/s) and +¼ Sol controls", failures)
	var min_pre_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var h_pre_hud: float = mgr.sim.sim_hours
	btn_qsol.pressed.emit()
	var min_post_hud: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var exp_qsol_h := 0.25 * HydroSimScript.MARS_SOL_HOURS
	var exp_qsol_min := 0.25 * 1477.0
	_assert(absf((mgr.sim.sim_hours - h_pre_hud) - exp_qsol_h) < 0.02, "HUD '+¼ Sol' advanced HydroSim +%.3fh (got %.3fh)" % [exp_qsol_h, mgr.sim.sim_hours - h_pre_hud], failures)
	_assert(absf((min_post_hud - min_pre_hud) - exp_qsol_min) < 0.5, "HUD '+¼ Sol' advanced MarsClock +%.2f min in lockstep (got %.2f min)" % [exp_qsol_min, min_post_hud - min_pre_hud], failures)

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

	# Re-measure updates snapshot to current probe-measured values & new timestamp
	measure_btn.pressed.emit()
	var snap2_ec := float(mgr.sim.reservoirs[res_id]["last_measured_ec"])
	var snap2_clock := String(mgr.sim.reservoirs[res_id]["last_measured_clock"])
	var expected_probe_ec: float = mgr.sim.get_handheld_measured_ec(live_ec_after)
	_assert(absf(snap2_ec - expected_probe_ec) < 0.01 and snap2_clock != snap1_clock, "Second Hand-Measure updated snapshot EC (%.2f) and timestamp ('%s')" % [snap2_ec, snap2_clock], failures)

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

	# 2. Place a Mini-DWC germination tray, fill water, turn on aerator & propagation LED, sow 15 plugs
	sim.add_germination_bath(Vector3(7.6, -2.68, -2.5), 0.0, "floor", "", -1, 2.6)
	sim.draw_utility_water(4.0)
	var poured: float = sim.pour_carboy_into_bath(1.4)
	_assert(poured > 0.5, "Carboy water poured into Mini-DWC bath (%.2f L)" % poured, failures)
	sim.set_bath_aerator(true)
	sim.set_bath_light(true)
	var sown: int = sim.sow_all_empty_bath_slots()
	_assert(sown == 15, "Sowed all 15 rockwool plugs in Mini-DWC bath", failures)
	_assert(int(sim.count_bath_stages()["dormant"]) == 15, "Newly sown plugs start in Dormant stage", failures)

	# 3. Advance 30 hours -> Realistic staggered emergence (Hero + early runners sprouting, slower siblings still dormant!)
	for _h in range(30):
		sim.step_hour(1.0)
	var sp30: int = int(sim.count_bath_stages()["sprouting"])
	_assert(sp30 >= 1 and sp30 < 15, "Biological germination stagger produces non-uniform emergence at 30h (%d/15 sprouting)" % sp30, failures)

	# Advance another 18 hours (48h total) -> All 15 plugs visibly sprouting
	for _h in range(18):
		sim.step_hour(1.0)
	_assert(int(sim.count_bath_stages()["sprouting"]) == 15, "All 15 staggered plugs advance to Sprouting by 48h", failures)

	# 4. Advance another 30 hours (78h total) -> Rooted (ready for NFT)
	for _h in range(30):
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


func _test_rule_based_peristaltic_controller(failures: Array[String]) -> void:
	print("[Test 12] Rule-based peristaltic controller: < / > triggers, cooldowns, staggered vs simultaneous A+B, pH-Up/Down, rotor gating & drifted probe...")
	# A. Staggered Part A (delay 0) + Part B (delay 6 min) with cooldown 20 min -> clean ramp, ZERO precipitation!
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	for _t in range(3):
		sim.draw_utility_water(10.0)
		sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.install_peristaltic(res, true)
	sim.clear_dosing_rules(res)
	sim.add_dosing_rule(res, "ec", "<", 1.15, "part_a", 25.0, 20.0, 0.0, true)
	sim.add_dosing_rule(res, "ec", "<", 1.15, "part_b", 25.0, 20.0, 6.0, true)
	sim.set_peristaltic_enabled(res, true)

	# First live slice (dt_h = 0.015 h ~0.9 min): ONLY Head 0 (Part A) fires; Head 1 (Part B) waits for 6 min delay!
	sim.step_hour(0.015)
	var r: Dictionary = sim.reservoirs[res]
	var heads1: Array = r["peristaltic_head_active"]
	_assert(bool(heads1[0]) and not bool(heads1[1]) and not bool(heads1[2]) and not bool(heads1[3]), "First live slice fires only Head A while staggered Head B waits", failures)
	_assert(absf(float(r["peristaltic_dosed_a_ml"]) - 25.0) < 0.2 and float(r["peristaltic_dosed_b_ml"]) == 0.0, "Rule A dosed 25 mL while staggered Rule B waited", failures)

	# Next live slice (1.8 min elapsed): Rule A is locked out by 20-min cooldown, Rule B still waiting for 6-min delay -> ALL rotors idle!
	sim.step_hour(0.015)
	var heads2: Array = r["peristaltic_head_active"]
	_assert(not bool(heads2[0]) and not bool(heads2[1]), "Cooldown locks out Rule A while Rule B waits for stagger delay", failures)

	# Advance to 7 min total (7 more slices of 0.015h): Rule B fires cleanly AFTER Part A has circulated!
	var b_fired_clean := false
	for _s in range(8):
		sim.step_hour(0.015)
		if bool(r["peristaltic_head_active"][1]):
			b_fired_clean = true
			break
	_assert(b_fired_clean and absf(float(r["peristaltic_dosed_b_ml"]) - 25.0) < 0.2, "Staggered Rule B fired after 6-min mixing delay (B=%.1f mL)" % float(r["peristaltic_dosed_b_ml"]), failures)
	_assert(float(r["precipitate_g"]) < 0.02 and float(r["turbidity"]) < 0.05, "Staggered Part A -> Part B rules avoided CaSO4 precipitation (ppt=%.3fg)" % float(r["precipitate_g"]), failures)

	# B. Simultaneous Part A + Part B (delay 0 on both!) -> triggers emergent A+B concentrate precipitation!
	var sim_col = HydroSimScript.new()
	var rk_c: String = sim_col.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res_c: String = sim_col.add_reservoir("sump_30l", rk_c, Vector3.ZERO)
	for _t in range(2):
		sim_col.draw_utility_water(10.0)
		sim_col.pour_carboy_into_reservoir(res_c, 10.0)
	sim_col.set_pump_on(res_c, true)
	sim_col.install_peristaltic(res_c, true)
	sim_col.clear_dosing_rules(res_c)
	sim_col.add_dosing_rule(res_c, "ec", "<", 1.15, "part_a", 60.0, 20.0, 0.0, true)
	sim_col.add_dosing_rule(res_c, "ec", "<", 1.15, "part_b", 60.0, 20.0, 0.0, true)
	sim_col.set_peristaltic_enabled(res_c, true)
	sim_col.step_hour(0.015)
	var rc: Dictionary = sim_col.reservoirs[res_c]
	_assert(float(rc["precipitate_g"]) > 0.5 and float(rc["turbidity"]) > 0.15, "Simultaneous 0-delay A+B rules triggered milky CaSO4 precipitation (ppt=%.2fg, turb=%.2f)" % [float(rc["precipitate_g"]), float(rc["turbidity"])], failures)

	# C. pH-Down ('>') and pH-Up ('<') rules + dry-jug rotor gating + drifted inline probe mis-triggering!
	var sim_ph = HydroSimScript.new()
	var rk_p: String = sim_ph.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res_p: String = sim_ph.add_reservoir("carboy_10l", rk_p, Vector3.ZERO)
	sim_ph.draw_utility_water(10.0)
	sim_ph.pour_carboy_into_reservoir(res_p, 10.0)
	sim_ph.set_pump_on(res_p, true)
	sim_ph.install_peristaltic(res_p, true)
	sim_ph.clear_dosing_rules(res_p)
	sim_ph.add_dosing_rule(res_p, "ph", ">", 6.00, "ph_down", 4.0, 10.0, 0.0, true)
	sim_ph.add_dosing_rule(res_p, "ph", "<", 5.50, "ph_up", 4.0, 10.0, 0.0, true)
	sim_ph.set_peristaltic_enabled(res_p, true)
	# Tap water starts at pH ~6.78 -> pH-Down rule fires Head 2!
	sim_ph.step_hour(0.015)
	var rp: Dictionary = sim_ph.reservoirs[res_p]
	_assert(bool(rp["peristaltic_head_active"][2]) and float(rp["peristaltic_dosed_ph_ml"]) > 3.5, "pH > 6.00 rule fired pH-Down (Head 2) cleanly", failures)
	# Push pH acidic (< 5.0): at 15 min (0.25h) default 30-min poll cadence has NOT polled yet; at 30 min (0.50h) it fires Head 3!
	sim_ph.dose_reservoir_from_jug(res_p, "ph_down", 15.0)
	var ph_low := float(rp["ph"])
	var ph_up_before := float(rp["peristaltic_dosed_ph_up_ml"])
	sim_ph.step_hour(0.25)
	_assert(absf(float(rp["peristaltic_dosed_ph_up_ml"]) - ph_up_before) < 0.01, "Default 30-min probe poll cadence holds off dosing at 15 min", failures)
	sim_ph.step_hour(0.30)
	_assert(bool(rp["peristaltic_head_active"][3]) and float(rp["peristaltic_dosed_ph_up_ml"]) > 3.5 and float(rp["ph"]) > ph_low, "pH < 5.50 rule fired pH-Up (Head 3) after 30-min poll cadence and raised pH (%.2f -> %.2f)" % [ph_low, float(rp["ph"])], failures)

	# Dry jug keeps that head rotor stopped
	sim_ph.jugs["ph_up"]["remaining_ml"] = 0.0
	sim_ph.dose_reservoir_from_jug(res_p, "ph_down", 15.0)
	sim_ph.step_hour(0.55)
	_assert(not bool(rp["peristaltic_head_active"][3]), "Dry pH-Up jug keeps Head 3 rotor stopped", failures)

	# Uncalibrated inline pH probe drift (+0.85 pH): tank is ACTUALLY pH ~5.85 (safe!), but drifted inline probe reads ~6.70 -> misfires pH-Down!
	sim_ph.set_peristaltic_enabled(res_p, false)
	sim_ph.refill_all_jugs()
	sim_ph.dump_reservoir(res_p)
	sim_ph.draw_utility_water(10.0)
	sim_ph.pour_carboy_into_reservoir(res_p, 10.0)
	sim_ph.set_pump_on(res_p, true)
	sim_ph.dose_reservoir_from_jug(res_p, "part_a", 100.0)
	sim_ph.step_hour(0.20)
	sim_ph.dose_reservoir_from_jug(res_p, "part_b", 100.0)
	sim_ph.dose_reservoir_from_jug(res_p, "ph_down", 1.0) # true pH ~5.85
	sim_ph.set_peristaltic_enabled(res_p, true)
	var ph_before_drift := float(rp["ph"])
	var dosed_before_drift := float(rp["peristaltic_dosed_ph_ml"])
	rp["inline_ph_drift"] = 0.85
	sim_ph.step_hour(0.55)
	_assert(float(rp["peristaltic_dosed_ph_ml"]) > dosed_before_drift + 2.0 and float(rp["ph"]) < ph_before_drift - 0.15, "Drifted inline probe (+0.85 pH) falsely fired pH-Down on a healthy tank (%.2f -> %.2f)" % [ph_before_drift, float(rp["ph"])], failures)
	# Calibrating inline probes stops the false trigger!
	sim_ph.calibrate_inline_probes(res_p)
	var dosed_after_cal := float(rp["peristaltic_dosed_ph_ml"])
	sim_ph.step_hour(0.55)
	_assert(absf(float(rp["peristaltic_dosed_ph_ml"]) - dosed_after_cal) < 0.01, "Calibrating inline probes stopped false pH-Down misfires", failures)


func _test_ab_concentrate_precipitation_and_recovery(failures: Array[String]) -> void:
	print("[Test 13] A+B concentrate precipitation (CaSO4/Ca3(PO4)2) turbidity, chalky sediment, EC drop, fouling & flush recovery...")
	# Compare proper circulated mix vs. back-to-back undiluted mix of identical 200 mL A + 200 mL B in 20 L
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var r_good: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var r_bad: String = sim.add_reservoir("sump_30l", rk, Vector3(2.0, 0.0, 0.0))
	for rid in [r_good, r_bad]:
		for _t in range(2):
			sim.draw_utility_water(10.0)
			sim.pour_carboy_into_reservoir(rid, 10.0)

	# Good tank: pump ON, dose Part A, circulate 10 min, then dose Part B
	sim.set_pump_on(r_good, true)
	sim.dose_reservoir_from_jug(r_good, "part_a", 200.0)
	sim.step_hour(0.18)
	sim.dose_reservoir_from_jug(r_good, "part_b", 200.0)
	var good_ec := float(sim.record_handheld_reading(r_good)["ec_ds_m"])

	# Bad tank: pump OFF, dump Part A + Part B back-to-back with zero mixing!
	sim.dose_reservoir_from_jug(r_bad, "part_a", 200.0)
	sim.dose_reservoir_from_jug(r_bad, "part_b", 200.0)
	var bad_ec := float(sim.record_handheld_reading(r_bad)["ec_ds_m"])
	var rb: Dictionary = sim.reservoirs[r_bad]
	var clarity_txt: String = sim.describe_water_clarity_visual(rb)
	var sed_txt: String = sim.describe_tank_sediment_visual(rb)

	_assert(float(rb["turbidity"]) > 0.35 and clarity_txt.to_lower().find("cloudy") != -1, "Back-to-back A+B produces visible milky-white turbidity ('%s')" % clarity_txt, failures)
	_assert(float(rb["precipitate_g"]) > 3.0 and sed_txt.to_lower().find("white") != -1, "Precipitation deposits visible white chalky sediment (%.2fg: '%s')" % [float(rb["precipitate_g"]), sed_txt], failures)
	_assert(bad_ec < good_ec - 0.25, "Handheld probe reads unexpectedly low EC from precipitated Ca/P/S (bad=%.2f vs good=%.2f dS/m)" % [bad_ec, good_ec], failures)
	_assert(float(rb["intake_fouling"]) > 0.20 and float(rb["effective_flow_lpm"]) < float(rb["pump_flow_lpm"]) * 0.80, "Precipitate fouls pump intake and cuts effective flow (%.2f -> %.2f L/min)" % [float(rb["pump_flow_lpm"]), float(rb["effective_flow_lpm"])], failures)

	# Recovery: Dump/Flush & Scrub tank, refill and mix properly!
	sim.dump_reservoir(r_bad)
	_assert(float(rb["precipitate_g"]) == 0.0 and float(rb["turbidity"]) == 0.0 and float(rb["intake_fouling"]) == 0.0, "Flush & scrub clears precipitate, turbidity, and intake fouling", failures)


func _test_vpd_transpiration_and_ca_tipburn(failures: Array[String]) -> void:
	print("[Test 14] VPD-driven transpiration, CO2 growth response & Ca xylem mass-flow tipburn...")
	# Two identical heading lettuce setups with PLENTIFUL Ca in sump:
	# Sim A: nominal VPD (65% RH, 0.35 m/s airflow) vs. Sim B: humid stagnant air (90% RH, 0.08 m/s airflow)
	var sim_ok = HydroSimScript.new()
	var sim_hi = HydroSimScript.new()
	var pids: Array[String] = []
	for s in [sim_ok, sim_hi]:
		var rk: String = s.add_rack("rack_1tier", Vector3.ZERO, 0.0)
		var res: String = s.add_reservoir("sump_30l", rk, Vector3.ZERO)
		var ch: String = s.add_channel(rk, 0, res, 4)
		s.add_light(rk, 0)
		for _t in range(3):
			s.draw_utility_water(10.0)
			s.pour_carboy_into_reservoir(res, 10.0)
		s.set_pump_on(res, true)
		s.dose_reservoir_from_jug(res, "part_a", 300.0)
		s.step_hour(0.20)
		s.dose_reservoir_from_jug(res, "part_b", 300.0)
		s.dose_reservoir_from_jug(res, "ph_down", 7.0)
		var pid: String = s.seed_site(ch, 1)
		# Place plant into active heading size with abundant internal Ca
		s.plants[pid]["dry_kg"] = 0.0020
		s.plants[pid]["stage"] = "heading"
		for e in HydroSimScript.ELEMENTS:
			s.plants[pid]["nutrients_mol"][e] = 0.0020 * float(HydroSimScript.TARGET_TISSUE_MOL_PER_KG_DRY[e])
		pids.append(pid)

	sim_ok.set_cabin_climate(23.0, 0.65, 1000.0, 0.35)
	sim_hi.set_cabin_climate(23.0, 0.90, 1000.0, 0.08)

	for _h in range(96):
		sim_ok.step_hour(1.0)
		sim_hi.step_hour(1.0)

	var p_ok: Dictionary = sim_ok.plants[pids[0]]
	var p_hi: Dictionary = sim_hi.plants[pids[1]]
	_assert(sim_hi.total_transpired_l < sim_ok.total_transpired_l * 0.60, "High RH / low VPD sharply cuts transpiration (humid=%.3f L vs nominal=%.3f L)" % [sim_hi.total_transpired_l, sim_ok.total_transpired_l], failures)
	_assert(float(p_hi["tipburn"]) > 0.30 and float(p_ok["tipburn"]) < 0.08, "Humid stagnant air triggers Ca xylem tipburn even with full sump Ca (humid=%.2f vs nominal=%.2f)" % [float(p_hi["tipburn"]), float(p_ok["tipburn"])], failures)
	var cue_hi: String = sim_hi.describe_plant_foliage_visual(p_hi)
	_assert(cue_hi.to_lower().find("inner") != -1 and cue_hi.to_lower().find("tip") != -1, "Tipburn is visually detectable on inner heart leaf tips ('%s')" % cue_hi, failures)

	# CO2 response check: 400 ppm vs 1100 ppm under identical light
	var sim_co2_lo = HydroSimScript.new()
	var sim_co2_hi = HydroSimScript.new()
	var c_pids: Array[String] = []
	for s in [sim_co2_lo, sim_co2_hi]:
		var rk: String = s.add_rack("rack_1tier", Vector3.ZERO, 0.0)
		var res: String = s.add_reservoir("sump_30l", rk, Vector3.ZERO)
		var ch: String = s.add_channel(rk, 0, res, 4)
		s.add_light(rk, 0)
		for _t in range(2):
			s.draw_utility_water(10.0)
			s.pour_carboy_into_reservoir(res, 10.0)
		s.set_pump_on(res, true)
		s.dose_reservoir_from_jug(res, "part_a", 200.0)
		s.step_hour(0.20)
		s.dose_reservoir_from_jug(res, "part_b", 200.0)
		c_pids.append(s.seed_site(ch, 1))
	sim_co2_lo.set_cabin_climate(23.0, 0.65, 400.0, 0.35)
	sim_co2_hi.set_cabin_climate(23.0, 0.65, 1100.0, 0.35)
	for _h in range(120):
		sim_co2_lo.step_hour(1.0)
		sim_co2_hi.step_hour(1.0)
	_assert(float(sim_co2_hi.plants[c_pids[1]]["dry_kg"]) > float(sim_co2_lo.plants[c_pids[0]]["dry_kg"]) * 1.25, "Elevated cabin CO2 (1100 vs 400 ppm) realistically boosts photosynthesis biomass", failures)


func _test_carbonate_ph_cliff_nh4_and_ph_up(failures: Array[String]) -> void:
	print("[Test 15] Carbonate/phosphate pH buffering cliff, NH4+:NO3- pH balance, and pH-Up (0.4M KOH)...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	var ph_init := float(sim.reservoirs[res]["ph"])

	# Buffered region: first 3 mL of 0.4M HNO3 moves pH moderately (~0.3..0.5 units)
	sim.dose_reservoir_from_jug(res, "ph_down", 3.0)
	var ph_mid := float(sim.reservoirs[res]["ph"])
	var drop_buffered := ph_init - ph_mid

	# Exhaust carbonate buffer -> next 6 mL plunges steeply off the low-pH titration cliff (< 4.6)!
	sim.dose_reservoir_from_jug(res, "ph_down", 6.0)
	var ph_cliff := float(sim.reservoirs[res]["ph"])
	var drop_cliff := ph_mid - ph_cliff
	_assert(ph_cliff < 4.70 and drop_cliff > drop_buffered * 2.0, "Carbonate buffer exhibits steep low-pH acid cliff (buffered drop=%.2f vs cliff drop=%.2f -> pH %.2f)" % [drop_buffered, drop_cliff, ph_cliff], failures)

	# Recover with pH-Up (0.4M KOH) -> restores pH into band AND adds K+!
	var k_before := float(sim.reservoirs[res]["ions_mol"]["K"])
	sim.dose_reservoir_from_jug(res, "ph_up", 6.0)
	var ph_rec := float(sim.reservoirs[res]["ph"])
	var k_after := float(sim.reservoirs[res]["ions_mol"]["K"])
	_assert(ph_rec >= 5.50 and ph_rec <= 6.20 and k_after > k_before + 0.0022, "0.4M KOH pH-Up recovers pH off cliff (%.2f -> %.2f) and adds K+" % [ph_cliff, ph_rec], failures)

	# Verify NH4+ uptake acidifies while pure NO3- uptake alkalinizes!
	var sim_nh4 = HydroSimScript.new()
	var sim_no3 = HydroSimScript.new()
	var rids: Array[String] = []
	for idx in range(2):
		var s = sim_nh4 if idx == 0 else sim_no3
		var rki: String = s.add_rack("rack_1tier", Vector3.ZERO, 0.0)
		var ri: String = s.add_reservoir("carboy_10l", rki, Vector3.ZERO)
		var chi: String = s.add_channel(rki, 0, ri, 4)
		s.add_light(rki, 0)
		s.draw_utility_water(10.0)
		s.pour_carboy_into_reservoir(ri, 10.0)
		s.set_pump_on(ri, true)
		s.dose_reservoir_from_jug(ri, "part_a", 100.0)
		s.step_hour(0.20)
		s.dose_reservoir_from_jug(ri, "part_b", 100.0)
		if idx == 0:
			# High NH4+ share (50% of N) -> net H+ efflux acidifies solution!
			s.reservoirs[ri]["nh4_mol"] = float(s.reservoirs[ri]["ions_mol"]["N"]) * 0.50
		else:
			# 0% NH4+ (100% NO3-) -> OH-/HCO3- efflux alkalinizes solution!
			s.reservoirs[ri]["nh4_mol"] = 0.0
		for si in range(4):
			var pid: String = s.seed_site(chi, si)
			s.plants[pid]["dry_kg"] = 0.0025
		rids.append(ri)
	var ph0_nh4 := float(sim_nh4.reservoirs[rids[0]]["ph"])
	var ph0_no3 := float(sim_no3.reservoirs[rids[1]]["ph"])
	for _h in range(24):
		sim_nh4.step_hour(1.0)
		sim_no3.step_hour(1.0)
	_assert(float(sim_nh4.reservoirs[rids[0]]["ph"]) < ph0_nh4 and float(sim_no3.reservoirs[rids[1]]["ph"]) > ph0_no3, "NH4+ uptake acidifies (%.2f->%.2f) while NO3- uptake alkalinizes (%.2f->%.2f)" % [ph0_nh4, float(sim_nh4.reservoirs[rids[0]]["ph"]), ph0_no3, float(sim_no3.reservoirs[rids[1]]["ph"])], failures)


func _test_ballast_salt_accumulation_and_dump_reset(failures: Array[String]) -> void:
	print("[Test 16] Ballast salt (Na+/Cl-) accumulation masking EC & reservoir dump-and-reset...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)
	sim.add_light(rk, 0)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	var r: Dictionary = sim.reservoirs[res]
	var ballast_start := float(r["ballast_mol"])

	# Simulate repeated top-offs over many cycles (accumulating rejected Na+/Cl- while essential K/P run dry!)
	r["ballast_mol"] = 0.10 # 10 mM accumulated NaCl ballast -> ~1.14 dS/m bulk EC with ZERO nutrients!
	sim._recompute_solution_state(r)
	var probe_ec := float(sim.record_handheld_reading(res)["ec_ds_m"])
	_assert(probe_ec >= 1.05 and float(r["ions_mol"]["K"]) < 1e-6, "Accumulated ballast salts hold handheld EC normal (%.2f dS/m) despite zero K/P" % probe_ec, failures)

	# Growing plant in this ballast-masked tank develops visible mobile K/P/N deficiency cues despite normal EC!
	var pid: String = sim.seed_site(ch, 1)
	sim.plants[pid]["dry_kg"] = 0.0020
	for _h in range(96):
		sim.step_hour(1.0)
	var p: Dictionary = sim.plants[pid]
	var cue: String = sim.describe_plant_foliage_visual(p)
	_assert(float(p["marginal_scorch"]) > 0.25 or float(p["old_leaf_chlorosis"]) > 0.25, "Ballast-masked tank causes visible mobile outer-leaf deficiency ('%s')" % cue, failures)

	# Dump & refill resets ballast back to clean baseline!
	sim.dump_reservoir(res)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	_assert(absf(float(r["ballast_mol"]) - ballast_start) < 1e-5, "Dump-and-reset flushes accumulated ballast salts cleanly", failures)


func _test_root_zone_do_pythium_root_rot(failures: Array[String]) -> void:
	print("[Test 17] Root-zone temp, Benson-Krause DO/BOD, flow-per-channel & Pythium root rot...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO) # small 1.4 L/min pump feeding 6 channels!
	var ch1: String = sim.add_channel(rk, 0, res, 4, 0)
	var ch2: String = sim.add_channel(rk, 0, res, 4, 1)
	var _ch3: String = sim.add_channel(rk, 0, res, 4, 2)
	var _ch4: String = sim.add_channel(rk, 1, res, 4, 0)
	sim.add_light(rk, 0)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	var pid1: String = ""
	var pid2: String = ""
	for cid in [ch1, ch2, _ch3, _ch4]:
		for si in range(4):
			var pid: String = sim.seed_site(cid, si)
			sim.plants[pid]["dry_kg"] = 0.0055
			for e in HydroSimScript.ELEMENTS:
				sim.plants[pid]["nutrients_mol"][e] = 0.0055 * float(HydroSimScript.TARGET_TISSUE_MOL_PER_KG_DRY[e])
			if cid == ch1 and si == 1:
				pid1 = pid
			elif cid == ch2 and si == 1:
				pid2 = pid

	# Raise cabin/water temperature to warm 29.5 C with overloaded 1.4 L/min pump across 4 channels (0.35 L/min/ch)
	sim.set_cabin_climate(29.5, 0.65, 1000.0, 0.35)
	for _h in range(36):
		sim.step_hour(1.0)

	var r: Dictionary = sim.reservoirs[res]
	var snap: Dictionary = sim.record_handheld_reading(res)
	var p1: Dictionary = sim.plants[pid1]
	var p2: Dictionary = sim.plants[pid2]
	var root_cue: String = sim.describe_plant_roots_visual(p1)
	_assert(float(snap["temp_c"]) > 28.0, "Handheld thermometer reads elevated root-zone water temp (%.1f C)" % float(snap["temp_c"]), failures)
	_assert(float(r["do_mg_l"]) < 7.2 and float(sim.channels[ch1]["flow_lpm"]) < 0.40, "Warm overloaded sump drops Benson-Krause DO (%.2f mg/L) and per-channel flow (%.2f L/min)" % [float(r["do_mg_l"]), float(sim.channels[ch1]["flow_lpm"])], failures)
	_assert(float(r["pythium_load"]) > 0.45 and float(p1["root_rot"]) > 0.35 and float(p2["root_rot"]) > 0.35, "Pythium spreads across shared-sump channels (load=%.2f, rot=%.2f)" % [float(r["pythium_load"]), float(p1["root_rot"])], failures)
	_assert(root_cue.to_lower().find("brown") != -1 or root_cue.to_lower().find("tan") != -1, "Pythium is visually detectable via slimy tan/brown root inspection ('%s')" % root_cue, failures)
	_assert(float(sim.channels[ch1]["root_wetness"]) >= 0.60 and float(p1["wilt"]) > 0.20, "Pythium causes mid-day leaf wilt EVEN WITH wet NFT channel (wet=%.2f, wilt=%.2f)" % [float(sim.channels[ch1]["root_wetness"]), float(p1["wilt"])], failures)


func _test_mobile_vs_immobile_leaf_diagnostics(failures: Array[String]) -> void:
	print("[Test 18] Mobile (N/K/P/Mg outer leaves) vs Immobile (Fe/Ca inner heart) visual diagnostics...")
	# 1. Mobile K deficiency -> outer leaf margin scorch (while inner heart stays clean!)
	var sim_k = HydroSimScript.new()
	var rk_k: String = sim_k.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res_k: String = sim_k.add_reservoir("carboy_10l", rk_k, Vector3.ZERO)
	var ch_k: String = sim_k.add_channel(rk_k, 0, res_k, 2)
	sim_k.add_light(rk_k, 0)
	sim_k.draw_utility_water(10.0)
	sim_k.pour_carboy_into_reservoir(res_k, 10.0)
	sim_k.set_pump_on(res_k, true)
	sim_k.dose_reservoir_from_jug(res_k, "part_a", 100.0)
	sim_k.step_hour(0.20)
	sim_k.dose_reservoir_from_jug(res_k, "part_b", 100.0)
	sim_k.dose_reservoir_from_jug(res_k, "ph_down", 3.0)
	sim_k.reservoirs[res_k]["ions_mol"]["K"] = 0.0 # strip K only!
	var pk_id: String = sim_k.seed_site(ch_k, 0)
	sim_k.plants[pk_id]["dry_kg"] = 0.0020
	for e in HydroSimScript.ELEMENTS:
		sim_k.plants[pk_id]["nutrients_mol"][e] = (0.0002 if e == "K" else 0.0020) * float(HydroSimScript.TARGET_TISSUE_MOL_PER_KG_DRY[e])
	for _h in range(48):
		sim_k.step_hour(1.0)
	var pk: Dictionary = sim_k.plants[pk_id]
	var cue_k: String = sim_k.describe_plant_foliage_visual(pk)
	_assert(float(pk["marginal_scorch"]) > 0.35 and float(pk["new_leaf_chlorosis"]) < 0.15 and cue_k.to_lower().find("outer") != -1, "K shortage shows mobile outer-leaf marginal scorch ('%s')" % cue_k, failures)

	# 2. Immobile Fe lockout from high pH (> 6.9) -> bright yellow inner heart leaves while older N leaves stay green!
	var sim_fe = HydroSimScript.new()
	var rk_f: String = sim_fe.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res_f: String = sim_fe.add_reservoir("carboy_10l", rk_f, Vector3.ZERO)
	var ch_f: String = sim_fe.add_channel(rk_f, 0, res_f, 2)
	sim_fe.add_light(rk_f, 0)
	sim_fe.draw_utility_water(10.0)
	sim_fe.pour_carboy_into_reservoir(res_f, 10.0)
	sim_fe.set_pump_on(res_f, true)
	sim_fe.dose_reservoir_from_jug(res_f, "part_a", 100.0)
	sim_fe.step_hour(0.20)
	sim_fe.dose_reservoir_from_jug(res_f, "part_b", 100.0)
	sim_fe.reservoirs[res_f]["nh4_mol"] = 0.0 # pure NO3- mature tank stays alkaline!
	sim_fe.dose_reservoir_from_jug(res_f, "ph_up", 18.0) # push pH > 7.5 -> Fe-EDTA locks out!
	var pf_id: String = sim_fe.seed_site(ch_f, 0)
	sim_fe.plants[pf_id]["dry_kg"] = 0.0020
	for e in HydroSimScript.ELEMENTS:
		sim_fe.plants[pf_id]["nutrients_mol"][e] = (0.0002 if e == "Fe" else 0.0020) * float(HydroSimScript.TARGET_TISSUE_MOL_PER_KG_DRY[e])
	for _h in range(72):
		sim_fe.step_hour(1.0)
	var pf: Dictionary = sim_fe.plants[pf_id]
	var cue_fe: String = sim_fe.describe_plant_foliage_visual(pf)
	_assert(float(pf["new_leaf_chlorosis"]) > 0.35 and float(pf["old_leaf_chlorosis"]) < 0.15 and cue_fe.to_lower().find("inner") != -1, "High-pH Fe lockout shows immobile young inner-heart chlorosis ('%s')" % cue_fe, failures)


func _test_probe_drift_and_bench_calibration(failures: Array[String]) -> void:
	print("[Test 19] Handheld probe calibration drift & Prep Bench pH 7.00 / 4.01 / EC 1.413 standards...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)

	# Advance 21 sols (504 hours) without calibrating handheld probe
	for _h in range(504):
		sim.step_hour(1.0)

	var true_ph := float(sim.reservoirs[res]["ph"])
	var true_ec := float(sim.reservoirs[res]["ec_ds_m"])
	var drifted_snap := sim.record_handheld_reading(res)
	_assert(absf(float(drifted_snap["ph"]) - true_ph) > 0.08, "Uncalibrated handheld probe drifts measurably over 21 sols (true=%.2f, read=%.2f)" % [true_ph, float(drifted_snap["ph"])], failures)
	_assert(absf(float(drifted_snap["ec_ds_m"]) - true_ec) > 0.04, "Uncalibrated EC probe drifts over 21 sols (true=%.2f, read=%.2f)" % [true_ec, float(drifted_snap["ec_ds_m"])], failures)

	# Detect drift physically by dipping probe into Prep Bench calibration buffer bottles!
	var buf_before := sim.check_handheld_probe_in_buffers()
	_assert(absf(float(buf_before["ph_700_read"]) - 7.00) > 0.08 and absf(float(buf_before["ec_1413_read"]) - 1.413) > 0.04, "Dipping probe in pH 7.00 / EC 1.413 bench buffers reveals offset (pH7->%.2f, EC1.413->%.3f)" % [float(buf_before["ph_700_read"]), float(buf_before["ec_1413_read"])], failures)

	# 2-point recalibration restores exact reference & tank readings!
	var buf_after := sim.calibrate_handheld_probe()
	var cal_snap := sim.record_handheld_reading(res)
	_assert(absf(float(buf_after["ph_700_read"]) - 7.00) < 0.005 and absf(float(buf_after["ph_401_read"]) - 4.01) < 0.005 and absf(float(buf_after["ec_1413_read"]) - 1.413) < 0.005, "2-point bench calibration zeroes pH 7.00 / 4.01 & EC 1.413 readings", failures)
	_assert(absf(float(cal_snap["ph"]) - true_ph) < 0.01 and absf(float(cal_snap["ec_ds_m"]) - true_ec) < 0.01, "Calibrated handheld probe reads tank accurately again", failures)


func _test_performance_tick_budget_and_ppfd_cache(failures: Array[String]) -> void:
	print("[Test 20] Audit performance check: PPFD cache correctness + 240-plant / 10-reservoir tick budget...")
	var sim = HydroSimScript.new()
	var sample_ch := ""
	var sample_led := ""
	for r_i in range(5):
		var rk: String = sim.add_rack("rack_2tier", Vector3(float(r_i) * 2.0, 0.0, 0.0), 0.0)
		for ti in range(2):
			var res: String = sim.add_reservoir("sump_30l", rk, Vector3(float(r_i) * 2.0, 0.0, float(ti) * 0.5))
			for _t in range(3):
				sim.draw_utility_water(10.0)
				sim.pour_carboy_into_reservoir(res, 10.0)
			sim.set_pump_on(res, true)
			sim.dose_reservoir_from_jug(res, "part_a", 250.0)
			sim.reservoirs[res]["unmixed_a_ml"] = 0.0
			sim.dose_reservoir_from_jug(res, "part_b", 250.0)
			sim.reservoirs[res]["unmixed_b_ml"] = 0.0
			sim.install_peristaltic(res, true)
			sim.set_peristaltic_enabled(res, true)
			var led: String = sim.add_light(rk, ti)
			var chs: Array[String] = sim.add_tier_channels(rk, ti, res)
			for cid in chs:
				sim.seed_all_empty(cid)
			if sample_ch == "":
				sample_ch = chs[0]
				sample_led = led

	# Verify PPFD cache matches direct 3D line-segment integration & invalidates on light edit
	var ch_d: Dictionary = sim.channels[sample_ch]
	var cached_v: float = sim.compute_site_ppfd(ch_d, 2, true)
	var direct_v: float = sim.compute_point_ppfd(sim.lights[sample_led], float(ch_d["site_x_offsets"][2]), float(ch_d["lane_z_m"]), true)
	_assert(absf(cached_v - direct_v) < 0.01, "Cached site PPFD matches direct 3D integration (%.2f vs %.2f)" % [cached_v, direct_v], failures)
	sim.set_light_params(sample_led, true, 0.20, 95.0, 16.0)
	var updated_v: float = sim.compute_site_ppfd(ch_d, 2, true)
	_assert(updated_v > cached_v * 1.4, "PPFD cache cleanly invalidates on light height/dimmer change (%.1f -> %.1f)" % [cached_v, updated_v], failures)

	# Benchmark 20 live ticks across 10 reservoirs, 30 channels, 10 linear LED rigs, 140 plants
	var n_plants: int = sim.plants.size()
	var n_res: int = sim.reservoirs.size()
	sim.step_hour(0.015) # warm-up
	var t0 := Time.get_ticks_usec()
	for _k in range(20):
		sim.step_hour(0.015)
	var avg_ms := float(Time.get_ticks_usec() - t0) / 20000.0
	print("  Perf benchmark (%d reservoirs, %d plants): %.3f ms/tick" % [n_res, n_plants, avg_ms])
	_assert(n_plants >= 140 and avg_ms < 8.0, "High-density sim tick stays well within frame budget (%.3f ms/tick for %d plants)" % [avg_ms, n_plants], failures)


func _test_multi_tray_germination_and_manual_seeding_count(failures: Array[String]) -> void:
	print("[Test 21] Multiple independent placed germination trays, manual seeding count (1..15) & cross-tray NFT transplant...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3(9.0, -2.68, -3.0), -PI * 0.5)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var chs: Array[String] = sim.add_tier_channels(rk, 0, res) # 3 channels = 14 hex sites total (5+4+5)

	# Desk starts clean (0 trays); place 3 independent trays (two floor stands + one open Rack Tier 1)
	var b1: String = sim.add_germination_bath(Vector3(7.2, -2.68, -2.5), 0.0, "floor", "", -1, 2.6)
	var b2: String = sim.add_germination_bath(Vector3(7.8, -2.68, -2.5), 0.0, "floor", "", -1, 0.0)
	var b3: String = sim.add_germination_bath(Vector3(0.0, 1.46, 0.0), 0.0, "rack_tier", rk, 1, 0.0)
	_assert(sim.germination_baths.size() == 3, "Three independent germination trays registered (got %d)" % sim.germination_baths.size(), failures)

	# Manual seeding count: sow exact 14 plugs into 15-cell Tray #1 (matching a 14-site NFT shelf!)
	var start_sterile: int = sim.sterile_rockwool_plugs
	var sown1: int = sim.sow_bath_count(14, b1)
	var c1: Dictionary = sim.count_bath_stages(b1)
	_assert(sown1 == 14 and int(c1["dormant"]) == 14 and int(c1["empty"]) == 1, "Manual count sowed exact 14 plugs into 15-cell tray (dormant=%d, empty=%d)" % [int(c1["dormant"]), int(c1["empty"])], failures)
	_assert(sim.sterile_rockwool_plugs == start_sterile - 14, "Sowing 14 plugs consumed exact 14 sterile rockwool plugs", failures)

	# Sow 6 plugs into Tray #2, leave Tray #2 aerated/lit while keeping Tray #1 dry/off to prove true independence!
	sim.draw_utility_water(4.0)
	sim.pour_carboy_into_bath(2.5, b2)
	sim.set_bath_aerator(true, b2)
	sim.set_bath_light(true, b2)
	var sown2: int = sim.sow_bath_count(6, b2)
	_assert(sown2 == 6, "Sowed 6 plugs into Tray #2", failures)

	# Keep Tray #1 OFF (aerator=false, light=false) so its progress is slow (0.35*0.55 = 0.1925x) while Tray #2 roots at 1.0x!
	sim.set_bath_aerator(false, b1)
	sim.set_bath_light(false, b1)
	for _h in range(76):
		sim.step_hour(1.0)

	var c1_after: Dictionary = sim.count_bath_stages(b1)
	var c2_after: Dictionary = sim.count_bath_stages(b2)
	_assert(int(c2_after["rooted"]) == 6 and int(c1_after["rooted"]) == 0, "Independent tray stepping: lit/aerated Tray #2 rooted all 6 while unlit Tray #1 stayed dormant/sprouting (b2=%d, b1=%d)" % [int(c2_after["rooted"]), int(c1_after["rooted"])], failures)
	_assert(sim.count_rooted_bath_plugs() == 6, "Global rooted count aggregates across all placed trays (got %d)" % sim.count_rooted_bath_plugs(), failures)

	# Transplant from ANY placed tray into NFT channels seamlessly!
	var tres1: Dictionary = sim.transplant_all_from_bath(chs[0]) # 5 sites -> pulls 5 from Tray #2
	var tres2: Dictionary = sim.transplant_from_bath(chs[1], 0)  # 1 site -> pulls last 1 from Tray #2
	_assert(int(tres1["transplanted"]) == 5 and bool(tres2["ok"]) and String(tres2["bath_id"]) == b2, "NFT channels seamlessly pulled all 6 rooted plugs from Tray #2", failures)
	_assert(sim.count_rooted_bath_plugs() == 0, "All 6 rooted plugs consumed from Tray #2", failures)

	# Test clamping when sterile inventory is smaller than requested count (e.g., 3 sterile left, ask for 10)
	sim.sterile_rockwool_plugs = 3
	var clamped_sown: int = sim.sow_bath_count(10, b3)
	_assert(clamped_sown == 3 and sim.sterile_rockwool_plugs == 0, "Manual seeding cleanly clamped by available sterile rockwool inventory (sown=%d)" % clamped_sown, failures)

	# Removing Tray #3 recovers its 3 occupied plugs into used_rockwool_plugs!
	var used_before_rm: int = sim.used_rockwool_plugs
	sim.remove_germination_bath(b3)
	_assert(sim.germination_baths.size() == 2 and sim.used_rockwool_plugs == used_before_rm + 3, "Removing occupied tray cleanly recovered 3 used rockwool plugs", failures)


func _test_rockwool_consumable_accounting_and_restock(failures: Array[String]) -> void:
	print("[Test 22] Tracked basalt rockwool consumable accounting (seed / transplant / harvest / Pythium pull / reserve restock)...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)
	sim.add_light(rk, 0)
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res, 10.0)
	sim.set_pump_on(res, true)

	_assert(sim.sterile_rockwool_plugs == HydroSimScript.INITIAL_STERILE_PLUGS and sim.used_rockwool_plugs == 0, "Lab starts with %d sterile plugs and 0 used plugs" % HydroSimScript.INITIAL_STERILE_PLUGS, failures)

	# Place bath_1, sow 4 plugs (-4 sterile), root them, transplant 2 into NFT (0 change on transplant!)
	var b1: String = sim.add_germination_bath(Vector3(7.6, -2.68, -2.5), 0.0, "floor", "", -1, 2.6)
	sim.set_bath_aerator(true, b1)
	sim.set_bath_light(true, b1)
	sim.sow_bath_count(4, b1)
	_assert(sim.sterile_rockwool_plugs == HydroSimScript.INITIAL_STERILE_PLUGS - 4, "Sowing 4 plugs decremented sterile stock by 4", failures)
	for _h in range(76):
		sim.step_hour(1.0)

	var st_before_tx: int = sim.sterile_rockwool_plugs
	var used_before_tx: int = sim.used_rockwool_plugs
	sim.transplant_from_bath(ch, 0)
	sim.transplant_from_bath(ch, 1)
	_assert(sim.sterile_rockwool_plugs == st_before_tx and sim.used_rockwool_plugs == used_before_tx, "Transplanting rooted plugs into NFT preserves plug inventory without double-counting", failures)

	# Harvest healthy plant at site 0 -> +1 used plug; mark site 1 dead/Pythium & pull -> +1 used plug; clear 1 tray cell -> +1 used plug!
	sim.harvest_site(ch, 0)
	var pid1: String = sim.channels[ch]["site_plants"][1]
	sim.plants[pid1]["root_rot"] = 0.95
	sim.plants[pid1]["alive"] = false
	sim.harvest_site(ch, 1)
	sim.clear_bath_slot(2, "bath_1", true)
	_assert(sim.used_rockwool_plugs == 3, "Harvest, dead/Pythium pull, and manual tray pull each recovered 1 used rockwool plug (got %d)" % sim.used_rockwool_plugs, failures)

	# Restock fresh pack from bulk agronomy reserves (+30 sterile plugs, -1 pack)
	var packs0: int = sim.rockwool_reserve_packs
	var st0: int = sim.sterile_rockwool_plugs
	var rres: Dictionary = sim.restock_rockwool_pack()
	_assert(bool(rres["ok"]) and sim.sterile_rockwool_plugs == st0 + 30 and sim.rockwool_reserve_packs == packs0 - 1, "Restocking reserve pack added +30 sterile plugs and consumed 1 pack", failures)

	# Exhausting all reserve packs refuses cleanly
	sim.rockwool_reserve_packs = 0
	var rfail: Dictionary = sim.restock_rockwool_pack()
	_assert(not bool(rfail["ok"]), "Empty reserve packs refuse restock cleanly", failures)


func _test_steam_autoclave_cycle_and_attrition_yield(failures: Array[String]) -> void:
	print("[Test 23] Benchtop 121 C / 15 psi steam autoclave cycle on MarsClock, water use, door lock & ~87% attrition yield...")
	var holder := Node.new()
	root.add_child(holder)
	var clock := MarsClockScript.new()
	clock.name = "MarsClock"
	clock.set_time(1, 540.0)
	holder.add_child(clock)

	var mgr := HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()
	var sim = mgr.sim

	# Verify zero floating Label3D even with benchtop autoclave & multiple placed germination trays!
	sim.add_germination_bath(Vector3(7.6, mgr.FLOOR_Y, -2.5), 0.0, "floor")
	mgr.rebuild_all_hardware_visuals()
	_assert(_count_label3d(mgr) == 0, "Zero floating Label3D with benchtop steam autoclave and multiple placed trays", failures)

	# Give 35 used plugs and verify capacity clamp to 30
	sim.used_rockwool_plugs = 35
	var loaded: int = sim.load_autoclave_plugs(35)
	_assert(loaded == 30 and sim.used_rockwool_plugs == 5 and int(sim.autoclave["loaded_plugs"]) == 30, "Autoclave chamber clamped batch cleanly to 30 capacity (loaded=%d, bin=%d)" % [loaded, sim.used_rockwool_plugs], failures)

	# Verify boiler water check + start cycle consumes 0.35 L & locks door
	var w_before: float = float(sim.autoclave["water_l"])
	var sres: Dictionary = sim.start_autoclave_cycle()
	_assert(bool(sres["ok"]) and bool(sim.autoclave["door_locked"]) and absf(float(sim.autoclave["water_l"]) - (w_before - 0.35)) < 0.001, "Starting steam cycle locked door and consumed 0.35 L boiler water", failures)

	# Advance 15 in-game minutes via MarsClock -> must be in 121 C / 15 psi sterilizing hold with door locked!
	var step_s := (15.0 / float(clock.time_scale_min_per_sec)) / 30.0
	for _i in range(30):
		clock._process(step_s)
	_assert(String(sim.autoclave["state"]) == "sterilizing" and absf(float(sim.autoclave["temp_c"]) - 121.0) < 0.5 and absf(float(sim.autoclave["pressure_psi"]) - 15.0) < 0.2, "Mid-cycle on MarsClock holds 121 C / 15 psi (state=%s, T=%.1f, P=%.1f)" % [String(sim.autoclave["state"]), float(sim.autoclave["temp_c"]), float(sim.autoclave["pressure_psi"])], failures)
	var mid_unload: Dictionary = sim.unload_autoclave_chamber()
	_assert(not bool(mid_unload["ok"]), "Pressurized door interlock blocks mid-cycle unload", failures)

	# Advance remaining 18 in-game minutes via MarsClock -> cycle completes, depressurizes, door unlocks!
	var step_s2 := (18.0 / float(clock.time_scale_min_per_sec)) / 30.0
	for _i in range(30):
		clock._process(step_s2)
	_assert(String(sim.autoclave["state"]) == "complete" and not bool(sim.autoclave["door_locked"]) and float(sim.autoclave["pressure_psi"]) == 0.0, "30-min MarsClock cycle completed, vented to 0 psi, and unlocked door (state=%s)" % String(sim.autoclave["state"]), failures)

	# Unload chamber -> realistic ~87% basalt rockwool yield (30 loaded -> 26 sterile recovered, 4 crumbled fibers discarded!)
	var st_before_u: int = sim.sterile_rockwool_plugs
	var ures: Dictionary = sim.unload_autoclave_chamber()
	var rec: int = int(ures["recovered"])
	var disc: int = int(ures["discarded"])
	_assert(bool(ures["ok"]) and rec == 26 and disc == 4 and sim.sterile_rockwool_plugs == st_before_u + 26, "Autoclave unload yielded realistic ~87%% sterile basalt rockwool (recovered=%d, attrition=%d)" % [rec, disc], failures)
	_assert(String(sim.autoclave["state"]) == "idle" and int(sim.autoclave["loaded_plugs"]) == 0, "Autoclave returned cleanly to idle after unload", failures)

	# Verify boiler refill from carboy works
	sim.draw_utility_water(2.0)
	var poured_ac: float = sim.pour_carboy_into_autoclave(2.0)
	_assert(poured_ac > 1.0 and absf(float(sim.autoclave["water_l"]) - 2.0) < 0.01, "Carboy cleanly refilled autoclave steam boiler to 2.0 L", failures)

	holder.queue_free()


func _test_peristaltic_ruleset_copy_paste(failures: Array[String]) -> void:
	print("[Test 24] 4-head peristaltic dosing ruleset Copy/Paste JSON round-trip, deep-copy isolation, timer reset & validation...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res_src: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var res_dst: String = sim.add_reservoir("sump_30l", "", Vector3(2.0, 0.0, 0.0), 0.0)
	sim.install_peristaltic(res_src, true)
	sim.install_peristaltic(res_dst, true)

	# Configure a custom 3-rule ruleset on res_src (including disabled rule + stagger delay)
	sim.clear_dosing_rules(res_src)
	var r1_id: String = sim.add_dosing_rule(res_src, "ec", "<", 1.35, "part_a", 22.5, 25.0, 0.0, true)
	var r2_id: String = sim.add_dosing_rule(res_src, "ec", "<", 1.35, "part_b", 22.5, 25.0, 8.0, true)
	sim.add_dosing_rule(res_src, "ph", ">", 6.15, "ph_down", 3.5, 18.0, 2.0, false)

	# Simulate active firing & pending stagger timers on source rules
	sim.draw_utility_water(10.0)
	sim.pour_carboy_into_reservoir(res_src, 10.0)
	sim.set_pump_on(res_src, true)
	sim.set_peristaltic_enabled(res_src, true)
	sim.step_hour(0.05) # 3 min -> r1 fires, r2 enters pending stagger
	var src_rules: Array = sim.reservoirs[res_src]["dosing_rules"]
	_assert(int(src_rules[0]["fired_count"]) == 1 and float(src_rules[0]["last_fired_h"]) >= 0.0, "Source rule #1 fired and recorded runtime cooldown timestamp", failures)
	_assert(float(src_rules[1]["pending_since_h"]) >= 0.0, "Source rule #2 recorded pending stagger timer", failures)

	# Set distinct target reservoir state (jugs, inline drift/cal, tube wear, manual reading) that paste must NEVER disturb
	sim.reservoirs[res_dst]["inline_ph_drift"] = 0.42
	sim.reservoirs[res_dst]["inline_ec_drift_frac"] = 0.91
	sim.reservoirs[res_dst]["inline_last_cal_clock"] = "Sol 3 · 10:00"
	sim.reservoirs[res_dst]["peristaltic_tube_wear"] = 17.5
	sim.reservoirs[res_dst]["has_manual_reading"] = true
	sim.reservoirs[res_dst]["last_measured_ec"] = 1.44
	var jug_a_before: float = float(sim.jugs["part_a"]["remaining_ml"])

	# 1. Export JSON round-trip & import onto target reservoir (cleanly replacing starter 4 rules)
	var exported_json: String = sim.export_dosing_ruleset_json(res_src)
	_assert(exported_json.find("watney.dosing_ruleset") != -1 and exported_json.find("last_fired_h") == -1, "Exported JSON includes schema marker and excludes runtime timers", failures)
	var imp: Dictionary = sim.import_dosing_ruleset(res_dst, exported_json)
	_assert(bool(imp["ok"]) and int(imp["count"]) == 3, "Imported 3-rule JSON payload cleanly onto target reservoir (count=%d)" % int(imp.get("count", -1)), failures)

	var dst_rules: Array = sim.reservoirs[res_dst]["dosing_rules"]
	_assert(dst_rules.size() == 3, "Target reservoir now holds exact 3 pasted rules (replaced starter 4)", failures)
	_assert(String(dst_rules[0]["metric"]) == "ec" and String(dst_rules[0]["op"]) == "<" and absf(float(dst_rules[0]["threshold"]) - 1.35) < 0.001 and absf(float(dst_rules[0]["dose_ml"]) - 22.5) < 0.01 and bool(dst_rules[0]["enabled"]), "Pasted rule #1 preserved metric/op/threshold/dose/enabled", failures)
	_assert(String(dst_rules[1]["channel"]) == "part_b" and absf(float(dst_rules[1]["delay_min"]) - 8.0) < 0.01 and absf(float(dst_rules[1]["cooldown_min"]) - 25.0) < 0.01, "Pasted rule #2 preserved channel/delay/cooldown", failures)
	_assert(String(dst_rules[2]["metric"]) == "ph" and String(dst_rules[2]["op"]) == ">" and String(dst_rules[2]["channel"]) == "ph_down" and not bool(dst_rules[2]["enabled"]), "Pasted rule #3 preserved disabled state and pH fields", failures)

	# 2. Verify runtime timers were cleanly reset on pasted rules
	_assert(float(dst_rules[0]["last_fired_h"]) == -999.0 and float(dst_rules[0]["pending_since_h"]) == -1.0 and int(dst_rules[0]["fired_count"]) == 0, "Pasted rule #1 reset cooldown and fired_count timers", failures)
	_assert(float(dst_rules[1]["last_fired_h"]) == -999.0 and float(dst_rules[1]["pending_since_h"]) == -1.0 and int(dst_rules[1]["fired_count"]) == 0, "Pasted rule #2 reset pending stagger timer", failures)

	# 3. Verify target reservoir jugs, calibration, probe drift, tube wear & manual reading untouched
	_assert(absf(float(sim.reservoirs[res_dst]["inline_ph_drift"]) - 0.42) < 0.001 and String(sim.reservoirs[res_dst]["inline_last_cal_clock"]) == "Sol 3 · 10:00", "Paste left target inline probe drift & calibration untouched", failures)
	_assert(absf(float(sim.reservoirs[res_dst]["peristaltic_tube_wear"]) - 17.5) < 0.001 and absf(float(sim.reservoirs[res_dst]["last_measured_ec"]) - 1.44) < 0.001 and absf(float(sim.jugs["part_a"]["remaining_ml"]) - jug_a_before) < 0.001, "Paste left target tubing wear, manual reading & jugs untouched", failures)

	# 4. Deep-copy isolation: mutating source and target rules independently never leaks
	_assert(String(dst_rules[0]["id"]) != r1_id and String(dst_rules[1]["id"]) != r2_id, "Pasted rules received brand-new unique rule IDs", failures)
	sim.update_dosing_rule(res_src, r1_id, {"threshold": 2.10, "dose_ml": 50.0})
	_assert(absf(float(sim.reservoirs[res_dst]["dosing_rules"][0]["threshold"]) - 1.35) < 0.001, "Mutating source rule after paste leaves target reservoir isolated", failures)
	sim.update_dosing_rule(res_dst, String(dst_rules[0]["id"]), {"threshold": 0.95})
	_assert(absf(float(sim.reservoirs[res_src]["dosing_rules"][0]["threshold"]) - 2.10) < 0.001, "Mutating target rule after paste leaves source reservoir isolated", failures)

	# 5. Field clamping on out-of-bounds valid numeric payload
	var clamped_payload := {
		"schema": HydroSimScript.DOSING_RULESET_SCHEMA,
		"version": HydroSimScript.DOSING_RULESET_VERSION,
		"rules": [
			{"metric": "ec", "op": "<", "threshold": 99.0, "channel": "part_a", "dose_ml": 999.0, "cooldown_min": 9999.0, "delay_min": 500.0, "enabled": true},
		],
	}
	var clamp_res: Dictionary = sim.import_dosing_ruleset(res_dst, JSON.stringify(clamped_payload))
	var cr0: Dictionary = sim.reservoirs[res_dst]["dosing_rules"][0]
	_assert(bool(clamp_res["ok"]) and absf(float(cr0["threshold"]) - 4.0) < 0.001 and absf(float(cr0["dose_ml"]) - 250.0) < 0.001 and absf(float(cr0["cooldown_min"]) - 720.0) < 0.001 and absf(float(cr0["delay_min"]) - 180.0) < 0.001, "Out-of-range numeric fields clamped safely on import", failures)

	# 6. Invalid payloads rejected cleanly without modifying target reservoir
	var bad_payloads: Array[String] = [
		"",
		"not json at all",
		"{\"schema\":\"other\",\"version\":1,\"rules\":[]}",
		"{\"schema\":\"watney.dosing_ruleset\",\"version\":99,\"rules\":[]}",
		"{\"schema\":\"watney.dosing_ruleset\",\"version\":1,\"rules\":[{\"metric\":\"temp\",\"op\":\"<\",\"threshold\":1.2,\"channel\":\"part_a\",\"dose_ml\":10,\"cooldown_min\":15}]}",
		"{\"schema\":\"watney.dosing_ruleset\",\"version\":1,\"rules\":[{\"metric\":\"ec\",\"op\":\"==\",\"threshold\":1.2,\"channel\":\"part_a\",\"dose_ml\":10,\"cooldown_min\":15}]}",
		"{\"schema\":\"watney.dosing_ruleset\",\"version\":1,\"rules\":[{\"metric\":\"ec\",\"op\":\"<\",\"threshold\":\"bad\",\"channel\":\"part_a\",\"dose_ml\":10,\"cooldown_min\":15}]}",
	]
	var all_bad_rejected := true
	for bp in bad_payloads:
		var br: Dictionary = sim.import_dosing_ruleset(res_dst, bp)
		if bool(br["ok"]):
			all_bad_rejected = false
	_assert(all_bad_rejected and sim.reservoirs[res_dst]["dosing_rules"].size() == 1, "Malformed / wrong-schema / invalid-field payloads rejected without altering target ruleset", failures)

	# 7. OS clipboard precedence vs in-session fallback + empty (0-rule) ruleset copy/paste
	sim.copy_dosing_ruleset_to_session(res_src) # 3 rules in session
	var fallback_res: Dictionary = sim.paste_dosing_ruleset_from_sources(res_dst, "random non-json browser text")
	_assert(bool(fallback_res["ok"]) and String(fallback_res["source"]) == "session" and int(fallback_res["count"]) == 3, "Invalid OS clipboard cleanly fell back to in-session copied ruleset", failures)

	var ext_override_json := JSON.stringify({
		"schema": HydroSimScript.DOSING_RULESET_SCHEMA,
		"version": HydroSimScript.DOSING_RULESET_VERSION,
		"rules": [
			{"metric": "ph", "op": "<", "threshold": 5.40, "channel": "ph_up", "dose_ml": 4.0, "cooldown_min": 12.0, "delay_min": 0.0, "enabled": true},
		],
	})
	var ext_res: Dictionary = sim.paste_dosing_ruleset_from_sources(res_dst, ext_override_json)
	_assert(bool(ext_res["ok"]) and String(ext_res["source"]) == "clipboard" and int(ext_res["count"]) == 1 and String(sim.reservoirs[res_dst]["dosing_rules"][0]["channel"]) == "ph_up", "Valid external OS clipboard JSON took precedence over in-session copy", failures)

	# Empty (0-rule) ruleset copy & paste clears target cleanly
	sim.clear_dosing_rules(res_src)
	var empty_copy: Dictionary = sim.copy_dosing_ruleset_to_session(res_src)
	var empty_paste: Dictionary = sim.paste_dosing_ruleset_from_sources(res_dst, "")
	_assert(bool(empty_copy["ok"]) and int(empty_copy["count"]) == 0 and bool(empty_paste["ok"]) and int(empty_paste["count"]) == 0 and sim.reservoirs[res_dst]["dosing_rules"].is_empty(), "Copying and pasting an empty (0-rule) ruleset cleanly clears target rules", failures)

	# 8. HUD Reservoir modal Copy/Paste button wiring & inline feedback (zero top alerts)
	sim.reset_starter_dosing_rules(res_src)
	var hud := HydroHudScript.new()
	root.add_child(hud)
	hud.setup(sim)
	hud.open_station("reservoir", res_src)
	var btns_src: Array[Button] = []
	_collect_buttons(hud._modal_body, btns_src)
	var copy_btn := _find_btn(btns_src, "Copy Ruleset")
	var paste_btn_src := _find_btn(btns_src, "Paste Ruleset")
	_assert(copy_btn != null and paste_btn_src != null, "Reservoir modal exposes Copy Ruleset and Paste Ruleset buttons", failures)
	if copy_btn != null:
		copy_btn.pressed.emit()
	var lbls_src: Array[Label] = []
	_collect_labels(hud._modal_body, lbls_src)
	var saw_copied_inline := false
	for l in lbls_src:
		if l.visible and l.text.find("Copied 4 rules") != -1:
			saw_copied_inline = true
	_assert(saw_copied_inline, "Copy Ruleset displays inline 'Copied 4 rules' feedback inside Reservoir modal", failures)

	# Switch to target reservoir (currently 0 rules) and click Paste Ruleset
	hud.open_station("reservoir", res_dst)
	var btns_dst: Array[Button] = []
	_collect_buttons(hud._modal_body, btns_dst)
	var paste_btn_dst := _find_btn(btns_dst, "Paste Ruleset")
	if paste_btn_dst != null:
		paste_btn_dst.pressed.emit()
	var lbls_dst: Array[Label] = []
	_collect_labels(hud._modal_body, lbls_dst)
	var saw_pasted_inline := false
	for l in lbls_dst:
		if l.visible and l.text.find("Pasted 4 rules") != -1:
			saw_pasted_inline = true
	_assert(sim.reservoirs[res_dst]["dosing_rules"].size() == 4 and saw_pasted_inline, "Paste Ruleset copied all 4 rules into target reservoir and showed inline feedback", failures)
	hud.queue_free()


func _test_hydro_playability_dwc_crops_build_and_pc(failures: Array[String]) -> void:
	print("[Test 25] Clean desk, live 24-in PC monitor, direct fills, 4-head SOP & labels, build catalog/full-mesh ghosts, Tomato & Air-Gap Potato DWC...")
	var holder := Node.new()
	root.add_child(holder)
	var mgr := HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()
	var sim = mgr.sim
	var hud = mgr.hud

	# 1. Clean desk: 0 pre-placed germination trays on startup
	_assert(sim.germination_baths.is_empty(), "Desk starts clean with 0 pre-placed germination trays", failures)

	# 2. Full-size 24" desk PC exists with live SubViewport screen & reflects last viewed station/SOP
	_assert(mgr._pc_visuals.has("pc_viewport") and mgr._pc_visuals.has("pc_title_lbl"), "Prep Bench builds full-size PC with live SubViewport screen", failures)
	var init_pc_title := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(init_pc_title.find("SOP-101") >= 0, "Desk PC defaults to displaying active TIST SOP-101 ('%s')" % init_pc_title, failures)

	# 3. Direct alpha water fill & drain conserve water ledger + chemistry cleanly
	var rk: String = sim.add_rack("rack_2tier", Vector3(9.0, -2.68, -3.0), 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var filled: float = sim.fill_reservoir_utility(res, 25.0)
	_assert(absf(filled - 25.0) < 0.01 and absf(sim.total_water_drawn_l - 25.0) < 0.01, "Direct utility fill added 25.0 L and tracked water ledger accurately", failures)
	var drained: float = sim.drain_reservoir_water(res, 5.0)
	_assert(absf(drained - 5.0) < 0.01 and absf(float(sim.reservoirs[res]["water_l"]) - 20.0) < 0.01, "Controlled drain lowered reservoir to 20.0 L cleanly", failures)

	# 4. Fixed 4-head peristaltic SOP (TIST-SOP-102) text & instant evaluation on enable
	var sop2: Dictionary = sim.protocols[1]
	_assert(String(sop2["id"]) == "TIST-SOP-102" and String(sop2["sponsor"]).find("Texas Institute for Science and Technology") >= 0, "Procedures use TIST SOP branding (%s)" % String(sop2["id"]), failures)
	var peri_step_txt := ""
	for st: Dictionary in sop2["steps"]:
		if String(st["id"]) == "test_peristaltic":
			peri_step_txt = String(st["text"])
	_assert(peri_step_txt.find("4-Head") >= 0 and peri_step_txt.find("3-head") < 0, "SOP-102 references 4-Head Peristaltic Dosing Controller (not 3-head)", failures)
	sim.install_peristaltic(res, true)
	sim.set_peristaltic_enabled(res, true)
	var peri_done := false
	for st: Dictionary in sim.protocols[1]["steps"]:
		if String(st["id"]) == "test_peristaltic":
			peri_done = bool(st["done"])
	_assert(peri_done, "Enabling 4-head peristaltic controller immediately completes SOP-102 step", failures)

	# 5. Plain-English 4-head dosing automation labels in HUD + 1:1 PC OS desk monitor stays on active PC tab
	hud.open_station("reservoir", res)
	var res_txt := _modal_all_text(hud._modal_body)
	_assert(res_txt.find("Nutrient EC") >= 0 and res_txt.find("Wait ") >= 0, "Reservoir modal shows plain-English 4-head dosing rule labels", failures)
	var pc_still_sop := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(pc_still_sop.find("SOP-101") >= 0, "Desk PC screen preserves active PC OS view when inspecting reservoir ('%s')" % pc_still_sop, failures)
	hud.close_modal()

	# 6. Build Catalog popup (KEY_B), continuous placement & full-object translucent ghost (with front water meter tag!)
	mgr.handle_build_key(KEY_B)
	_assert(hud.is_build_catalog_open(), "Pressing [B] opens Build Catalog popup menu", failures)
	hud.build_tool_selected.emit(1)
	_assert(mgr.build_mode and mgr.build_tool == 1, "Selecting item from Build Catalog enters placement mode", failures)
	var ghost_meshes := 0
	var ghost_front_meters := 0
	var ghost_colliders := 0
	var stack: Array[Node] = [mgr._ghost_content]
	while not stack.is_empty():
		var cur_n: Node = stack.pop_back()
		for ch_n in cur_n.get_children():
			if ch_n is MeshInstance3D:
				ghost_meshes += 1
				if ch_n.has_meta("ghost_front_meter") and bool(ch_n.get_meta("ghost_front_meter")):
					ghost_front_meters += 1
			elif ch_n is CollisionObject3D and not ch_n.is_queued_for_deletion():
				ghost_colliders += 1
			stack.append(ch_n)
	_assert(ghost_meshes >= 20 and ghost_front_meters >= 3 and ghost_colliders == 0, "Full-object translucent ghost built %d meshes, %d highlighted front water-meter parts, %d colliders" % [ghost_meshes, ghost_front_meters, ghost_colliders], failures)
	mgr.handle_build_key(KEY_B)
	_assert(not mgr.build_mode, "Pressing [B] while placing exits Build Mode cleanly", failures)

	# 7. Dwarf Tomato in 20L DWC Bucket -> healthy ripe fruit harvest + SOP-201
	var sim_crop = HydroSimScript.new()
	var dwc_tom: String = sim_crop.add_dwc_bucket("dwc_20l", Vector3(8.5, -2.68, -2.5), 0.0)
	var tom_u: Dictionary = sim_crop.dwc_units[dwc_tom]
	var tom_res := String(tom_u["reservoir_id"])
	var tom_ch := String(tom_u["channel_id"])
	sim_crop.fill_reservoir_utility(tom_res, 14.0)
	sim_crop.set_pump_on(tom_res, true)
	sim_crop.dose_reservoir_from_jug(tom_res, "part_a", 220.0)
	sim_crop.step_hour(0.5)
	sim_crop.dose_reservoir_from_jug(tom_res, "part_b", 220.0)
	sim_crop.dose_reservoir_from_jug(tom_res, "ph_down", 6.0)
	sim_crop.install_peristaltic(tom_res, true)
	sim_crop.clear_dosing_rules(tom_res)
	sim_crop.add_dosing_rule(tom_res, "ec", "<", 1.75, "part_a", 20.0, 20.0, 0.0, true)
	sim_crop.add_dosing_rule(tom_res, "ec", "<", 1.75, "part_b", 20.0, 20.0, 6.0, true)
	sim_crop.add_dosing_rule(tom_res, "ph", ">", 6.10, "ph_down", 2.0, 15.0, 0.0, true)
	sim_crop.add_dosing_rule(tom_res, "ph", "<", 5.55, "ph_up", 2.0, 15.0, 0.0, true)
	sim_crop.set_peristaltic_enabled(tom_res, true)
	var tom_seed: Dictionary = sim_crop.seed_dwc_site(dwc_tom, 0, "tomato")
	_assert(bool(tom_seed["ok"]), "Seeded Red Robin Dwarf Tomato in 20L DWC Bucket", failures)

	# 8. Norland Potato Air-Gap DWC (safe 12L air-gap) VS Overfilled Submerged DWC (19L -> tuber soft rot!)
	var dwc_pot_ok: String = sim_crop.add_dwc_bucket("dwc_20l", Vector3(9.2, -2.68, -2.5), 0.0)
	var pok_res := String(sim_crop.dwc_units[dwc_pot_ok]["reservoir_id"])
	var pok_ch := String(sim_crop.dwc_units[dwc_pot_ok]["channel_id"])
	sim_crop.fill_reservoir_utility(pok_res, 12.0)
	sim_crop.set_pump_on(pok_res, true)
	sim_crop.dose_reservoir_from_jug(pok_res, "part_a", 180.0)
	sim_crop.step_hour(0.5)
	sim_crop.dose_reservoir_from_jug(pok_res, "part_b", 180.0)
	sim_crop.dose_reservoir_from_jug(pok_res, "ph_down", 6.0)
	sim_crop.install_peristaltic(pok_res, true)
	sim_crop.set_peristaltic_enabled(pok_res, true)
	sim_crop.seed_dwc_site(dwc_pot_ok, 0, "potato")

	var dwc_pot_wet: String = sim_crop.add_dwc_bucket("dwc_20l", Vector3(9.9, -2.68, -2.5), 0.0)
	var pwet_res := String(sim_crop.dwc_units[dwc_pot_wet]["reservoir_id"])
	var pwet_ch := String(sim_crop.dwc_units[dwc_pot_wet]["channel_id"])
	sim_crop.fill_reservoir_utility(pwet_res, 19.0) # OVERFILLED above 14 L amber air-gap ring!
	sim_crop.set_pump_on(pwet_res, true)
	sim_crop.dose_reservoir_from_jug(pwet_res, "part_a", 260.0)
	sim_crop.step_hour(0.5)
	sim_crop.dose_reservoir_from_jug(pwet_res, "part_b", 260.0)
	sim_crop.dose_reservoir_from_jug(pwet_res, "ph_down", 8.0)
	sim_crop.install_peristaltic(pwet_res, true)
	sim_crop.set_peristaltic_enabled(pwet_res, true)
	sim_crop.seed_dwc_site(dwc_pot_wet, 0, "potato")

	# Step 56 days (refilling safe bucket to 12 L and keeping overfilled bucket submerged at 19 L)
	for day_i in range(56):
		for _h in range(24):
			sim_crop.step_hour(1.0)
		sim_crop.refill_all_jugs()
		var tom_w := float(sim_crop.reservoirs[tom_res]["water_l"])
		if tom_w < 13.0:
			sim_crop.fill_reservoir_utility(tom_res, 14.0 - tom_w)
		var pok_w := float(sim_crop.reservoirs[pok_res]["water_l"])
		if pok_w < 11.5:
			sim_crop.fill_reservoir_utility(pok_res, 12.5 - pok_w)
		var pwet_w := float(sim_crop.reservoirs[pwet_res]["water_l"])
		if pwet_w < 18.5:
			sim_crop.fill_reservoir_utility(pwet_res, 19.0 - pwet_w)

	var tom_p: Dictionary = sim_crop.plants[String(sim_crop.channels[tom_ch]["site_plants"][0])]
	var pok_p: Dictionary = sim_crop.plants[String(sim_crop.channels[pok_ch]["site_plants"][0])]
	var pwet_p: Dictionary = sim_crop.plants[String(sim_crop.channels[pwet_ch]["site_plants"][0])]
	print("  Day 56 DWC: Tomato=%.0fg (%s) | Air-Gap Potato=%.0fg rot=%.2f | Overfilled Potato=%.0fg rot=%.2f" % [
		float(tom_p["fruit_fresh_g"]), String(tom_p["stage"]),
		float(pok_p["tuber_fresh_g"]), float(pok_p["tuber_rot"]),
		float(pwet_p["tuber_fresh_g"]), float(pwet_p["tuber_rot"]),
	])
	_assert(bool(tom_p["alive"]) and float(tom_p["fruit_fresh_g"]) >= 60.0 and String(tom_p["stage"]) == "harvestable", "Red Robin Dwarf Tomato ripened to harvestable fruit in 20L DWC (%.0f g)" % float(tom_p["fruit_fresh_g"]), failures)
	_assert(bool(pok_p["alive"]) and float(pok_p["tuber_fresh_g"]) >= 150.0 and float(pok_p["tuber_rot"]) < 0.05, "Air-Gap Norland Potato (12 L) bulked clean rot-free tubers (%.0f g, rot=%.2f)" % [float(pok_p["tuber_fresh_g"]), float(pok_p["tuber_rot"])], failures)
	_assert(float(pwet_p["tuber_rot"]) >= 0.70, "Overfilled DWC Potato (19 L > 14 L air-gap) suffered realistic lenticel hypoxia & tuber soft rot (rot=%.2f)" % float(pwet_p["tuber_rot"]), failures)

	var h_tom: Dictionary = sim_crop.harvest_site(tom_ch, 0)
	var h_pok: Dictionary = sim_crop.harvest_site(pok_ch, 0)
	var h_pwet: Dictionary = sim_crop.harvest_site(pwet_ch, 0)
	_assert(float(h_tom["fresh_g"]) >= 60.0 and bool(sim_crop.protocols[3]["complete"]), "Harvesting DWC Dwarf Tomato completed TIST-SOP-201 (%.0f g)" % float(h_tom["fresh_g"]), failures)
	_assert(float(h_pok["fresh_g"]) >= 150.0 and bool(sim_crop.protocols[4]["complete"]), "Harvesting Air-Gap Norland Potato completed TIST-SOP-202 (%.0f g)" % float(h_pok["fresh_g"]), failures)
	_assert(float(h_pwet["fresh_g"]) < float(h_pok["fresh_g"]) * 0.35, "Submerged tuber rot devastated edible yield vs air-gap control (%.0fg vs %.0fg)" % [float(h_pwet["fresh_g"]), float(h_pok["fresh_g"])], failures)

	holder.queue_free()


func _collect_spinboxes(node: Node, out: Array[SpinBox]) -> void:
	if node is SpinBox:
		out.append(node as SpinBox)
	for c in node.get_children():
		_collect_spinboxes(c, out)


func _test_wave2_pc_os_build_ux_nomagic_and_sops(failures: Array[String]) -> void:
	print("[Test 26] Wave 2: 30-min poll, Utility telemetry, 5-tab PC OS + 1:1 monitor, separated Prep/Autoclave, Landscape Build Menu, Tool 6 Rack fix, Corners, No-Magic DWC & SOP gates...")
	var holder := Node.new()
	root.add_child(holder)
	var mgr := HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()
	var sim = mgr.sim
	var hud = mgr.hud

	# 1. Peristaltic poll interval default (30 min) + set_peristaltic_poll_interval + unclipped SpinBoxes
	var rk: String = sim.add_rack("rack_2tier", Vector3(9.4, mgr.FLOOR_Y, -3.2), 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	sim.add_tier_channels(rk, 0, res)
	sim.add_light(rk, 0, 220.0, 2)
	mgr.rebuild_all_hardware_visuals()
	_assert(absf(float(sim.reservoirs[res]["peristaltic_poll_interval_min"]) - 30.0) < 0.01, "Peristaltic default poll interval is 30 min", failures)
	sim.install_peristaltic(res, true)
	sim.set_peristaltic_poll_interval(res, 15.0)
	_assert(absf(float(sim.reservoirs[res]["peristaltic_poll_interval_min"]) - 15.0) < 0.01, "set_peristaltic_poll_interval updates poll interval to 15 min", failures)

	hud.open_station("reservoir", res)
	var spins: Array[SpinBox] = []
	_collect_spinboxes(hud._modal_body, spins)
	var has_clipped_prefix := false
	var poll_spin_found := false
	for sb in spins:
		if sb.prefix.length() > 0:
			has_clipped_prefix = true
		if String(sb.name) == "ProbePollSpinBox":
			poll_spin_found = true
			sb.set_value_no_signal(45.0)
			sb.value_changed.emit(45.0)
	_assert(not has_clipped_prefix, "Reservoir peristaltic SpinBoxes have zero long prefix clipping", failures)
	_assert(poll_spin_found and absf(float(sim.reservoirs[res]["peristaltic_poll_interval_min"]) - 45.0) < 0.01, "ProbePollSpinBox wired cleanly to set_peristaltic_poll_interval (found=%s, val=%.1f, spins=%d)" % [str(poll_spin_found), float(sim.reservoirs[res]["peristaltic_poll_interval_min"]), spins.size()], failures)
	var res_modal_txt := _modal_all_text(hud._modal_body)
	_assert(res_modal_txt.find(">=") < 0 and res_modal_txt.find("<=") < 0, "Reservoir modal has zero '>=' or '<=' in player text", failures)

	# 2. Utility consumption report rates & rolling windows (1h/24h/7d/30d)
	sim.fill_reservoir_utility(res, 20.0)
	sim.set_pump_on(res, true)
	for _h in range(25):
		sim.step_hour(1.0)
	var rep: Dictionary = sim.get_utility_consumption_report()
	_assert(float(rep["current_power_w"]) > 10.0 and float(rep["average_power_w"]) > 10.0, "Utility report computes live & duty-average power draw (%.1fW / %.1fW)" % [float(rep["current_power_w"]), float(rep["average_power_w"])], failures)
	_assert(float(rep["projected_kwh_per_day"]) > 0.2 and float(rep["projected_kwh_per_month"]) > 5.0, "Utility report projects kWh/day (%.2f) and kWh/mo (%.1f)" % [float(rep["projected_kwh_per_day"]), float(rep["projected_kwh_per_month"])], failures)
	_assert(float(rep["energy_24h"]) > 0.1 and float(rep["energy_total"]) >= float(rep["energy_24h"]) - 0.001, "Utility report tracks rolling 24h & total kWh (24h=%.2f, total=%.2f)" % [float(rep["energy_24h"]), float(rep["energy_total"])], failures)
	_assert(absf(float(rep["water_total"]) - 20.0) < 0.01 and float(rep["water_7d"]) >= 19.9, "Utility report tracks rolling water drawn (total=%.1f L, 7d=%.1f L)" % [float(rep["water_total"]), float(rep["water_7d"])], failures)

	# 3. Full-Screen Lab PC Monitor OS (5 tabs) + 1:1 24" Desk Monitor Mirror
	hud.open_station("lab_pc", "lab_pc")
	_assert(hud._modal_bg.anchor_left <= 0.05 and hud._modal_bg.anchor_right >= 0.95 and hud._modal_bg.anchor_top <= 0.05 and hud._modal_bg.anchor_bottom >= 0.95, "Lab PC opens in full-screen workstation monitor frame (~94% screen)", failures)
	var sops_txt := _modal_all_text(hud._modal_body)
	_assert(sops_txt.find("Bench Walkthrough Notes") >= 0 and sops_txt.find(">=") < 0, "Lab PC TIST Procedures tab renders walkthrough notes with zero '>='", failures)

	hud.set_pc_tab("inventory")
	var inv_txt := _modal_all_text(hud._modal_body)
	var mon_inv := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(inv_txt.find("4-Jug Nutrient") >= 0 and inv_txt.find("Basalt Rockwool") >= 0 and mon_inv.find("Lab Inventory") >= 0, "Lab PC Inventory tab renders & mirrors 1:1 to 3D desk monitor ('%s')" % mon_inv, failures)

	hud.set_pc_tab("utilities")
	var util_txt := _modal_all_text(hud._modal_body)
	var mon_util := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(util_txt.find("Electricity") >= 0 and util_txt.find("Projected Consumption") >= 0 and util_txt.find("Reclaimed Habitat Water") >= 0 and mon_util.find("Utilities") >= 0, "Lab PC Utilities tab renders electricity/water & mirrors 1:1 to 3D desk monitor ('%s')" % mon_util, failures)

	hud.set_pc_tab("reference")
	hud.set_pc_ref_crop("potato")
	var ref_txt := _modal_all_text(hud._modal_body)
	var mon_ref := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(ref_txt.find("Norland Potato") >= 0 and ref_txt.find("Solanum tuberosum") >= 0 and ref_txt.find("Failure Modes") >= 0 and mon_ref.find("Norland Potato") >= 0, "Lab PC Crop Reference tab shows Norland Potato datasheet & mirrors 1:1 to 3D desk monitor ('%s')" % mon_ref, failures)

	hud.set_pc_tab("ops")
	var ops_txt := _modal_all_text(hud._modal_body)
	var mon_ops := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	_assert(ops_txt.find("World Clock Sync") >= 0 and ops_txt.find("H2 Lab HVAC") >= 0 and mon_ops.find("Lab Operations") >= 0, "Lab PC Ops tab shows clock/HVAC controls & mirrors 1:1 to 3D desk monitor ('%s')" % mon_ops, failures)

	# 4. Physical separation: Prep Bench has NO Lab PC / Autoclave / SOP shortcuts; Autoclave & Tray separated too
	hud.open_station("prep_bench", "prep_bench")
	_assert(hud._modal_bg.anchor_left > 0.9, "Non-PC station restores right-side station inspector layout", failures)
	var prep_txt := _modal_all_text(hud._modal_body)
	_assert(prep_txt.find("Open Lab PC") < 0 and prep_txt.find("Open Steam Autoclave") < 0 and prep_txt.find("TIST Lab Procedures") < 0, "Prep Bench cleanly separates Lab PC, Autoclave & TIST SOPs", failures)
	_assert(prep_txt.find("4-Jug Stock Inventory") >= 0 and prep_txt.find("Probe Calibration Standards") >= 0, "Prep Bench retains physical jugs, rockwool & probe calibration", failures)

	hud.open_station("autoclave", "autoclave")
	var ac_txt := _modal_all_text(hud._modal_body)
	_assert(ac_txt.find("Open Prep Bench") < 0 and ac_txt.find("Lab Control") < 0, "Autoclave modal stays focused on itself without cross-station shortcuts", failures)

	var bath_id: String = sim.add_germination_bath(Vector3(6.10, mgr.FLOOR_Y, -1.30), 0.0, "floor", "", -1, 2.6)
	hud.open_station("germination_bath", bath_id)
	var bath_txt := _modal_all_text(hud._modal_body)
	_assert(bath_txt.find("Open Steam Autoclave") < 0, "Germination Tray modal removes Open Steam Autoclave shortcut", failures)
	hud.close_modal()

	# 5. Landscape Thumbnail Build Catalog + Right-Click return + Esc complete exit
	mgr.handle_build_key(KEY_B)
	_assert(hud.is_build_catalog_open(), "[B] opens Landscape Build Catalog", failures)
	var cat_w: float = float(hud._modal_bg.offset_right) - float(hud._modal_bg.offset_left)
	var cat_h: float = float(hud._modal_bg.offset_bottom) - float(hud._modal_bg.offset_top)
	_assert(cat_w > cat_h and cat_w >= 800.0, "Build Catalog uses centered landscape layout (%.0fx%.0f)" % [cat_w, cat_h], failures)
	var cat_btns: Array[Button] = []
	_collect_buttons(hud._modal_body, cat_btns)
	var icon_cards := 0
	for cb in cat_btns:
		if cb.icon != null and cb.tooltip_text != "":
			icon_cards += 1
	_assert(icon_cards >= 10, "Build Catalog renders %d procedural thumbnail cards with hover tooltips" % icon_cards, failures)

	var card_6: Button = _find_btn(cat_btns, "4-Head Doser")
	_assert(card_6 != null, "Build Catalog exposes 4-Head Doser card button", failures)
	if card_6 != null:
		card_6.pressed.emit()
	_assert(mgr.build_mode and mgr.build_tool == 6 and not hud.is_build_catalog_open(), "Selecting card enters placement mode & closes Build Catalog", failures)
	mgr.return_to_build_catalog()
	_assert(not mgr.build_mode and hud.is_build_catalog_open(), "Right-Click while placing exits placement & immediately reopens Build Catalog", failures)
	hud.build_tool_selected.emit(6)
	mgr.handle_build_key(KEY_ESCAPE)
	_assert(not mgr.build_mode and not hud.is_build_catalog_open(), "Escape while placing exits build system completely without reopening catalog", failures)

	# 6. Tool 6 (Bolt 4-Head Peristaltic) works targeting BOTH Rack AND Sump + Rack collider split
	sim.install_peristaltic(res, false)
	mgr.start_build_tool(6)
	var hit_rack: Dictionary = mgr.resolve_targeted_build_hit("rack", rk)
	_assert(bool(hit_rack["ok"]) and String(hit_rack["target_id"]) == res and String(hit_rack["label"]).find("30L Bench Sump") >= 0, "Tool 6 targeting Rack resolves its 30L Bench Sump cleanly ('%s')" % String(hit_rack["label"]), failures)
	mgr._ghost_valid = bool(hit_rack["ok"])
	mgr._ghost_target_id = String(hit_rack["target_id"])
	_assert(mgr.try_build_action() and bool(sim.reservoirs[res]["peristaltic_installed"]), "Tool 6 bolts 4-Head Doser onto Rack Sump via Rack target", failures)
	var hit_already: Dictionary = mgr.resolve_targeted_build_hit("reservoir", res)
	_assert(not bool(hit_already["ok"]) and String(hit_already["reason"]).find("already") >= 0, "Tool 6 reports clear reason when doser is already mounted", failures)
	mgr.set_build_mode(false)

	# Verify rack interactable layer-2 box starts above sump bay (y >= 0.62)
	var rnode: Node3D = mgr._rack_nodes[rk]
	var rack_inter_y_bot := 999.0
	for child in rnode.get_children():
		if "kind" in child and String(child.get("kind")) == "rack":
			for sub in child.get_children():
				if sub is CollisionShape3D and sub.shape is BoxShape3D:
					rack_inter_y_bot = sub.position.y - (sub.shape as BoxShape3D).size.y * 0.5
	_assert(rack_inter_y_bot >= 0.60, "Rack layer-2 interactable box sits above sump bay (y_bot=%.2f >= 0.60)" % rack_inter_y_bot, failures)

	# 7. Corner floor placement works in open B-03+B-04 Executive Suite corners + explicit _ghost_block_reason on obstacles
	sim.remove_germination_bath(bath_id)
	var nw_ok: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.80, mgr.FLOOR_Y, -1.55), 0.23, 0.18)
	var ne_ok: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.30, mgr.FLOOR_Y, -1.55), 0.23, 0.18)
	var se_ok: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.30, mgr.FLOOR_Y, -4.65), 0.23, 0.18)
	_assert(bool(nw_ok["ok"]) and bool(ne_ok["ok"]) and bool(se_ok["ok"]), "Open B-03+B-04 lab corners (NW, NE, SE) cleanly allow 0.46x0.36m tray stand placement", failures)
	var bench_blk: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.65, mgr.FLOOR_Y, -3.00), 0.23, 0.18)
	var door_w_blk: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(2.79, mgr.FLOOR_Y, -1.50), 0.23, 0.18)
	var door_e_blk: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(8.36, mgr.FLOOR_Y, -1.50), 0.23, 0.18)
	_assert(not bool(bench_blk["ok"]) and String(bench_blk["reason"]).find("Prep Bench") >= 0, "Prep Bench overlap reports explicit block reason ('%s')" % String(bench_blk["reason"]), failures)
	_assert(not bool(door_w_blk["ok"]) and String(door_w_blk["reason"]).find("Doorway") >= 0, "West Lab Doorway overlap reports explicit block reason ('%s')" % String(door_w_blk["reason"]), failures)
	_assert(not bool(door_e_blk["ok"]) and String(door_e_blk["reason"]).find("Doorway") >= 0, "East Lab Doorway overlap reports explicit block reason ('%s')" % String(door_e_blk["reason"]), failures)

	# 8. Strict No-Magic DWC UI + concise hover prompts (zero '[Click / F]', zero 'OVERFILLED', zero 'rot', zero '>=')
	var dwc_id: String = sim.add_dwc_bucket("dwc_20l", Vector3(8.5, mgr.FLOOR_Y, -3.5), 0.0)
	var dwc_res := String(sim.dwc_units[dwc_id]["reservoir_id"])
	sim.fill_reservoir_utility(dwc_res, 19.0) # physically above 14 L upper rim
	var dwc_prompt := mgr._get_prompt("dwc_unit", dwc_id, -1)
	_assert(dwc_prompt.find("[Click / F]") < 0 and dwc_prompt.find("OVERFILLED") < 0 and dwc_prompt == String(sim.dwc_units[dwc_id]["label"]), "Hover prompt returns clean concise name without [Click / F] or magic warnings ('%s')" % dwc_prompt, failures)
	hud.open_station("dwc_unit", dwc_id)
	var dwc_txt := _modal_all_text(hud._modal_body)
	var dwc_lower := dwc_txt.to_lower()
	_assert(dwc_lower.find("overfilled") < 0 and dwc_lower.find("rot") < 0 and dwc_lower.find("keep water") < 0 and dwc_txt.find("<=") < 0 and dwc_txt.find(">=") < 0, "DWC Bucket modal contains zero magic warnings ('OVERFILLED'/'rot'/'keep water') or '>='/'<='", failures)
	_assert(dwc_txt.find("Waterline above 14 L upper basket rim") >= 0, "DWC Bucket modal displays neutral physical waterline description", failures)
	hud.close_modal()

	# Zero '>=' in ANY SOP title/objective/bench_spec/walkthrough_notes/steps
	var any_ascii_ge := false
	for sop: Dictionary in sim.protocols:
		for fld in ["title", "objective", "bench_spec", "walkthrough_notes"]:
			if String(sop.get(fld, "")).find(">=") >= 0:
				any_ascii_ge = true
		for st: Dictionary in sop["steps"]:
			if String(st.get("text", "")).find(">=") >= 0:
				any_ascii_ge = true
	_assert(not any_ascii_ge, "Zero '>=' anywhere in TIST SOP texts", failures)

	# 9. Stricter SOP verification gates: SOP-101 Step 4 (full NFT), SOP-102 Step 1 (3 readings >25h apart), SOP-103 Step 1 (handheld cal)
	var sim_sop = HydroSimScript.new()
	var rk_s: String = sim_sop.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res_s: String = sim_sop.add_reservoir("sump_30l", rk_s, Vector3.ZERO)
	var ch_s: String = sim_sop.add_channel(rk_s, 0, res_s, 5)
	sim_sop.add_light(rk_s, 0, 220.0, 2)
	sim_sop.fill_reservoir_utility(res_s, 20.0)
	sim_sop.set_pump_on(res_s, true)

	# SOP-101 Step 4: partial channel (4/5 sites) MUST NOT pass; full channel (5/5 sites) MUST pass!
	for si in range(4):
		sim_sop.seed_site(ch_s, si)
	_assert(not bool(sim_sop.protocols[0]["steps"][3]["done"]), "SOP-101 Step 4 stays PENDING when NFT channel is only partially planted (4/5)", failures)
	sim_sop.seed_site(ch_s, 4)
	_assert(bool(sim_sop.protocols[0]["steps"][3]["done"]), "SOP-101 Step 4 passes once EVERY site on a lit NFT channel is planted (5/5)", failures)

	# SOP-102 Step 1: 3 rapid readings (1h apart) MUST NOT pass; 3 readings spaced >25h apart MUST pass!
	sim_sop.record_handheld_reading(res_s)
	sim_sop.step_hour(1.0)
	sim_sop.record_handheld_reading(res_s)
	sim_sop.step_hour(1.0)
	sim_sop.record_handheld_reading(res_s)
	_assert(sim_sop.get_distinct_day_readings_count() == 1 and not bool(sim_sop.protocols[1]["steps"][0]["done"]), "SOP-102 Step 1 rejects 3 same-day readings (distinct=%d)" % sim_sop.get_distinct_day_readings_count(), failures)
	sim_sop.step_hour(26.0)
	sim_sop.record_handheld_reading(res_s)
	_assert(sim_sop.get_distinct_day_readings_count() == 2 and not bool(sim_sop.protocols[1]["steps"][0]["done"]), "SOP-102 Step 1 counts 2nd distinct day reading (>25h apart)", failures)
	sim_sop.step_hour(26.0)
	sim_sop.record_handheld_reading(res_s)
	_assert(sim_sop.get_distinct_day_readings_count() == 3 and bool(sim_sop.protocols[1]["steps"][0]["done"]), "SOP-102 Step 1 passes after 3 readings spaced >25h apart", failures)

	# SOP-103 Step 1: requires handheld probe calibration!
	_assert(not bool(sim_sop.protocols[2]["steps"][0]["done"]), "SOP-103 Step 1 stays PENDING before handheld probe calibration", failures)
	sim_sop.calibrate_handheld_probe()
	_assert(sim_sop.handheld_calibrations_done >= 1 and bool(sim_sop.protocols[2]["steps"][0]["done"]), "SOP-103 Step 1 passes after handheld probe calibration", failures)

	holder.queue_free()


func _test_sample_log_sop104_and_sol_skips(failures: Array[String]) -> void:
	print("[Test 27] Sample Log PC tab + 1:1 monitor, sorted SOP-104 acid-cliff recovery & Martian Sol bunk time-skips...")
	var holder := Node.new()
	root.add_child(holder)

	var clock := MarsClockScript.new()
	clock.name = "MarsClock"
	clock.set_time(1, 540.0)
	holder.add_child(clock)

	var mgr := HydroLabManagerScript.new()
	holder.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()
	var sim = mgr.sim
	var hud = mgr.hud

	# 1. Populate all 4 sample_log kinds (probe_sample, titration, calibration, harvest) + verify TIST-SOP-104!
	sim.calibrate_handheld_probe() # Zero Sol-1 Mars EDL transit drift before running SOP-104 pH band check
	var rk: String = sim.add_rack("rack_1tier", Vector3(9.0, mgr.FLOOR_Y, -3.0), 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)
	sim.add_light(rk, 0, 220.0, 2)
	sim.fill_reservoir_utility(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)

	# Push pH off the carbonate acid cliff (< 5.35) with pH-Down, then observe via handheld probe -> Step 1 of SOP-104
	sim.dose_reservoir_from_jug(res, "ph_down", 9.0)
	var snap_acid: Dictionary = sim.record_handheld_reading(res)
	_assert(float(snap_acid["ph"]) < 5.35, "Excess 0.4M HNO3 pushed solution below pH 5.35 acid cliff (got %.2f)" % float(snap_acid["ph"]), failures)
	_assert(sim.protocols.size() > 5 and String(sim.protocols[5]["id"]) == "TIST-SOP-104", "TIST-SOP-104 present at protocols[5]", failures)
	_assert(bool(sim.protocols[5]["steps"][0]["done"]) and not bool(sim.protocols[5]["complete"]), "SOP-104 Step 1 (observe_acid_drop) passed on acid probe dip", failures)

	# Manually dose pH-Up to recover into 5.5..6.1 -> Step 2, then verify via handheld probe -> Step 3 & SOP-104 COMPLETE!
	sim.dose_reservoir_from_jug(res, "ph_up", 6.0)
	_assert(bool(sim.protocols[5]["steps"][1]["done"]), "SOP-104 Step 2 (dose_ph_up) passed on manual KOH recovery", failures)
	var snap_rec: Dictionary = sim.record_handheld_reading(res)
	_assert(float(snap_rec["ph"]) >= 5.5 and float(snap_rec["ph"]) <= 6.1, "Manual KOH pH-Up recovered pH cleanly into 5.5–6.1 band (got %.2f)" % float(snap_rec["ph"]), failures)
	_assert(bool(sim.protocols[5]["steps"][2]["done"]) and bool(sim.protocols[5]["complete"]), "SOP-104 completed cleanly after verifying recovery with handheld probe", failures)

	# Also log a calibration and a harvest so all 4 log kinds exist!
	sim.calibrate_handheld_probe()
	var pid: String = sim.seed_site(ch, 0)
	sim.plants[pid]["dry_kg"] = 0.0080
	sim.plants[pid]["tissue_water_kg"] = 0.1480
	sim.plants[pid]["stage"] = "harvestable"
	sim.harvest_site(ch, 0)

	var log_entries: Array[Dictionary] = sim.get_sample_log(true)
	var seen_kinds := {}
	for e in log_entries:
		seen_kinds[String(e.get("kind", ""))] = true
	_assert(seen_kinds.has("probe_sample") and seen_kinds.has("titration") and seen_kinds.has("calibration") and seen_kinds.has("harvest"), "sample_log captured all 4 event kinds (probe_sample, titration, calibration, harvest)", failures)
	_assert(String(log_entries[0]["kind"]) == "harvest", "get_sample_log(true) returns newest-first ordering (first='%s')" % String(log_entries[0]["kind"]), failures)

	# 2. Lab PC SOP selector strip renders sorted by ID: SOP-101, 102, 103, 104, 201, 202
	hud.open_station("lab_pc", "lab_pc")
	hud.set_pc_tab("sops")
	var sop_row: Node = hud._modal_body.find_child("SOPTabRow", true, false)
	var sop_tab_labels: Array[String] = []
	if sop_row != null:
		for c in sop_row.get_children():
			if c is Button:
				sop_tab_labels.append((c as Button).text)
	_assert(sop_tab_labels.size() == 6, "Lab PC SOP tab strip renders all 6 SOPs (got %d)" % sop_tab_labels.size(), failures)
	var idx_103 := -1
	var idx_104 := -1
	var idx_201 := -1
	for i in range(sop_tab_labels.size()):
		if sop_tab_labels[i].find("SOP-103") >= 0:
			idx_103 = i
		elif sop_tab_labels[i].find("SOP-104") >= 0:
			idx_104 = i
		elif sop_tab_labels[i].find("SOP-201") >= 0:
			idx_201 = i
	_assert(idx_103 >= 0 and idx_104 == idx_103 + 1 and idx_201 == idx_104 + 1, "SOP tabs sorted by ID so SOP-104 sits cleanly between SOP-103 and SOP-201 (%s)" % str(sop_tab_labels), failures)

	# 3. Lab PC "Sample Log" ("log") tab renders entries, supports filters & mirrors live to 24" desk monitor
	hud.set_pc_tab("log")
	var log_txt := _modal_all_text(hud._modal_body)
	var mon_log_title := String((mgr._pc_visuals["pc_title_lbl"] as Label).text)
	var mon_log_body := String((mgr._pc_visuals["pc_body_lbl"] as Label).text)
	_assert(log_txt.find("[SAMPLE]") >= 0 and log_txt.find("[TITRATION]") >= 0 and log_txt.find("[CAL]") >= 0 and log_txt.find("[HARVEST]") >= 0, "Lab PC Sample Log tab displays color-coded [SAMPLE], [TITRATION], [CAL] & [HARVEST] entries", failures)
	_assert(mon_log_title.find("Sample & Experiment Log") >= 0 and mon_log_body.find("[HARVEST]") >= 0 and mon_log_body.find("[CAL]") >= 0, "24-in desk monitor mirrors live Sample Log entries 1:1 ('%s')" % mon_log_title, failures)

	hud.set_pc_log_filter("calibration")
	var cal_only_txt := _modal_all_text(hud._modal_body)
	_assert(cal_only_txt.find("[CAL]") >= 0 and cal_only_txt.find("[HARVEST]") < 0, "Sample Log Calibrations filter isolates [CAL] entries cleanly", failures)
	hud.set_pc_log_filter("all")

	# 4. Sol-Multiple Bunk Time-Skips (+¼ Sol, +1 Sol, +3 Sols, +7 Sols) in Lab PC Ops, Lab Control, bunk_skip_sols & KEY_T
	hud.set_pc_tab("ops")
	var pc_ops_txt := _modal_all_text(hud._modal_body)
	_assert(pc_ops_txt.find("+¼ Sol") >= 0 and pc_ops_txt.find("+1 Sol") >= 0 and pc_ops_txt.find("+3 Sols") >= 0 and pc_ops_txt.find("+7 Sols") >= 0, "Lab PC Ops tab exposes Sol-multiple bunk skips (+¼/+1/+3/+7 Sols)", failures)
	_assert(pc_ops_txt.find("+6 Hours") < 0 and pc_ops_txt.find("+24 Hours") < 0 and pc_ops_txt.find("+3 Days") < 0 and pc_ops_txt.find("+7 Days") < 0 and pc_ops_txt.find(">=") < 0, "Lab PC Ops tab removed Earth-hour/day bunk skips and has zero '>='", failures)
	hud.close_modal()

	# Verify sim.bunk_skip_sols(1.0) on standalone sim
	var sim_sol = HydroSimScript.new()
	var h0: float = sim_sol.sim_hours
	sim_sol.bunk_skip_sols(1.0)
	_assert(absf((sim_sol.sim_hours - h0) - HydroSimScript.MARS_SOL_HOURS) < 0.01, "sim.bunk_skip_sols(1.0) advances exact Martian Sol (%.4f h)" % (sim_sol.sim_hours - h0), failures)

	# Verify bunk_skip_sols_synced(0.25) and KEY_T (1.0 Sol) keep MarsClock at exact 1477 min/sol multiples
	var min_b0: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	var sim_h0: float = sim.sim_hours
	mgr.bunk_skip_sols_synced(0.25)
	var min_b1: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	_assert(absf((sim.sim_hours - sim_h0) - 0.25 * HydroSimScript.MARS_SOL_HOURS) < 0.02 and absf((min_b1 - min_b0) - 0.25 * 1477.0) < 0.5, "bunk_skip_sols_synced(0.25) advances exact ¼ Sol (%.2f min)" % (min_b1 - min_b0), failures)

	var min_t0: float = min_b1
	var sim_ht0: float = sim.sim_hours
	mgr.handle_build_key(KEY_T)
	var min_t1: float = float(clock.sol - 1) * float(clock.sol_length_minutes) + float(clock.minutes_in_sol)
	_assert(absf((sim.sim_hours - sim_ht0) - HydroSimScript.MARS_SOL_HOURS) < 0.02 and absf((min_t1 - min_t0) - 1477.0) < 0.5, "KEY_T hotkey advances exact 1.0 Martian Sol (%.1f min)" % (min_t1 - min_t0), failures)

	holder.queue_free()


func _test_benchtop_ion_assay(failures: Array[String]) -> void:
	print("[Test 28] Benchtop Multi-Ion Photometer / Ion Chromatograph Assay (NFT & DWC, 15 mL draw, ppm bands, No-Magic snapshot, sample_log)...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("carboy_10l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)
	sim.add_light(rk, 0, 220.0, 2)

	# 1. Dry reservoir rejected cleanly
	var dry_res: Dictionary = sim.run_ion_assay(res)
	_assert(not bool(dry_res.get("ok", true)) and String(dry_res.get("error", "")).find("15 mL") >= 0, "Dry reservoir cleanly rejected for 15 mL ion assay ('%s')" % String(dry_res.get("error", "")), failures)
	_assert((sim.reservoirs[res]["last_ion_assay"] as Dictionary).is_empty(), "Failed dry assay leaves last_ion_assay empty", failures)

	# 2. Balanced 1/2-Hoagland lettuce NFT loop -> exact 0.015 L draw, concentrations preserved, all 7 elements OK
	sim.fill_reservoir_utility(res, 10.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 100.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 100.0)
	sim.dose_reservoir_from_jug(res, "ph_down", 3.0)
	sim.seed_site(ch, 0, "lettuce")

	var vol_before: float = float(sim.reservoirs[res]["water_l"])
	var ec_before: float = float(sim.reservoirs[res]["ec_ds_m"])
	var ph_before: float = float(sim.reservoirs[res]["ph"])
	var assay: Dictionary = sim.run_ion_assay(res)
	var vol_after: float = float(sim.reservoirs[res]["water_l"])
	var ec_after: float = float(sim.reservoirs[res]["ec_ds_m"])
	var ph_after: float = float(sim.reservoirs[res]["ph"])

	_assert(bool(assay.get("ok", false)), "NFT ion assay succeeded", failures)
	_assert(absf((vol_before - vol_after) - HydroSimScript.ION_ASSAY_SAMPLE_L) < 0.0005, "Ion assay deducted exact 0.015 L (%.4f -> %.4f L)" % [vol_before, vol_after], failures)
	_assert(absf(ec_after - ec_before) < 0.001 and absf(ph_after - ph_before) < 0.001, "15 mL sample draw preserved EC (%.3f) and pH (%.3f) exactly" % [ec_after, ph_after], failures)
	_assert(String(assay["crop_key"]) == "lettuce", "NFT ion assay auto-detected active crop 'lettuce'", failures)

	var ppm: Dictionary = assay["ppm"]
	var status: Dictionary = assay["status"]
	var targets: Dictionary = assay["targets"]
	var all_7_present := true
	var all_7_ok := true
	for e in HydroSimScript.ELEMENTS:
		if not ppm.has(e) or not status.has(e) or not targets.has(e):
			all_7_present = false
		elif String(status[e]) != "OK":
			all_7_ok = false
	_assert(all_7_present and ppm.size() == 7, "Ion assay returned all 7 tracked elements (N, P, K, Ca, Mg, S, Fe) with targets & status", failures)
	_assert(all_7_ok, "Balanced 1/2-Hoagland lettuce solution scored OK across all 7 ions (%s)" % String(assay["summary"]), failures)
	_assert(float(ppm["N"]) > 95.0 and float(ppm["N"]) < 120.0 and float(ppm["Ca"]) > 90.0 and float(ppm["Fe"]) > 2.5, "Assay ppm values match 1/2-Hoagland stoichiometry (N=%.1f Ca=%.1f Fe=%.2f)" % [float(ppm["N"]), float(ppm["Ca"]), float(ppm["Fe"])], failures)

	# Snapshot stored on reservoir & sample_log updated with kind == "ion_assay"
	var stored: Dictionary = sim.reservoirs[res]["last_ion_assay"]
	_assert(bool(stored.get("ok", false)) and String(stored["summary"]) == String(assay["summary"]), "Reservoir stored frozen last_ion_assay snapshot", failures)
	var latest_log: Dictionary = sim.get_sample_log(true)[0]
	_assert(String(latest_log["kind"]) == "ion_assay" and String(latest_log["summary"]) == String(assay["summary"]) and (latest_log["ppm"] as Dictionary).size() == 7, "sample_log recorded kind='ion_assay' with full ppm breakdown", failures)

	# 3. No-Magic frozen check + LOW / HIGH detection after chemistry mutation
	var old_k_ppm: float = float(stored["ppm"]["K"])
	sim.reservoirs[res]["ions_mol"]["K"] = 0.0 # deplete K completely
	sim.dose_reservoir_from_jug(res, "part_a", 250.0) # spike Ca/N high
	_assert(absf(float(sim.reservoirs[res]["last_ion_assay"]["ppm"]["K"]) - old_k_ppm) < 0.01, "Stored last_ion_assay stayed frozen until re-assayed (No-Magic)", failures)
	var assay_mut: Dictionary = sim.run_ion_assay(res)
	_assert(String(assay_mut["status"]["K"]) == "LOW" and String(assay_mut["status"]["Ca"]) == "HIGH", "Re-assay cleanly detected K=LOW and Ca=HIGH (K=%.1f, Ca=%.1f)" % [float(assay_mut["ppm"]["K"]), float(assay_mut["ppm"]["Ca"])], failures)

	# Dump reservoir keeps old assay snapshot safely without crashing
	sim.dump_reservoir(res)
	_assert(bool(sim.reservoirs[res]["last_ion_assay"].get("ok", false)), "dump_reservoir preserves historical last_ion_assay report safely", failures)

	# 4. DWC Bucket with Red Robin Dwarf Tomato -> auto-detects 'tomato' targets, deducts 15 mL, logs ion_assay
	var dwc_id: String = sim.add_dwc_bucket("dwc_20l", Vector3(2.0, 0.0, 0.0), 0.0)
	var dwc_res := String(sim.dwc_units[dwc_id]["reservoir_id"])
	sim.fill_reservoir_utility(dwc_res, 14.0)
	sim.set_pump_on(dwc_res, true)
	sim.dose_reservoir_from_jug(dwc_res, "part_a", 220.0)
	sim.step_hour(0.25)
	sim.dose_reservoir_from_jug(dwc_res, "part_b", 220.0)
	sim.dose_reservoir_from_jug(dwc_res, "ph_down", 5.0)
	sim.seed_dwc_site(dwc_id, 0, "tomato")

	var dwc_vol0: float = float(sim.reservoirs[dwc_res]["water_l"])
	var dwc_assay: Dictionary = sim.run_ion_assay(dwc_res)
	var tom_targets: Dictionary = sim.get_ion_target_ranges("tomato")
	_assert(bool(dwc_assay["ok"]) and String(dwc_assay["crop_key"]) == "tomato", "DWC ion assay auto-detected active crop 'tomato'", failures)
	_assert(absf((dwc_vol0 - float(sim.reservoirs[dwc_res]["water_l"])) - HydroSimScript.ION_ASSAY_SAMPLE_L) < 0.0005, "DWC ion assay deducted exact 0.015 L", failures)
	_assert(absf(float((dwc_assay["targets"]["K"] as Array)[0]) - float((tom_targets["K"] as Array)[0])) < 0.01, "DWC ion assay used Tomato target ppm bands (K min=%.0f)" % float((tom_targets["K"] as Array)[0]), failures)
	_assert(String(dwc_assay["status"]["N"]) == "OK" and String(dwc_assay["status"]["K"]) == "OK" and String(dwc_assay["status"]["Ca"]) == "OK", "Tomato DWC solution scored OK on fruiting target bands (%s)" % String(dwc_assay["summary"]), failures)
	var dwc_log: Dictionary = sim.get_sample_log(true)[0]
	_assert(String(dwc_log["kind"]) == "ion_assay" and String(dwc_log["station"]).find("20L DWC") >= 0, "DWC ion assay appended cleanly to sample_log ('%s')" % String(dwc_log["station"]), failures)


func _test_2tier_sump_hydraulic_sizing(failures: Array[String]) -> void:
	print("[Test 29] 2-Tier (6-channel) NFT rack 30L Bench Sump hydraulic sizing & precipitate fouling trickle...")
	var sim = HydroSimScript.new()
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	var t0_chs: Array[String] = sim.add_tier_channels(rk, 0, res)
	var t1_chs: Array[String] = sim.add_tier_channels(rk, 1, res)
	var all_chs: Array[String] = []
	all_chs.append_array(t0_chs)
	all_chs.append_array(t1_chs)
	_assert(all_chs.size() == 6, "2-tier NFT rack plumbed with all 6 hex channels (got %d)" % all_chs.size(), failures)

	sim.fill_reservoir_utility(res, 25.0)
	sim.set_pump_on(res, true)
	sim.step_hour(1.0)

	var sample_ch: Dictionary = sim.channels[all_chs[0]]
	var clean_flow: float = float(sample_ch["flow_lpm"])
	var clean_vis: String = sim.describe_root_film_visual(sample_ch)
	_assert(clean_flow >= 0.55 and clean_vis == "Active flowing film", "Clean 2-tier 6-channel rack gets %.2f L/min/ch and reports 'Active flowing film' (got '%s')" % [clean_flow, clean_vis], failures)

	# Moderate precipitate fouling from unmixed A+B collision degrades intake flow into Weak trickle (restricted flow)
	sim.set_pump_on(res, false)
	sim.dose_reservoir_from_jug(res, "part_a", 75.0)
	sim.dose_reservoir_from_jug(res, "part_b", 75.0)
	sim.set_pump_on(res, true)
	sim.step_hour(1.0)
	var fouled_flow: float = float(sample_ch["flow_lpm"])
	var fouled_vis: String = sim.describe_root_film_visual(sample_ch)
	_assert(fouled_flow < 0.45 and fouled_vis == "Weak trickle (restricted flow)", "Precipitate intake fouling drops 6-channel flow to %.2f L/min/ch ('%s')" % [fouled_flow, fouled_vis], failures)


func _test_plant_circadian_breathing(failures: Array[String]) -> void:
	print("[Test 30] Plant circadian nyctinasty, transpiration turgor dip, circumnutation & anchored tubers...")
	var lettuce := {"crop_key": "lettuce", "alive": true, "wilt": 0.0, "ec_claw": 0.0, "dry_kg": 0.004, "tissue_water_kg": 0.08, "stage": "rosette", "age_h": 360.0}
	var base_env := {
		"sim_hours": 100.0,
		"cycle_len_h": 24.6167,
		"photoperiod_h": 16.0,
		"light_enabled": true,
		"light_dimmer_frac": 1.0,
		"vpd_kpa": 0.85,
		"root_wetness": 1.0,
		"site_seed": 0.0,
	}

	# 1. Morning peak alertness vs deep-night nyctinastic sleep + pre-dawn circadian anticipation
	var e_morn := base_env.duplicate()
	e_morn["cycle_hour"] = 2.0
	var s_morn: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_morn)

	var e_night := base_env.duplicate()
	e_night["cycle_hour"] = 20.0
	var s_night: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_night)

	var e_predawn := base_env.duplicate()
	e_predawn["cycle_hour"] = 24.6167 - 0.30 # ~18 min before lights turn on!
	var s_predawn: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_predawn)

	_assert(float(s_morn["rigidity"]) > 0.65, "Morning photoperiod posture is rigid/upright (rig=%.2f)" % float(s_morn["rigidity"]), failures)
	_assert(float(s_night["rigidity"]) < -0.75, "Nighttime dark posture relaxes into nyctinastic sleep (rig=%.2f)" % float(s_night["rigidity"]), failures)
	_assert(float(s_predawn["nyctinasty"]) > float(s_night["nyctinasty"]) + 0.25, "Pre-dawn circadian anticipation begins lifting before lights turn on (predawn=%.2f vs night=%.2f)" % [float(s_predawn["nyctinasty"]), float(s_night["nyctinasty"])], failures)

	# 2. Afternoon transpiration / xylem-tension turgor dip scales with VPD (water demand!)
	var e_cool_pm := base_env.duplicate()
	e_cool_pm["cycle_hour"] = 10.0
	e_cool_pm["vpd_kpa"] = 0.55
	var s_cool_pm: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_cool_pm)

	var e_dry_pm := base_env.duplicate()
	e_dry_pm["cycle_hour"] = 10.0
	e_dry_pm["vpd_kpa"] = 1.65
	var s_dry_pm: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_dry_pm)
	_assert(float(s_dry_pm["transp_dip"]) > float(s_cool_pm["transp_dip"]) + 0.15 and float(s_dry_pm["rigidity"]) < float(s_cool_pm["rigidity"]) - 0.08, "High-VPD afternoon transpiration produces deeper turgor dip (dry=%.2f vs cool=%.2f)" % [float(s_dry_pm["transp_dip"]), float(s_cool_pm["transp_dip"])], failures)

	# 3. Wilted plant loses stiffening capacity; dead plant is completely motionless
	var wilted := lettuce.duplicate()
	wilted["wilt"] = 0.75
	var s_wilt: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(wilted, e_morn)
	_assert(float(s_wilt["rigidity"]) < 0.10, "Heavy wilt prevents hydrostatic stiffening even in morning light (rig=%.2f)" % float(s_wilt["rigidity"]), failures)

	var dead := lettuce.duplicate()
	dead["alive"] = false
	var s_dead: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(dead, e_morn)
	_assert(is_zero_approx(float(s_dead["rigidity"])) and (s_dead["nutation_rad"] as Vector2).length() < 0.0001, "Dead plant has zero circadian breathing and zero circumnutation", failures)

	# 4. Neighboring plants have out-of-phase circumnutation; 3D foliage scales & potato tubers stay anchored
	var e_peer := e_morn.duplicate()
	e_peer["site_seed"] = 1.37
	var s_peer: Dictionary = HydroMeshFactoryScript.compute_plant_breathing_state(lettuce, e_peer)
	_assert((s_morn["nutation_rad"] as Vector2).distance_to(s_peer["nutation_rad"] as Vector2) > 0.005, "Neighboring plants circumnutate out of phase (not robotic unison)", failures)

	var fac := HydroMeshFactoryScript.new()
	var holder := Node3D.new()
	var pvis: Dictionary = fac._populate_lettuce_rosette(holder)
	fac.update_plant_visual(holder, pvis, lettuce, e_morn)
	var morn_scale: Vector3 = (pvis["outer_mi"] as MeshInstance3D).scale
	fac.update_plant_visual(holder, pvis, lettuce, e_night)
	var night_scale: Vector3 = (pvis["outer_mi"] as MeshInstance3D).scale
	_assert(morn_scale.y > 1.08 and morn_scale.x < 0.96, "Morning lettuce outer whorl elevates & cups upward (scale=%s)" % str(morn_scale), failures)
	_assert(night_scale.y < 0.90 and night_scale.x > 1.04, "Nighttime lettuce outer whorl relaxes & splays outward (scale=%s)" % str(night_scale), failures)

	# Norland Potato haulm canopy sways while upper-basket tubers remain rock-steady
	var potato := {"crop_key": "potato", "alive": true, "wilt": 0.0, "ec_claw": 0.0, "dry_kg": 0.035, "tissue_water_kg": 0.14, "tuber_fresh_g": 180.0, "stage": "bulking", "age_h": 900.0}
	fac.update_plant_visual(holder, pvis, potato, e_morn)
	var pot_canopy: Node3D = pvis["potato_canopy_grp"]
	var pot_tubers: Node3D = pvis["tuber_grp"]
	_assert(pot_canopy.rotation.length() > 0.001 and pot_tubers.rotation == Vector3.ZERO, "Potato haulm canopy breathes/nutates while basket tubers stay rock-steady", failures)
	holder.free()


func _test_plant_phenotype_variation_and_crop_rigs(failures: Array[String]) -> void:
	print("[Test 31] Deterministic per-plant phenotype variation across Lettuce, Tomato, Potato & unified crop_rigs...")
	# 1. Verify 14 shelf plants all receive distinct deterministic phenotypes (zero clones!)
	var seen_yaws: Array[float] = []
	var seen_aspects: Array[Vector3] = []
	for i in range(1, 15):
		var ph: Dictionary = HydroMeshFactoryScript.compute_plant_phenotype({"id": "plant_%d" % i, "crop_key": "lettuce"})
		var ph_again: Dictionary = HydroMeshFactoryScript.compute_plant_phenotype({"id": "plant_%d" % i, "crop_key": "lettuce"})
		if i == 1:
			_assert(bool(ph["has_variation"]) and absf(float(ph["yaw_rad"]) - float(ph_again["yaw_rad"])) < 1e-6 and absf(float(ph["vigor_scale"]) - float(ph_again["vigor_scale"])) < 1e-6, "Phenotype is strictly deterministic for a given plant ID", failures)
		seen_yaws.append(float(ph["yaw_rad"]))
		seen_aspects.append(Vector3(float(ph["aspect_x"]), float(ph["height_y"]), float(ph["aspect_z"])))

	var distinct_pairs := true
	for a in range(seen_yaws.size()):
		for b in range(a + 1, seen_yaws.size()):
			if absf(seen_yaws[a] - seen_yaws[b]) < 0.0001 and seen_aspects[a].distance_to(seen_aspects[b]) < 0.0001:
				distinct_pairs = false
	_assert(distinct_pairs, "All 14 plants on a full NFT shelf have unique orientations & proportions (zero clones)", failures)

	# 2. Verify unified crop_rigs registry covers all crops and produces distinct 3D visuals for identical-age twins
	var fac := HydroMeshFactoryScript.new()
	var h1 := Node3D.new()
	var h2 := Node3D.new()
	var pv1: Dictionary = fac._populate_lettuce_rosette(h1)
	var pv2: Dictionary = fac._populate_lettuce_rosette(h2)
	var rigs: Dictionary = pv1.get("crop_rigs", {})
	_assert(rigs.has("lettuce") and rigs.has("tomato") and rigs.has("potato"), "All crops registered in unified crop_rigs for automatic variation & breathing", failures)

	var env := {"sim_hours": 100.0, "cycle_hour": 3.0, "cycle_len_h": 24.6167, "photoperiod_h": 16.0, "light_enabled": true, "light_dimmer_frac": 1.0, "vpd_kpa": 0.85, "root_wetness": 1.0, "site_seed": 0.0}
	var l1 := {"id": "plant_101", "crop_key": "lettuce", "alive": true, "wilt": 0.0, "ec_claw": 0.0, "dry_kg": 0.004, "tissue_water_kg": 0.08, "stage": "rosette", "age_h": 360.0}
	var l2 := l1.duplicate()
	l2["id"] = "plant_102"
	fac.update_plant_visual(h1, pv1, l1, env)
	fac.update_plant_visual(h2, pv2, l2, env)
	_assert(absf((pv1["lettuce_grp"] as Node3D).rotation.y - (pv2["lettuce_grp"] as Node3D).rotation.y) > 0.05, "Identical-age lettuce twins face distinct compass azimuths", failures)
	_assert(absf((pv1["inner_mi"] as Node3D).rotation.y - (pv2["inner_mi"] as Node3D).rotation.y) > 0.05, "Lettuce twins have independent inner-heart azimuth rotation", failures)
	_assert((pv1["inner_mi"] as Node3D).rotation.y == (pv1["tip_mi"] as Node3D).rotation.y, "Lettuce inner tips stay locked to inner leaves", failures)
	_assert((pv1["outer_mi"] as Node3D).scale.distance_to((pv2["outer_mi"] as Node3D).scale) > 0.01, "Lettuce twins have distinct organic fullness & aspect proportions", failures)
	_assert((pv1["outer_mat"] as StandardMaterial3D).albedo_color != (pv2["outer_mat"] as StandardMaterial3D).albedo_color, "Lettuce twins have subtle distinct natural leaf chlorophyll tint", failures)

	# Tomato twins
	var t1 := {"id": "plant_201", "crop_key": "tomato", "alive": true, "wilt": 0.0, "ec_claw": 0.0, "dry_kg": 0.018, "tissue_water_kg": 0.12, "fruit_fresh_g": 95.0, "stage": "fruiting", "age_h": 950.0}
	var t2 := t1.duplicate()
	t2["id"] = "plant_202"
	fac.update_plant_visual(h1, pv1, t1, env)
	fac.update_plant_visual(h2, pv2, t2, env)
	_assert(absf((pv1["tomato_grp"] as Node3D).rotation.y - (pv2["tomato_grp"] as Node3D).rotation.y) > 0.05 and (pv1["fruit_grp"] as Node3D).scale.distance_to((pv2["fruit_grp"] as Node3D).scale) > 0.01, "Tomato twins have distinct bush orientation & cherry-truss proportions", failures)

	# Potato twins (haulm varies + tubers have unique compass layout while remaining strictly level!)
	var p1 := {"id": "plant_301", "crop_key": "potato", "alive": true, "wilt": 0.0, "ec_claw": 0.0, "dry_kg": 0.035, "tissue_water_kg": 0.14, "tuber_fresh_g": 180.0, "stage": "bulking", "age_h": 900.0}
	var p2 := p1.duplicate()
	p2["id"] = "plant_302"
	fac.update_plant_visual(h1, pv1, p1, env)
	fac.update_plant_visual(h2, pv2, p2, env)
	var tg1: Node3D = pv1["tuber_grp"]
	var tg2: Node3D = pv2["tuber_grp"]
	_assert(absf((pv1["potato_canopy_grp"] as Node3D).rotation.y - (pv2["potato_canopy_grp"] as Node3D).rotation.y) > 0.05, "Potato twins have distinct haulm canopy orientations", failures)
	_assert(absf(tg1.rotation.y - tg2.rotation.y) > 0.05 and is_zero_approx(tg1.rotation.x) and is_zero_approx(tg1.rotation.z), "Potato twins have unique level basket tuber layouts with zero tilt/sway", failures)

	h1.free()
	h2.free()


func _test_rack_bulk_multi_harvest_tomato_and_sticky_notes(failures: Array[String]) -> void:
	print("[Test 32] Unified rack bulk ops (3-lane & 2-tier), multi-harvest Tomatoes (4 flushes) & germinator/rack/DWC sticky-note timestamps...")
	var sim = HydroSimScript.new()
	# Link MarsClock values (Sol 1, 09:00 -> Dec 17)
	sim.sync_mars_clock(1, 540.0, 1477.0, 3.3, false)
	_assert(sim.format_short_date() == "Dec 17", "format_short_date matches MarsClock arrival date ('%s')" % sim.format_short_date(), failures)

	var standalone_sim = HydroSimScript.new()
	_assert(standalone_sim.format_short_date() == "Sol 1", "Standalone format_short_date falls back cleanly to 'Sol 1' ('%s')" % standalone_sim.format_short_date(), failures)

	# 1. Germinator plug sown_sol / sown_clock / sown_date & bath started_sol / started_date
	var b1: String = sim.add_germination_bath(Vector3(7.0, 0.0, -2.5), 0.0, "floor", "", -1, 2.6)
	var b2: String = sim.add_germination_bath(Vector3(7.6, 0.0, -2.5), 0.0, "floor", "", -1, 2.6)
	for bid in [b1, b2]:
		sim.set_bath_aerator(true, bid)
		sim.set_bath_light(true, bid)
	sim.sow_bath_count(15, b1, "lettuce")
	sim.sow_bath_count(15, b2, "lettuce")
	var slot0: Dictionary = sim.germination_baths[b1]["slots"][0]
	_assert(int(slot0["sown_sol"]) == 1 and String(slot0["sown_date"]) == "Dec 17" and String(slot0["sown_clock"]).find("Sol 1") >= 0 and float(slot0["sown_sim_h"]) >= 0.0, "Germinator plug recorded sown_sol, sown_date, sown_clock & sown_sim_h", failures)
	_assert(int(sim.germination_baths[b1]["started_sol"]) == 1 and String(sim.germination_baths[b1]["started_date"]) == "Dec 17", "Germination tray recorded started_sol & started_date", failures)

	# Root all 30 seedlings (~3 sols = 75h)
	for _h in range(75):
		sim.step_hour(1.0)
	_assert(sim.count_rooted_bath_plugs() == 30, "30 lettuce plugs rooted across 2 trays", failures)

	# 2. Unified 2-Tier (6-channel, 28-site) Rack bulk ops + side (+1 / -1) tier sticky-notes
	var rk: String = sim.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res: String = sim.add_reservoir("sump_30l", rk, Vector3.ZERO)
	sim.add_tier_channels(rk, 0, res)
	sim.add_tier_channels(rk, 1, res)
	sim.add_light(rk, 0, 220.0, 2)
	sim.add_light(rk, 1, 220.0, 2)
	sim.fill_reservoir_utility(res, 28.0)
	sim.set_pump_on(res, true)
	sim.dose_reservoir_from_jug(res, "part_a", 280.0)
	sim.step_hour(0.20)
	sim.dose_reservoir_from_jug(res, "part_b", 280.0)
	sim.dose_reservoir_from_jug(res, "ph_down", 6.0)

	var t0_chs: Array[String] = sim.get_rack_channels(rk, 0)
	var all_chs: Array[String] = sim.get_rack_channels(rk, -1)
	_assert(t0_chs.size() == 3 and all_chs.size() == 6, "get_rack_channels returns 3 channels for tier 0 and 6 for full 2-tier rack", failures)

	# Transplant Tier 0 from side +1 (14 sites across all 3 hex lanes in one call)
	var tr0: Dictionary = sim.transplant_rack_from_bath(rk, "", 0, "lettuce", 1)
	_assert(bool(tr0["ok"]) and int(tr0["transplanted"]) == 14, "transplant_rack_from_bath filled all 14 sites across Tier 0's 3 lanes (moved=%d)" % int(tr0["transplanted"]), failures)
	var tn0: Dictionary = sim.racks[rk]["tier_notes"].get(0, {})
	_assert(int(tn0.get("side", 0)) == 1 and int(tn0.get("started_sol", 0)) == sim.get_current_sol() and String(tn0.get("crop_key", "")) == "lettuce", "Tier 0 sticky-note recorded side=+1, started_sol & crop_key", failures)

	# Transplant Tier 1 from side -1 (14 sites across all 3 hex lanes in one call)
	var tr1: Dictionary = sim.transplant_rack_from_bath(rk, "", 1, "lettuce", -1)
	_assert(bool(tr1["ok"]) and int(tr1["transplanted"]) == 14, "transplant_rack_from_bath filled all 14 sites across Tier 1's 3 lanes (moved=%d)" % int(tr1["transplanted"]), failures)
	var tn1: Dictionary = sim.racks[rk]["tier_notes"].get(1, {})
	_assert(int(tn1.get("side", 0)) == -1 and int(tn1.get("started_sol", 0)) == sim.get_current_sol(), "Tier 1 sticky-note recorded side=-1 cleanly", failures)

	# Emptying tray b1 clears its started_sol / started_date!
	_assert(int(sim.germination_baths[b1]["started_sol"]) == 0 and String(sim.germination_baths[b1]["started_date"]) == "", "Emptied germination tray b1 cleared started_sol & started_date", failures)

	var sum_all: Dictionary = sim.get_rack_crop_summary(rk, -1)
	_assert(int(sum_all["total_sites"]) == 28 and int(sum_all["occupied"]) == 28 and int(sum_all["living"]) == 28 and int(sum_all["crops"]["lettuce"]) == 28, "get_rack_crop_summary aggregates all 28 sites across 2 tiers", failures)

	# Mark all 14 Tier 0 plants mature & harvest Tier 0 in ONE call -> clears Tier 0 sticky note!
	for cid in t0_chs:
		for pid in sim.channels[cid]["site_plants"]:
			sim.plants[pid]["dry_kg"] = 0.0075
			sim.plants[pid]["tissue_water_kg"] = 0.138
			sim.plants[pid]["stage"] = "harvestable"
	var harv0: Dictionary = sim.harvest_rack_mature(rk, 0)
	_assert(bool(harv0["ok"]) and int(harv0["harvested_count"]) == 14 and float(harv0["total_fresh_g"]) > 1500.0, "harvest_rack_mature harvested all 14 mature lettuce heads across Tier 0 in 1 call (%.0f g)" % float(harv0["total_fresh_g"]), failures)
	_assert(not (sim.racks[rk]["tier_notes"] as Dictionary).has(0), "Harvesting Tier 0 empty cleanly cleared Tier 0 sticky-note metadata", failures)
	_assert((sim.racks[rk]["tier_notes"] as Dictionary).has(1), "Tier 1 sticky-note remained intact when only Tier 0 was cleared", failures)

	# Kill 5 plants on Tier 1 and clear_rack_dead in ONE call -> 5 dead removed, 9 living untouched, 5 plugs recycled!
	var t1_chs: Array[String] = sim.get_rack_channels(rk, 1)
	var killed := 0
	for cid in t1_chs:
		for pid in sim.channels[cid]["site_plants"]:
			if pid != "" and killed < 5:
				sim.plants[pid]["alive"] = false
				sim.plants[pid]["stage"] = "dead"
				killed += 1
	var used_before_dead: int = sim.used_rockwool_plugs
	var clr_dead: Dictionary = sim.clear_rack_dead(rk, 1)
	var sum_t1_after_dead: Dictionary = sim.get_rack_crop_summary(rk, 1)
	_assert(bool(clr_dead["ok"]) and int(clr_dead["cleared_count"]) == 5 and sim.used_rockwool_plugs == used_before_dead + 5, "clear_rack_dead removed all 5 dead plants and recovered 5 rockwool plugs", failures)
	_assert(int(sum_t1_after_dead["living"]) == 9 and int(sum_t1_after_dead["dead"]) == 0, "clear_rack_dead left 9 living plants untouched", failures)

	# clear_rack_all removes remaining 9 living plants across the entire rack & clears Tier 1 sticky-note!
	var clr_all: Dictionary = sim.clear_rack_all(rk, -1)
	var sum_final: Dictionary = sim.get_rack_crop_summary(rk, -1)
	_assert(bool(clr_all["ok"]) and int(clr_all["cleared_count"]) == 9 and int(sum_final["occupied"]) == 0, "clear_rack_all wiped remaining 9 plants across rack in 1 call", failures)
	_assert((sim.racks[rk]["tier_notes"] as Dictionary).is_empty(), "Clearing rack empty wiped all tier_notes cleanly", failures)

	# 3. Multi-Harvest Red Robin Dwarf Tomato (4 successive flushes in DWC + DWC sticky-note metadata!)
	var sim_tom = HydroSimScript.new()
	sim_tom.sync_mars_clock(1, 540.0, 1477.0, 3.3, false)
	var dwc_id: String = sim_tom.add_dwc_bucket("dwc_20l", Vector3.ZERO, 0.0)
	var dwc_res := String(sim_tom.dwc_units[dwc_id]["reservoir_id"])
	var dwc_ch := String(sim_tom.dwc_units[dwc_id]["channel_id"])
	sim_tom.fill_reservoir_utility(dwc_res, 14.0)
	sim_tom.set_pump_on(dwc_res, true)
	sim_tom.dose_reservoir_from_jug(dwc_res, "part_a", 220.0)
	sim_tom.step_hour(0.5)
	sim_tom.dose_reservoir_from_jug(dwc_res, "part_b", 220.0)
	sim_tom.dose_reservoir_from_jug(dwc_res, "ph_down", 6.0)
	sim_tom.install_peristaltic(dwc_res, true)
	sim_tom.clear_dosing_rules(dwc_res)
	sim_tom.add_dosing_rule(dwc_res, "ec", "<", 1.75, "part_a", 20.0, 20.0, 0.0, true)
	sim_tom.add_dosing_rule(dwc_res, "ec", "<", 1.75, "part_b", 20.0, 20.0, 6.0, true)
	sim_tom.add_dosing_rule(dwc_res, "ph", ">", 6.10, "ph_down", 2.0, 15.0, 0.0, true)
	sim_tom.add_dosing_rule(dwc_res, "ph", "<", 5.55, "ph_up", 2.0, 15.0, 0.0, true)
	sim_tom.set_peristaltic_enabled(dwc_res, true)
	sim_tom.seed_dwc_site(dwc_id, 0, "tomato")

	var dwc_u: Dictionary = sim_tom.dwc_units[dwc_id]
	_assert(int(dwc_u["started_sol"]) == 1 and String(dwc_u["started_date"]) == "Dec 17" and String(dwc_u["crop_key"]) == "tomato", "DWC unit recorded started_sol, started_date & crop_key on planting", failures)

	var step_days_tom := func(n_days: int) -> void:
		for _d in range(n_days):
			for _h in range(24):
				sim_tom.step_hour(1.0)
			sim_tom.refill_all_jugs()
			sim_tom.calibrate_inline_probes(dwc_res)
			var w := float(sim_tom.reservoirs[dwc_res]["water_l"])
			if w < 13.0:
				sim_tom.fill_reservoir_utility(dwc_res, 14.0 - w)

	# Grow 56 days -> Flush 1 ripe red cherry tomatoes!
	step_days_tom.call(56)
	var tom_pid := String(sim_tom.channels[dwc_ch]["site_plants"][0])
	var tom_p: Dictionary = sim_tom.plants[tom_pid]
	_assert(bool(tom_p["alive"]) and String(tom_p["stage"]) == "harvestable" and float(tom_p["fruit_fresh_g"]) >= 60.0, "Tomato reached ripe Flush 1 (%.0f g)" % float(tom_p["fruit_fresh_g"]), failures)

	var h1_tom: Dictionary = sim_tom.harvest_site(dwc_ch, 0)
	_assert(bool(h1_tom["ok"]) and bool(h1_tom["kept_alive"]) and int(h1_tom["harvest_count"]) == 1 and float(h1_tom["fresh_g"]) >= 60.0, "Flush 1 pick harvested %.0f g and kept tomato bush alive" % float(h1_tom["fresh_g"]), failures)
	_assert(String(sim_tom.channels[dwc_ch]["site_plants"][0]) == tom_pid and bool(tom_p["alive"]) and String(tom_p["stage"]) == "flowering" and float(tom_p["fruit_fresh_g"]) == 0.0, "After Flush 1 pick, bush stayed planted in flowering stage with 0 g fruit", failures)
	_assert(bool(sim_tom.protocols[3]["complete"]), "TIST-SOP-201 still completed cleanly on Flush 1", failures)

	# Step 1 day -> verify age_days does NOT snap tomato straight back to harvestable with 0g fruit!
	step_days_tom.call(1)
	_assert(String(tom_p["stage"]) == "flowering", "1 day after Flush 1 pick, bush stays flowering (not snapped back to harvestable)", failures)

	# Advance 14 more days -> Flush 2 regrows ripe cherry tomatoes!
	step_days_tom.call(14)
	_assert(bool(tom_p["alive"]) and String(tom_p["stage"]) == "harvestable" and float(tom_p["fruit_fresh_g"]) >= 60.0, "Flush 2 regrew ripe red cherry tomatoes within ~14 sols (%.0f g, stage=%s)" % [float(tom_p["fruit_fresh_g"]), String(tom_p["stage"])], failures)
	var h2_tom: Dictionary = sim_tom.harvest_dwc_unit(dwc_id)
	_assert(bool(h2_tom["ok"]) and int(h2_tom["harvested_count"]) == 1 and int(tom_p["harvest_count"]) == 2 and String(tom_p["stage"]) == "flowering", "Flush 2 picked %.0f g via harvest_dwc_unit (harvest_count=2, still flowering)" % float(h2_tom["total_fresh_g"]), failures)

	# Advance through Flush 3 and Flush 4 -> Flush 4 marks bush senescent!
	step_days_tom.call(15)
	var h3_tom: Dictionary = sim_tom.harvest_site(dwc_ch, 0)
	_assert(bool(h3_tom["ok"]) and int(tom_p["harvest_count"]) == 3 and String(tom_p["stage"]) == "flowering", "Flush 3 picked %.0f g (harvest_count=3)" % float(h3_tom["fresh_g"]), failures)
	step_days_tom.call(15)
	var h4_tom: Dictionary = sim_tom.harvest_site(dwc_ch, 0)
	_assert(bool(h4_tom["ok"]) and int(tom_p["harvest_count"]) == HydroSimScript.TOMATO_MAX_FLUSHES and String(tom_p["stage"]) == "senescent", "Flush 4 picked %.0f g and marked bush senescent (harvest_count=%d)" % [float(h4_tom["fresh_g"]), int(tom_p["harvest_count"])], failures)
	_assert(float(tom_p["total_harvested_g"]) > 260.0, "4-flush Red Robin bush delivered %.0f g cumulative cherry tomatoes" % float(tom_p["total_harvested_g"]), failures)

	# Clear spent bush via clear_dwc_unit -> removes bush & clears DWC sticky-note metadata!
	var clr_dwc: Dictionary = sim_tom.clear_dwc_unit(dwc_id)
	_assert(bool(clr_dwc["ok"]) and String(sim_tom.channels[dwc_ch]["site_plants"][0]) == "" and int(dwc_u["started_sol"]) == 0 and String(dwc_u["started_date"]) == "", "clear_dwc_unit removed spent bush and cleared DWC sticky-note metadata", failures)


func _test_earth_showcase_mix_countdown_and_mars_cost(failures: Array[String]) -> void:
	print("[Test 33] Earth TIST 5-station showcase, mixing countdown tau & live Mars Operating Cost calculator...")
	var sim = HydroSimScript.new()
	var ids: Dictionary = sim.seed_earth_tutorial_showcase()

	# Station 1: Lifecycle 2-tier NFT (no 4-head doser here; 0 used plugs at start -> harvesting Tier 1 yields exact 14)
	var life_r: Dictionary = sim.reservoirs[ids["lifecycle_res_id"]]
	_assert(not bool(life_r["peristaltic_installed"]), "Station 1 lifecycle rack has NO 4-head doser (moved to Station 4)", failures)
	_assert(sim.sterile_rockwool_plugs == 90 and sim.used_rockwool_plugs == 0, "Earth showcase starts with 90 sterile and 0 used plugs", failures)
	var harv_t1: Dictionary = sim.harvest_rack_mature(ids["lifecycle_rack_id"], 1)
	_assert(bool(harv_t1["ok"]) and int(harv_t1["harvested_count"]) == 14 and sim.used_rockwool_plugs == 14, "Harvesting Station 1 Tier 1 generates exact 14 used plugs for Autoclave", failures)

	# Station 2: Gypsum precipitation on back-to-back +50 mL A + 50 mL B, then real mix_tau countdown via get_mix_wait_remaining_min!
	var mix_res := String(ids["mix_res_id"])
	_assert(float(sim.reservoirs[mix_res]["water_l"]) == 0.0 and not bool(sim.reservoirs[mix_res]["pump_on"]), "Station 2 mix rack starts dry with pump OFF", failures)
	_assert(sim.count_rooted_bath_plugs(ids["starter_tray_id"]) == 14, "Station 2 starter tray holds 14 ready-to-transplant lettuce seedlings", failures)
	sim.fill_reservoir_utility(mix_res, 15.0)
	sim.set_pump_on(mix_res, true)
	sim.dose_reservoir_from_jug(mix_res, "part_a", 50.0)
	sim.dose_reservoir_from_jug(mix_res, "part_b", 50.0)
	_assert(float(sim.reservoirs[mix_res]["precipitate_g"]) > 0.05 and float(sim.reservoirs[mix_res]["turbidity"]) > 0.15, "Back-to-back +50 mL A + 50 mL B produces visible gypsum precipitate & turbidity (ppt=%.2fg, turb=%.2f)" % [float(sim.reservoirs[mix_res]["precipitate_g"]), float(sim.reservoirs[mix_res]["turbidity"])], failures)

	sim.dump_reservoir(mix_res)
	sim.fill_reservoir_utility(mix_res, 15.0)
	sim.set_pump_on(mix_res, true)
	sim.dose_reservoir_from_jug(mix_res, "part_a", 50.0)
	var wait_min: float = sim.get_mix_wait_remaining_min(mix_res)
	_assert(wait_min > 3.5 and wait_min < 6.0, "get_mix_wait_remaining_min reports realistic ~4.6 min countdown after +50 mL Part A (got %.2f min)" % wait_min, failures)
	sim.step_hour(5.0 / 60.0) # advance 5 in-game minutes
	var wait_after: float = sim.get_mix_wait_remaining_min(mix_res)
	_assert(wait_after == 0.0 and float(sim.reservoirs[mix_res]["unmixed_a_ml"]) < 2.0, "After 5 in-game min circulation, mix countdown reaches 0.0 min (unmixed=%.2f mL)" % float(sim.reservoirs[mix_res]["unmixed_a_ml"]), failures)
	sim.dose_reservoir_from_jug(mix_res, "part_b", 50.0)
	_assert(float(sim.reservoirs[mix_res]["precipitate_g"]) == 0.0 and float(sim.reservoirs[mix_res]["turbidity"]) == 0.0, "Adding Part B after countdown reaches 0.0 min gives zero gypsum precipitate & crystal clear solution", failures)

	# Station 3: Sick lettuce rack pH ~7.25 + drifted handheld probe (-0.85 -> reads ~6.40)
	var diag_r: Dictionary = sim.reservoirs[ids["diag_res_id"]]
	_assert(absf(float(diag_r["ph"]) - 7.25) < 0.08 and absf(sim.get_handheld_measured_ph(float(diag_r["ph"])) - 6.40) < 0.10, "Station 3 diagnostic rack has true pH ~7.25 while drifted probe reads ~6.40", failures)

	# Station 4: Controlled Science-Fair Experiment (12.0 L air-gap control vs 17.8 L submerged test, identical EC/pH!) + unarmed 4-head doser
	var ctrl_r: Dictionary = sim.reservoirs[ids["sci_control_res_id"]]
	var test_r: Dictionary = sim.reservoirs[ids["sci_test_res_id"]]
	var ctrl_ch := String(sim.dwc_units[ids["sci_control_dwc_id"]]["channel_id"])
	var test_ch := String(sim.dwc_units[ids["sci_test_dwc_id"]]["channel_id"])
	var ctrl_p: Dictionary = sim.plants[String(sim.channels[ctrl_ch]["site_plants"][0])]
	var test_p: Dictionary = sim.plants[String(sim.channels[test_ch]["site_plants"][0])]
	_assert(absf(float(ctrl_r["water_l"]) - 12.0) < 0.05 and absf(float(test_r["water_l"]) - 17.8) < 0.05, "Station 4 Control (12.0 L) vs Test (17.8 L) waterlines staged cleanly", failures)
	_assert(absf(float(ctrl_r["ec_ds_m"]) - float(test_r["ec_ds_m"])) < 0.03 and absf(float(ctrl_r["ph"]) - float(test_r["ph"])) < 0.05, "Station 4 Control & Test have identical EC (%.2f vs %.2f) and pH (%.2f vs %.2f) — true single-variable experiment" % [float(ctrl_r["ec_ds_m"]), float(test_r["ec_ds_m"]), float(ctrl_r["ph"]), float(test_r["ph"])], failures)
	_assert(float(ctrl_p["tuber_rot"]) == 0.0 and float(test_p["tuber_rot"]) > 0.20, "Station 4 Control is rot-free while overfilled Test shows early lenticel/rot symptoms", failures)
	var doser_r: Dictionary = sim.reservoirs[ids["sci_doser_res_id"]]
	_assert(bool(doser_r["peristaltic_installed"]) and not bool(doser_r["peristaltic_enabled"]), "Station 4 4-head doser starts installed & UNARMED for player commissioning", failures)

	# Station 5: Live Mars Operating Cost Demo Bay (2 NFT racks + 2 Tomatoes + 2 Potatoes)
	var econ_res_ids: Array = ids["econ_res_ids"]
	var econ_light_ids: Array = ids["econ_light_ids"]
	_assert((ids["econ_rack_ids"] as Array).size() == 2 and (ids["econ_dwc_ids"] as Array).size() == 4 and econ_res_ids.size() == 6 and econ_light_ids.size() == 7, "Station 5 Demo Bay has 2 NFT racks, 4 DWCs (2 tomato + 2 potato), 6 reservoirs & 7 LEDs", failures)

	var cost0: Dictionary = sim.compute_stations_mars_operating_cost(econ_res_ids, econ_light_ids)
	_assert(int(cost0["active_leds"]) == 7 and int(cost0["active_pumps"]) == 6 and int(cost0["active_dosers"]) == 1, "Mars cost meter counts exact active hardware (leds=%d, pumps=%d, dosers=%d)" % [int(cost0["active_leds"]), int(cost0["active_pumps"]), int(cost0["active_dosers"])], failures)
	_assert(float(cost0["total_w"]) > 500.0 and float(cost0["kwh_per_sol"]) > 8.0 and float(cost0["power_usd_per_sol"]) > 1000.0, "Mars power cost reflects $145.46/kWh outpost baseline (%.0fW, %.2f kWh/sol, $%.0f/sol)" % [float(cost0["total_w"]), float(cost0["kwh_per_sol"]), float(cost0["power_usd_per_sol"])], failures)
	_assert(float(cost0["water_fill_l"]) > 95.0 and float(cost0["water_fill_usd"]) > 20000.0 and float(cost0["water_l_per_sol"]) > 0.5, "Mars water cost reflects $212.11/L ISRU baseline (fill=%.1f L = $%.0f, transp=%.2f L/sol)" % [float(cost0["water_fill_l"]), float(cost0["water_fill_usd"]), float(cost0["water_l_per_sol"])], failures)
	_assert(absf(float(cost0["total_usd_per_month"]) - float(cost0["total_usd_per_sol"]) * 30.0) < 0.05, "Monthly Mars cost equals 30 x daily total ($%.0f/sol -> $%.0f/mo)" % [float(cost0["total_usd_per_sol"]), float(cost0["total_usd_per_month"])], failures)

	# Live reactivity: toggling 1 LED OFF, 1 pump OFF, and draining 10 L water immediately lowers Mars cost!
	var l0: Dictionary = sim.lights[String(econ_light_ids[0])]
	sim.set_light_params(String(econ_light_ids[0]), false, float(l0["height_above_tray_m"]), float(l0["dimmer_pct"]), float(l0["photoperiod_h"]))
	sim.set_pump_on(String(econ_res_ids[0]), false)
	sim.drain_reservoir_water(String(econ_res_ids[0]), 10.0)
	var cost1: Dictionary = sim.compute_stations_mars_operating_cost(econ_res_ids, econ_light_ids)
	_assert(int(cost1["active_leds"]) == 6 and int(cost1["active_pumps"]) == 5 and float(cost1["total_w"]) < float(cost0["total_w"]) - 100.0, "Toggling LED & pump OFF immediately drops live Mars wattage (%.0fW -> %.0fW)" % [float(cost0["total_w"]), float(cost1["total_w"])], failures)
	_assert(float(cost1["total_usd_per_sol"]) < float(cost0["total_usd_per_sol"]) - 200.0 and float(cost1["water_fill_usd"]) < float(cost0["water_fill_usd"]) - 2000.0, "Live Mars operating & fill costs drop immediately when hardware/water is reduced", failures)


func _test_1tier_545_layout_and_eco_pump(failures: Array[String]) -> void:
	print("[Test 34] 1-Tier NFT Bench 5-4-5 (14-site) layout & low-power 20L Eco Sump (1.8 L/min · 9 W)...")
	var sim1 = HydroSimScript.new()
	var rk1: String = sim1.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res1: String = sim1.add_reservoir("sump_20l", rk1, Vector3.ZERO)
	var chs1: Array[String] = sim1.add_tier_channels(rk1, 0, res1)
	sim1.add_light(rk1, 0, 220.0, 2)
	sim1.fill_reservoir_utility(res1, 18.0)
	sim1.set_pump_on(res1, true)
	sim1.step_hour(1.0)

	var sim2 = HydroSimScript.new()
	var rk2: String = sim2.add_rack("rack_2tier", Vector3.ZERO, 0.0)
	var res2: String = sim2.add_reservoir("sump_30l", rk2, Vector3.ZERO)
	sim2.add_tier_channels(rk2, 0, res2)
	sim2.add_tier_channels(rk2, 1, res2)
	sim2.add_light(rk2, 0, 220.0, 2)
	sim2.add_light(rk2, 1, 220.0, 2)
	sim2.fill_reservoir_utility(res2, 28.0)
	sim2.set_pump_on(res2, true)
	sim2.step_hour(1.0)

	# 1. Exact 5-4-5 (14 sites) hex layout & 1.50 m width on rack_1tier
	var counts1: Array[int] = []
	var total_sites1 := 0
	for cid in chs1:
		var c: int = int(sim1.channels[cid]["site_count"])
		counts1.append(c)
		total_sites1 += c
	_assert(absf(float(sim1.racks[rk1]["width_m"]) - 1.50) < 0.001, "rack_1tier width_m is 1.50 m matching rack_2tier", failures)
	_assert(counts1 == [5, 4, 5] and total_sites1 == 14, "rack_1tier creates exact 5-4-5 (14 sites) layout (got %s = %d)" % [str(counts1), total_sites1], failures)

	# 2. Weaker, lower-power pump on sump_20l vs sump_30l
	var r1: Dictionary = sim1.reservoirs[res1]
	var r2: Dictionary = sim2.reservoirs[res2]
	_assert(float(r1["pump_watts"]) < float(r2["pump_watts"]) and absf(float(r1["pump_watts"]) - 9.0) < 0.01, "sump_20l pump draw (%.1f W) is strictly lower than sump_30l (%.1f W)" % [float(r1["pump_watts"]), float(r2["pump_watts"])], failures)
	_assert(float(r1["pump_flow_lpm"]) < float(r2["pump_flow_lpm"]) and absf(float(r1["pump_flow_lpm"]) - 1.8) < 0.01, "sump_20l flow rate (%.2f L/min) is strictly lower than sump_30l (%.2f L/min)" % [float(r1["pump_flow_lpm"]), float(r2["pump_flow_lpm"])], failures)

	# 3. Healthy laminar flow across all 3 channels (>= 0.50 L/min/ch, NO "Weak trickle")
	var all_healthy := true
	var min_flow := 999.0
	for cid in chs1:
		var ch: Dictionary = sim1.channels[cid]
		var fl := float(ch["flow_lpm"])
		min_flow = minf(min_flow, fl)
		var film_txt: String = sim1.describe_root_film_visual(ch)
		if fl < 0.50 or film_txt.find("Weak trickle") >= 0 or film_txt.find("Active flowing film") < 0:
			all_healthy = false
	_assert(all_healthy and absf(min_flow - 0.60) < 0.03, "rack_1tier + sump_20l delivers healthy %.2f L/min/ch Active flowing film (NO Weak trickle)" % min_flow, failures)

	# 4. Strictly lower electrical power draw (full 1-tier vs 2-tier AND pump-only savings vs 30L sump)
	var p1_w: float = sim1.current_power_w
	var p2_w: float = sim2.current_power_w
	_assert(p1_w < p2_w - 150.0, "Running 1-tier bench draws strictly less power than 2-tier rack (%.1f W vs %.1f W)" % [p1_w, p2_w], failures)

	# Compare equal single-tier LED load: sump_20l (9 W) vs sump_30l (18 W)
	var sim1_big = HydroSimScript.new()
	var rk1b: String = sim1_big.add_rack("rack_1tier", Vector3.ZERO, 0.0)
	var res1b: String = sim1_big.add_reservoir("sump_30l", rk1b, Vector3.ZERO)
	sim1_big.add_tier_channels(rk1b, 0, res1b)
	sim1_big.add_light(rk1b, 0, 220.0, 2)
	sim1_big.fill_reservoir_utility(res1b, 18.0)
	sim1_big.set_pump_on(res1b, true)
	sim1_big.step_hour(1.0)
	var p1_big_w: float = sim1_big.current_power_w
	_assert(p1_w < p1_big_w - 8.5, "20L Eco Sump saves exact 9 W continuous pump power vs 30L Bench Sump (%.1f W vs %.1f W)" % [p1_w, p1_big_w], failures)
	_assert(sim1.total_energy_kwh < sim1_big.total_energy_kwh, "1-tier eco sump records strictly lower cumulative kWh than 30L sump (%.4f vs %.4f kWh)" % [sim1.total_energy_kwh, sim1_big.total_energy_kwh], failures)


func _count_mesh_tris(m: Mesh) -> int:
	if m == null:
		return 0
	var total := 0
	for si in range(m.get_surface_count()):
		var arrays := m.surface_get_arrays(si)
		var idxs: Variant = arrays[Mesh.ARRAY_INDEX]
		if idxs is PackedInt32Array and (idxs as PackedInt32Array).size() > 0:
			total += (idxs as PackedInt32Array).size() / 3
		else:
			var verts: Variant = arrays[Mesh.ARRAY_VERTEX]
			if verts is PackedVector3Array:
				total += (verts as PackedVector3Array).size() / 3
	return total


func _count_visible_rig_tris(rig: Dictionary) -> int:
	var n_tris := 0
	for k in ["hook_mi", "testa_mi", "stem_mi", "coty_l", "coty_r", "plumule_mi", "true_mi"]:
		var mi := rig.get(k, null) as MeshInstance3D
		if mi != null and mi.is_visible_in_tree():
			n_tris += _count_mesh_tris(mi.mesh)
	return n_tris


func _test_hero_sprout_variance_first_mars_milestone_and_b03_b04_suite(failures: Array[String]) -> void:
	print("[Test 35] Hero-pass dry-seed germination variance, FIRST_MARS_SPROUT milestone, save round-trip & B-03+B-04 Suite...")

	# 1. Per-slot biological variance & definite ONE earliest Hero sprout (>= 4h ahead of #2!)
	var sim = HydroSimScript.new()
	var bid: String = sim.add_germination_bath(Vector3(4.5, -2.68, -3.0), 0.0, "floor", "", -1, 2.8)
	sim.set_bath_aerator(true, bid)
	sim.set_bath_light(true, bid)
	var sown: int = sim.sow_bath_count(15, bid, "lettuce")
	_assert(sown == 15, "Sowed 15 dry lettuce seeds into Mars germination tray", failures)

	var offsets: Array[float] = []
	var yaws := {}
	var h_min := 999.0
	var h_max := 0.0
	var t_min := 999.0
	var t_max := 0.0
	var hero_slot_idx := -1
	var earliest_off := 999.0
	for s: Dictionary in sim.germination_baths[bid]["slots"]:
		var off := float(s["germ_offset_h"])
		offsets.append(off)
		if off < earliest_off:
			earliest_off = off
			hero_slot_idx = int(s["idx"])
		yaws[int(round(float(s["yaw_rad"]) * 100.0))] = true
		h_min = minf(h_min, float(s["height_scale"]))
		h_max = maxf(h_max, float(s["height_scale"]))
		t_min = minf(t_min, float(s["tilt_deg"]))
		t_max = maxf(t_max, float(s["tilt_deg"]))
	offsets.sort()
	var lead_gap_h := offsets[1] - offsets[0]
	var tail_span_h := offsets[offsets.size() - 1] - offsets[1]
	_assert(lead_gap_h >= 4.0, "Definite single earliest Hero sprout leads #2 runner-up by %.2f h (>= 4.0h)" % lead_gap_h, failures)
	_assert(tail_span_h >= 12.0, "Remaining siblings stagger organically across %.2f h (>= 12.0h)" % tail_span_h, failures)
	_assert(yaws.size() >= 10 and h_min >= 0.87 and h_max <= 1.15 and t_min >= 1.9 and t_max <= 8.1, "Per-slot yaw/height/tilt variance populated organically (yaws=%d, h=%.2f..%.2f, tilt=%.1f..%.1f deg)" % [yaws.size(), h_min, h_max, t_min, t_max], failures)

	# 2. FIRST_MARS_SPROUT milestone signal + bunk-skip interrupt stopping right on historic emergence!
	var signal_events: Array[Dictionary] = []
	sim.first_mars_sprout.connect(func(ev: Dictionary): signal_events.append(ev))
	var skip_res: Dictionary = sim.bunk_skip(48.0)
	_assert(bool(skip_res["interrupted"]) and String(skip_res["reason"]).find("First terrestrial plant ever germinated on Mars") >= 0, "bunk_skip interrupted right on FIRST_MARS_SPROUT milestone ('%s')" % String(skip_res["reason"]), failures)
	_assert(sim.first_mars_sprout_logged and sim.first_mars_sprout_unit_id == bid and sim.first_mars_sprout_slot_idx == hero_slot_idx and sim.first_mars_sprout_crop == "lettuce" and sim.first_mars_sprout_sol >= 1 and sim.first_mars_sprout_hour > 10.0, "FIRST_MARS_SPROUT logged exact Hero slot #%d at Sol %d (%.1fh)" % [sim.first_mars_sprout_slot_idx, sim.first_mars_sprout_sol, sim.first_mars_sprout_hour], failures)
	_assert(signal_events.size() == 1 and String(signal_events[0].get("code", "")) == "FIRST_MARS_SPROUT", "first_mars_sprout signal fired exactly once", failures)
	var sp_now: int = int(sim.count_bath_stages(bid)["sprouting"])
	_assert(sp_now == 1, "At exact FIRST_MARS_SPROUT interrupt moment, ONLY the ONE Hero sprout has visibly emerged (sprouting=%d, dormant=%d)" % [sp_now, int(sim.count_bath_stages(bid)["dormant"])], failures)

	# 3. Earth-mode suppression: Earth Training Bay NEVER triggers FIRST_MARS_SPROUT
	var sim_earth = HydroSimScript.new()
	sim_earth.earth_mode = true
	var ebid: String = sim_earth.add_germination_bath(Vector3.ZERO, 0.0, "floor", "", -1, 2.8)
	sim_earth.set_bath_aerator(true, ebid)
	sim_earth.set_bath_light(true, ebid)
	sim_earth.sow_bath_count(15, ebid, "lettuce")
	var earth_skip: Dictionary = sim_earth.bunk_skip(48.0)
	_assert(not sim_earth.first_mars_sprout_logged and not bool(earth_skip["interrupted"]), "Earth mode cleanly suppresses FIRST_MARS_SPROUT milestone & bunk-skip interrupt", failures)

	# 4. Lossless JSON serialize_state / deserialize_state round-trip preserves variance & milestone fields
	var json_str := JSON.stringify(sim.serialize_state())
	var parsed: Dictionary = JSON.parse_string(json_str)
	var sim_rt = HydroSimScript.new()
	_assert(sim_rt.deserialize_state(parsed), "deserialize_state restored JSON round-trip cleanly", failures)
	_assert(sim_rt.first_mars_sprout_logged == sim.first_mars_sprout_logged and sim_rt.first_mars_sprout_slot_idx == sim.first_mars_sprout_slot_idx and absf(sim_rt.first_mars_sprout_hour - sim.first_mars_sprout_hour) < 0.001 and sim_rt.first_mars_sprout_crop == "lettuce", "Round-trip preserved all first_mars_sprout_* milestone fields", failures)
	var orig_s0: Dictionary = sim.germination_baths[bid]["slots"][hero_slot_idx]
	var rt_s0: Dictionary = sim_rt.germination_baths[bid]["slots"][hero_slot_idx]
	_assert(absf(float(rt_s0["germ_offset_h"]) - float(orig_s0["germ_offset_h"])) < 0.001 and int(rt_s0["visual_seed"]) == int(orig_s0["visual_seed"]) and absf(float(rt_s0["yaw_rad"]) - float(orig_s0["yaw_rad"])) < 0.001 and absf(float(rt_s0["tilt_deg"]) - float(orig_s0["tilt_deg"])) < 0.001 and absf(float(rt_s0["leaf_spread"]) - float(orig_s0["leaf_spread"])) < 0.001, "Round-trip preserved exact per-slot biological germination variance fields", failures)

	# 5. Expanded H2 B-03+B-04 Executive Suite bounds (x in 1.5..9.5 valid including removed x=5.575 wall, both doors blocked!)
	var mgr = HydroLabManagerScript.new()
	root.add_child(mgr)
	if mgr.sim == null:
		mgr._ready()
	for test_x: float in [1.8, 3.8, 5.575, 7.2, 9.5]:
		var chk: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(test_x, mgr.FLOOR_Y, -3.10), 0.75, 0.38)
		_assert(bool(chk["ok"]), "Expanded B-03+B-04 Executive Suite allows 1.50x0.76m rack at x=%.3f ('%s')" % [test_x, String(chk["reason"])], failures)
	var blk_w: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(2.79, mgr.FLOOR_Y, -1.55), 0.25, 0.20)
	var blk_e: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(8.36, mgr.FLOOR_Y, -1.55), 0.25, 0.20)
	_assert(not bool(blk_w["ok"]) and not bool(blk_e["ok"]), "Both B-03 West (2.79) and B-04 East (8.36) doorways block placement cleanly", failures)

	# 5B. Flush cleanroom wall & corner-tuck placement across all Executive Suite edges (NW, NE, SE + East/North/South walls)
	var tuck_nw: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.50, mgr.FLOOR_Y, -1.26), 0.23, 0.18)
	var tuck_ne: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.65, mgr.FLOOR_Y, -1.26), 0.23, 0.18)
	var tuck_se: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.65, mgr.FLOOR_Y, -4.80), 0.23, 0.18)
	var flush_e: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.65, mgr.FLOOR_Y, -3.10), 0.23, 0.18)
	var flush_n: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(5.50, mgr.FLOOR_Y, -1.22), 0.23, 0.18)
	var flush_s: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(5.50, mgr.FLOOR_Y, -4.84), 0.23, 0.18)
	_assert(bool(tuck_nw["ok"]) and bool(tuck_ne["ok"]) and bool(tuck_se["ok"]), "Germination tray tucks cleanly into NW (0.50,-1.26), NE (10.65,-1.26) & SE (10.65,-4.80) corners", failures)
	_assert(bool(flush_e["ok"]) and bool(flush_n["ok"]) and bool(flush_s["ok"]), "Germination tray places flush along East (10.65), North (-1.22) & South (-4.84) cleanroom walls", failures)

	# Actual wall clipping, corner-cove clipping & fixed station overlaps remain strictly blocked with clear reasons
	var clip_w: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.40, mgr.FLOOR_Y, -1.50), 0.23, 0.18)
	var clip_n: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(5.50, mgr.FLOOR_Y, -1.15), 0.23, 0.18)
	var clip_e: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(10.75, mgr.FLOOR_Y, -3.10), 0.23, 0.18)
	var clip_s: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(5.50, mgr.FLOOR_Y, -4.90), 0.23, 0.18)
	var clip_nw_cove: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.45, mgr.FLOOR_Y, -1.21), 0.23, 0.18)
	var blk_bench: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.60, mgr.FLOOR_Y, -3.05), 0.23, 0.18)
	var blk_auto: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(0.72, mgr.FLOOR_Y, -4.78), 0.23, 0.18)
	var blk_sink: Dictionary = mgr._floor_pos_clear_for_footprint(Vector3(1.78, mgr.FLOOR_Y, -4.78), 0.23, 0.18)
	_assert(not bool(clip_w["ok"]) and not bool(clip_n["ok"]) and not bool(clip_e["ok"]) and not bool(clip_s["ok"]), "Actual West/North/East/South cleanroom wall clips stay blocked", failures)
	_assert(not bool(clip_nw_cove["ok"]) and String(clip_nw_cove["reason"]).find("NW wall corner") >= 0, "Actual NW corner-cove clip blocked with explicit reason ('%s')" % String(clip_nw_cove["reason"]), failures)
	_assert(not bool(blk_bench["ok"]) and not bool(blk_auto["ok"]) and not bool(blk_sink["ok"]), "Prep Bench, Steam Autoclave & Lab Utility Sink footprints stay protected", failures)

	# 6. Hero-Pass Botanical Sprout active triangle budget <= 160 tris across all stages & species
	var fac = HydroMeshFactoryScript.new()
	var test_root := Node3D.new()
	root.add_child(test_root)
	var rig: Dictionary = fac.build_hero_sprout_rig(test_root)
	var max_tris := 0
	for spec_case in [
		{"crop_key": "lettuce", "state": "sprouting", "germ_progress": 0.16},
		{"crop_key": "lettuce", "state": "sprouting", "germ_progress": 0.48},
		{"crop_key": "lettuce", "state": "rooted", "germ_progress": 1.0},
		{"crop_key": "tomato", "state": "sprouting", "germ_progress": 0.16},
		{"crop_key": "tomato", "state": "rooted", "germ_progress": 1.0},
		{"crop_key": "potato", "state": "rooted", "germ_progress": 1.0},
	]:
		fac.update_hero_sprout_rig(rig, spec_case)
		var tc := _count_visible_rig_tris(rig)
		max_tris = maxi(max_tris, tc)
	_assert(max_tris > 40 and max_tris <= 160, "Hero-pass botanical sprouts stay within <= 160 tri/sprout 144 Hz budget (max=%d tris)" % max_tris, failures)

	# 7. Zero-Hitch Mini-DWC Placement: shared primitive mesh cache, lazy empty slots, & O(1) incremental mount
	fac.prewarm_caches()
	var bath_a: Dictionary = fac.build_germination_bath_visual(test_root, {"id": "cache_a", "mount_kind": "floor"}, Callable(), Callable())
	var bath_b: Dictionary = fac.build_germination_bath_visual(test_root, {"id": "cache_b", "mount_kind": "floor"}, Callable(), Callable())
	var uniq_a: Dictionary = {}
	var uniq_both: Dictionary = {}
	var shdw_a := 0
	var stk_a: Array[Node] = [bath_a["root"] as Node]
	while not stk_a.is_empty():
		var ca: Node = stk_a.pop_back()
		if ca is MeshInstance3D:
			var mia := ca as MeshInstance3D
			if mia.mesh != null:
				uniq_a[mia.mesh.get_instance_id()] = true
				uniq_both[mia.mesh.get_instance_id()] = true
			if mia.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				shdw_a += 1
		for ch_a in ca.get_children():
			stk_a.append(ch_a)
	var stk_b: Array[Node] = [bath_b["root"] as Node]
	while not stk_b.is_empty():
		var cb: Node = stk_b.pop_back()
		if cb is MeshInstance3D and (cb as MeshInstance3D).mesh != null:
			uniq_both[(cb as MeshInstance3D).mesh.get_instance_id()] = true
		for ch_b in cb.get_children():
			stk_b.append(ch_b)
	_assert(uniq_a.size() > 0 and uniq_both.size() == uniq_a.size() and shdw_a <= 24,
		"Two Mini-DWC trays share 100%% of cached primitive meshes (uniq=%d, shadow_meshes=%d <= 24)" % [uniq_both.size(), shdw_a], failures)
	var slot0: Dictionary = (bath_a["slots"] as Array)[0]
	_assert(slot0["plug"] == null and (slot0["sprout_rig"] as Dictionary).is_empty(),
		"Empty Mini-DWC cells defer plug/sprout_rig allocation until sown", failures)
	fac.ensure_bath_slot_visuals(slot0, "rooted")
	_assert(slot0["plug"] != null and not (slot0["sprout_rig"] as Dictionary).is_empty() and slot0["roots"] != null,
		"ensure_bath_slot_visuals() lazily materializes plug, HeroSprout rig & roots cleanly on demand", failures)

	# Verify O(1) incremental Mini-DWC placement in HydroLabManager preserves existing hardware nodes!
	var existing_bath_id := ""
	for bk: String in mgr._bath_visuals:
		existing_bath_id = bk
		break
	var prev_bath_root_id: int = (mgr._bath_visuals[existing_bath_id]["root"] as Node).get_instance_id() if existing_bath_id != "" else 0
	mgr.start_build_tool(7)
	mgr._ghost_valid = true
	mgr._ghost_world_pos = Vector3(3.1, mgr.FLOOR_Y, -2.9)
	mgr._ghost_bath_yaw = 0.0
	mgr._ghost_bath_mount_kind = "floor"
	mgr._ghost_bath_parent_id = ""
	mgr._ghost_bath_tier_idx = 0
	var t_place0 := Time.get_ticks_usec()
	var placed_ok: bool = mgr.try_build_action()
	var place_ms := float(Time.get_ticks_usec() - t_place0) / 1000.0
	var after_bath_root_id: int = (mgr._bath_visuals[existing_bath_id]["root"] as Node).get_instance_id() if (existing_bath_id != "" and mgr._bath_visuals.has(existing_bath_id)) else 0
	_assert(placed_ok and (existing_bath_id == "" or after_bath_root_id == prev_bath_root_id) and place_ms < 25.0,
		"O(1) incremental Mini-DWC placement preserved existing hardware (no full-lab rebuild) in %.2f ms" % place_ms, failures)
	test_root.queue_free()
	mgr.queue_free()


func _test_phase2_crew_unlocks_basalt_compost_and_mars_weather(failures: Array[String]) -> void:
	print("[Test 36] Phase 2 Core Gameplay Loop: Cal TOU, Nadya 3-Tier (45-site), Ollie v2.0 Doser, Kwame+Mei+Tessa Basalt Wool, Keiko Compost Tea, Mars Dust/SPE Storms, Airlock Billing & Save/Load...")
	var sim = HydroSimScript.new()
	var eco = sim.economy

	# 1. Cal (H1 NOC) Daytime ROSA TOU Photoperiod Scheduling (-26.7% power rate, strictly gated!)
	var rk1: String = sim.add_rack("rack_1tier", Vector3(2.5, -2.68, -3.0), 0.0)
	var led1: String = sim.add_light(rk1, 0, 220.0, 2)
	var tou_blocked: Dictionary = sim.set_unit_tou_daytime(rk1, true)
	_assert(not bool(tou_blocked["ok"]), "set_unit_tou_daytime cleanly gated until Cal unlocks ROSA TOU", failures)
	_assert(bool(eco.execute_npc_action("cal", "get_rosa_tou_sheet")["ok"]) and eco.is_unlock_active("cal_tou_unlocked"), "Cal action unlocked cal_tou_unlocked", failures)
	var tou_ok: Dictionary = sim.set_unit_tou_daytime(rk1, true)
	_assert(bool(tou_ok["ok"]) and bool(sim.racks[rk1]["tou_daytime_only"]) and bool(sim.lights[led1]["tou_daytime_only"]), "Cal TOU enabled on rack & grow light (08:00-17:00 LMST)", failures)
	# Verify 100% of TOU LED power over 24h lands in Daytime ROSA bucket (zero night fission LED burn!)
	sim.world_sol = 1
	sim.world_minutes_in_sol = 0.0
	sim.mars_clock_linked = true
	var rosa_pre: float = eco.power_kwh_rosa
	var fiss_pre: float = eco.power_kwh_fission
	for _h in range(24):
		sim.step_hour(1.0)
	var rosa_delta: float = eco.power_kwh_rosa - rosa_pre
	var fiss_delta: float = eco.power_kwh_fission - fiss_pre
	_assert(rosa_delta > 1.0 and fiss_delta < 0.01, "TOU rack LED draws 100%% daytime ROSA kWh (rosa=%.2f, fission=%.2f)" % [rosa_delta, fiss_delta], failures)

	# 2. Nadya (H1 Shop) Craftable 3-Tier Fixed-Height Stacked LED NFT Rack (nft_3tier: 45 sites = 3x15, 1.35x LED W)
	var blocked_3t: Dictionary = sim.build_complete_nft_3tier_rack(Vector3(5.0, -2.68, -3.0), 0.0)
	_assert(not bool(blocked_3t["ok"]), "nft_3tier rack assembly cleanly gated until Nadya unlocks 3-tier brackets", failures)
	_assert(not bool(eco.buy_store_item("hw_rack_3tier")["ok"]), "Store hw_rack_3tier cleanly gated until Nadya unlock", failures)
	eco.adjust_goodwill("nadya", 30)
	_assert(bool(eco.execute_npc_action("nadya", "unlock_vertical_brackets")["ok"]) and eco.is_unlock_active("nadya_3tier_unlocked"), "Nadya unlocked nadya_3tier_unlocked", failures)
	var buy_3t: Dictionary = eco.buy_store_item("hw_rack_3tier")
	_assert(bool(buy_3t["ok"]), "Store hw_rack_3tier purchasable once Nadya unlocked ($%.0f)" % float(buy_3t["price"]), failures)
	var built_3t: Dictionary = sim.build_complete_nft_3tier_rack(Vector3(5.0, -2.68, -3.0), 0.0)
	_assert(bool(built_3t["ok"]) and int(built_3t["site_count"]) == 45, "nft_3tier assembled with exact 45 planting sites (3 tiers x 15 = %d)" % int(built_3t["site_count"]), failures)
	var rk3_id: String = String(built_3t["rack_id"])
	var res3_id: String = String(built_3t["reservoir_id"])
	var leds3: Array = built_3t["light_ids"]
	var total_3t_led_w := 0.0
	for lid3 in leds3:
		total_3t_led_w += float(sim.lights[lid3]["rated_watts"])
		sim.set_light_params(lid3, true, 0.55, 70.0, 16.0) # height stays fixed at 0.30 m!
	_assert(absf(total_3t_led_w - 594.0) < 1.0 and absf(float(sim.lights[leds3[0]]["height_above_tray_m"]) - 0.30) < 0.001, "nft_3tier fixed LEDs draw exact 1.35x 2-tier power (%.0f W vs 440 W) with locked 0.30 m height" % total_3t_led_w, failures)
	sim.fill_reservoir_utility(res3_id, 42.0)
	sim.set_pump_on(res3_id, true)
	sim.step_hour(0.25)
	var ch3_0: Dictionary = sim.channels[String((built_3t["channel_ids"] as Array)[0])]
	_assert(float(ch3_0["flow_lpm"]) >= 0.55, "nft_3tier 45L sump delivers healthy laminar flow across all 9 channels (%.2f L/min/ch)" % float(ch3_0["flow_lpm"]), failures)
	# Verify sculpted nft_3tier 3D rack mesh + fixed LED clips build cleanly!
	var fac = HydroMeshFactoryScript.new()
	var vis_root := Node3D.new()
	root.add_child(vis_root)
	var rk3_vis: Node3D = fac.build_rack_visual(vis_root, sim.racks[rk3_id], Callable(), Callable())
	var led3_vis: Dictionary = fac.build_led_bar_visual(vis_root, sim.lights[leds3[0]], 1.50, 2.14, Callable(), Callable())
	_assert(rk3_vis.get_node_or_null("NadyaCnc3TierBrackets") != null and (led3_vis["cables"] as Array).is_empty(), "HydroMeshFactory renders sculpted nft_3tier CNC brackets & rigid fixed LED mounts", failures)

	# 3. Ollie (H3 B-02) v2.0 Phase-Aware 4-Head Peristaltic Doser Firmware (zero gypsum + stage-adaptive EC/A:B!)
	var dwc_t: String = sim.add_dwc_bucket("dwc_20l", Vector3(8.0, -2.68, -3.0), 0.0)
	var res_t: String = String(sim.dwc_units[dwc_t]["reservoir_id"])
	var ch_t: String = String(sim.dwc_units[dwc_t]["channel_id"])
	sim.fill_reservoir_utility(res_t, 16.0)
	sim.set_pump_on(res_t, true)
	sim.install_peristaltic(res_t, true)
	_assert(not bool(sim.set_reservoir_doser_v2(res_t, true)["ok"]), "Doser v2.0 cleanly gated until Ollie unlocks firmware", failures)
	eco.adjust_goodwill("ollie", 15)
	_assert(bool(eco.execute_npc_action("ollie", "flash_doser_v2")["ok"]) and eco.is_unlock_active("ollie_doser_v2_unlocked"), "Ollie unlocked ollie_doser_v2_unlocked", failures)
	# Seed a Day-36 fruiting tomato & intentionally set un-staggered delay_min=0 A+B rules!
	var pid_tom: String = sim.seed_site(ch_t, 0, "tomato")
	sim.plants[pid_tom]["age_h"] = 36.0 * 24.0
	sim.plants[pid_tom]["stage"] = "fruiting"
	sim.clear_dosing_rules(res_t)
	sim.add_dosing_rule(res_t, "ec", "<", 1.15, "part_a", 25.0, 15.0, 0.0, true)
	sim.add_dosing_rule(res_t, "ec", "<", 1.15, "part_b", 25.0, 15.0, 0.0, true)
	var v2_res: Dictionary = sim.set_reservoir_doser_v2(res_t, true)
	_assert(bool(v2_res["ok"]) and absf(float(sim.reservoirs[res_t]["peristaltic_target_ec"]) - 2.15) < 0.01, "Ollie v2.0 adapted fruiting tomato target EC to 2.15 dS/m", failures)
	sim.set_peristaltic_enabled(res_t, true)
	for _s in range(4):
		sim.step_hour(1.0)
	var r_tom: Dictionary = sim.reservoirs[res_t]
	_assert(float(r_tom["precipitate_g"]) < 0.001 and float(r_tom["peristaltic_dosed_a_ml"]) > float(r_tom["peristaltic_dosed_b_ml"]) * 1.15, "Ollie v2.0 prevented gypsum precipitate (%.4f g) & boosted Ca Part A vs Part B for fruiting tomato (%.1f vs %.1f mL)" % [float(r_tom["precipitate_g"]), float(r_tom["peristaltic_dosed_a_ml"]), float(r_tom["peristaltic_dosed_b_ml"])], failures)

	# 4. Kwame + Mei + Tessa In-Situ Martian Basalt Wool R&D, $6.46/plug Ordering, Uncertified +0.18 pH/sol Drift vs Certified Zero Drift & PBR Material
	_assert(not bool(eco.order_martian_basalt_plugs(1)["ok"]), "Basalt plug orders cleanly blocked before Mei's kiln run", failures)
	_assert(bool(eco.execute_npc_action("kwame", "start_basalt_sourcing")["ok"]) and eco.is_unlock_active("kwame_outcrop_sampled"), "Stage 1: Kwame sampled high-plagioclase basalt outcrop", failures)
	var rosa_pre_kiln: float = eco.power_kwh_rosa
	_assert(bool(eco.execute_npc_action("mei", "fund_kiln_batch1")["ok"]) and eco.is_unlock_active("mei_kiln_funded") and eco.power_kwh_rosa > rosa_pre_kiln + 10.0, "Stage 2: Mei kiln funded with real daytime ROSA kWh ($106.63/kWh)", failures)
	var ord_raw: Dictionary = eco.order_martian_basalt_plugs(1)
	_assert(bool(ord_raw["ok"]) and absf(float(ord_raw["total_cost"]) - 193.80) < 0.05 and not bool(ord_raw["certified"]) and sim.basalt_wool_plugs == 30, "Ordered 30-pack raw Martian Basalt Wool for $193.80 ($6.46/plug, uncertified)", failures)
	# Sow & grow on raw uncertified basalt plug -> observable +0.18 pH/sol alkaline drift!
	var dwc_b: String = sim.add_dwc_bucket("dwc_20l", Vector3(9.2, -2.68, -3.0), 0.0)
	var res_b: String = String(sim.dwc_units[dwc_b]["reservoir_id"])
	sim.fill_reservoir_utility(res_b, 16.0)
	sim.set_pump_on(res_b, true)
	sim.dose_reservoir_from_jug(res_b, "ph_down", 5.0)
	var seed_b: Dictionary = sim.seed_dwc_site(dwc_b, 0, "lettuce")
	_assert(bool(seed_b["ok"]) and String(seed_b["plug_material"]) == "basalt", "DWC direct-sow used Martian basalt wool plug when selected", failures)
	var ph_b0: float = float(sim.reservoirs[res_b]["ph"])
	for _h_u in range(48):
		sim.step_hour(1.0)
	var ph_b_uncert: float = float(sim.reservoirs[res_b]["ph"])
	_assert(ph_b_uncert - ph_b0 >= 0.30, "Uncertified raw basalt wool applied realistic +0.18 pH/sol alkaline drift (pH %.2f -> %.2f over 48h)" % [ph_b0, ph_b_uncert], failures)
	# Stage 3: Tessa certifies acid-rinse leachate protocol -> drift stops cleanly!
	_assert(bool(eco.execute_npc_action("tessa", "certify_basalt_leachate")["ok"]) and eco.is_unlock_active("tessa_leachate_certified"), "Stage 3: Tessa certified Martian Basalt Wool leachate rinse", failures)
	var ph_b_cert0: float = float(sim.reservoirs[res_b]["ph"])
	for _h_c in range(48):
		sim.step_hour(1.0)
	var ph_b_cert1: float = float(sim.reservoirs[res_b]["ph"])
	_assert(ph_b_cert1 - ph_b_cert0 < 0.08, "After Tessa certification, basalt alkaline drift ceases cleanly (delta=%.3f pH over 48h)" % (ph_b_cert1 - ph_b_cert0), failures)
	var basalt_mat: StandardMaterial3D = HydroMeshFactoryScript.get_basalt_wool_plug_material()
	_assert(basalt_mat != null and basalt_mat.albedo_texture != null and basalt_mat.normal_texture != null, "HydroMeshFactory loads dark felted isru_basalt_fiber_wool albedo & normal maps via GlbAssetCache", failures)
	vis_root.queue_free()

	# 5. Keiko (H2 B-01) Compost Mineral-Tea Nutrient Recovery
	_assert(not bool(sim.compost_harvest_waste(dwc_b)["ok"]), "Compost Mineral-Tea cleanly gated until Keiko unlock", failures)
	_assert(bool(eco.execute_npc_action("keiko", "unlock_compost_tea")["ok"]) and eco.is_unlock_active("keiko_compost_unlocked"), "Keiko unlocked keiko_compost_unlocked", failures)
	# Kill plant on dwc_b so composting sweeps dead biomass cleanly
	var pid_dead: String = String(sim.channels[String(sim.dwc_units[dwc_b]["channel_id"])]["site_plants"][0])
	sim.plants[pid_dead]["alive"] = false
	var cw: Dictionary = sim.compost_harvest_waste(dwc_b)
	_assert(bool(cw["ok"]) and float(cw["collected_kg"]) >= 0.05 and sim.compost_biomass_kg > 0.04, "compost_harvest_waste collected %.2f kg dead biomass into Keiko digester" % float(cw["collected_kg"]), failures)
	var br: Dictionary = sim.brew_compost_tea()
	_assert(bool(br["ok"]) and float(br["brewed_ml"]) >= 25.0 and sim.compost_tea_ml >= 25.0, "brew_compost_tea brewed %.0f mL Keiko Mineral Tea" % float(br["brewed_ml"]), failures)
	var ec_pre_tea: float = float(sim.reservoirs[res_b]["ec_ds_m"])
	var n_pre_tea: float = float(sim.reservoirs[res_b]["ions_mol"]["N"])
	var k_pre_tea: float = float(sim.reservoirs[res_b]["ions_mol"]["K"])
	var ds: Dictionary = sim.dose_compost_tea(dwc_b, 30.0)
	_assert(bool(ds["ok"]) and float(sim.reservoirs[res_b]["ec_ds_m"]) > ec_pre_tea + 0.01 and float(sim.reservoirs[res_b]["ions_mol"]["N"]) > n_pre_tea and float(sim.reservoirs[res_b]["ions_mol"]["K"]) > k_pre_tea, "dose_compost_tea restored real N/P/K/Ca/Mg into DWC sump (EC %.2f -> %.2f)" % [ec_pre_tea, float(sim.reservoirs[res_b]["ec_ds_m"])], failures)

	# 6. Mars Environmental Pressure: Dust Opacity tau, 48-hr SPE Solar Storms, Airlock Gas-Loss Billing, Sol-60 & Ship-06 Freeze
	var w_signals: Array[Dictionary] = []
	eco.weather_changed.connect(func(st: Dictionary): w_signals.append(st))
	var dw_st: Dictionary = eco.trigger_weather_event("DUST_WATCH", 2)
	_assert(String(dw_st["storm_state"]) == "DUST_WATCH" and float(dw_st["dust_tau"]) > 1.0 and eco.delivered_message_ids.has("evt_lukas_dust_warning_%d" % (eco.current_sol + 2)), "DUST_WATCH raised tau (%.2f) & delivered Lukas 48-hr dust warning" % float(dw_st["dust_tau"]), failures)
	var ds_st: Dictionary = eco.trigger_weather_event("DUST_STORM", 3)
	_assert(String(ds_st["storm_state"]) == "DUST_STORM" and float(ds_st["rosa_output_factor"]) <= 0.40 and eco.get_effective_rosa_rate() > 130.0, "DUST_STORM derated ROSA output (%.2f) & raised daytime power tariff to $%.2f/kWh" % [float(ds_st["rosa_output_factor"]), eco.get_effective_rosa_rate()], failures)
	var sw_st: Dictionary = eco.trigger_weather_event("SPE_WARNING", 2)
	_assert(String(sw_st["storm_state"]) == "SPE_WARNING" and eco.delivered_message_ids.has("evt_lukas_spe_warning_%d" % (eco.current_sol + 2)), "SPE_WARNING delivered Lukas 48-hr SPE storm alert", failures)
	var ss_st: Dictionary = eco.trigger_weather_event("SPE_STORM", 2)
	_assert(bool(ss_st["spe_active"]) and eco.is_spe_shelter_active() and w_signals.size() >= 4, "SPE_STORM activated is_spe_shelter_active() & emitted weather_changed signals", failures)

	# Airlock gas-loss billing: shadow-billed during Sols 1..60, live cash burn Sol 61+
	var cash_air_pre: float = eco.cash_balance
	var sh_pre: float = eco.shadow_billed_total
	var air1: Dictionary = eco.record_airlock_cycle_gas_loss("H2", 18.0)
	_assert(bool(air1["ok"]) and absf(float(air1["cost_usd"]) - 8583.70) < 0.05 and bool(air1["shadow_billed"]) and absf(eco.cash_balance - cash_air_pre) < 0.01 and eco.shadow_billed_total > sh_pre + 8500.0, "Sol 1-60 airlock depressurization shadow-billed exact $8,583.70 N2/O2 loss", failures)
	eco.current_sol = 65
	eco.last_processed_sol = 65
	var cash_air65_pre: float = eco.cash_balance
	var air2: Dictionary = eco.record_airlock_cycle_gas_loss("H2", 18.0)
	_assert(bool(air2["ok"]) and not bool(air2["shadow_billed"]) and absf(eco.cash_balance - (cash_air65_pre - 8583.70)) < 0.05 and eco.airlock_cycles_billed == 2, "Post-Sol 60 airlock depressurization billed live cash $8,583.70", failures)

	# Sol 480 SHIP-06 Manifest Freeze audit
	eco.total_displaced_kg = 220.0
	eco.current_sol = 480
	var freeze: Dictionary = eco.evaluate_ship6_manifest_freeze()
	_assert(bool(freeze["manifest_qualified"]) and bool(freeze["solvent"]) and String(freeze["status"]) == "MANIFEST_LOCKED" and eco.delivered_message_ids.has("evt_ship6_manifest_freeze"), "Sol 480 SHIP-06 Manifest Freeze locked cargo displacement & settled final rebate bonus", failures)

	# 7. Full Phase 2 JSON Save/Load Round-Trip Persistence
	var snap_json := JSON.stringify(sim.serialize_state())
	var parsed: Dictionary = JSON.parse_string(snap_json)
	var sim_rt = HydroSimScript.new()
	_assert(sim_rt.deserialize_state(parsed), "Phase 2 HydroSim + MartianEconomy JSON round-trip succeeded", failures)
	var eco_rt = sim_rt.economy
	_assert(bool(sim_rt.racks[rk1]["tou_daytime_only"]) and String(sim_rt.racks[rk3_id]["type"]) == "nft_3tier" and bool(sim_rt.reservoirs[res_t]["doser_firmware_v2"]), "Round-trip preserved Cal TOU, Nadya nft_3tier & Ollie v2.0 doser flags", failures)
	_assert(sim_rt.basalt_wool_plugs == sim.basalt_wool_plugs and absf(sim_rt.compost_tea_ml - sim.compost_tea_ml) < 0.01 and absf(sim_rt.total_compost_tea_dosed_ml - sim.total_compost_tea_dosed_ml) < 0.01, "Round-trip preserved Basalt Wool plugs & Keiko compost tea stocks", failures)
	_assert(eco_rt.is_spe_shelter_active() and eco_rt.airlock_cycles_billed == 2 and eco_rt.ship6_freeze_evaluated and eco_rt.is_unlock_active("tessa_leachate_certified"), "Round-trip preserved SPE storm state, airlock cycles, Ship-06 freeze & Phase 2 unlocks", failures)


func _test_c6_mature_crops_and_stress_cues(failures: Array[String]) -> void:
	print("[Test C6] Mid & mature botanical meshes, DWC air-gap tubers, stress cues & O(1) cache stability...")
	var fac = HydroMeshFactoryScript.new()
	fac.prewarm_caches()
	var req_keys := [
		"lettuce_outer_whorl",
		"lettuce_inner_whorl",
		"lettuce_inner_tips",
		"lettuce_heart",
		"tomato_fruits",
		"tomato_fruits_late",
		"tomato_ber",
		"potato_tubers",
		"potato_airgap_tubers",
		"potato_stolons",
		"dwc_hw_20l",
		"dwc_hw_40l",
		"dwc_basket_ring",
	]
	for k in req_keys:
		_assert(fac._mesh_cache.has(k), "prewarm_caches populated _mesh_cache['%s']" % k, failures)

	var stage_root := Node3D.new()
	root.add_child(stage_root)
	var p_root := Node3D.new()
	stage_root.add_child(p_root)
	var pvis: Dictionary = fac._populate_lettuce_rosette(p_root)

	# Verify tiny < 4 cm sub-parts keep cast_shadow = OFF for 144 Hz lab perf
	var no_shadow_keys := ["heart_mi", "tip_mi", "ber_mi", "lenticel_mi", "airgap_lenticel_mi", "dwc_root_mi"]
	for nk in no_shadow_keys:
		var mi := pvis.get(nk, null) as MeshInstance3D
		_assert(mi != null and mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s keeps cast_shadow = OFF" % nk, failures)

	# Record mesh cache size & mesh references before repeated updates (0 per-update mesh leaks!)
	var cache_count_before: int = fac._mesh_cache.size()
	var outer_mesh_ref: Mesh = (pvis["outer_mi"] as MeshInstance3D).mesh
	var heart_mesh_ref: Mesh = (pvis["heart_mi"] as MeshInstance3D).mesh
	var fruit_mesh_ref: Mesh = (pvis["fruit_mi"] as MeshInstance3D).mesh
	var ag_tuber_mesh_ref: Mesh = (pvis["airgap_tuber_mi"] as MeshInstance3D).mesh

	# 1. Mature Healthy Butterhead Lettuce (compact luminous lime-yellow butterhead heart + green ruffled rosette)
	var lettuce_ok := {
		"id": "p_c6_let", "crop_key": "lettuce", "alive": true, "stage": "harvestable",
		"dry_kg": 0.011, "tissue_water_kg": 0.165, "age_h": 650.0,
		"tipburn": 0.0, "old_leaf_chlorosis": 0.0, "new_leaf_chlorosis": 0.0, "wilt": 0.0,
	}
	fac.update_plant_visual(p_root, pvis, lettuce_ok)
	var heart_mi := pvis["heart_mi"] as MeshInstance3D
	var heart_col: Color = (pvis["heart_mat"] as StandardMaterial3D).albedo_color
	var outer_let_col: Color = (pvis["outer_mat"] as StandardMaterial3D).albedo_color
	_assert(heart_mi.visible and heart_mi.scale.x >= 0.95, "Mature Butterhead Lettuce shows full swollen butterhead heart (scale=%.2f)" % heart_mi.scale.x, failures)
	_assert(heart_col.g > outer_let_col.g + 0.12 and heart_col.r > outer_let_col.r + 0.15, "Butterhead heart displays luminous lime-yellow tone vs outer emerald foliage", failures)

	# 2. Lettuce Tipburn + Chlorosis Stress Cues
	var lettuce_tb := lettuce_ok.duplicate()
	lettuce_tb["tipburn"] = 0.85
	fac.update_plant_visual(p_root, pvis, lettuce_tb)
	var tip_col: Color = (pvis["tip_mat"] as StandardMaterial3D).albedo_color
	var tip_mat := pvis["tip_mat"] as StandardMaterial3D
	_assert(tip_col.r < 0.24 and tip_col.g < 0.16 and tip_mat.roughness > 0.80 and not tip_mat.backlight_enabled, "Lettuce tipburn scorches inner tips dark necrotic brown (r=%.2f, g=%.2f)" % [tip_col.r, tip_col.g], failures)

	var lettuce_ch := lettuce_ok.duplicate()
	lettuce_ch["old_leaf_chlorosis"] = 0.90
	lettuce_ch["new_leaf_chlorosis"] = 0.90
	fac.update_plant_visual(p_root, pvis, lettuce_ch)
	var chlor_col: Color = (pvis["outer_mat"] as StandardMaterial3D).albedo_color
	_assert(chlor_col.r > 0.65 and chlor_col.g > 0.68 and chlor_col.b < 0.30, "Chlorosis shifts foliage smoothly from emerald green to pale yellow-lime (rgb=%.2f,%.2f,%.2f)" % [chlor_col.r, chlor_col.g, chlor_col.b], failures)

	# 3. Red Robin Dwarf Tomato: Pale Green -> Amber-Orange -> Crimson Ripening + BER Bottom Caps
	var tom_green := {
		"id": "p_c6_tom", "crop_key": "tomato", "alive": true, "stage": "fruiting",
		"dry_kg": 0.032, "tissue_water_kg": 0.240, "age_h": 980.0,
		"fruit_fresh_g": 12.0, "blossom_end_rot": 0.0, "wilt": 0.0,
	}
	fac.update_plant_visual(p_root, pvis, tom_green)
	var col_green: Color = (pvis["fruit_mat"] as StandardMaterial3D).albedo_color
	_assert((pvis["fruit_grp"] as Node3D).visible and col_green.g > col_green.r + 0.15, "Early tomato fruit cluster starts glossy pale lime-green (rgb=%.2f,%.2f,%.2f)" % [col_green.r, col_green.g, col_green.b], failures)

	var tom_amber := tom_green.duplicate()
	tom_amber["fruit_fresh_g"] = 60.0
	fac.update_plant_visual(p_root, pvis, tom_amber)
	var col_amber: Color = (pvis["fruit_mat"] as StandardMaterial3D).albedo_color
	_assert(col_amber.r > 0.80 and col_amber.g > 0.38 and col_amber.g < 0.66, "Mid-ripening tomato hits warm amber-orange breaker (rgb=%.2f,%.2f,%.2f)" % [col_amber.r, col_amber.g, col_amber.b], failures)

	var tom_ripe := tom_green.duplicate()
	tom_ripe["stage"] = "harvestable"
	tom_ripe["fruit_fresh_g"] = 148.0
	fac.update_plant_visual(p_root, pvis, tom_ripe)
	var col_red: Color = (pvis["fruit_mat"] as StandardMaterial3D).albedo_color
	var col_late: Color = (pvis["fruit_late_mat"] as StandardMaterial3D).albedo_color
	_assert(col_red.r > 0.72 and col_red.g < 0.22 and col_late.g > col_red.g + 0.04, "Ripe tomato shows glossy crimson primary trusses + warmer breaker distal trusses", failures)
	_assert(not (pvis["ber_mi"] as MeshInstance3D).visible, "Healthy tomato hides BER necrotic caps", failures)

	var tom_ber := tom_ripe.duplicate()
	tom_ber["blossom_end_rot"] = 0.78
	fac.update_plant_visual(p_root, pvis, tom_ber)
	var ber_col: Color = (pvis["ber_mat"] as StandardMaterial3D).albedo_color
	_assert((pvis["ber_mi"] as MeshInstance3D).visible and ber_col.r < 0.18 and ber_col.g < 0.10, "Tomato BER reveals dark sunken leathery brown-black bottom caps", failures)

	# 4. Norland Red Potato: Visible Air-Gap Tubers + Hypoxia Lenticels / Soft Rot / Wilted Haulm Droop
	var pot_ok := {
		"id": "p_c6_pot", "crop_key": "potato", "alive": true, "stage": "harvestable",
		"dry_kg": 0.060, "tissue_water_kg": 0.340, "age_h": 1450.0,
		"tuber_fresh_g": 240.0, "tuber_submersion": 0.0, "tuber_rot": 0.0, "wilt": 0.0,
	}
	fac.update_plant_visual(p_root, pvis, pot_ok)
	var ag_grp := pvis["airgap_tuber_grp"] as Node3D
	var tub_col_ok: Color = (pvis["tuber_mat"] as StandardMaterial3D).albedo_color
	var healthy_canopy_rot_x: float = (pvis["crop_rigs"]["potato"]["canopy"] as Node3D).rotation.x
	var healthy_root_sy: float = p_root.scale.y
	_assert(ag_grp.visible and (pvis["tuber_grp"] as Node3D).visible and tub_col_ok.r > tub_col_ok.g + 0.25, "Mature Norland Potato renders visible mottled rose-red tubers inside air-gap zone", failures)
	_assert(not (pvis["airgap_lenticel_mi"] as MeshInstance3D).visible, "Healthy air-gap tubers show zero hypoxic lenticel swelling", failures)

	var pot_hyp := pot_ok.duplicate()
	pot_hyp["tuber_submersion"] = 0.85
	pot_hyp["tuber_rot"] = 0.72
	fac.update_plant_visual(p_root, pvis, pot_hyp)
	var tub_col_rot: Color = (pvis["tuber_mat"] as StandardMaterial3D).albedo_color
	var hyp_canopy_rot_x: float = (pvis["crop_rigs"]["potato"]["canopy"] as Node3D).rotation.x
	_assert((pvis["airgap_lenticel_mi"] as MeshInstance3D).visible and (pvis["lenticel_mi"] as MeshInstance3D).visible, "Flooded potato displays hypoxic swollen lenticels on air-gap & basket tubers", failures)
	_assert(tub_col_rot.r < 0.34 and (tub_col_rot.r - tub_col_rot.g) < 0.10, "Hypoxic/soft-rot potato tubers darken to dull soggy brown-grey (rgb=%.2f,%.2f,%.2f)" % [tub_col_rot.r, tub_col_rot.g, tub_col_rot.b], failures)
	_assert(p_root.scale.y < healthy_root_sy * 0.78 and hyp_canopy_rot_x > healthy_canopy_rot_x + 0.14, "Hypoxic potato haulm visibly wilts & droops (sy %.2f->%.2f, slump %.2f->%.2f rad)" % [healthy_root_sy, p_root.scale.y, healthy_canopy_rot_x, hyp_canopy_rot_x], failures)

	# 5. Repeated updates cause 0 mesh cache growth / 0 mesh leaks
	for _i in range(20):
		fac.update_plant_visual(p_root, pvis, lettuce_ok)
		fac.update_plant_visual(p_root, pvis, tom_ripe)
		fac.update_plant_visual(p_root, pvis, pot_hyp)
	_assert(fac._mesh_cache.size() == cache_count_before, "20x visual updates allocated 0 new cached meshes (%d == %d)" % [fac._mesh_cache.size(), cache_count_before], failures)
	_assert((pvis["outer_mi"] as MeshInstance3D).mesh == outer_mesh_ref and (pvis["heart_mi"] as MeshInstance3D).mesh == heart_mesh_ref and (pvis["fruit_mi"] as MeshInstance3D).mesh == fruit_mesh_ref and (pvis["airgap_tuber_mi"] as MeshInstance3D).mesh == ag_tuber_mesh_ref, "All botanical MeshInstance3Ds preserve exact cached ArrayMesh references across updates", failures)

	stage_root.queue_free()










