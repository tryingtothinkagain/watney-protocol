extends SceneTree
## Headless verification suite for SaveManager (Ticket A4) + HydroSim & MarsClock serialization:
## 1. Full round-trip save/load of MarsClock + HydroSim (2-tier NFT rack with 6 channels,
##    30L sump with exact 7-ion moles + peristaltic rules + probe drift + last_ion_assay,
##    sticky-note tier_notes with side = -1, 20L DWC bucket with multi-flush tomato at Flush 2,
##    germination tray with plug timestamps, modified stock jugs & rockwool counts, sample_log).
## 2. Compatibility matrix: COMPATIBLE (v1), INCOMPATIBLE_TOO_NEW (v99), INCOMPATIBLE_TOO_OLD (v0),
##    CORRUPT (missing header & malformed JSON on disk) with zero crash.
## 3. Slot sanitization, list_saves() newest-first sorting & .bak.json exclusion,
##    get_latest_compatible_save(), autosave(), and delete_save().

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const MarsClockScript := preload("res://scripts/world/mars_clock.gd")
const EarthTutorialControllerScript := preload("res://scripts/earth/earth_tutorial_controller.gd")

const TEST_SAVE_DIR: String = "user://test_saves_tmp"
const MARS_MAIN_SCENE: String = "res://scenes/main.tscn"
const EPS: float = 1e-6


class _MockSceneRoot extends Node:
	var sim: Object = null


func _initialize() -> void:
	call_deferred("_run_suite")


func _run_suite() -> void:
	var failures: Array[String] = []
	_cleanup_test_dir()

	_test_full_roundtrip(failures)
	_test_compatibility_and_corrupt_files(failures)
	_test_listing_autosave_and_delete(failures)
	_test_save_exists_and_starship_arrival_spawn(failures)
	await _test_tutorial_skip_to_mars_handoff(failures)

	_cleanup_test_dir()

	if failures.is_empty():
		print("PASS: all SaveManager save/load, compatibility, round-trip, and Tutorial->Mars handoff checks succeeded.")
		quit(0)
	else:
		for f: String in failures:
			push_error("FAIL: " + f)
		quit(1)


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if not cond:
		failures.append(msg)
	else:
		print("  OK: " + msg)


func _assert_near(a: float, b: float, eps: float, msg: String, failures: Array[String]) -> void:
	var diff := absf(a - b)
	if diff > eps:
		failures.append("%s (expected %.9f, got %.9f, diff=%.9f)" % [msg, a, b, diff])
	else:
		print("  OK: " + msg)


func _cleanup_test_dir() -> void:
	var abs_dir := ProjectSettings.globalize_path(TEST_SAVE_DIR)
	if not DirAccess.dir_exists_absolute(abs_dir):
		return
	var dir := DirAccess.open(abs_dir)
	if dir != null:
		dir.list_dir_begin()
		var fname := dir.get_next()
		while not fname.is_empty():
			if not dir.current_is_dir():
				DirAccess.remove_absolute(abs_dir.path_join(fname))
			fname = dir.get_next()
		dir.list_dir_end()
	DirAccess.remove_absolute(abs_dir)


func _make_mock_scene() -> Dictionary:
	var root := _MockSceneRoot.new()
	var clock: Node = MarsClockScript.new()
	clock.name = "MarsClock"
	root.add_child(clock)
	var sim: Object = HydroSimScript.new()
	root.sim = sim
	return {"root": root, "clock": clock, "sim": sim}


func _get_tier_note(tier_notes: Dictionary, tier_idx: int) -> Dictionary:
	if tier_notes.has(tier_idx):
		return tier_notes[tier_idx] as Dictionary
	var sk := str(tier_idx)
	if tier_notes.has(sk):
		return tier_notes[sk] as Dictionary
	return {}


# ==============================================================================
# TEST 1: FULL HYDROSIM + MARSCLOCK ROUND-TRIP
# ==============================================================================

