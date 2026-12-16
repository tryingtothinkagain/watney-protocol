extends SceneTree
## Headless verification suite for Phase 1 Stage 2 Gameplay UI, Clickable 11-Crew NPCs,
## and Options Menu Block 2 Construction Stage Scrubber:
## 1. Lab PC Live Economy Strip, Inbox tab (unread badge, mark_read, interactive dilemma choice)
##    & 24" desk monitor mirror.
## 2. Lab PC Market & Econ tab (Daytime ROSA TOU button dropping projected COGS, pricing slider,
##    graded produce Sell/Compost, requisition store purchase, Ship-06 manifest tracker, zero >= / <=).
## 3. All 11 Hab1CrewRoutines placeholder avatars have Layer-2 CrewInteractable hitboxes + hover prompts,
##    and NpcDialoguePanel opens cleanly for nadya, ollie, kwame, mei, tessa with executable actions
##    (including Ollie fix_probe_cable clearing Sol 1 transit drift & Kwame -> Mei basalt chain).
## 4. Options menu (O) Block 2 Construction Inspector scrubber drives Wave2ConstructionController
##    debug_sol_override across stages and resets cleanly to -1.0 (Live Sol).

const MAIN_SCENE_PATH := "res://scenes/main.tscn"
const EXPECTED_CREW_IDS: Array[String] = [
	"nadya", "cal", "mateo", "samira",
	"keiko", "tessa", "kwame",
	"elena", "lukas", "mei", "ollie",
]


func _initialize() -> void:
	call_deferred("_run_suite")


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if not cond:
		failures.append(msg)
	else:
		print("  OK: " + msg)


func _collect_visible_text(node: Node, out: PackedStringArray) -> void:
	if node is Control and not (node as Control).visible:
		return
	if node is Label:
		out.append((node as Label).text)
	elif node is Button:
		out.append((node as Button).text)
	elif node is RichTextLabel:
		out.append((node as RichTextLabel).text)
	for c in node.get_children():
		_collect_visible_text(c, out)


