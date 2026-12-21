extends SceneTree
## Comprehensive unit & integration verification for MartianEconomy (Phase 1 Core Gameplay Loop):
## Tariffs, ROSA TOU COGS, Sol 1-60 Shadow Billing vs Sol 61+ Live Billing, Grade A/B/C Produce,
## 4 Pricing Bands, Store Requisition, Inbox Dispatches, FIRST_MARS_SPROUT Grant, 11-Crew Favors,
## Basalt Wool R&D Chain, Who-Eats-First Branches, Ship-6 Rebates, Transit Drift, and Save/Load!

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const MartianEconomyScript := preload("res://scripts/core/martian_economy.gd")
const SaveManagerScript := preload("res://scripts/core/save_manager.gd")


func _init() -> void:
	var failures: Array[String] = []
	_test_tariffs_shadow_billing_and_sol60_cliff(failures)
	_test_cogs_optimization_and_rosa_tou(failures)
	_test_produce_grading_pricing_bands_and_compost(failures)
	_test_first_mars_sprout_inbox_grant_and_goodwill(failures)
	_test_basalt_wool_quest_chain_and_all_11_crew(failures)
	_test_who_eats_first_both_branches_and_meridian_27y(failures)
	_test_ship6_manifest_displacement_and_rebates(failures)
	_test_transit_probe_drift_and_earth_mode_suppression(failures)
	_test_m3_edl_scarcity_ship06_cart_synodic_and_crew_requests(failures)
	_test_economy_save_load_and_legacy_compat(failures)

	if failures.is_empty():
		print("PASS: all MartianEconomy verification checks succeeded.")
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