func _test_full_roundtrip(failures: Array[String]) -> void:
	print("[Test 1] Full HydroSim + MarsClock JSON save/load round-trip...")
	var src := _make_mock_scene()
	var src_root: Node = src["root"]
	var src_clock: Node = src["clock"]
	var src_sim = src["sim"]

	_assert(src_sim.has_method("serialize_state") and src_sim.has_method("deserialize_state"),
		"HydroSim exposes serialize_state() & deserialize_state()", failures)
	_assert(src_clock.has_method("serialize_state") and src_clock.has_method("deserialize_state"),
		"MarsClock exposes serialize_state() & deserialize_state()", failures)
	if not src_sim.has_method("serialize_state") or not src_clock.has_method("serialize_state"):
		src_root.free()
		return

	# 1. Configure custom MarsClock state
	src_clock.set("time_scale_min_per_sec", 13.2)
	src_clock.set("paused", true)
	src_clock.call("set_time", 14, 812.5)
	src_sim.sync_mars_clock(
		int(src_clock.get("sol")),
		float(src_clock.get("minutes_in_sol")),
		float(src_clock.get("sol_length_minutes")),
		float(src_clock.get("time_scale_min_per_sec")),
		bool(src_clock.get("paused"))
	)

	# 2. Placed 2-tier NFT rack with 6 channels + 30L sump + 2 overhead LEDs
	var rack_id: String = src_sim.add_rack("rack_2tier", Vector3(8.2, -2.68, -2.9), 0.25)
	var res_id: String = src_sim.add_reservoir("sump_30l", rack_id, Vector3(8.2, -2.68, -2.9), 0.25)
	var t0_chs: Array[String] = src_sim.add_tier_channels(rack_id, 0, res_id)
	var t1_chs: Array[String] = src_sim.add_tier_channels(rack_id, 1, res_id)
	var led0: String = src_sim.add_light(rack_id, 0, 220.0, 2)
	var led1: String = src_sim.add_light(rack_id, 1, 220.0, 2)
	src_sim.set_light_params(led0, true, 0.34, 82.0, 16.0)
	src_sim.set_light_params(led1, true, 0.38, 76.0, 14.0)

	# 3. 30L sump exact chemistry + peristaltic controller + rules + probe drift + ion assay
	src_sim.fill_reservoir_utility(res_id, 26.5)
	src_sim.dose_reservoir_from_jug(res_id, "part_a", 240.0, true)
	src_sim.dose_reservoir_from_jug(res_id, "part_b", 225.0, true)
	src_sim.dose_reservoir_from_jug(res_id, "ph_down", 18.0, true)
	src_sim.dose_reservoir_from_jug(res_id, "ph_up", 4.5, true)
	src_sim.set_pump_on(res_id, true)
	src_sim.install_peristaltic(res_id, true)
	src_sim.set_peristaltic_poll_interval(res_id, 45.0)
	var custom_rule_id: String = src_sim.add_dosing_rule(res_id, "ec", "<", 1.35, "part_a", 12.5, 25.0, 3.0, true)
	src_sim.set_peristaltic_enabled(res_id, true)

	var src_res: Dictionary = src_sim.reservoirs[res_id]
	src_res["inline_ph_drift"] = 0.27
	src_res["inline_ec_drift_factor"] = 1.08
	src_res["inline_hours_since_cal"] = 96.5
	src_sim.handheld_probe["ph_drift"] = -0.19
	src_sim.handheld_probe["ec_drift_factor"] = 0.94
	src_sim.handheld_probe["dips_since_cal"] = 7
	src_sim.handheld_probe["hours_since_cal"] = 52.25

	# Handheld reading + benchtop multi-ion photometer assay (populates last_ion_assay & sample_log!)
	src_sim.record_handheld_reading(res_id)
	var assay_res: Dictionary = src_sim.run_ion_assay(res_id)
	_assert(bool(assay_res.get("ok", false)), "run_ion_assay succeeded before save", failures)

	# 4. Sticky-note tier_notes with side = -1 on Tier 0
	var lettuce_pid: String = src_sim.seed_site(t0_chs[0], 0, "lettuce", -1)
	var lettuce_pid2: String = src_sim.seed_site(t1_chs[1], 2, "lettuce", 1)
	_assert(lettuce_pid != "" and lettuce_pid2 != "", "Seeded NFT lettuce on both tiers", failures)

	# 5. 20L DWC bucket with multi-flush tomato at Flush 2
	var dwc_id: String = src_sim.add_dwc_bucket("dwc_20l", Vector3(9.8, -2.68, -4.1), 1.57)
	var dwc_unit: Dictionary = src_sim.dwc_units[dwc_id]
	var dwc_res_id: String = String(dwc_unit["reservoir_id"])
	src_sim.fill_reservoir_utility(dwc_res_id, 12.5)
	src_sim.dose_reservoir_from_jug(dwc_res_id, "part_a", 180.0, true)
	src_sim.dose_reservoir_from_jug(dwc_res_id, "part_b", 180.0, true)
	src_sim.set_pump_on(dwc_res_id, true)
	var dwc_seed: Dictionary = src_sim.seed_dwc_site(dwc_id, 0, "tomato")
	var tom_pid: String = String(dwc_seed.get("plant_id", ""))
	_assert(tom_pid != "", "Seeded dwarf tomato in 20L DWC bucket", failures)

	var src_tom: Dictionary = src_sim.plants[tom_pid]
	src_tom["age_h"] = 1420.0
	src_tom["flush_age_h"] = 185.5
	src_tom["harvest_count"] = 1 # Flush 2 in progress (1 completed flush)
	src_tom["total_harvested_g"] = 178.4
	src_tom["fruit_dry_kg"] = 0.0112
	src_tom["fruit_fresh_g"] = 94.6
	src_tom["stage"] = "fruiting"
	src_sim.total_harvest_fresh_g = 178.4
	src_sim.total_harvest_dry_g = 15.6
	src_sim.total_harvest_count = 1
	src_sim.harvest_by_crop["tomato"] = 178.4

	# 6. Germination tray with plug timestamps
	var bath_id: String = src_sim.add_germination_bath(Vector3(6.2, -1.85, -3.5), 0.0, "bench", "", -1, 3.2)
	src_sim.set_bath_aerator(true, bath_id)
	src_sim.set_bath_light(true, bath_id)
	var sown_n: int = src_sim.sow_bath_count(4, bath_id, "lettuce")
	_assert(sown_n == 4, "Sowed 4 plugs in germination tray", failures)

	# 7. Modify rockwool inventory & advance 6 hours for realistic live values
	src_sim.restock_rockwool_pack()
	src_sim.used_rockwool_plugs += 5
	src_sim.step_hour(6.0)

	# 7B. Mutate MartianEconomy & M3 Alpha state (Basalt Wool unlock, custom pricing, EDL ack, SHIP-06 orders, crew requests, arrival flags)
	src_sim.economy.execute_npc_action("kwame", "start_basalt_sourcing")
	src_sim.economy.execute_npc_action("mei", "fund_kiln_batch1")
	src_sim.economy.set_crop_price("lettuce", 6250.0)
	src_sim.economy.mark_read("sol1_cal_tariff")
	src_sim.acknowledge_edl_transit_notice()
	src_sim.economy.arrival_shuttle_completed = true
	src_sim.economy.arrival_orientation_completed = true
	src_sim.economy.add_ship06_order("seed_lettuce_case", 2)
	src_sim.economy.add_ship06_order("rockwool_case_60", 1)
	src_sim.economy.record_harvest_yield("lettuce", 1200.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	src_sim.economy.fulfill_crew_produce_request("req_elena_biophilia")

	# Refresh assay after step so last_ion_assay reflects current sump
	src_sim.run_ion_assay(res_id)

	# Save to JSON via SaveManager
	var save_res: Dictionary = SaveManagerScript.save_game("roundtrip_slot", "Sol 14 Full Lab", src_root, TEST_SAVE_DIR)
	_assert(bool(save_res.get("ok", false)), "SaveManager.save_game succeeded: " + String(save_res.get("error", "")), failures)

	# Inspect saved JSON envelope directly
	var read_res: Dictionary = SaveManagerScript.read_save_file(String(save_res["path"]))
	_assert(bool(read_res.get("ok", false)), "Saved JSON parses cleanly from disk", failures)
	var env_data: Dictionary = read_res["data"]
	_assert(String(env_data.get("game_version", "")) == SaveManagerScript.GAME_VERSION, "Envelope game_version matches", failures)
	_assert(int(env_data.get("save_schema_version", 0)) == SaveManagerScript.SAVE_SCHEMA_VERSION, "Envelope save_schema_version matches", failures)
	var env_sum: Dictionary = env_data.get("summary", {})
	_assert(int(env_sum.get("sol", 0)) == 14, "Envelope summary.sol == 14", failures)
	_assert(int(env_sum.get("racks", 0)) == 1, "Envelope summary.racks == 1", failures)
	_assert(int(env_sum.get("dwc_units", 0)) == 1, "Envelope summary.dwc_units == 1", failures)
	_assert(int(env_sum.get("living_plants", 0)) == 3, "Envelope summary.living_plants == 3", failures)
	_assert(env_data.has("economy") and env_data["economy"] is Dictionary and not (env_data["economy"] as Dictionary).is_empty(), "Envelope persists top-level 'economy' dictionary", failures)
	_assert_near(float(env_sum.get("cash_balance", 0.0)), float(src_sim.economy.cash_balance), 0.05, "Envelope summary.cash_balance matches MartianEconomy", failures)

	# Load into a completely fresh MarsClock + HydroSim
	var dst := _make_mock_scene()
	var dst_root: Node = dst["root"]
	var dst_clock: Node = dst["clock"]
	var dst_sim = dst["sim"]

	var load_res: Dictionary = SaveManagerScript.load_game("roundtrip_slot", dst_root, TEST_SAVE_DIR)
	_assert(bool(load_res.get("ok", false)), "SaveManager.load_game succeeded: " + String(load_res.get("error", "")), failures)

	# --- Assert MarsClock exact equality ---
	_assert(int(dst_clock.get("sol")) == int(src_clock.get("sol")), "MarsClock.sol exact match (14)", failures)
	_assert_near(float(dst_sim.economy.cash_balance), float(src_sim.economy.cash_balance), 0.05, "MartianEconomy.cash_balance exact match across disk save/load", failures)
	_assert(bool(dst_sim.economy.unlocks["basalt_batch1_funded"]) and absf(float(dst_sim.economy.crop_prices["lettuce"]) - 6250.0) < 0.01, "MartianEconomy unlocks & custom crop prices restored from disk", failures)
	_assert(dst_sim.economy.get_unread_count() == src_sim.economy.get_unread_count() and int(dst_sim.economy.crew_state["mei"]["goodwill"]) == int(src_sim.economy.crew_state["mei"]["goodwill"]), "MartianEconomy inbox unread count & crew goodwill restored from disk", failures)
	_assert(dst_sim.edl_crumbled_plugs_lost == 45 and dst_sim.edl_transit_notice_acknowledged and dst_sim.economy.edl_transit_notice_acknowledged, "M3 EDL crumbled plug loss (45) & acknowledged notice persisted across disk save/load", failures)
	_assert(dst_sim.economy.arrival_shuttle_completed and dst_sim.economy.arrival_orientation_completed, "M3 arrival_shuttle_completed & arrival_orientation_completed persisted across disk save/load", failures)
	_assert(int(dst_sim.economy.ship06_orders.get("seed_lettuce_case", 0)) == 2 and int(dst_sim.economy.ship06_orders.get("rockwool_case_60", 0)) == 1 and absf(dst_sim.economy.ship06_bonus_mass_kg - src_sim.economy.ship06_bonus_mass_kg) < 0.01 and dst_sim.economy.ship06_bonus_mass_kg >= 8.0, "M3 SHIP-06 manifest orders & bonus mass (%.1f kg) persisted across disk save/load" % dst_sim.economy.ship06_bonus_mass_kg, failures)
	_assert(dst_sim.first_sprout_recorded == src_sim.first_sprout_recorded and dst_sim.economy.first_sprout_recorded == src_sim.economy.first_sprout_recorded and dst_sim.economy.first_sprout_crop == src_sim.economy.first_sprout_crop and dst_sim.economy.first_sprout_container == src_sim.economy.first_sprout_container, "M3 first_sprout_* milestone state persisted across disk save/load", failures)
	_assert(bool((dst_sim.economy.crew_produce_requests.get("req_elena_biophilia", {}) as Dictionary).get("fulfilled", false)), "M3 fulfilled crew_produce_requests persisted across disk save/load", failures)
	_assert_near(float(dst_clock.get("minutes_in_sol")), float(src_clock.get("minutes_in_sol")), EPS, "MarsClock.minutes_in_sol exact match", failures)
	_assert_near(float(dst_clock.get("time_scale_min_per_sec")), float(src_clock.get("time_scale_min_per_sec")), EPS, "MarsClock.time_scale_min_per_sec exact match", failures)
	_assert(bool(dst_clock.get("paused")) == bool(src_clock.get("paused")), "MarsClock.paused exact match", failures)

	# --- Assert Rack, 6 NFT Channels, Sticky-Note tier_notes & side = -1 ---
	_assert(dst_sim.racks.size() == 1 and dst_sim.racks.has(rack_id), "2-tier NFT rack restored with exact ID", failures)
	_assert(dst_sim.channels.size() == src_sim.channels.size(), "All 6 NFT channels + 1 DWC channel restored (%d)" % dst_sim.channels.size(), failures)
	_assert(dst_sim.lights.size() == src_sim.lights.size(), "All lights restored (%d)" % dst_sim.lights.size(), failures)
	if dst_sim.racks.has(rack_id):
		var src_rack: Dictionary = src_sim.racks[rack_id]
		var dst_rack: Dictionary = dst_sim.racks[rack_id]
		_assert_near(float(dst_rack["yaw"]), float(src_rack["yaw"]), EPS, "Rack yaw exact match", failures)
		var dst_pos: Vector3 = dst_rack["pos"]
		var src_pos: Vector3 = src_rack["pos"]
		_assert(dst_pos.distance_to(src_pos) < EPS, "Rack Vector3 pos exact match", failures)
		var src_note: Dictionary = _get_tier_note(src_rack.get("tier_notes", {}), 0)
		var dst_note: Dictionary = _get_tier_note(dst_rack.get("tier_notes", {}), 0)
		_assert(not dst_note.is_empty(), "Rack tier_notes[0] restored", failures)
		_assert(int(dst_note.get("side", 0)) == -1, "Rack tier_notes[0].side == -1 preserved", failures)
		_assert(int(dst_note.get("started_sol", -1)) == int(src_note.get("started_sol", -2)), "Rack tier_notes[0].started_sol exact match", failures)
		_assert(String(dst_note.get("started_date", "")) == String(src_note.get("started_date", "")), "Rack tier_notes[0].started_date exact match", failures)

	# --- Assert 30L Sump exact 7-ion moles, peristaltic rules, probe drift, last_ion_assay ---
	_assert(dst_sim.reservoirs.has(res_id), "30L sump restored with exact ID", failures)
	if dst_sim.reservoirs.has(res_id):
		var sr: Dictionary = src_sim.reservoirs[res_id]
		var dr: Dictionary = dst_sim.reservoirs[res_id]
		_assert_near(float(dr["water_l"]), float(sr["water_l"]), EPS, "Sump water_l exact match", failures)
		_assert_near(float(dr["ph"]), float(sr["ph"]), EPS, "Sump pH exact match", failures)
		_assert_near(float(dr["ec_ds_m"]), float(sr["ec_ds_m"]), EPS, "Sump EC exact match", failures)
		_assert_near(float(dr["nh4_mol"]), float(sr["nh4_mol"]), EPS, "Sump nh4_mol exact match", failures)
		_assert_near(float(dr["dic_mol"]), float(sr["dic_mol"]), EPS, "Sump dic_mol exact match", failures)
		_assert_near(float(dr["ballast_mol"]), float(sr["ballast_mol"]), EPS, "Sump ballast_mol exact match", failures)
		_assert_near(float(dr["alkalinity_meq"]), float(sr["alkalinity_meq"]), EPS, "Sump alkalinity_meq exact match", failures)
		for el: String in HydroSimScript.ELEMENTS:
			_assert_near(float(dr["ions_mol"][el]), float(sr["ions_mol"][el]), EPS, "Sump ion %s mol exact match" % el, failures)

		_assert(bool(dr["peristaltic_installed"]) == true, "Sump peristaltic_installed == true", failures)
		_assert(bool(dr["peristaltic_enabled"]) == true, "Sump peristaltic_enabled == true", failures)
		_assert_near(float(dr["peristaltic_poll_interval_min"]), 45.0, EPS, "Sump peristaltic_poll_interval_min == 45.0", failures)
		var sr_rules: Array = sr.get("dosing_rules", [])
		var dr_rules: Array = dr.get("dosing_rules", [])
		_assert(dr_rules.size() == sr_rules.size(), "Sump dosing_rules count exact match (%d)" % dr_rules.size(), failures)
		var found_custom := false
		for rule_v in dr_rules:
			if rule_v is Dictionary and String((rule_v as Dictionary).get("id", "")) == custom_rule_id:
				found_custom = true
				_assert_near(float((rule_v as Dictionary)["dose_ml"]), 12.5, EPS, "Custom peristaltic rule dose_ml exact match", failures)
				_assert_near(float((rule_v as Dictionary)["delay_min"]), 3.0, EPS, "Custom peristaltic rule delay_min exact match", failures)
		_assert(found_custom, "Custom peristaltic rule ID restored", failures)

		_assert_near(float(dr["inline_ph_drift"]), float(sr["inline_ph_drift"]), EPS, "Sump inline_ph_drift exact match", failures)
		_assert_near(float(dr["inline_ec_drift_factor"]), float(sr["inline_ec_drift_factor"]), EPS, "Sump inline_ec_drift_factor exact match", failures)
		_assert_near(float(dr["inline_hours_since_cal"]), float(sr["inline_hours_since_cal"]), EPS, "Sump inline_hours_since_cal exact match", failures)

		var src_assay: Dictionary = sr.get("last_ion_assay", {})
		var dst_assay: Dictionary = dr.get("last_ion_assay", {})
		_assert(not dst_assay.is_empty(), "Sump last_ion_assay restored non-empty", failures)
		if not dst_assay.is_empty() and not src_assay.is_empty():
			_assert(String(dst_assay.get("clock", "")) == String(src_assay.get("clock", "")), "last_ion_assay clock exact match", failures)
			var src_ppm: Dictionary = src_assay.get("ppm", {})
			var dst_ppm: Dictionary = dst_assay.get("ppm", {})
			for el: String in HydroSimScript.ELEMENTS:
				if src_ppm.has(el):
					_assert_near(float(dst_ppm.get(el, -999.0)), float(src_ppm[el]), EPS, "last_ion_assay ppm[%s] exact match" % el, failures)

	# --- Assert Handheld Probe Drift ---
	_assert_near(float(dst_sim.handheld_probe["ph_drift"]), float(src_sim.handheld_probe["ph_drift"]), EPS, "handheld_probe.ph_drift exact match", failures)
	_assert_near(float(dst_sim.handheld_probe["ec_drift_factor"]), float(src_sim.handheld_probe["ec_drift_factor"]), EPS, "handheld_probe.ec_drift_factor exact match", failures)
	_assert(int(dst_sim.handheld_probe["dips_since_cal"]) == int(src_sim.handheld_probe["dips_since_cal"]), "handheld_probe.dips_since_cal exact match", failures)

	# --- Assert 20L DWC Bucket & Multi-Flush Tomato (Flush 2) ---
	_assert(dst_sim.dwc_units.has(dwc_id), "20L DWC bucket restored with exact ID", failures)
	_assert(dst_sim.plants.has(tom_pid), "Multi-flush tomato plant restored with exact ID", failures)
	if dst_sim.plants.has(tom_pid):
		var st: Dictionary = src_sim.plants[tom_pid]
		var dt: Dictionary = dst_sim.plants[tom_pid]
		_assert(int(dt["harvest_count"]) == 1, "Tomato harvest_count == 1 (Flush 2)", failures)
		_assert_near(float(dt["flush_age_h"]), float(st["flush_age_h"]), EPS, "Tomato flush_age_h exact match", failures)
		_assert_near(float(dt["age_h"]), float(st["age_h"]), EPS, "Tomato age_h exact match", failures)
		_assert_near(float(dt["total_harvested_g"]), float(st["total_harvested_g"]), EPS, "Tomato total_harvested_g exact match", failures)
		_assert_near(float(dt["fruit_dry_kg"]), float(st["fruit_dry_kg"]), EPS, "Tomato fruit_dry_kg exact match", failures)
		_assert_near(float(dt["fruit_fresh_g"]), float(st["fruit_fresh_g"]), EPS, "Tomato fruit_fresh_g exact match", failures)
		_assert(String(dt["stage"]) == String(st["stage"]), "Tomato stage exact match", failures)
		_assert_near(float(dst_sim.total_harvest_fresh_g), float(src_sim.total_harvest_fresh_g), EPS, "sim.total_harvest_fresh_g exact match", failures)
		_assert_near(float(dst_sim.harvest_by_crop["tomato"]), float(src_sim.harvest_by_crop["tomato"]), EPS, "sim.harvest_by_crop['tomato'] exact match", failures)

	# --- Assert Germination Tray & Plug Timestamps ---
	_assert(dst_sim.germination_baths.has(bath_id), "Germination tray restored with exact ID", failures)
	if dst_sim.germination_baths.has(bath_id):
		var sb: Dictionary = src_sim.germination_baths[bath_id]
		var db: Dictionary = dst_sim.germination_baths[bath_id]
		_assert_near(float(db["water_l"]), float(sb["water_l"]), EPS, "Germination tray water_l exact match", failures)
		_assert(bool(db["aerator_on"]) == true and bool(db["light_on"]) == true, "Germination tray aerator & light restored ON", failures)
		var s_slots: Array = sb["slots"]
		var d_slots: Array = db["slots"]
		_assert(d_slots.size() == s_slots.size(), "Germination tray slot count == 15", failures)
		for i in range(4):
			var ss: Dictionary = s_slots[i]
			var ds: Dictionary = d_slots[i]
			_assert(String(ds["state"]) == String(ss["state"]), "Plug %d state exact match" % i, failures)
			_assert(int(ds["sown_sol"]) == int(ss["sown_sol"]), "Plug %d sown_sol exact match" % i, failures)
			_assert(String(ds["sown_clock"]) == String(ss["sown_clock"]), "Plug %d sown_clock exact match" % i, failures)
			_assert(String(ds["sown_date"]) == String(ss["sown_date"]), "Plug %d sown_date exact match" % i, failures)
			_assert_near(float(ds["sown_sim_h"]), float(ss["sown_sim_h"]), EPS, "Plug %d sown_sim_h exact match" % i, failures)
			_assert_near(float(ds["age_h"]), float(ss["age_h"]), EPS, "Plug %d age_h exact match" % i, failures)
			_assert_near(float(ds["progress_h"]), float(ss["progress_h"]), EPS, "Plug %d progress_h exact match" % i, failures)

	# --- Assert Stock Jugs, Rockwool Counts, and sample_log ---
	for jk: String in ["part_a", "part_b", "ph_down", "ph_up"]:
		_assert_near(float(dst_sim.jugs[jk]["remaining_ml"]), float(src_sim.jugs[jk]["remaining_ml"]), EPS, "Jug %s remaining_ml exact match" % jk, failures)
		_assert_near(float(dst_sim.jugs[jk]["dosed_ml"]), float(src_sim.jugs[jk]["dosed_ml"]), EPS, "Jug %s dosed_ml exact match" % jk, failures)

	_assert(int(dst_sim.sterile_rockwool_plugs) == int(src_sim.sterile_rockwool_plugs), "sterile_rockwool_plugs exact match", failures)
	_assert(int(dst_sim.used_rockwool_plugs) == int(src_sim.used_rockwool_plugs), "used_rockwool_plugs exact match", failures)
	_assert(int(dst_sim.rockwool_reserve_packs) == int(src_sim.rockwool_reserve_packs), "rockwool_reserve_packs exact match", failures)

	_assert(dst_sim.sample_log.size() == src_sim.sample_log.size() and dst_sim.sample_log.size() >= 2,
		"sample_log entries exact count (%d)" % dst_sim.sample_log.size(), failures)
	if dst_sim.sample_log.size() == src_sim.sample_log.size() and dst_sim.sample_log.size() > 0:
		var sl0: Dictionary = src_sim.sample_log[0]
		var dl0: Dictionary = dst_sim.sample_log[0]
		_assert(String(dl0.get("kind", "")) == String(sl0.get("kind", "")), "sample_log[0].kind exact match", failures)
		_assert(String(dl0.get("station", "")) == String(sl0.get("station", "")), "sample_log[0].station exact match", failures)
		_assert(String(dl0.get("summary", "")) == String(sl0.get("summary", "")), "sample_log[0].summary exact match", failures)

	src_root.free()
	dst_root.free()


# ==============================================================================
# TEST 2: COMPATIBILITY MATRIX & CORRUPT JSON RESILIENCE
# ==============================================================================

func _test_compatibility_and_corrupt_files(failures: Array[String]) -> void:
	print("[Test 2] SaveManager.check_compatibility() & corrupt file handling...")

	var c_ok: Dictionary = SaveManagerScript.check_compatibility({
		"game_version": "0.3.0-alpha",
		"save_schema_version": 1,
		"min_compatible_schema": 1,
	})
	_assert(int(c_ok["status"]) == SaveManagerScript.CompatStatus.COMPATIBLE, "Schema v1 -> COMPATIBLE", failures)
	_assert(bool(c_ok["can_load"]) == true, "Schema v1 -> can_load == true", failures)

	var c_new: Dictionary = SaveManagerScript.check_compatibility({
		"game_version": "9.9.0",
		"save_schema_version": 99,
		"min_compatible_schema": 99,
	})
	_assert(int(c_new["status"]) == SaveManagerScript.CompatStatus.INCOMPATIBLE_TOO_NEW, "Schema v99 -> INCOMPATIBLE_TOO_NEW", failures)
	_assert(bool(c_new["can_load"]) == false, "Schema v99 -> can_load == false", failures)

	var c_old: Dictionary = SaveManagerScript.check_compatibility({
		"game_version": "0.0.1-proto",
		"save_schema_version": 0,
	})
	_assert(int(c_old["status"]) == SaveManagerScript.CompatStatus.INCOMPATIBLE_TOO_OLD, "Schema v0 -> INCOMPATIBLE_TOO_OLD", failures)
	_assert(bool(c_old["can_load"]) == false, "Schema v0 -> can_load == false", failures)

	var c_empty: Dictionary = SaveManagerScript.check_compatibility({})
	_assert(int(c_empty["status"]) == SaveManagerScript.CompatStatus.CORRUPT, "Empty header -> CORRUPT", failures)
	_assert(bool(c_empty["can_load"]) == false, "Empty header -> can_load == false", failures)

	# Write malformed JSON to disk and ensure read_save_file & load_game handle cleanly with zero crash
	SaveManagerScript.ensure_save_dir(TEST_SAVE_DIR)
	var corrupt_path: String = SaveManagerScript.get_save_path("corrupt_test", TEST_SAVE_DIR)
	var f := FileAccess.open(ProjectSettings.globalize_path(corrupt_path), FileAccess.WRITE)
	_assert(f != null, "Created malformed JSON fixture on disk", failures)
	if f != null:
		f.store_string("{ \"game_version\": \"0.3.0-alpha\", BROKEN_JSON !!! ")
		f.close()

	var read_bad: Dictionary = SaveManagerScript.read_save_file(corrupt_path)
	_assert(bool(read_bad["ok"]) == false, "Malformed JSON -> read_save_file returns ok == false", failures)
	_assert(int(read_bad["compat"]["status"]) == SaveManagerScript.CompatStatus.CORRUPT, "Malformed JSON -> CompatStatus.CORRUPT", failures)

	var scene := _make_mock_scene()
	var load_bad: Dictionary = SaveManagerScript.load_game("corrupt_test", scene["root"], TEST_SAVE_DIR)
	_assert(bool(load_bad["ok"]) == false, "Malformed JSON -> load_game safely refuses with ok == false", failures)
	scene["root"].free()


# ==============================================================================
# TEST 3: LISTING, SORTING, AUTOSAVE, SANITIZATION & DELETE
# ==============================================================================

func _test_listing_autosave_and_delete(failures: Array[String]) -> void:
	print("[Test 3] sanitize_slot_id(), list_saves(), get_latest_compatible_save(), autosave(), delete_save()...")
	_cleanup_test_dir()

	_assert(SaveManagerScript.sanitize_slot_id("../Evil Slot!! / Name") == "evil_slot_name",
		"sanitize_slot_id strips path traversal & symbols", failures)
	_assert(SaveManagerScript.sanitize_slot_id("   ") == "slot_1",
		"sanitize_slot_id falls back cleanly on blank input", failures)

	var scene := _make_mock_scene()
	var root: Node = scene["root"]
	var clock: Node = scene["clock"]

	# Save older slot (2026-12-10)
	clock.call("set_time", 2, 600.0)
	var p_old: Dictionary = SaveManagerScript.collect_scene_state(root, "slot_old", "Sol 2 Early")
	p_old["saved_at_utc"] = "2026-12-10T10:00:00Z"
	SaveManagerScript.save_payload("slot_old", p_old, TEST_SAVE_DIR)

	# Save newer compatible slot (2026-12-11)
	clock.call("set_time", 6, 720.0)
	var p_new: Dictionary = SaveManagerScript.collect_scene_state(root, "slot_new", "Sol 6 Mid")
	p_new["saved_at_utc"] = "2026-12-11T15:30:00Z"
	SaveManagerScript.save_payload("slot_new", p_new, TEST_SAVE_DIR)

	# Save even newer INCOMPATIBLE v99 slot (2026-12-12)
	var p_future: Dictionary = SaveManagerScript.collect_scene_state(root, "slot_future", "Future Build v99")
	p_future["saved_at_utc"] = "2026-12-12T23:59:59Z"
	p_future["save_schema_version"] = 99
	p_future["min_compatible_schema"] = 99
	SaveManagerScript.save_payload("slot_future", p_future, TEST_SAVE_DIR)

	# Write a .bak.json file that list_saves() MUST ignore
	var bak_abs := ProjectSettings.globalize_path(TEST_SAVE_DIR + "/slot_old.v1.bak.json")
	var bf := FileAccess.open(bak_abs, FileAccess.WRITE)
	if bf != null:
		bf.store_string("{\"save_schema_version\": 1}")
		bf.close()

	var listed: Array[Dictionary] = SaveManagerScript.list_saves(TEST_SAVE_DIR)
	_assert(listed.size() == 3, "list_saves() finds 3 saves and excludes .bak.json (got %d)" % listed.size(), failures)
	if listed.size() == 3:
		_assert(String(listed[0]["slot_id"]) == "slot_future", "list_saves()[0] is newest (slot_future)", failures)
		_assert(String(listed[1]["slot_id"]) == "slot_new", "list_saves()[1] is second newest (slot_new)", failures)
		_assert(String(listed[2]["slot_id"]) == "slot_old", "list_saves()[2] is oldest (slot_old)", failures)

	# get_latest_compatible_save() must skip slot_future (v99) and pick slot_new!
	var latest: Dictionary = SaveManagerScript.get_latest_compatible_save(TEST_SAVE_DIR)
	_assert(String(latest.get("slot_id", "")) == "slot_new", "get_latest_compatible_save() skips v99 and returns slot_new", failures)

	# autosave() writes rolling "autosave" slot with Sol label
	clock.call("set_time", 9, 540.0)
	var auto_res: Dictionary = SaveManagerScript.autosave(root, TEST_SAVE_DIR)
	_assert(bool(auto_res.get("ok", false)), "autosave() succeeds", failures)
	_assert(String(auto_res.get("slot_id", "")) == "autosave", "autosave() uses 'autosave' slot_id", failures)
	_assert(String(auto_res.get("label", "")) == "Auto-Save (Sol 9)", "autosave() sets 'Auto-Save (Sol 9)' label", failures)

	# delete_save() removes slot cleanly
	_assert(SaveManagerScript.save_exists("slot_old", TEST_SAVE_DIR) == true, "save_exists('slot_old') returns true before delete", failures)
	_assert(SaveManagerScript.delete_save("slot_old", TEST_SAVE_DIR) == true, "delete_save('slot_old') returns true", failures)
	_assert(SaveManagerScript.save_exists("slot_old", TEST_SAVE_DIR) == false, "save_exists('slot_old') returns false after delete", failures)
	_assert(SaveManagerScript.delete_save("slot_old", TEST_SAVE_DIR) == false, "delete_save('slot_old') second call returns false", failures)
	var listed_after: Array[Dictionary] = SaveManagerScript.list_saves(TEST_SAVE_DIR)
	_assert(listed_after.size() == 3, "list_saves() reflects deletion (autosave + slot_future + slot_new = 3)", failures)

	root.free()


# ==============================================================================
# TEST 4: SAVE_EXISTS() & STARSHIP SHIP 4 ARRIVAL SPAWN GEOMETRY
# ==============================================================================

func _test_save_exists_and_starship_arrival_spawn(failures: Array[String]) -> void:
	print("[Test 4] SaveManager.save_exists() & Starship Ship 4 elevator foot arrival spawn...")
	_assert(SaveManagerScript.save_exists("nonexistent_slot_xyz", TEST_SAVE_DIR) == false,
		"save_exists() returns false for missing slot", failures)

	var spawn: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
	var pos_arr: Array = spawn.get("pos", [])
	_assert(pos_arr.size() == 3, "Starship arrival spawn provides 3-element pos array", failures)
	var pos: Vector3 = spawn.get("pos_vec3", Vector3.ZERO)
	_assert_near(pos.x, float(pos_arr[0]), EPS, "pos_vec3.x matches pos[0]", failures)
	_assert_near(pos.y, float(pos_arr[1]), EPS, "pos_vec3.y matches pos[1]", failures)
	_assert_near(pos.z, float(pos_arr[2]), EPS, "pos_vec3.z matches pos[2]", failures)

	# Must sit flush on the sintered basalt touchdown pad 2 (r < 15.5 m from (360, 300), y >= 0.54)
	var pad_xz := Vector2(360.0, 300.0)
	var rel_pad := Vector2(pos.x - pad_xz.x, pos.z - pad_xz.y)
	var pad_r := rel_pad.length()
	_assert(pad_r < 15.5 and pad_r > 5.0,
		"Starship spawn is on sintered pad outside hull (r = %.2f m, valid 5.0..15.5 m)" % pad_r, failures)
	_assert(pos.y >= 0.54 and pos.y <= 0.65,
		"Starship spawn y = %.2f m is flush on sintered basalt pad (>= 0.54 m)" % pos.y, failures)

	# Transform back to Starship_Ship4 local space to verify clearance from all 6 landing legs & crew lift truss
	var dir_outpost := (-pad_xz).normalized()
	var ship_yaw := atan2(dir_outpost.x, dir_outpost.y)
	var inv_ship_basis := Basis(Vector3.UP, ship_yaw).transposed()
	var local_p := inv_ship_basis * Vector3(rel_pad.x, pos.y - 0.54, rel_pad.y)

	# Crew lift truss collider: center (1.48, _, 5.12), half-size (0.80, _, 0.80), player capsule r=0.35
	var lift_dx := maxf(0.0, absf(local_p.x - 1.48) - 0.80)
	var lift_dz := maxf(0.0, absf(local_p.z - 5.12) - 0.80)
	var lift_clear := Vector2(lift_dx, lift_dz).length()
	_assert(lift_clear > 0.50 and Vector2(local_p.x - 1.48, local_p.z - 5.12).length() < 4.0,
		"Starship spawn is right beside crew lift exit yet clear of truss collider (clear=%.2f m)" % lift_clear, failures)

	# 6 Landing leg footpad colliders: 60 deg spacing starting at 30 deg, r = 6.35 m, box half-size 0.95 m
	var min_leg_clear := 999.0
	for li in range(6):
		var lang := deg_to_rad(30.0 + float(li) * 60.0)
		var fx := cos(lang) * 6.35
		var fz := sin(lang) * 6.35
		var ldx := maxf(0.0, absf(local_p.x - fx) - 0.95)
		var ldz := maxf(0.0, absf(local_p.z - fz) - 0.95)
		min_leg_clear = minf(min_leg_clear, Vector2(ldx, ldz).length())
	_assert(min_leg_clear > 0.50,
		"Starship spawn strictly clears all 6 landing leg footpad colliders (min clear=%.2f m)" % min_leg_clear, failures)

	# Facing direction must look out across the pad toward the outpost (0, 0)
	var yaw := float(spawn.get("yaw", 0.0))
	var fwd := Vector2(-sin(yaw), -cos(yaw)).normalized()
	var to_outpost := Vector2(-pos.x, -pos.z).normalized()
	_assert(fwd.dot(to_outpost) > 0.99,
		"Starship spawn yaw faces outward toward Arcadia Planitia outpost (dot=%.4f)" % fwd.dot(to_outpost), failures)


# ==============================================================================
# TEST 5: TUTORIAL SKIP / DEPLOY -> MARS SOL 1 LIVE SCENE HANDOFF REGRESSION
# ==============================================================================

func _test_tutorial_skip_to_mars_handoff(failures: Array[String]) -> void:
	print("[Test 5] Earth Tutorial Skip/Deploy -> Mars Sol 1 handoff (bypasses Main Menu & spawns at Ship 4)...")
	SaveManagerScript.request_main_menu_boot()

	# 1. Invoke EarthTutorialController.deploy_to_mars(false) directly (exact call from Welcome Skip,
	#    Top-Right [F8] HUD button, F8 hotkey, Harlan Dialogue Skip, and Pause Menu Skip)
	var tut_ctrl: Node = EarthTutorialControllerScript.new()
	tut_ctrl.call("deploy_to_mars", false)
	_assert(SaveManagerScript.has_pending_mars_launch(),
		"EarthTutorialController.deploy_to_mars(false) queues pending Mars launch in SaveManager", failures)
	_assert(SaveManagerScript.skip_menu_on_next_boot and SaveManagerScript.spawn_at_starship_on_next_boot,
		"deploy_to_mars(false) sets skip_menu_on_next_boot & spawn_at_starship_on_next_boot", failures)
	tut_ctrl.free()

	# 2. Instantiate res://scenes/main.tscn and let _ready() + deferred startup settle
	var packed: PackedScene = load(MARS_MAIN_SCENE) as PackedScene
	_assert(packed != null, "Loaded res://scenes/main.tscn cleanly", failures)
	if packed == null:
		SaveManagerScript.request_main_menu_boot()
		return

	var main_root: Node = packed.instantiate()
	_assert(main_root != null, "Instantiated Main scene cleanly", failures)
	root.add_child(main_root)

	await process_frame
	await process_frame

	var menu_ctrl := main_root.get_node_or_null("MainMenuController")
	var player := main_root.get_node_or_null("WalkPlayer") as CharacterBody3D
	var player_cam := main_root.get_node_or_null("WalkPlayer/Pivot/Camera3D") as Camera3D
	var vignette_cam := main_root.get_node_or_null("MenuVignetteCam") as Camera3D

	_assert(menu_ctrl != null and player != null and player_cam != null,
		"Main scene has MainMenuController, WalkPlayer, and WalkPlayer/Pivot/Camera3D", failures)

	if menu_ctrl != null:
		_assert(not bool(menu_ctrl.call("is_menu_or_pause_open")),
			"MainMenuController is in active gameplay mode (NOT kicked to Main Menu!)", failures)
		_assert(not bool(menu_ctrl.call("is_main_menu_open")),
			"MainMenuController.is_main_menu_open() == false", failures)
		var splash_node := menu_ctrl.get("_splash_root") as Control
		var mm_node := menu_ctrl.get("_main_menu_root") as Control
		var pause_node := menu_ctrl.get("_pause_menu_root") as Control
		var arr_node := menu_ctrl.get("_arrival_root") as Control
		_assert(splash_node != null and not splash_node.visible, "SplashScreen is hidden", failures)
		_assert(mm_node != null and not mm_node.visible, "MainMenu overlay is hidden", failures)
		_assert(pause_node != null and not pause_node.visible, "PauseMenu overlay is hidden", failures)
		_assert(arr_node != null and not arr_node.visible, "ArrivalCard overlay is hidden on direct skip", failures)

	# 3. Verify player camera active (NOT MenuVignetteCam) & player spawned at Ship 4's elevator foot!
	_assert(vignette_cam == null or not vignette_cam.current,
		"MenuVignetteCam is inactive during direct Mars arrival", failures)
	if player_cam != null:
		_assert(player_cam.current, "WalkPlayer/Pivot/Camera3D is current active camera", failures)
	if player != null:
		var expected: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
		var exp_pos: Vector3 = expected["pos_vec3"] as Vector3
		var exp_yaw: float = float(expected["yaw"])
		var dist := player.global_position.distance_to(exp_pos)
		_assert(dist < 0.05,
			"WalkPlayer spawned at Starship Ship 4 elevator foot (dist=%.4f m, pos=%s)" % [dist, str(player.global_position)], failures)
		var yaw_err := absf(float(player.get("_yaw")) - exp_yaw)
		_assert(yaw_err < 0.02,
			"WalkPlayer yaw faces outward from Ship 4 toward habs (err=%.4f rad)" % yaw_err, failures)
		_assert(bool(player.get("_captured")) and player.is_physics_processing(),
			"WalkPlayer is captured and physics-active on arrival", failures)

	# 4. Verify one-shot arrival flags were cleanly consumed & Return to Main Menu still works afterwards!
	_assert(not SaveManagerScript.has_pending_mars_launch(),
		"One-shot SaveManager arrival flags were cleanly consumed on startup", failures)
	if menu_ctrl != null:
		menu_ctrl.call("return_to_main_menu")
		_assert(bool(menu_ctrl.call("is_main_menu_open")),
			"Esc -> Return to Main Menu still opens Main Menu cleanly after arrival", failures)

	main_root.queue_free()
	await process_frame
	SaveManagerScript.request_main_menu_boot()