func _run_suite() -> void:
	var failures: Array[String] = []
	print("=== Phase 1 Stage 2: Lab PC Economy/Inbox + Clickable NPCs + Options Scrubber ===")

	var packed: PackedScene = load(MAIN_SCENE_PATH) as PackedScene
	_assert(packed != null, "Loaded res://scenes/main.tscn", failures)
	if packed == null:
		_finish(failures)
		return

	var main_root: Node = packed.instantiate()
	root.add_child(main_root)
	await process_frame
	await process_frame
	await process_frame

	var hydro_mgr: Node = main_root.get_node_or_null("HydroLabManager")
	var walk_cam: Node = main_root.get_node_or_null("WalkPlayer")
	_assert(hydro_mgr != null, "HydroLabManager present in main.tscn", failures)
	_assert(walk_cam != null, "WalkPlayer present in main.tscn", failures)
	if hydro_mgr == null or walk_cam == null:
		_finish(failures)
		return

	var sim: Object = hydro_mgr.get("sim")
	var hud: Node = hydro_mgr.get("hud") as Node
	var npc_panel: Node = hydro_mgr.get("npc_dialogue_panel") as Node
	var econ: Object = sim.get("economy") if sim != null else null
	_assert(sim != null and econ != null, "HydroSim and MartianEconomy active", failures)
	_assert(hud != null and npc_panel != null, "HydroHud and NpcDialoguePanel instantiated", failures)

	# ------------------------------------------------------------------
	# 1. LAB PC INBOX + LIVE ECONOMY STRIP + INTERACTIVE DILEMMA CHOICE
	# ------------------------------------------------------------------
	print("[Test 1] Lab PC Live Economy Strip & Inbox tab...")
	var init_unread := int(econ.call("get_unread_count"))
	_assert(init_unread >= 2, "Sol 1 opens with at least 2 unread Inbox dispatches (got %d)" % init_unread, failures)

	hud.call("open_station", "lab_pc", "lab_pc")
	await process_frame
	var strip_node := hud.find_child("LiveEconomyStrip", true, false)
	var strip_cash := hud.find_child("StripCashLabel", true, false) as Label
	var strip_cogs := hud.find_child("StripCogsLabel", true, false) as Label
	_assert(strip_node != null and strip_cash != null and strip_cash.text.find("$45,000") >= 0, "Live Economy Strip renders Cash: $45,000", failures)
	_assert(strip_cogs != null and strip_cogs.text.find("Meridian $9,583/kg") >= 0, "Live Economy Strip renders Projected Lettuce COGS vs Meridian $9,583/kg", failures)

	hud.call("set_pc_tab", "inbox")
	await process_frame
	var inbox_btn := hud.find_child("InboxMsg_sol1_cal_tariff", true, false) as Button
	_assert(inbox_btn != null, "Inbox lists Cal's Sol 1 ROSA tariff dispatch", failures)
	hud.call("select_inbox_message", "sol1_cal_tariff")
	await process_frame
	var after_read_unread := int(econ.call("get_unread_count"))
	_assert(after_read_unread == init_unread - 1, "Selecting inbox message marks it read (%d -> %d)" % [init_unread, after_read_unread], failures)
	var body_lbl := hud.find_child("InboxBodyLabel", true, false) as Label
	_assert(body_lbl != null and body_lbl.text.find("$106.63/kWh") >= 0, "Inbox reader displays full dispatch body", failures)
	var desk_inbox: Dictionary = hud.call("get_pc_screen_state")
	_assert(String(desk_inbox.get("title", "")).find("Inbox") >= 0 and String(desk_inbox.get("footer", "")).find("$45,000") >= 0, "24-inch desk monitor mirrors Inbox & live economy footer", failures)

	# Trigger "Who Eats First?" dilemma (0.6 kg Grade A harvest) and resolve via UI button
	econ.call("record_harvest_yield", "lettuce", 600.0, {"alive": true, "crop_key": "lettuce", "stage": "harvestable"})
	hud.call("select_inbox_message", "evt_who_eats_first")
	await process_frame
	var choice_h1 := hud.find_child("InboxChoice_h1_pioneer_dinner", true, false) as Button
	var choice_el := hud.find_child("InboxChoice_elena_buyout", true, false) as Button
	_assert(choice_h1 != null and choice_el != null, "Inbox displays both interactive choice buttons for Who Eats First?", failures)
	if choice_h1 != null:
		var nadya_gw_before := int((econ.get("crew_state") as Dictionary)["nadya"]["goodwill"])
		choice_h1.emit_signal("pressed")
		await process_frame
		var nadya_gw_after := int((econ.get("crew_state") as Dictionary)["nadya"]["goodwill"])
		_assert(String((econ.get("unlocks") as Dictionary).get("who_eats_first_choice", "")) == "h1_pioneer_dinner", "Clicking Inbox choice resolves decision in MartianEconomy", failures)
		_assert(nadya_gw_after > nadya_gw_before, "Hab 1 Pioneer Dinner boosts Nadya goodwill (%d -> %d)" % [nadya_gw_before, nadya_gw_after], failures)

	# ------------------------------------------------------------------
	# 2. LAB PC MARKET & ECON TAB (COGS + ROSA TOU + PRICING + STORE)
	# ------------------------------------------------------------------
	print("[Test 2] Lab PC Market & Econ tab...")
	# Add a 1-tier rack + nighttime LED so ROSA TOU shift has a real measurable drop in COGS
	var rk_id := String(sim.call("add_rack", "rack_1tier", Vector3(4.0, -2.68, -3.0), 0.0))
	var led_id := String(sim.call("add_light", rk_id, 0, 220.0, 2))
	var lights_d: Dictionary = sim.get("lights")
	lights_d[led_id]["start_hour_lmst"] = 20.0
	lights_d[led_id]["photoperiod_h"] = 9.0
	lights_d[led_id]["enabled"] = true

	var cogs_before := float((econ.call("get_projected_cogs_breakdown") as Dictionary).get("total_per_kg", 0.0))
	hud.call("set_pc_tab", "market")
	await process_frame

	var rosa_btn := hud.find_child("ApplyRosaTouBtn", true, false) as Button
	_assert(rosa_btn != null, "Market tab renders Apply Daytime ROSA TOU button", failures)
	if rosa_btn != null:
		rosa_btn.emit_signal("pressed")
		await process_frame
	var cogs_after := float((econ.call("get_projected_cogs_breakdown") as Dictionary).get("total_per_kg", 0.0))
	_assert(cogs_after < cogs_before - 500.0, "Apply Daytime ROSA TOU drops projected lettuce COGS ($%.0f -> $%.0f/kg)" % [cogs_before, cogs_after], failures)

	# Pricing slider updates MartianEconomy & band info
	var price_sl := hud.find_child("PriceSlider_lettuce", true, false) as HSlider
	_assert(price_sl != null, "Market tab renders Buttercrunch Lettuce pricing slider", failures)
	if price_sl != null:
		price_sl.value = 5500.0
		await process_frame
		var cur_p := float((econ.get("crop_prices") as Dictionary).get("lettuce", 0.0))
		var cur_band := String((econ.call("get_pricing_band_info", "lettuce") as Dictionary).get("band", ""))
		_assert(absf(cur_p - 5500.0) < 1.0 and cur_band == "crew_friendly", "Pricing slider updates sim.economy price ($%.0f) & band (%s)" % [cur_p, cur_band], failures)

	# Store purchase deducts cash & updates purchased stock
	var cash_pre_buy := float(econ.get("cash_balance"))
	var buy_seed_btn := hud.find_child("StoreBuy_seed_pack_lettuce", true, false) as Button
	_assert(buy_seed_btn != null and not buy_seed_btn.disabled, "Requisition Store renders affordable Seed Pack buy button", failures)
	if buy_seed_btn != null:
		buy_seed_btn.emit_signal("pressed")
		await process_frame
		var cash_post_buy := float(econ.get("cash_balance"))
		var qty_bought := int((econ.get("purchased_hardware") as Dictionary).get("seed_pack_lettuce", 0))
		_assert(absf((cash_pre_buy - cash_post_buy) - 420.0) < 0.5 and qty_bought >= 60, "Store purchase deducts $420 and credits 60 lettuce seeds", failures)

	# Graded produce Sell Grade A + Compost Grade C buttons
	econ.call("record_harvest_yield", "tomato", 400.0, {"alive": true, "crop_key": "tomato", "stage": "harvestable"})
	econ.call("record_harvest_yield", "lettuce", 500.0, {"alive": false, "crop_key": "lettuce", "stage": "harvestable"})
	hud.call("_refresh_modal_in_place")
	await process_frame
	var sell_tom_btn := hud.find_child("SellBtn_tomato_A", true, false) as Button
	var comp_let_btn := hud.find_child("CompostBtn_lettuce", true, false) as Button
	_assert(sell_tom_btn != null and not sell_tom_btn.disabled, "Sell Grade A tomato button active when Grade A stock present", failures)
	_assert(comp_let_btn != null and not comp_let_btn.disabled, "Compost Grade C lettuce button active when Grade C stock present", failures)
	if sell_tom_btn != null and comp_let_btn != null:
		var cash_pre_sales := float(econ.get("cash_balance"))
		sell_tom_btn.emit_signal("pressed")
		comp_let_btn.emit_signal("pressed")
		await process_frame
		_assert(float(econ.get("cash_balance")) > cash_pre_sales + 5000.0, "Selling Grade A produce & composting Grade C credits cash balance", failures)

	# Verify zero ASCII >= or <= anywhere in Lab PC Market tab text
	var market_texts: PackedStringArray = []
	_collect_visible_text(hud, market_texts)
	var joined_market := "\n".join(market_texts)
	_assert(joined_market.find(">=") < 0 and joined_market.find("<=") < 0, "Zero ASCII '>=' or '<=' in Lab PC Market & Economy Strip UI", failures)

	hud.call("close_modal")
	await process_frame

	# ------------------------------------------------------------------
	# 3. CLICKABLE 11-CREW PLACEHOLDER NPCS & NPC DIALOGUE PANEL
	# ------------------------------------------------------------------
	print("[Test 3] All 11 clickable placeholder NPCs & NpcDialoguePanel...")
	var attached_n := int(hydro_mgr.call("attach_crew_npc_interactables"))
	_assert(attached_n == 11, "All 11 crew placeholder avatars attached with interactables (got %d)" % attached_n, failures)

	var routines := get_first_node_in_group("hab1_crew_routines")
	_assert(routines != null, "Hab1CrewRoutines group node found", failures)
	if routines != null:
		var cs_d: Dictionary = routines.get("_crew_state")
		var all_ok := true
		for cid: String in EXPECTED_CREW_IDS:
			if not cs_d.has(cid):
				all_ok = false
				continue
			var av: Node3D = cs_d[cid]["node"] as Node3D
			var inter: Node = av.get_node_or_null("CrewInteractable") if av != null else null
			if inter == null or int(inter.get("collision_layer")) != 2:
				all_ok = false
			else:
				var prompt := String(inter.call("get_prompt"))
				if prompt.find("[Click/F] Talk") < 0:
					all_ok = false
		_assert(all_ok, "Every one of the 11 crew avatars has Layer-2 CrewInteractable & '[Click/F] Talk' prompt", failures)

	# Verify NpcDialoguePanel opens cleanly for nadya, ollie, kwame, mei, tessa & executes favor actions
	for check_id: String in ["nadya", "tessa", "kwame", "mei", "ollie"]:
		var opened := bool(hydro_mgr.call("open_npc_dialogue", check_id))
		await process_frame
		var greet_lbl := npc_panel.find_child("NpcGreetingLabel", true, false) as Label
		var name_lbl := npc_panel.find_child("NpcNameLabel", true, false) as Label
		_assert(opened and bool(npc_panel.call("is_open")) and greet_lbl != null and greet_lbl.text.length() > 10 and name_lbl != null and name_lbl.text.length() > 2,
			"NpcDialoguePanel opens with greeting for %s" % check_id, failures)

	# Execute Ollie's fix_probe_cable via UI button -> clears Sol 1 transit drift!
	var ollie_gw_pre := int((econ.get("crew_state") as Dictionary)["ollie"]["goodwill"])
	var ollie_btn := npc_panel.find_child("NpcAction_fix_probe_cable", true, false) as Button
	_assert(ollie_btn != null and not ollie_btn.disabled, "Ollie panel exposes executable 'fix_probe_cable' favor button", failures)
	if ollie_btn != null:
		ollie_btn.emit_signal("pressed")
		await process_frame
		_assert(bool((econ.get("unlocks") as Dictionary).get("probe_cable_fixed", false)), "Clicking Ollie's action sets probe_cable_fixed unlock", failures)
		_assert(int((econ.get("crew_state") as Dictionary)["ollie"]["goodwill"]) == ollie_gw_pre + 10, "Ollie goodwill increased by +10", failures)
		_assert(not bool(sim.get("transit_probe_drift")), "Ollie's solder fix cleared Sol 1 transit probe drift", failures)

	# Execute Kwame -> Mei basalt wool chain step 1 via UI buttons
	hydro_mgr.call("open_npc_dialogue", "kwame")
	await process_frame
	var kwame_btn := npc_panel.find_child("NpcAction_start_basalt_sourcing", true, false) as Button
	_assert(kwame_btn != null and not kwame_btn.disabled, "Kwame panel exposes 'start_basalt_sourcing' button", failures)
	if kwame_btn != null:
		kwame_btn.emit_signal("pressed")
		await process_frame
	hydro_mgr.call("open_npc_dialogue", "mei")
	await process_frame
	var mei_btn := npc_panel.find_child("NpcAction_fund_kiln_batch1", true, false) as Button
	_assert(mei_btn != null and not mei_btn.disabled, "Mei panel unlocks 'fund_kiln_batch1' right after Kwame sources basalt cores", failures)

	_assert(bool(hydro_mgr.call("is_modal_open")), "HydroLabManager.is_modal_open() returns true while NpcDialoguePanel is open", failures)
	npc_panel.call("close")
	await process_frame
	_assert(not bool(hydro_mgr.call("is_modal_open")), "HydroLabManager.is_modal_open() returns false after NpcDialoguePanel closes", failures)

	# ------------------------------------------------------------------
	# 4. OPTIONS MENU (O) — BLOCK 2 CONSTRUCTION STAGE SCRUBBER
	# ------------------------------------------------------------------
	print("[Test 4] Options menu Block 2 Construction Stage Scrubber...")
	var w2_ctrl := get_first_node_in_group("wave2_construction_controller")
	_assert(w2_ctrl != null, "Wave2ConstructionController present in main.tscn", failures)
	walk_cam.call("set_settings_open", true)
	await process_frame
	var stage_opt := walk_cam.find_child("ConstructionStageOption", true, false) as OptionButton
	_assert(stage_opt != null and stage_opt.item_count == 9, "Options menu renders 9-stage ConstructionStageOption selector", failures)
	if stage_opt != null and w2_ctrl != null:
		_assert(stage_opt.selected == 0 and float(w2_ctrl.get("debug_sol_override")) < 0.0, "Default construction scrubber starts at Live Sol (-1.0)", failures)
		# Select Stage 2 (Sol 230, index 3)
		stage_opt.select(3)
		stage_opt.emit_signal("item_selected", 3)
		await process_frame
		_assert(absf(float(w2_ctrl.get("debug_sol_override")) - 230.0) < 0.01, "Scrubber sets Wave2ConstructionController.debug_sol_override = 230.0", failures)
		# Select Complete (Sol 750, index 8)
		stage_opt.select(8)
		stage_opt.emit_signal("item_selected", 8)
		await process_frame
		_assert(absf(float(w2_ctrl.get("debug_sol_override")) - 750.0) < 0.01, "Scrubber sets Wave2ConstructionController.debug_sol_override = 750.0", failures)
		# Reset back to Live Sol (-1.0, index 0)
		stage_opt.select(0)
		stage_opt.emit_signal("item_selected", 0)
		await process_frame
		_assert(float(w2_ctrl.get("debug_sol_override")) < 0.0, "Scrubber cleanly resets Wave2ConstructionController back to Live Sol (-1.0)", failures)
	walk_cam.call("set_settings_open", false)
	await process_frame

	main_root.queue_free()
	await process_frame
	_finish(failures)


func _finish(failures: Array[String]) -> void:
	if failures.is_empty():
		print("PASS: all Phase 1 Stage 2 UI, Inbox, Market, 11-Crew NPC & Options Scrubber checks succeeded.")
		quit(0)
	else:
		for f: String in failures:
			push_error("FAIL: " + f)
		quit(1)