func _test_tariffs_shadow_billing_and_sol60_cliff(failures: Array[String]) -> void:
	print("[Eco Test 1] Exact Meridian tariffs, Sol 1-60 TIST shadow billing, Sol 61 live burn & sump dump...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	_assert(eco != null and eco.enabled, "HydroSim attaches active MartianEconomy on Mars start", failures)
	_assert(absf(eco.cash_balance - 45000.0) < 0.01, "Starts Sol 1 with $45,000 TIST Discretionary Balance", failures)
	_assert(absf(MartianEconomyScript.POWER_FISSION_RATE - 146.04) < 0.01 and absf(MartianEconomyScript.POWER_ROSA_TOU_RATE - 106.63) < 0.01, "Exact Meridian power tariffs ($146.04 fission / $106.63 ROSA TOU)", failures)
	_assert(absf(MartianEconomyScript.WATER_DI_RATE - 212.11) < 0.01 and absf(MartianEconomyScript.LEASE_RATE_PER_SOL - 11161.0) < 0.01, "Exact Meridian water ($212.11/L) & lease ($11,161/sol) tariffs", failures)
	_assert(absf(MartianEconomyScript.PLUG_COST_EARTH - 227.70) < 0.01 and absf(MartianEconomyScript.PLUG_COST_AUTOCLAVED - 36.66) < 0.01 and absf(MartianEconomyScript.PLUG_COST_BASALT - 6.46) < 0.01, "Exact rockwool tariffs ($227.70 Earth / $36.66 auto / $6.46 basalt)", failures)

	# Run a 1-tier bench during Sol 1 (subsidy active): shadow bill rises, cash stays $45,000!
	var rk: String = sim.add_rack("rack_1tier", Vector3(3.0, -2.68, -3.0), 0.0)
	var res: String = sim.add_reservoir("sump_20l", rk, Vector3.ZERO)
	sim.add_light(rk, 0, 220.0, 2)
	sim.fill_reservoir_utility(res, 18.0)
	sim.set_pump_on(res, true)
	var cash_before_sol1: float = eco.cash_balance
	for _h in range(24):
		sim.step_hour(1.0)
	_assert(eco.is_subsidy_active() and absf(eco.cash_balance - cash_before_sol1) < 0.01, "Sol 1-60 TIST Commissioning Grant shields cash balance from utility/lease burn", failures)
	_assert(eco.shadow_billed_total > 10000.0 and eco.period_power_cost > 100.0 and eco.period_water_cost > 3000.0 and eco.period_lease_cost > 10000.0, "Shadow P&L accurately meters real power ($%.0f), water ($%.0f) & lease ($%.0f)" % [eco.period_power_cost, eco.period_water_cost, eco.period_lease_cost], failures)
	_assert(eco.power_kwh_rosa > 0.0 and eco.power_kwh_fission > 0.0, "Power meter splits Daytime ROSA kWh (%.2f) vs Night Fission kWh (%.2f)" % [eco.power_kwh_rosa, eco.power_kwh_fission], failures)

	# Dumping a fouled sump hits real salt loss immediately!
	var cash_before_dump: float = eco.cash_balance
	sim.dump_reservoir(res)
	_assert(eco.cash_balance < cash_before_dump - 1500.0 and eco.water_dumped_l >= 17.5 and eco.period_dumped_cost > 5000.0, "Fouled sump dump bills full DI water + Hoagland replacement ($%.0f total loss)" % eco.period_dumped_cost, failures)

	# Advance past Sol 60 cliff -> Sol 61+ deducts live lease, power & water against cash_balance!
	eco.current_sol = 61
	eco.last_processed_sol = 61
	sim.world_sol = 61
	sim.mars_clock_linked = true
	var cash_sol61_start: float = eco.cash_balance
	for _h in range(25):
		sim.step_hour(1.0)
	_assert(not eco.is_subsidy_active() and eco.cash_balance < cash_sol61_start - 10000.0, "Post-Sol 60 live billing deducts real lease & power from cash ($%.0f -> $%.0f)" % [cash_sol61_start, eco.cash_balance], failures)

	# Insolvency warning triggers cleanly below -$100,000 without crashing
	eco.cash_balance = -98000.0
	for _h in range(25):
		sim.step_hour(1.0)
	_assert(eco.insolvency_warning_active and eco.cash_balance < -100000.0, "Insolvency warning triggers cleanly below -$100,000 (cash=$%.0f)" % eco.cash_balance, failures)


func _test_cogs_optimization_and_rosa_tou(failures: Array[String]) -> void:
	print("[Eco Test 2] Live Projected Lettuce COGS ($29,167/kg Day-1 -> ROSA TOU / Autoclave / Basalt / Brackets < $9,583/kg)...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	var rk1: String = sim.add_rack("rack_1tier", Vector3(3.0, -2.68, -3.0), 0.0)
	var led1: String = sim.add_light(rk1, 0, 220.0, 2)
	# Put LED on nighttime fission schedule (20:00..05:00 = 0% ROSA TOU overlap!)
	sim.set_light_schedule(led1, 20.0, 9.0)
	var cogs_night: Dictionary = eco.get_projected_cogs_breakdown()
	_assert(absf(float(cogs_night["total_per_kg"]) - 29167.0) < 120.0 and not bool(cogs_night["beats_meridian"]), "Day-1 unoptimized lettuce COGS lands at ~$29,167/kg (got $%.0f/kg)" % float(cogs_night["total_per_kg"]), failures)

	# Shift LED schedule to Cal's Daytime 08:00-17:00 ROSA TOU -> immediate ~$1,680/kg drop!
	sim.apply_rosa_daytime_tou_schedule(9.0)
	var cogs_tou: Dictionary = eco.get_projected_cogs_breakdown()
	var tou_savings := float(cogs_night["power_per_kg"]) - float(cogs_tou["power_per_kg"])
	_assert(tou_savings > 1500.0 and absf(float(cogs_tou["rosa_tou_fraction"]) - 1.0) < 0.01, "Shifting LED to 08:00-17:00 ROSA TOU immediately cuts power COGS by $%.0f/kg" % tou_savings, failures)

	# Autoclave reuse drops plug unit cost $227.70 -> $36.66 (-84%)
	sim.total_plugs_autoclaved = 26
	var cogs_auto: Dictionary = eco.get_projected_cogs_breakdown()
	_assert(absf(float(cogs_auto["plug_unit_cost"]) - 36.66) < 0.05 and float(cogs_auto["plug_salt_per_kg"]) < float(cogs_tou["plug_salt_per_kg"]) - 1000.0, "Autoclaving plugs drops plug COGS cleanly ($%.0f -> $%.0f/kg)" % [float(cogs_tou["plug_salt_per_kg"]), float(cogs_auto["plug_salt_per_kg"])], failures)

	# Full Mid-Alpha optimization: 2-tier rack + Nadya brackets + Martian Basalt Wool + Ollie v2.0 + Keiko compost -> BEATS $9,583/kg!
	sim.add_rack("rack_2tier", Vector3(6.0, -2.68, -3.0), 0.0)
	eco.unlocks["vertical_brackets_unlocked"] = true
	eco.unlocks["basalt_wool_unlocked"] = true
	eco.unlocks["doser_v2_firmware"] = true
	eco.unlocks["keiko_compost_credit"] = true
	var cogs_opt: Dictionary = eco.get_projected_cogs_breakdown()
	_assert(bool(cogs_opt["beats_meridian"]) and float(cogs_opt["total_per_kg"]) < MartianEconomyScript.MERIDIAN_SHADOW_BENCHMARK, "Full Mid-Alpha optimization beats Meridian's $9,583/kg shadow benchmark (got $%.0f/kg!)" % float(cogs_opt["total_per_kg"]), failures)


func _test_produce_grading_pricing_bands_and_compost(failures: Array[String]) -> void:
	print("[Eco Test 3] Grade A/B/C produce grading, 4 pricing bands, demand elasticity & Keiko compost credit...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	var rk: String = sim.add_rack("rack_1tier", Vector3(3.0, -2.68, -3.0), 0.0)
	var res: String = sim.add_reservoir("sump_20l", rk, Vector3.ZERO)
	var ch: String = sim.add_channel(rk, 0, res, 4)

	# Plant 3 lettuce heads with crisp Grade A, mild-tipburn Grade B, and necrotic Grade C physiology
	var pid_a: String = sim.seed_site(ch, 0, "lettuce")
	var pid_b: String = sim.seed_site(ch, 1, "lettuce")
	var pid_c: String = sim.seed_site(ch, 2, "lettuce")
	for pid in [pid_a, pid_b, pid_c]:
		sim.plants[pid]["dry_kg"] = 0.010
		sim.plants[pid]["tissue_water_kg"] = 0.190 # 200 g fresh
		sim.plants[pid]["stage"] = "harvestable"
	sim.plants[pid_b]["tipburn"] = 0.28 # Grade B
	sim.plants[pid_c]["damage"] = 0.55  # Grade C

	var ha: Dictionary = sim.harvest_site(ch, 0)
	var hb: Dictionary = sim.harvest_site(ch, 1)
	var hc: Dictionary = sim.harvest_site(ch, 2)
	_assert(String(ha["grade"]) == "A" and String(hb["grade"]) == "B" and String(hc["grade"]) == "C", "Physiological grading classifies healthy=A, tipburn=B, necrotic=C (got %s/%s/%s)" % [String(ha["grade"]), String(hb["grade"]), String(hc["grade"])], failures)
	_assert(float(eco.inventory["lettuce"]["A"]) > 0.19 and float(eco.inventory["lettuce"]["B"]) > 0.19 and float(eco.inventory["lettuce"]["C"]) > 0.05, "Graded harvest kg stocked cleanly in economy.inventory", failures)

	# Grade C cannot be sold as human food -> compost_grade_c pays $850/kg reclaimed salt credit!
	var bad_sell: Dictionary = eco.sell_produce("lettuce", "C", 0.05)
	_assert(not bool(bad_sell["ok"]), "Grade C biomass cleanly blocked from human galley sale", failures)
	var comp: Dictionary = eco.compost_grade_c("lettuce")
	_assert(bool(comp["ok"]) and float(comp["credit_usd"]) > 50.0 and bool(eco.unlocks["keiko_compost_credit"]), "Keiko bio-recovery paid $%.2f salt credit for Grade C biomass" % float(comp["credit_usd"]), failures)

	# Verify all 4 pricing bands relative to $9,583/kg lettuce benchmark
	_assert(String(eco.set_crop_price("lettuce", 3500.0)["band"]) == "loss_leader", "$3,500/kg lettuce classifies as loss_leader", failures)
	_assert(String(eco.set_crop_price("lettuce", 5500.0)["band"]) == "crew_friendly", "$5,500/kg lettuce classifies as crew_friendly", failures)
	_assert(String(eco.set_crop_price("lettuce", 8000.0)["band"]) == "commercial", "$8,000/kg lettuce classifies as commercial", failures)
	_assert(String(eco.set_crop_price("lettuce", 11000.0)["band"]) == "overpriced", "$11,000/kg lettuce classifies as overpriced", failures)

	# Compare Grade A vs Grade B unit price (0.70x) & goodwill boost on crew_friendly vs penalty on overpriced
	eco.set_crop_price("lettuce", 5500.0) # crew_friendly
	var gw_before: int = int(eco.crew_state["nadya"]["goodwill"])
	var sa: Dictionary = eco.sell_produce("lettuce", "A", 0.10)
	var sb: Dictionary = eco.sell_produce("lettuce", "B", 0.10)
	_assert(bool(sa["ok"]) and bool(sb["ok"]) and absf(float(sb["unit_price"]) - float(sa["unit_price"]) * 0.70) < 0.1, "Grade B pays exact 0.70x Grade A unit price ($%.0f vs $%.0f)" % [float(sb["unit_price"]), float(sa["unit_price"])], failures)
	_assert(int(eco.crew_state["nadya"]["goodwill"]) > gw_before, "Crew-friendly pricing boosts outpost crew goodwill (%d -> %d)" % [gw_before, int(eco.crew_state["nadya"]["goodwill"])], failures)

	# Overpriced sale triggers demand collapse & goodwill penalty
	eco.inventory["lettuce"]["A"] = 2.0
	eco.set_crop_price("lettuce", 12000.0)
	var gw_pre_gouge: int = int(eco.crew_state["nadya"]["goodwill"])
	var sg: Dictionary = eco.sell_produce("lettuce", "A", 2.0)
	_assert(bool(sg["ok"]) and float(sg["sold_kg"]) < 0.50 and int(eco.crew_state["nadya"]["goodwill"]) < gw_pre_gouge, "Overpriced lettuce collapses demand (sold %.2f/2.00 kg) and reduces goodwill" % float(sg["sold_kg"]), failures)


func _test_first_mars_sprout_inbox_grant_and_goodwill(failures: Array[String]) -> void:
	print("[Eco Test 4] Sol 1-3 scheduled inbox dispatches & formal FIRST_MARS_SPROUT +$25k press grant + +25 kg SHIP-06 mass + signal...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	_assert(eco.get_unread_count() >= 2 and eco.delivered_message_ids.has("sol1_cal_tariff") and eco.delivered_message_ids.has("sol1_meridian_dare"), "Sol 1 delivers Cal's TOU notice & Meridian's $29,167/kg dare", failures)

	var sim_sig_events: Array[Dictionary] = []
	var eco_sig_events: Array[Dictionary] = []
	sim.first_sprout_on_mars_achieved.connect(func(info: Dictionary): sim_sig_events.append(info))
	eco.first_sprout_on_mars_achieved.connect(func(info: Dictionary): eco_sig_events.append(info))

	var bid: String = sim.add_germination_bath(Vector3(4.0, -2.68, -3.0), 0.0, "floor", "", -1, 2.8)
	sim.set_bath_aerator(true, bid)
	sim.set_bath_light(true, bid)
	sim.sow_bath_count(15, bid, "lettuce")
	_assert(eco.delivered_message_ids.has("evt_rockwool_shock"), "First Mars sow delivers $227.70 rockwool sticker-shock inbox alert", failures)

	var cash_pre: float = eco.cash_balance
	var keiko_pre: int = int(eco.crew_state["keiko"]["goodwill"])
	var max_kg_pre: float = eco.get_ship06_max_mass_kg()
	var skip: Dictionary = sim.bunk_skip(48.0)
	_assert(bool(skip["interrupted"]) and sim.first_mars_sprout_logged and sim.first_sprout_recorded and eco.first_sprout_recorded, "bunk_skip stopped on formal FIRST_MARS_SPROUT milestone", failures)
	_assert(eco.delivered_message_ids.has("evt_first_mars_sprout") and eco.tist_media_dispatches.size() == 1, "FIRST_MARS_SPROUT auto-delivered formal TIST Media Dispatch", failures)
	_assert(absf(eco.cash_balance - (cash_pre + 25000.0)) < 0.01, "FIRST_MARS_SPROUT credited exact +$25,000 TIST Press Grant", failures)
	_assert(absf(eco.get_ship06_max_mass_kg() - (max_kg_pre + 25.0)) < 0.01 and absf(eco.ship06_bonus_mass_kg - 25.0) < 0.01, "FIRST_MARS_SPROUT awarded +25.0 kg bonus SHIP-06 cargo mass (120 -> 145 kg)", failures)
	_assert(sim_sig_events.size() == 1 and eco_sig_events.size() == 1 and bool(eco_sig_events[0].get("crew_rally", false)), "first_sprout_on_mars_achieved signal emitted on both HydroSim & MartianEconomy with crew_rally=true", failures)
	_assert(eco.first_sprout_crop == "lettuce" and eco.first_sprout_sol > 1.0 and eco.first_sprout_container != "", "Recorded exact first_sprout_sol (%.2f), crop (%s) & container (%s)" % [eco.first_sprout_sol, eco.first_sprout_crop, eco.first_sprout_container], failures)
	_assert(int(eco.crew_state["keiko"]["goodwill"]) == keiko_pre + 8, "FIRST_MARS_SPROUT granted +8 goodwill across crew (Keiko %d -> %d)" % [keiko_pre, int(eco.crew_state["keiko"]["goodwill"])], failures)

	# Verify Sol 2 Samira & Sol 3 Harlan dispatches fire as Sols roll over
	sim.bunk_skip_sols(3.0)
	_assert(eco.delivered_message_ids.has("sol2_samira_clearance") and eco.delivered_message_ids.has("sol3_harlan_touchdown"), "Sol 2 Samira & Sol 3 Harlan 'Check Crate #3' emails delivered automatically", failures)


func _test_basalt_wool_quest_chain_and_all_11_crew(failures: Array[String]) -> void:
	print("[Eco Test 5] All 11 crew dialogue/actions + full Kwame -> Mei -> Tessa -> $6.46/plug Martian Basalt Wool chain...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	_assert(eco.get_all_crew_status().size() == 11, "All 11 outpost crew registered in crew_state", failures)

	# Verify store rockwool pack starts at Earth price ($6,831 = 30 x $227.70)
	var cat0: Array[Dictionary] = eco.get_store_catalog()
	var rwk_price0 := 0.0
	for it in cat0:
		if String(it["id"]) == "rockwool_pack_30":
			rwk_price0 = float(it["price"])
	_assert(absf(rwk_price0 - 6831.0) < 0.5, "Store 30-pack rockwool starts at Earth volumetric tariff ($%.2f)" % rwk_price0, failures)

	# Full Kwame -> Mei Batch #1 ($1,500) -> Tessa Assay -> Mei Batch #2 ($1,200) -> $6.46/plug Basalt Wool!
	_assert(bool(eco.execute_npc_action("kwame", "start_basalt_sourcing")["ok"]), "Kwame started high-plagioclase basalt sourcing", failures)
	var cash_b1: float = eco.cash_balance
	_assert(bool(eco.execute_npc_action("mei", "fund_kiln_batch1")["ok"]) and absf(eco.cash_balance - (cash_b1 - 1500.0)) < 0.01, "Mei Batch #1 funded for $1,500 daytime kiln power", failures)
	_assert(bool(eco.execute_npc_action("tessa", "assay_basalt_batch1")["ok"]), "Tessa assayed Batch #1 CaO/FeO pH spike", failures)
	var cash_b2: float = eco.cash_balance
	_assert(bool(eco.execute_npc_action("mei", "fund_kiln_batch2")["ok"]) and absf(eco.cash_balance - (cash_b2 - 1200.0)) < 0.01, "Mei Batch #2 funded for $1,200 -> Martian Basalt Wool UNLOCKED!", failures)
	_assert(bool(eco.unlocks["basalt_wool_unlocked"]) and absf(eco.get_active_plug_unit_cost() - 6.46) < 0.01, "Plug cost dropped permanently to $6.46/plug (-97.2%!)", failures)

	# Buying 30-pack rockwool in Store now costs $193.80 and delivers +30 sterile plugs to HydroSim!
	var plugs_pre: int = sim.sterile_rockwool_plugs
	var buy_res: Dictionary = eco.buy_store_item("rockwool_pack_30")
	_assert(bool(buy_res["ok"]) and absf(float(buy_res["price"]) - 193.80) < 0.05 and sim.sterile_rockwool_plugs == plugs_pre + 30, "Store 30-pack now costs $193.80 ($6.46/plug) and delivered +30 sterile plugs", failures)

	# Ollie probe cable fix zeroes transit probe drift + builds goodwill -> flash Doser v2.0
	_assert(sim.transit_probe_drift and absf(float(sim.handheld_probe["ph_drift"]) - (-0.65)) < 0.01, "Mars start has -0.65 pH EDL transit probe drift", failures)
	_assert(bool(eco.execute_npc_action("ollie", "fix_probe_cable")["ok"]) and not sim.transit_probe_drift and absf(float(sim.handheld_probe["ph_drift"])) < 0.001, "Ollie's probe cable fix cleanly clears Sol-1 transit pH drift", failures)
	_assert(bool(eco.execute_npc_action("ollie", "flash_doser_v2")["ok"]) and bool(eco.unlocks["doser_v2_firmware"]), "Ollie goodwill >= 60 unlocked Phase-Aware Doser v2.0 firmware", failures)

	# Tessa perchlorate clearance -> unlocks Samira $6,500/kg wellness order
	_assert(not bool(eco.execute_npc_action("samira", "samira_wellness_order")["ok"]), "Samira wellness order cleanly gated until Tessa signs perchlorate clearance", failures)
	_assert(bool(eco.execute_npc_action("tessa", "free_baseline_assay")["ok"]) and bool(eco.execute_npc_action("tessa", "sign_perchlorate_clearance")["ok"]), "Tessa ran free baseline assay & signed perchlorate clearance", failures)
	_assert(bool(eco.execute_npc_action("samira", "samira_wellness_order")["ok"]) and bool(eco.unlocks["samira_wellness_order"]), "Samira activated $6,500/kg Medbay Wellness standing order", failures)

	# Cal, Nadya, Elena, Mateo, Lukas actions + greeting audit (zero ASCII '>=' or '<=')
	_assert(bool(eco.execute_npc_action("cal", "get_rosa_tou_sheet")["ok"]), "Cal unlocked Daytime ROSA TOU schedule sheet", failures)
	_assert(bool(eco.execute_npc_action("nadya", "repair_transit_bracket")["ok"]), "Nadya repaired transit bracket", failures)
	eco.adjust_goodwill("nadya", 20)
	_assert(bool(eco.execute_npc_action("nadya", "unlock_vertical_brackets")["ok"]) and absf(eco.get_active_lease_per_sol() - 11161.0 * 0.65) < 1.0, "Nadya vertical brackets cut suite lease overhead -35%", failures)
	_assert(bool(eco.execute_npc_action("elena", "elena_cortisol_grant")["ok"]), "Elena Aegis biophilia study activated", failures)
	_assert(bool(eco.execute_npc_action("mateo", "mateo_taco_tomatoes")["ok"]), "Mateo cherry tomato standing order activated", failures)
	_assert(bool(eco.execute_npc_action("lukas", "lukas_potato_reserve")["ok"]), "Lukas potato standing order & SPE alerts activated", failures)

	var any_ascii_cmp := false
	for cid in MartianEconomyScript.CREW_ROSTER_META:
		var inter: Dictionary = eco.get_npc_interaction(cid)
		var gtxt := String(inter.get("greeting", ""))
		if gtxt.find(">=") >= 0 or gtxt.find("<=") >= 0:
			any_ascii_cmp = true
		for act: Dictionary in inter.get("actions", []):
			var rtxt := String(act.get("reason", "")) + String(act.get("label", ""))
			if rtxt.find(">=") >= 0 or rtxt.find("<=") >= 0:
				any_ascii_cmp = true
	_assert(not any_ascii_cmp, "All 11 crew greetings & action labels contain zero ASCII '>=' or '<='", failures)


func _test_who_eats_first_both_branches_and_meridian_27y(failures: Array[String]) -> void:
	print("[Eco Test 6] 'Who Eats First?' dilemma (Elena buyout vs Hab 1 pioneer dinner) & Meridian '27 years' call...")
	# Branch A: Elena $12,000/kg buyout
	var sim_a = HydroSimScript.new()
	var eco_a = sim_a.economy
	eco_a.record_harvest_yield("lettuce", 1200.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	_assert(eco_a.delivered_message_ids.has("evt_who_eats_first"), "0.5+ kg first harvest triggers 'Who Eats First?' inbox dilemma", failures)
	var cash_a0: float = eco_a.cash_balance
	var ra: Dictionary = eco_a.resolve_choice("evt_who_eats_first", "elena_buyout")
	_assert(bool(ra["ok"]) and absf(eco_a.cash_balance - (cash_a0 + 14400.0)) < 1.0 and String(eco_a.unlocks["who_eats_first_choice"]) == "elena_buyout", "Elena buyout paid $14,400 ($12,000/kg x 1.2 kg)", failures)

	# Branch B: Hab 1 Pioneer Dinner ($4,500/kg + huge H1 goodwill boost!)
	var sim_b = HydroSimScript.new()
	var eco_b = sim_b.economy
	eco_b.record_harvest_yield("lettuce", 1200.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	var nadya_pre: int = int(eco_b.crew_state["nadya"]["goodwill"])
	var cash_b0: float = eco_b.cash_balance
	var rb: Dictionary = eco_b.resolve_choice("evt_who_eats_first", "h1_pioneer_dinner")
	_assert(bool(rb["ok"]) and absf(eco_b.cash_balance - (cash_b0 + 5400.0)) < 1.0 and int(eco_b.crew_state["nadya"]["goodwill"]) == nadya_pre + 18, "Hab 1 pioneer dinner paid $5,400 and boosted H1 goodwill +18 (Nadya %d -> %d)" % [nadya_pre, int(eco_b.crew_state["nadya"]["goodwill"])], failures)

	# 3 sols after first sale -> Meridian BizDev '27 goddamn years' dispatch unlocks galley pricing!
	sim_b.bunk_skip_sols(4.0)
	_assert(eco_b.delivered_message_ids.has("evt_meridian_27_years") and eco_b.galley_pricing_unlocked, "Meridian '27 goddamn years' dispatch delivered 3 sols after first sale & unlocked galley pricing", failures)


func _test_ship6_manifest_displacement_and_rebates(failures: Array[String]) -> void:
	print("[Eco Test 7] Ship-06 (Sol 864) Manifest Displacement Tracker & $2,676/kg rebate tranches...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	var cash0: float = eco.cash_balance
	# Harvest enough Grade A potatoes (0.28 dry-equiv factor) to cross the 150 kg displaced milestone (~540 kg fresh)
	eco.record_harvest_yield("potato", 550000.0, {"alive": true, "crop_key": "potato", "stage": "harvestable"})
	var m: Dictionary = eco.get_manifest_tracker()
	_assert(float(m["total_displaced_kg"]) >= 150.0 and float(m["fairing_volume_freed_m3"]) > 0.45, "Manifest tracker computed displaced mass (%.1f kg) & freed fairing volume (%.2f m3)" % [float(m["total_displaced_kg"]), float(m["fairing_volume_freed_m3"])], failures)
	_assert(bool(eco.rebate_milestones_paid["150"]) and absf(float(m["total_rebates_paid"]) - 150.0 * 2676.0) < 1.0 and eco.cash_balance > cash0 + 400000.0, "150 kg Ship-06 rebate milestone paid exact $%.0f ($2,676/kg)" % float(m["total_rebates_paid"]), failures)


func _test_transit_probe_drift_and_earth_mode_suppression(failures: Array[String]) -> void:
	print("[Eco Test 8] Sol 1 Mars EDL transit probe drift (-0.65 pH) & Earth-mode suppression...")
	var sim_mars = HydroSimScript.new()
	_assert(sim_mars.transit_probe_drift and absf(sim_mars.get_handheld_measured_ph(7.00) - 6.35) < 0.01, "Fresh Mars start shows -0.65 pH EDL transit drift on pH 7.00 buffer (reads %.2f)" % sim_mars.get_handheld_measured_ph(7.00), failures)
	sim_mars.calibrate_handheld_probe()
	_assert(not sim_mars.transit_probe_drift and absf(sim_mars.get_handheld_measured_ph(7.00) - 7.00) < 0.005, "Prep Bench 2-point calibration clears transit drift cleanly", failures)

	var sim_earth = HydroSimScript.new()
	sim_earth.earth_mode = true
	_assert(not sim_earth.transit_probe_drift and not sim_earth.economy.enabled and absf(sim_earth.get_handheld_measured_ph(7.00) - 7.00) < 0.005, "Earth tutorial mode cleanly suppresses both transit probe drift and Mars economy billing", failures)


func _test_m3_edl_scarcity_ship06_cart_synodic_and_crew_requests(failures: Array[String]) -> void:
	print("[Eco Test 8B] M3 Alpha: EDL Crumbled Plugs (45/90), SHIP-06 Manifest Cart & Lock, 26-Month Synodic Calendar, and 4 Named Crew Produce Requests...")
	var sim = HydroSimScript.new()
	var eco = sim.economy

	# 1. Early-Game Scarcity Dial — EDL Transit-Crumbled Rockwool Plugs (45 intact out of 90 manifested)
	_assert(sim.edl_crumbled_plugs_lost == 45 and sim.sterile_rockwool_plugs == 45 and sim.rockwool_plugs == 45, "Sol 1 Mars start has 45 intact Earth plugs remaining (45 crumbled in EDL)", failures)
	var edl_rep: Dictionary = sim.get_edl_transit_damage_report()
	_assert(bool(edl_rep["affected"]) and int(edl_rep["manifested_plugs"]) == 90 and int(edl_rep["crumbled_plugs_lost"]) == 45 and not bool(edl_rep["acknowledged"]), "EDL transit damage report reflects 45/90 plugs lost and unacknowledged state", failures)
	eco.acknowledge_edl_transit_notice()
	_assert(sim.edl_transit_notice_acknowledged and eco.edl_transit_notice_acknowledged and sim.sample_log.size() >= 1, "Acknowledging EDL notice persists flag and logs transit_manifest audit entry", failures)
	var sim_earth = HydroSimScript.new()
	sim_earth.earth_mode = true
	_assert(sim_earth.edl_crumbled_plugs_lost == 0 and not bool(sim_earth.get_edl_transit_damage_report()["affected"]), "Earth tutorial mode cleanly suppresses EDL transit plug damage", failures)

	# 2. SHIP-06 Manifest Requisition Cart (10 items, 120 kg base mass cap, add/remove refund, hard Sol 480 lock!)
	var s6_cat: Array[Dictionary] = eco.get_ship06_catalog()
	_assert(s6_cat.size() == 10, "SHIP-06 catalog exposes all 10 Earth cargo requisition items (got %d)" % s6_cat.size(), failures)
	var sum0: Dictionary = eco.get_ship06_manifest_summary()
	_assert(absf(float(sum0["max_kg"]) - 120.0) < 0.01 and absf(float(sum0["used_kg"])) < 0.01 and not bool(sum0["locked"]), "SHIP-06 starts with 120.0 kg base allocation, 0 kg used, unlocked", failures)

	var cash_s6_0: float = eco.cash_balance
	var add1: Dictionary = eco.add_ship06_order("rockwool_case_60", 2) # 4.8 kg, $19,200
	_assert(bool(add1["ok"]) and absf(eco.cash_balance - (cash_s6_0 - 19200.0)) < 0.01 and absf(eco.get_ship06_used_mass_kg() - 4.8) < 0.01, "add_ship06_order deducted $19,200 & reserved 4.8 kg for 2x rockwool_case_60", failures)
	var rem1: Dictionary = eco.remove_ship06_order("rockwool_case_60", 1) # refund $9,600, free 2.4 kg
	_assert(bool(rem1["ok"]) and absf(eco.cash_balance - (cash_s6_0 - 9600.0)) < 0.01 and absf(eco.get_ship06_used_mass_kg() - 2.4) < 0.01, "remove_ship06_order refunded $9,600 & freed 2.4 kg cleanly before Sol 480", failures)
	# Mass cap enforcement (even with generous cash!)
	eco.cash_balance = 500000.0
	var over_mass: Dictionary = eco.add_ship06_order("nutrient_ab_drum", 10) # 120 kg + 2.4 kg > 120 kg!
	_assert(not bool(over_mass["ok"]) and String(over_mass["error"]).find("mass cap") >= 0, "SHIP-06 rejects orders exceeding cargo mass cap cleanly", failures)
	# Hard lock at Sol >= 480 blocks BOTH add and remove!
	eco.current_sol = 480
	var lock_add: Dictionary = eco.add_ship06_order("seed_lettuce_case", 1)
	var lock_rem: Dictionary = eco.remove_ship06_order("rockwool_case_60", 1)
	_assert(not bool(lock_add["ok"]) and not bool(lock_rem["ok"]) and bool(eco.get_ship06_manifest_summary()["locked"]), "SHIP-06 manifest hard-locks both add and remove at Sol 480", failures)
	eco.current_sol = 18

	# 3. 26-Month Synodic Calendar State
	var cal1: Dictionary = eco.get_synodic_calendar_state(1.0)
	var cal60: Dictionary = eco.get_synodic_calendar_state(60.0)
	var cal480: Dictionary = eco.get_synodic_calendar_state(480.0)
	var cal668: Dictionary = eco.get_synodic_calendar_state(668.0)
	_assert(absf(float(cal1["progress_frac"])) < 0.001 and bool(cal1["subsidy_active"]) and not bool(cal1["manifest_locked"]), "Synodic calendar Sol 1: progress=0.0, subsidy active, manifest open", failures)
	_assert(bool(cal60["completed_badges"].has("sol_60_funding_cutoff")) and not bool(cal60["manifest_locked"]), "Synodic calendar Sol 60 marks Funding Cutoff milestone", failures)
	_assert(bool(cal480["manifest_locked"]) and bool(cal480["completed_badges"].has("sol_480_manifest_freeze")), "Synodic calendar Sol 480 locks SHIP-06 manifest", failures)
	_assert(absf(float(cal668["progress_frac"]) - 1.0) < 0.001 and bool(cal668["completed_badges"].has("sol_668_wave2_arrival")), "Synodic calendar Sol 668 reaches Wave 2 Arrival (progress=1.0)", failures)

	# 4. Named Crew Produce Requests (Mateo, Tessa, Samira, Elena)
	var reqs0: Array[Dictionary] = eco.get_crew_produce_requests()
	_assert(reqs0.size() == 4, "Crew produce request board exposes all 4 named requests", failures)
	var fail_req: Dictionary = eco.fulfill_crew_produce_request("req_mateo_dinner")
	_assert(not bool(fail_req["ok"]) and (fail_req.get("missing_kg", {}) as Dictionary).has("lettuce"), "Request fulfillment cleanly blocks when fresh harvest inventory is short", failures)

	# Stock fresh Grade A harvests via record_harvest_yield (2.5 kg lettuce, 1.8 kg tomato, 2.0 kg potato)
	eco.record_harvest_yield("lettuce", 2500.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	eco.record_harvest_yield("tomato", 1800.0, {"alive": true, "crop_key": "tomato", "stage": "harvestable"})
	eco.record_harvest_yield("potato", 2000.0, {"alive": true, "crop_key": "potato", "stage": "harvestable"})
	_assert(absf(float(eco.harvest_inventory_kg["lettuce"]) - 2.5) < 0.01, "harvest_inventory_kg tracks edible fresh stock cleanly", failures)

	var fulfilled_sigs: Array[String] = []
	eco.crew_produce_request_fulfilled.connect(func(rid: String, _p: Dictionary): fulfilled_sigs.append(rid))
	var cash_req_pre: float = eco.cash_balance
	var mass_req_pre: float = eco.get_ship06_max_mass_kg()
	var rm: Dictionary = eco.fulfill_crew_produce_request("req_mateo_dinner")
	var rt: Dictionary = eco.fulfill_crew_produce_request("req_tessa_sourdough")
	var rs: Dictionary = eco.fulfill_crew_produce_request("req_samira_vitamins")
	var re: Dictionary = eco.fulfill_crew_produce_request("req_elena_biophilia")
	_assert(bool(rm["ok"]) and bool(rt["ok"]) and bool(rs["ok"]) and bool(re["ok"]), "All 4 named crew produce requests fulfilled cleanly from fresh harvest stock", failures)
	_assert(absf(eco.cash_balance - (cash_req_pre + 55000.0)) < 0.1, "Fulfilling all 4 crew requests awarded exact +$55,000 ($12k+$15k+$18k+$10k)", failures)
	_assert(absf(eco.get_ship06_max_mass_kg() - (mass_req_pre + 45.0)) < 0.01, "Fulfilling all 4 crew requests unlocked exact +45.0 kg bonus SHIP-06 mass", failures)
	_assert(absf(float(eco.harvest_inventory_kg["lettuce"]) - 0.20) < 0.01 and absf(float(eco.harvest_inventory_kg["tomato"]) - 0.25) < 0.01 and absf(float(eco.harvest_inventory_kg["potato"]) - 0.20) < 0.01, "Fulfilling requests consumed exact required kg from fresh harvest inventory", failures)
	_assert(eco.h2_whiteboard_note.find("Sourdough") >= 0 and fulfilled_sigs.size() == 4, "Tessa's sourdough request updated live H2 Whiteboard note & emitted 4 fulfillment signals", failures)


func _test_economy_save_load_and_legacy_compat(failures: Array[String]) -> void:
	print("[Eco Test 9] Full JSON SaveManager round-trip persistence & backward compat for legacy saves without 'economy'...")
	var sim = HydroSimScript.new()
	var eco = sim.economy
	eco.execute_npc_action("kwame", "start_basalt_sourcing")
	eco.execute_npc_action("mei", "fund_kiln_batch1")
	eco.execute_npc_action("tessa", "assay_basalt_batch1")
	eco.execute_npc_action("mei", "fund_kiln_batch2")
	eco.set_crop_price("lettuce", 6100.0)
	eco.record_harvest_yield("lettuce", 800.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	eco.mark_read("sol1_cal_tariff")

	# Serialize via HydroSim + SaveManager JSON round-trip
	var raw_hydro: Dictionary = sim.serialize_state()
	var json_txt := JSON.stringify(raw_hydro)
	var parsed: Dictionary = JSON.parse_string(json_txt)
	var sim2 = HydroSimScript.new()
	_assert(sim2.deserialize_state(parsed), "HydroSim.deserialize_state restored full MartianEconomy JSON", failures)
	var eco2 = sim2.economy
	_assert(absf(eco2.cash_balance - eco.cash_balance) < 0.01 and bool(eco2.unlocks["basalt_wool_unlocked"]) and absf(float(eco2.crop_prices["lettuce"]) - 6100.0) < 0.01, "Round-trip preserved cash ($%.2f), Basalt Wool unlock & custom pricing" % eco2.cash_balance, failures)
	_assert(absf(float(eco2.inventory["lettuce"]["A"]) - float(eco.inventory["lettuce"]["A"])) < 0.001 and eco2.get_unread_count() == eco.get_unread_count() and int(eco2.crew_state["mei"]["goodwill"]) == int(eco.crew_state["mei"]["goodwill"]), "Round-trip preserved graded inventory, inbox read flags & crew goodwill", failures)

	# Backward compatibility: legacy save missing "economy" key loads cleanly without crashing!
	var legacy_dict: Dictionary = parsed.duplicate(true)
	legacy_dict.erase("economy")
	var sim_legacy = HydroSimScript.new()
	_assert(sim_legacy.deserialize_state(legacy_dict) and absf(sim_legacy.economy.cash_balance - 45000.0) < 0.01, "Legacy save without 'economy' key loads safely with clean default MartianEconomy", failures)

	# Full SaveManager disk round-trip (top-level 'economy' envelope + summary cash_balance + legacy compat)
	var test_dir := "user://saves_eco_test"
	var env_payload: Dictionary = {
		"game_version": SaveManagerScript.GAME_VERSION,
		"save_schema_version": SaveManagerScript.SAVE_SCHEMA_VERSION,
		"min_compatible_schema": SaveManagerScript.MIN_SUPPORTED_SCHEMA,
		"slot_id": "eco_disk_slot",
		"label": "Economy Disk Round-Trip",
		"scene_mode": "mars",
		"summary": sim.get_save_summary(),
		"world": {},
		"hydro": raw_hydro,
		"economy": eco.serialize_state(),
	}
	var save_disk: Dictionary = SaveManagerScript.save_payload("eco_disk_slot", env_payload, test_dir)
	var read_disk: Dictionary = SaveManagerScript.read_save_file(String(save_disk.get("path", "")))
	_assert(bool(save_disk.get("ok", false)) and bool(read_disk.get("ok", false)), "SaveManager wrote and read MartianEconomy JSON envelope to disk cleanly", failures)
	var disk_eco_raw: Dictionary = (read_disk.get("data", {}) as Dictionary).get("economy", {})
	var eco_disk_rt := MartianEconomyScript.new()
	_assert(eco_disk_rt.deserialize_state(disk_eco_raw) and absf(eco_disk_rt.cash_balance - eco.cash_balance) < 0.01 and bool(eco_disk_rt.unlocks["basalt_wool_unlocked"]), "SaveManager disk envelope restored exact MartianEconomy state", failures)
	SaveManagerScript.delete_save("eco_disk_slot", test_dir)
