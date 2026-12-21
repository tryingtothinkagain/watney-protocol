extends SceneTree
## Headless verification for Item 1 (Full 11-Crew Multi-Hab Daily Routines across H1/H2/H3 + Brick Tunnels)
## and Item 1a (Occupancy-Aware Virtual / Rendered Room Lighting across all 3 Habs).

const CrewRoutines := preload("res://scripts/site/hab1_crew_routines.gd")

var _failures: int = 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("[PASS] ", msg)
	else:
		_failures += 1
		push_error("[FAIL] " + msg)
		print("[FAIL] ", msg)


func _find_switch_in_room(sb: Node, hab_name: String, zone_id: String) -> Node:
	var key := hab_name + ":" + zone_id
	var rooms: Dictionary = sb.get("_occupancy_rooms") as Dictionary
	if not rooms.has(key):
		return null
	var sws: Array = (rooms[key] as Dictionary).get("switches", []) as Array
	return sws[0] as Node if not sws.is_empty() else null


func _first_light_for_room(sb: Node, hab_name: String, zone_id: String) -> Light3D:
	var sw := _find_switch_in_room(sb, hab_name, zone_id)
	if sw == null:
		return null
	return sw.get("target_light") as Light3D


func _open_door_instant(door: Node, openness: float) -> void:
	if door == null:
		return
	door.call("set_openness", openness)


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	_assert(packed != null, "main.tscn loads cleanly")
	if packed == null:
		quit(1)
		return

	var main_inst := packed.instantiate()
	root.add_child(main_inst)
	await process_frame
	await process_frame
	await process_frame

	var sb := get_first_node_in_group("room_occupancy_lighting")
	if sb == null:
		sb = main_inst.find_child("SiteRoot", true, false)
	var clock := main_inst.find_child("MarsClock", true, false)
	var crew: CrewRoutines = main_inst.find_child("Hab1CrewRoutines", true, false) as CrewRoutines
	_assert(sb != null, "SiteBuilder present in room_occupancy_lighting group")
	_assert(clock != null, "MarsClock present")
	_assert(crew != null, "Hab1CrewRoutines controller present")
	if sb == null or clock == null or crew == null:
		quit(1)
		return

	# =========================================================================
	# TEST 1: All 11 Non-Player Crew Spawn, Hab Placement & Player-Space Exclusion
	# =========================================================================
	var expected_ids := ["nadya", "cal", "mateo", "samira", "keiko", "tessa", "kwame", "elena", "lukas", "mei", "ollie"]
	var actual_ids: Array[String] = crew.get_all_crew_ids()
	_assert(actual_ids.size() == 11, "Exactly 11 non-player crewmembers spawned (got %d)" % actual_ids.size())
	for cid in expected_ids:
		_assert(actual_ids.has(cid), "Crewmember '%s' present" % cid)
		var cnode: Node3D = crew.get_crew_node(cid)
		_assert(cnode != null, "Crewmember '%s' has 3D avatar node" % cid)
		if cnode != null:
			var lbl := cnode.get_node_or_null("StatusLabel") as Label3D
			_assert(lbl != null and not lbl.text.is_empty(), "Crewmember '%s' has valid overhead StatusLabel" % cid)

	# Snap to Sol 1 09:00 (540 min -> Morning Shift 1 in home habs)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	await process_frame

	for cid in ["nadya", "cal", "mateo", "samira"]:
		var p: Vector3 = crew.get_crew_node(cid).position
		_assert(p.x >= -42.0 and p.x <= -18.0, "H1 crew '%s' in Hab 1 at 09:00 (x=%.2f)" % [cid, p.x])
	for cid in ["keiko", "tessa", "kwame"]:
		var p: Vector3 = crew.get_crew_node(cid).position
		_assert(p.x >= -12.0 and p.x <= 12.0, "H2 crew '%s' in Hab 2 at 09:00 (x=%.2f)" % [cid, p.x])
	for cid in ["elena", "lukas", "mei", "ollie"]:
		var p: Vector3 = crew.get_crew_node(cid).position
		_assert(p.x >= 18.0 and p.x <= 42.0, "H3 crew '%s' in Hab 3 at 09:00 (x=%.2f)" % [cid, p.x])

	# Strict Player-Space Exclusion Sweep across multiple sols & key times of day
	# D-032: ZERO NPCs ever enter Player Bedroom (H2 berth4) OR ANY half of Player's unified B-03+B-04 Executive Suite!
	var player_space_violations: int = 0
	for sol_i in [1, 2, 3, 7, 14]:
		for min_t in [120.0, 360.0, 410.0, 540.0, 740.0, 900.0, 1110.0, 1210.0, 1300.0, 1400.0]:
			clock.call("set_time", sol_i, min_t)
			crew._snap_all_to_current_time()
			for cid in expected_ids:
				var rkey: String = crew.get_crew_room(cid)
				if rkey == "H2_PLAYER:berth4" or rkey == "H2_PLAYER:lab_c" or rkey == "H2_PLAYER:player_lab":
					player_space_violations += 1
					push_error("Violation: %s in %s at Sol %d %.0f min" % [cid, rkey, sol_i, min_t])
	_assert(player_space_violations == 0, "ZERO NPCs ever enter Player Bedroom (H2 berth4) or ENTIRE Player Agronomy Executive Suite (H2 B-03+B-04)")

	# Verify D-032 relocated crew work bay assignments at 09:00 (Sol 1)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	_assert(crew.get_crew_room("kwame") == "H2_PLAYER:medical", "Dr. Kwame works in H2 N-01 Petrology Lab (got %s)" % crew.get_crew_room("kwame"))
	_assert(crew.get_crew_room("elena") == "H3:medical", "Dr. Elena works in H3 N-01 Human Factors Suite (got %s)" % crew.get_crew_room("elena"))
	_assert(crew.get_crew_room("lukas") == "H3:lab_a", "Dr. Lukas works in H3 B-01 Geophysics Lab (got %s)" % crew.get_crew_room("lukas"))
	_assert(crew.get_crew_room("ollie") == "H3:lab_b", "Ollie works in H3 B-02 Suits & Robotics Lab (got %s)" % crew.get_crew_room("ollie"))
	_assert(crew.get_crew_room("mei") == "H3:lab_c" or crew.get_crew_room("mei") == "H3:player_lab", "Mei works in H3 unified B-03+B-04 Basalt Ceramics Hall (got %s)" % crew.get_crew_room("mei"))

	# =========================================================================
	# TEST 2: Full Daily Lifecycle, Cross-Hab Brick Tunnel Transit, Shared Gym & Cards
	# =========================================================================
	clock.call("set_time", 1, 120.0) # 02:00
	crew._snap_all_to_current_time()
	var all_sleeping_0200 := true
	for cid in expected_ids:
		if crew.get_crew_activity(cid) != "Sleeping":
			all_sleeping_0200 = false
	_assert(all_sleeping_0200, "All 11 crew are Sleeping at Sol 1 02:00")

	# Verify cross-hab afternoon collaboration exists across sols 1..3
	var saw_cross_hab_visit := false
	for sol_i in [1, 2, 3]:
		clock.call("set_time", sol_i, 910.0) # 15:10
		crew._snap_all_to_current_time()
		var kwame_room: String = crew.get_crew_room("kwame")
		var mateo_room: String = crew.get_crew_room("mateo")
		if kwame_room.begins_with("H3:") or mateo_room.begins_with("H2_PLAYER:"):
			saw_cross_hab_visit = true
	_assert(saw_cross_hab_visit, "Afternoon cross-hab collaboration schedules visits across H1 <-> H2 <-> H3")

	# Explicit brick-tunnel pathfinding check: H2 N-01 -> H3 B-03+B-04 & H3 N-01 -> H1 Gym
	crew.force_crew_walk_test("kwame", "h2_lab_n01", "h3_lab_c")
	var kw_path: Array = (crew._crew_state["kwame"] as Dictionary)["path"] as Array
	_assert(kw_path.has("tunnel_h2_h3_mid"), "Kwame H2 N-01->H3 Mei Ceramics path routes cleanly through tunnel_h2_h3_mid (path=%s)" % [str(kw_path)])

	crew.force_crew_walk_test("elena", "h3_lab_n01", "bsmt_gym_treadmill")
	var el_path: Array = (crew._crew_state["elena"] as Dictionary)["path"] as Array
	_assert(el_path.has("tunnel_h2_h3_mid") and el_path.has("tunnel_h1_h2_mid"),
		"Elena H3 N-01->H1 Gym path routes cleanly through BOTH brick tunnels (tunnel_h2_h3_mid & tunnel_h1_h2_mid)")

	# Real-time speed test under 60x clock scale for H2 crewmember (kwame)
	var orig_scale: float = float(clock.get("time_scale_min_per_sec"))
	clock.set("time_scale_min_per_sec", 3.3 * 60.0)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	crew.force_crew_walk_test("kwame", "h2_berth_kwame", "h2_lab_n01")
	var kw_node: Node3D = crew.get_crew_node("kwame")
	var total_dist_m: float = 0.0
	var dt_real: float = 1.0 / 30.0
	for _k in range(30):
		var prev_p: Vector3 = kw_node.position
		var cur_min: float = float(clock.get("minutes_in_sol")) + float(clock.get("time_scale_min_per_sec")) * dt_real
		clock.call("set_time", 1, cur_min)
		crew.step_real(dt_real)
		total_dist_m += kw_node.position.distance_to(prev_p)
	clock.set("time_scale_min_per_sec", orig_scale)
	_assert(total_dist_m >= 1.10 and total_dist_m <= 1.40,
		"Under 60x clock scale, H2 crew ground speed stays natural ~1.25 m/real-s (1.0s -> %.3f m)" % total_dist_m)

	# 50-sol Monte Carlo: Gym <= 2 global, H2/H3 crew share H1 Gym, Cards != 1 per hab & globally
	var bad_gym := 0
	var bad_cards_global := 0
	var bad_cards_hab := 0
	var non_h1_gym_uses := 0
	for s in range(1, 51):
		var rec: Dictionary = CrewRoutines.compute_evening_rec(s)
		if int(rec["gym_participants"]) > 2:
			bad_gym += 1
		if int(rec["cards_participants"]) == 1:
			bad_cards_global += 1
		var cbh: Dictionary = rec.get("cards_by_hab", {}) as Dictionary
		for hkey in cbh.keys():
			if int(cbh[hkey]) == 1:
				bad_cards_hab += 1
		var assign: Dictionary = rec["assignments"] as Dictionary
		for cid in ["keiko", "tessa", "kwame", "elena", "lukas", "mei", "ollie"]:
			if str(assign.get(cid, "")) == "GYM":
				non_h1_gym_uses += 1
	_assert(bad_gym == 0, "50-sol shared H1 Gym cap strictly <= 2 across all 11 crew")
	_assert(non_h1_gym_uses >= 5, "H2 and H3 crew actively travel to share H1 Gym across 50 sols (%d uses)" % non_h1_gym_uses)
	_assert(bad_cards_global == 0 and bad_cards_hab == 0, "50-sol Cards rule: NEVER solo (cards != 1) globally or in any hab lounge")

	# =========================================================================
	# TEST 3: Occupancy-Aware Virtual / Rendered Room Lighting (Item 1a)
	# =========================================================================
	clock.call("set_time", 1, 540.0) # 09:00 Mars daytime (night_dim = 1.0)
	crew._snap_all_to_current_time()
	await process_frame

	var h2_doors: Dictionary = (sb.get("_hab_doors") as Dictionary).get("H2_PLAYER", {}) as Dictionary
	var h1_doors: Dictionary = (sb.get("_hab_doors") as Dictionary).get("H1", {}) as Dictionary
	var d_h2_laba: Node = h2_doors.get("lab_a", null) as Node
	var d_h1_labc: Node = h1_doors.get("lab_c", null) as Node
	var l_h2_laba: Light3D = _first_light_for_room(sb, "H2_PLAYER", "lab_a")
	var l_h1_labc: Light3D = _first_light_for_room(sb, "H1", "lab_c")
	var l_h1_plab: Light3D = _first_light_for_room(sb, "H1", "player_lab")
	var l_h2_berth2: Light3D = _first_light_for_room(sb, "H2_PLAYER", "berth2")
	var l_h2_plab: Light3D = _first_light_for_room(sb, "H2_PLAYER", "player_lab")
	_assert(l_h2_laba != null and l_h1_labc != null and l_h1_plab != null and l_h2_berth2 != null and l_h2_plab != null,
		"Located room lights for H2 lab_a, H1 merged NOC, H2 berth2, H2 player_lab")

	# Ensure doors closed initially and observer far outdoors
	_open_door_instant(d_h2_laba, 0.0)
	_open_door_instant(d_h1_labc, 0.0)
	sb.call("update_room_occupancy_lighting", true, Vector3(0.0, 2.0, 25.0))

	_assert(bool(sb.call("is_room_logically_occupied_awake", "H2_PLAYER", "lab_a")),
		"H2 lab_a is logically occupied by awake Dr. Keiko at 09:00")
	_assert(not bool(sb.call("is_room_rendered_lit", "H2_PLAYER", "lab_a")),
		"H2 lab_a GPU lighting stays OFF when player is outdoors / door closed")
	_assert(not l_h2_laba.visible and l_h2_laba.light_energy < 0.001,
		"H2 lab_a Light3D technically OFF when unobserved (visible=%s, energy=%.3f)" % [str(l_h2_laba.visible), l_h2_laba.light_energy])

	# Player stands right outside H2 lab_a in basement spine with door still CLOSED -> still OFF!
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, 0.0))
	_assert(not l_h2_laba.visible, "H2 lab_a stays OFF behind closed door even when player stands in spine")

	# Player opens H2 lab_a door -> INSTANTLY turns ON at daytime brightness!
	_open_door_instant(d_h2_laba, 1.0)
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, 0.0))
	var day_energy_laba: float = l_h2_laba.light_energy
	var z_h2_laba: Dictionary = sb.call("get_ambient_zone", "H2_PLAYER", "lab_a") as Dictionary
	_assert(bool(sb.call("is_room_rendered_lit", "H2_PLAYER", "lab_a")) and l_h2_laba.visible and day_energy_laba > 0.5,
		"Opening H2 lab_a door immediately renders light ON for awake Keiko (energy=%.2f)" % day_energy_laba)
	_assert(float(z_h2_laba.get("own_energy", 0.0)) > 0.10,
		"H2 lab_a ambient ReflectionProbe activates when NPC-lit room is opened (own_e=%.3f)" % float(z_h2_laba.get("own_energy", 0.0)))

	# Player closes door while standing INSIDE H2 lab_a -> stays ON!
	_open_door_instant(d_h2_laba, 0.0)
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))
	_assert(l_h2_laba.visible and l_h2_laba.light_energy > 0.5,
		"Walking inside occupied H2 lab_a keeps light ON even with door closed")

	# Verify H1 merged Machine Shop bay (B-03 + B-04): during Shift 2 (800 min), Nadya works inside B-03+B-04!
	# Opening West Shop door (d_h1_labc) lights BOTH halves of the merged 44.5 m2 shop!
	clock.call("set_time", 1, 800.0)
	crew._snap_all_to_current_time()
	await process_frame
	sb.call("update_room_occupancy_lighting", true, Vector3(-27.2, -1.2, 0.0))
	_assert(not l_h1_labc.visible and not l_h1_plab.visible,
		"H1 merged Machine Shop (B-03+B-04) stays technically OFF behind closed doors")
	_open_door_instant(d_h1_labc, 1.0)
	sb.call("update_room_occupancy_lighting", true, Vector3(-27.2, -1.2, 0.0))
	_assert(l_h1_labc.visible and l_h1_plab.visible,
		"Opening H1 Shop West door lights BOTH halves of merged Machine Shop when Nadya is working")
	_open_door_instant(d_h1_labc, 0.0)
	# Return to 09:00 for remaining lighting checks
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()

	# Verify 50% Mars Night Dimming applies to NPC-lit rooms too!
	clock.call("set_time", 1, 0.0) # Mars midnight -> sun_elev < -6 deg -> night_dim = 0.50
	sb.call("set_npc_room_occupancy", {"H2_PLAYER:lab_a": true})
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))
	var night_energy_laba: float = l_h2_laba.light_energy
	var night_ratio := night_energy_laba / maxf(0.001, day_energy_laba)
	_assert(l_h2_laba.visible and absf(night_ratio - 0.50) <= 0.03,
		"NPC-lit room obeys 50%% Mars midnight dimming (night=%.3f / day=%.3f = %.2f)" % [night_energy_laba, day_energy_laba, night_ratio])

	# Verify Sleeping NPC NEVER turns bedroom light ON, even when player walks straight inside!
	clock.call("set_time", 1, 120.0) # 02:00 -> Keiko sleeping in H2_PLAYER:berth2
	crew._snap_all_to_current_time()
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.0, 1.5, -1.2))
	_assert(crew.get_crew_room("keiko") == "H2_PLAYER:berth2" and crew.get_crew_activity("keiko") == "Sleeping",
		"Keiko is Sleeping inside H2_PLAYER:berth2 at 02:00")
	_assert(not bool(sb.call("is_room_logically_occupied_awake", "H2_PLAYER", "berth2")),
		"Sleeping NPC does NOT mark berth2 as awake-occupied")
	_assert(not l_h2_berth2.visible and l_h2_berth2.light_energy < 0.001,
		"H2 berth2 Light3D stays STRICTLY OFF while Keiko is sleeping (even with player inside!)")

	# Verify room turns back OFF when awake NPC leaves (and player never toggled wall switch ON)
	clock.call("set_time", 1, 540.0)
	sb.call("set_npc_room_occupancy", {"H2_PLAYER:lab_a": true})
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))
	_assert(l_h2_laba.visible, "H2 lab_a ON while awake NPC inside with player")
	sb.call("set_npc_room_occupancy", {})
	sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))
	_assert(not l_h2_laba.visible and l_h2_laba.light_energy < 0.001,
		"H2 lab_a turns OFF automatically once last awake NPC leaves")

	# Verify manual wall switch still works & overrides NPC light cleanly
	var sw_laba := _find_switch_in_room(sb, "H2_PLAYER", "lab_a")
	_assert(sw_laba != null, "H2 lab_a LightSwitch accessible")
	if sw_laba != null:
		sw_laba.call("toggle")
		sb.call("update_room_occupancy_lighting", true, Vector3(0.0, 2.0, 25.0))
		_assert(l_h2_laba.visible, "Manual wall switch ON keeps empty room lit")
		sw_laba.call("toggle")
		_assert(not l_h2_laba.visible, "Manual wall switch OFF turns empty room dark")
		sb.call("set_npc_room_occupancy", {"H2_PLAYER:lab_a": true})
		sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))
		_assert(l_h2_laba.visible, "Room re-lights when awake NPC occupies it")
		sw_laba.call("toggle")
		_assert(not l_h2_laba.visible, "Manual switch toggle turns OFF an NPC-lit room (player override)")
		sb.call("set_npc_room_occupancy", {})
		sb.call("update_room_occupancy_lighting", true, Vector3(-8.36, -1.2, -2.5))

	# Verify Player's H2 B-04 Agronomy Lab remains default ON
	_assert(l_h2_plab.visible and l_h2_plab.light_energy > 0.5,
		"Player's H2 B-04 Agronomy Lab remains default ON")

	# =========================================================================
	# TEST 4: Approved H1/H2/H3 Interior Rework, Customized Rooms, Utilities & Carryable Props
	# =========================================================================
	var h1_node := main_inst.get_node_or_null("H1") as Node3D
	var h2_node := main_inst.get_node_or_null("H2_PLAYER") as Node3D
	var h3_node := main_inst.get_node_or_null("H3") as Node3D
	_assert(h1_node != null and h2_node != null and h3_node != null, "H1, H2_PLAYER, and H3 roots present")

	# 4a. H1 Common Teleops removed + H1 Basement Floorplan Swap: Compact NOC in B-01 (x < -5.5), Unified Machine Shop in B-03+B-04 (x > 0.0)
	var h1_living := h1_node.get_node_or_null("H2_Living") as Node3D
	var h2_living := h2_node.get_node_or_null("H2_Living") as Node3D
	var h1_teleops_cols := 0
	var h2_teleops_cols := 0
	for pair_liv: Array in [[h1_living, -30.0, true], [h2_living, 0.0, false]]:
		var lr: Node3D = pair_liv[0] as Node3D
		var hx_l: float = float(pair_liv[1])
		var is_h1_l: bool = bool(pair_liv[2])
		if lr == null:
			continue
		var st_l: Array[Node] = [lr]
		while not st_l.is_empty():
			var n_l: Node = st_l.pop_back()
			if n_l is CollisionShape3D:
				var gp := (n_l as CollisionShape3D).global_position
				var lx_l := gp.x - hx_l
				if gp.y > 0.25 and gp.y < 1.30 and lx_l > -10.5 and lx_l < -6.3 and gp.z > 0.50 and gp.z < 2.10:
					if is_h1_l:
						h1_teleops_cols += 1
					else:
						h2_teleops_cols += 1
			for ch in n_l.get_children():
				st_l.append(ch)
	_assert(h1_teleops_cols == 0 and h2_teleops_cols > 0,
		"H1 common-area teleops station removed (H1 cols=%d, H2 cols=%d)" % [h1_teleops_cols, h2_teleops_cols])

	var rig1 := h1_node.find_child("TeleopRig_1", true, false) as Node3D
	var rig2 := h1_node.find_child("TeleopRig_2", true, false) as Node3D
	var noc_lbl := h1_node.find_child("H1_NOC_StatusLabel", true, false) as Node3D
	var scada := h1_node.find_child("H1_NOC_SCADA_Rack", true, false) as Node3D
	_assert(rig1 != null and rig2 != null and noc_lbl != null and scada != null,
		"H1 Compact NOC nodes (TeleopRig_1, TeleopRig_2, H1_NOC_StatusLabel, H1_NOC_SCADA_Rack) present")
	if rig1 != null and rig2 != null and noc_lbl != null:
		_assert(rig1.position.x < -5.575 and rig2.position.x < -5.575 and noc_lbl.position.x < -5.575,
			"H1 Compact NOC located strictly inside B-01 (rig1=%.2f, rig2=%.2f, status=%.2f)" % [rig1.position.x, rig2.position.x, noc_lbl.position.x])

	var cnc := h1_node.find_child("H1_Shop_CNC_5Axis", true, false) as Node3D
	var dpress := h1_node.find_child("H1_Shop_DrillPress", true, false) as Node3D
	var grinders := h1_node.find_child("H1_Shop_Grinders", true, false) as Node3D
	var wt_main := h1_node.find_child("H1_Shop_Worktable_Main", true, false) as Node3D
	var wt_lay := h1_node.find_child("H1_Shop_Worktable_Layout", true, false) as Node3D
	var dust_ex := h1_node.find_child("H1_Shop_DustExtractor", true, false) as Node3D
	var air_comp := h1_node.find_child("H1_Shop_AirCompressor", true, false) as Node3D
	_assert(cnc != null and dpress != null and grinders != null and wt_main != null and wt_lay != null and dust_ex != null and air_comp != null,
		"H1 Unified Machine Shop (B-03+B-04) has full-size 5-axis CNC, Drill Press, Grinders, Worktables, Dust Extractor & Air Compressor")
	_assert(h1_node.find_child("H1_Med_O2_Manifold", true, false) != null and h1_node.find_child("H1_Med_PlaceholderBoard", true, false) != null and h1_node.find_child("H1_Gym_ExhaustDuct", true, false) != null,
		"H1 specialized utilities (Med O2 manifold, neutral placeholder board, Gym exhaust duct) present")

	# 4b. Bedroom furniture trim (BerthEntryCaddy x12) & softer non-shadow bounce fills (zero extra shadow omnis)
	var caddy_count := 0
	var fill_count := 0
	var fill_shadows := 0
	var stack: Array[Node] = [main_inst]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur.name == "BerthEntryCaddy":
			caddy_count += 1
		elif cur.name.begins_with("BerthSoftBounceFill") and cur is OmniLight3D:
			fill_count += 1
			if (cur as OmniLight3D).shadow_enabled:
				fill_shadows += 1
		for ch in cur.get_children():
			stack.append(ch)
	_assert(caddy_count == 12, "All 12 berths trimmed to single bookcase + BerthEntryCaddy (got %d)" % caddy_count)
	_assert(fill_count == 24 and fill_shadows == 0, "All 12 berths have 2x strictly-contained non-shadow soft bounce fills (count=%d, shadow=%d)" % [fill_count, fill_shadows])

	# 4c. H3 Storage Bug Fixed + Common Spine LFP UPS & IFHX + H2/H3 Specialized Labs
	_assert(h2_node.find_child("H2_AgronomyStorageRack", true, false) != null, "H2 has H2_AgronomyStorageRack")
	_assert(h3_node.find_child("H2_AgronomyStorageRack", true, false) == null and h3_node.find_child("H3_CeramicsSuitsStorageRack", true, false) != null,
		"H3 storage bug FIXED: zero Agronomy Salt Rack in H3; H3_CeramicsSuitsStorageRack present")
	for h_chk in [h1_node, h2_node, h3_node]:
		_assert(h_chk.find_child("UnderStair_LFP_UPS_20kWh", true, false) != null and h_chk.find_child("UnderStair_Glycol_IFHX_15kW", true, false) != null,
			"%s has Common Spine 20 kWh LFP UPS & 15 kWth Glycol IFHX" % h_chk.name)

	_assert(h2_node.find_child("H2_LabB01_Keiko", true, false) != null and h2_node.find_child("H2_LabB02_Tessa", true, false) != null and h2_node.find_child("H2_LabN01_Kwame", true, false) != null and h2_node.find_child("H2_LabB03_Kwame", true, false) == null and h2_node.find_child("H2_GrowLightSubPanel", true, false) != null,
		"H2 specialized labs (B-01 Keiko, B-02 Tessa, N-01 Kwame Petrology; B-03+B-04 cleared for Player Executive Suite) & Grow-Light Sub-Panel present")
	_assert(h3_node.find_child("H3_LabN01_Elena", true, false) != null and h3_node.find_child("H3_LabB01_Lukas", true, false) != null and h3_node.find_child("H3_LabB02_Ollie", true, false) != null and h3_node.find_child("H3_LabB34_Mei", true, false) != null and h3_node.find_child("H3_Mei_KilnGlycolJacket", true, false) != null and h3_node.find_child("H3_Mei_WoolSpinner", true, false) != null and h3_node.find_child("H3_Mei_RockCrusher", true, false) != null and h3_node.find_child("H3_Ollie_LiIonVault", true, false) != null and h3_node.find_child("H3_Ollie_PLSSManifold", true, false) != null and h3_node.find_child("H3_EastRF_ColdplateRack", true, false) != null,
		"H3 D-032 labs (N-01 Elena, B-01 Lukas, B-02 Ollie Li-Ion Vault & PLSS, unified B-03+B-04 Mei Kiln/Spinner/Crusher Hall, East RF Coldplate) present")

	# 4d. Carryable Personal Props (Director Note #3: Mateo's acoustic guitar + wall mount sync, mugs, tablets!)
	clock.call("set_time", 1, 540.0) # 09:00 Work shift
	crew._snap_all_to_current_time()
	_assert(crew.get_crew_carried_prop("nadya") == "tablet" and crew.get_crew_carried_prop("samira") == "tablet",
		"Crew carry field tablets during work shifts (nadya=%s, samira=%s)" % [crew.get_crew_carried_prop("nadya"), crew.get_crew_carried_prop("samira")])

	# Check Mateo's guitar wall mount vs carried state
	var guitar_cradle := h1_node.find_child("H1_Mateo_GuitarWallMount", true, false) as Node3D
	_assert(guitar_cradle != null, "H1_Mateo_GuitarWallMount exists in Mateo's berth (H1 B3)")
	if guitar_cradle != null:
		# While Mateo is sleeping at 02:00 -> guitar is mounted on H1 B3 wall cradle!
		clock.call("set_time", 1, 120.0)
		crew._snap_all_to_current_time()
		_assert(crew.get_crew_carried_prop("mateo") == "" and guitar_cradle.visible == true,
			"Mateo's guitar stays mounted on H1 B3 wall while sleeping")
		# Find a sol where Mateo picks TV_MOVIES or CARDS in evening rec (1200 min -> Lounge!)
		var mateo_lounge_sol := -1
		for s in range(1, 30):
			var rec := CrewRoutines.compute_evening_rec(s)
			var pick := str((rec["assignments"] as Dictionary).get("mateo", ""))
			if pick == "TV_MOVIES" or pick == "CARDS":
				mateo_lounge_sol = s
				break
		_assert(mateo_lounge_sol > 0, "Found evening sol (%d) where Mateo heads to H1 Lounge rec" % mateo_lounge_sol)
		if mateo_lounge_sol > 0:
			clock.call("set_time", mateo_lounge_sol, 1210.0)
			crew._snap_all_to_current_time()
			_assert(crew.get_crew_carried_prop("mateo") == "guitar" and guitar_cradle.visible == false,
				"Mateo visibly carries his acoustic guitar during H1 Lounge rec (and H1 B3 wall mount hides!)")

	# Breakfast mug check (check Sol 1 735 min Lunch -> crew carry personal mug/thermos!)
	clock.call("set_time", 1, 735.0)
	crew._snap_all_to_current_time()
	var any_mug := false
	for cid in expected_ids:
		if crew.get_crew_carried_prop(cid) == "mug":
			any_mug = true
			break
	_assert(any_mug, "Crew visibly carry personal mugs / Cal's steel thermos during meals")

	# ------------------------------------------------------------------
	# 5. WAVE 1: ARTICULATED PUPPETS, HYGIENE DWELL, MULTI-STATION SHIFTS,
	#    H3 EURO GAME TABLE, SPE SHELTER & LOW-CPU FRAME-TIME BENCHMARK
	# ------------------------------------------------------------------
	print("\n[5/5] Verifying Wave 1 articulated puppets, hygiene dwell, multi-station shifts, H3 game table, SPE shelter & CPU budget...")
	var req_pivots: Array[String] = [
		"Pelvis", "Torso", "Head",
		"ShoulderL", "UpperArmL", "ElbowL", "ForearmL",
		"ShoulderR", "UpperArmR", "ElbowR", "ForearmR",
		"HipL", "ThighL", "KneeL", "ShinL", "FootL",
		"HipR", "ThighR", "KneeR", "ShinR", "FootR",
		"PropSocketR", "BackSocket", "StatusLabel",
	]
	var heights_seen: Array[float] = []
	var all_limbs_ok := true
	for cid in expected_ids:
		var pn: Node3D = crew.get_crew_node(cid)
		if pn == null:
			all_limbs_ok = false
			continue
		heights_seen.append(float(pn.get("height_m")))
		for jname in req_pivots:
			if pn.find_child(jname, true, false) == null:
				push_error("Missing articulated pivot %s on %s" % [jname, cid])
				all_limbs_ok = false
	_assert(all_limbs_ok, "All 11 crew puppets have complete articulated limb hierarchies & prop sockets")
	_assert(heights_seen.min() >= 1.59 and heights_seen.max() <= 1.90 and (heights_seen.max() - heights_seen.min()) >= 0.22,
		"Individualized crew heights span %.2f..%.2f m" % [heights_seen.min(), heights_seen.max()])

	# Verify articulated poses visibly articulate joints (SIT_DINING vs SLEEP vs WORK!)
	clock.call("set_time", 1, 735.0)
	crew._snap_all_to_current_time()
	var nadya_sit_pose: String = crew.get_crew_pose("nadya")
	var nadya_hip: Node3D = crew.get_crew_node("nadya").find_child("HipL", true, false) as Node3D
	var nadya_pel: Node3D = crew.get_crew_node("nadya").find_child("Pelvis", true, false) as Node3D
	_assert(nadya_sit_pose == "SIT_DINING" and nadya_hip != null and nadya_hip.rotation.x > 1.0,
		"Lunch seated pose bends hips cleanly (pose=%s, hip_x=%.2f rad)" % [nadya_sit_pose, nadya_hip.rotation.x if nadya_hip != null else 0.0])

	# Rigorous 02:00 LMST Supine Sleep Verification across ALL 11 crew berths!
	# Exact SiteBuilder _add_berth() mattress top = 0.19 + 0.490 = 0.680 m; bed axis foot->pillow = +Z (0, 0, +1).
	clock.call("set_time", 1, 120.0)
	crew._snap_all_to_current_time()
	await process_frame
	var berth_bed_truth := {
		"nadya":  {"hx": -30.0, "cx": -10.34, "pillow_z": -3.360}, # H1 B1
		"cal":    {"hx": -30.0, "cx": -10.34, "pillow_z": -0.585}, # H1 B2
		"mateo":  {"hx": -30.0, "cx":  10.34, "pillow_z": -3.360}, # H1 B3
		"samira": {"hx": -30.0, "cx":  10.34, "pillow_z": -0.585}, # H1 B4
		"tessa":  {"hx":   0.0, "cx": -10.34, "pillow_z": -3.360}, # H2 B1
		"keiko":  {"hx":   0.0, "cx": -10.34, "pillow_z": -0.585}, # H2 B2
		"kwame":  {"hx":   0.0, "cx":  10.34, "pillow_z": -3.360}, # H2 B3
		"elena":  {"hx":  30.0, "cx": -10.34, "pillow_z": -3.360}, # H3 B1
		"lukas":  {"hx":  30.0, "cx": -10.34, "pillow_z": -0.585}, # H3 B2
		"mei":    {"hx":  30.0, "cx":  10.34, "pillow_z": -3.360}, # H3 B3
		"ollie":  {"hx":  30.0, "cx":  10.34, "pillow_z": -0.585}, # H3 B4
	}
	const MATTRESS_TOP_Y: float = 0.19 + 0.490 # 0.680 m
	var all_sleep_aligned := true
	var min_spine_dot := 1.0
	var max_pillow_err := 0.0
	var min_body_clear := 99.0
	var max_body_clear := -99.0
	for cid in expected_ids:
		var pn: Node3D = crew.get_crew_node(cid)
		var pel: Node3D = pn.find_child("Pelvis", true, false) as Node3D
		var cran: Node3D = pn.find_child("Cranium", true, false) as Node3D
		var pose_now: String = crew.get_crew_pose(cid)
		var truth: Dictionary = berth_bed_truth[cid] as Dictionary
		var pillow_world := Vector3(float(truth["hx"]) + float(truth["cx"]), MATTRESS_TOP_Y, float(truth["pillow_z"]))
		if pose_now != "SLEEP_SUPINE" or pel == null or cran == null:
			push_error("Sleep FAIL %s: pose=%s pel=%s cran=%s" % [cid, pose_now, str(pel), str(cran)])
			all_sleep_aligned = false
			continue
		var p_pos: Vector3 = pel.global_position
		var h_pos: Vector3 = cran.global_position
		var spine_dir: Vector3 = (h_pos - p_pos).normalized()
		var spine_dot: float = spine_dir.dot(Vector3(0.0, 0.0, 1.0))
		var pillow_xz_err: float = Vector2(h_pos.x - pillow_world.x, h_pos.z - pillow_world.z).length()
		var pel_clear: float = p_pos.y - MATTRESS_TOP_Y
		var head_clear: float = h_pos.y - MATTRESS_TOP_Y
		min_spine_dot = minf(min_spine_dot, spine_dot)
		max_pillow_err = maxf(max_pillow_err, pillow_xz_err)
		min_body_clear = minf(min_body_clear, minf(pel_clear, head_clear))
		max_body_clear = maxf(max_body_clear, maxf(pel_clear, head_clear))
		if spine_dot < 0.96 or pillow_xz_err > 0.28 or pel_clear < 0.02 or pel_clear > 0.25 or head_clear < 0.02 or head_clear > 0.25:
			push_error("Sleep alignment FAIL for %s: dot=%.3f pillow_err=%.3f pel_clr=%.3f head_clr=%.3f" % [cid, spine_dot, pillow_xz_err, pel_clear, head_clear])
			all_sleep_aligned = false
	_assert(all_sleep_aligned,
		"All 11 crew sleep strictly lengthwise in SLEEP_SUPINE on top of mattress with head on pillow (min_dot=%.3f >= 0.96, max_pillow_err=%.3f m <= 0.28, clr=[%.3f..%.3f] m)" % [min_spine_dot, max_pillow_err, min_body_clear, max_body_clear])

	# Morning Restroom-FIRST (HYGIENE_TOILET -> HYGIENE_VANITY >= 8.0 sim min) + Workday Toilet & Handwash Breaks across ALL 11 crew!
	var sol1_sched: Dictionary = CrewRoutines.build_sol_schedule(1)
	var min_hyg_dwell: float = 999.0
	var all_restroom_first := true
	var all_workday_pitstops := true
	for cid in expected_ids:
		var blks: Array = (sol1_sched["blocks"] as Dictionary)[cid] as Array
		var toilet_min := 0.0
		var vanity_min := 0.0
		var toilet_start_m := 9999.0
		var vanity_start_m := 9999.0
		var saw_morning_toilet := false
		var saw_morning_vanity := false
		var workday_toilets := 0
		var workday_handwash := 0
		for b_v in blks:
			var b: Dictionary = b_v as Dictionary
			var b_s: float = float(b["start"])
			var b_e: float = float(b["end"])
			var lbl_s: String = str(b["label"])
			var pose_s: String = str(b.get("pose", ""))
			if b_s < 520.0 and pose_s == "HYGIENE_TOILET":
				toilet_min += b_e - b_s
				toilet_start_m = minf(toilet_start_m, b_s)
				saw_morning_toilet = true
				var mid_m: float = (b_s + b_e) * 0.5
				clock.call("set_time", 1, mid_m)
				crew._snap_all_to_current_time()
				var hroom: String = crew.get_crew_room(cid)
				if not (hroom.ends_with(":hygiene_w") or hroom.ends_with(":hygiene_e")):
					all_restroom_first = false
			elif b_s < 520.0 and (pose_s == "HYGIENE_VANITY" or pose_s == "GROOM_HAIR"):
				vanity_min += b_e - b_s
				vanity_start_m = minf(vanity_start_m, b_s)
				saw_morning_vanity = true
			elif b_s >= 520.0 and b_s < 1150.0 and pose_s == "HYGIENE_TOILET":
				workday_toilets += 1
			elif b_s >= 520.0 and b_s < 1150.0 and pose_s == "HYGIENE_VANITY":
				workday_handwash += 1
		min_hyg_dwell = minf(min_hyg_dwell, toilet_min + vanity_min)
		if not (saw_morning_toilet and saw_morning_vanity and toilet_start_m < vanity_start_m):
			push_error("Morning restroom-first FAIL for %s (toilet=%s@%.1f vanity=%s@%.1f)" % [cid, str(saw_morning_toilet), toilet_start_m, str(saw_morning_vanity), vanity_start_m])
			all_restroom_first = false
		if workday_toilets < 1 or workday_handwash < 1:
			push_error("Workday pitstop FAIL for %s (toilets=%d handwash=%d)" % [cid, workday_toilets, workday_handwash])
			all_workday_pitstops = false
	_assert(min_hyg_dwell >= 8.0 and all_restroom_first,
		"All 11 crew run morning Restroom-FIRST (HYGIENE_TOILET -> HYGIENE_VANITY, min=%.1f min >= 8.0) inside hygiene pods!" % min_hyg_dwell)
	_assert(all_workday_pitstops,
		"All 11 crew take workday Restroom + mandatory Handwash breaks during shifts")

	# Rotating Galley Roster (dinner_cook != dinner_dish per hab), Post-Gym & Dirty-Shift Showers, Zero Pod/Gym Double-Booking!
	var roster_ok := true
	var showers_ok := true
	var pod_double_bookings := 0
	var gym_double_bookings := 0
	for s_chk in range(1, 8):
		var sc_chk: Dictionary = CrewRoutines.build_sol_schedule(s_chk)
		var gr: Dictionary = sc_chk["galley_roster"] as Dictionary
		for hk in ["H1", "H2_PLAYER", "H3"]:
			var hr: Dictionary = gr[hk] as Dictionary
			if str(hr["dinner_cook"]) == str(hr["dinner_dish"]):
				roster_ok = false
		# Check zero per-side, per-fixture hygiene double-booking across all 3 habs x 2 sides x 3 fixtures!
		var pbs: Dictionary = sc_chk["pod_bookings"] as Dictionary
		for hk in ["H1", "H2_PLAYER", "H3"]:
			var hab_d: Dictionary = pbs[hk] as Dictionary
			for side_k in ["hyg_w", "hyg_e"]:
				var side_d: Dictionary = hab_d[side_k] as Dictionary
				for fix_k in ["toilet", "shower", "vanity"]:
					var ivs: Array = side_d[fix_k] as Array
					for k in range(ivs.size() - 1):
						if float((ivs[k] as Array)[1]) > float((ivs[k + 1] as Array)[0]) + 0.001:
							pod_double_bookings += 1
		# Check zero gym equipment collisions in Window 1 & Window 2
		var gw: Dictionary = sc_chk["gym_windows"] as Dictionary
		var w1_seen: Dictionary = {}
		for cid_g in (gw["w1"] as Dictionary).keys():
			var wp_g: String = str(((gw["w1"] as Dictionary)[cid_g] as Dictionary)["wp"])
			if w1_seen.has(wp_g):
				gym_double_bookings += 1
			w1_seen[wp_g] = true
		var w2_seen: Dictionary = {}
		for cid_g in (gw["w2"] as Dictionary).keys():
			var wp_g: String = str(((gw["w2"] as Dictionary)[cid_g] as Dictionary)["wp"])
			if w2_seen.has(wp_g):
				gym_double_bookings += 1
			w2_seen[wp_g] = true

	# Verify mandatory post-gym showers & post-dirty-shift showers (Nadya, Mei, Mateo) on Sol 1
	var sol1_blks: Dictionary = sol1_sched["blocks"] as Dictionary
	var sol1_gw: Dictionary = sol1_sched["gym_windows"] as Dictionary
	var gym_users_s1: Array[String] = []
	for wk in ["w1", "w2", "w3"]:
		for cid_g in (sol1_gw[wk] as Dictionary).keys():
			if not gym_users_s1.has(str(cid_g)):
				gym_users_s1.append(str(cid_g))
	for cid_chk in gym_users_s1:
		var had_pg_shower := false
		for b_v in (sol1_blks[cid_chk] as Array):
			var b: Dictionary = b_v as Dictionary
			if str(b.get("pose", "")) == "HYGIENE_SHOWER" and str(b["label"]).contains("Post-Gym"):
				had_pg_shower = true
		if not had_pg_shower:
			showers_ok = false
	for dirty_cid in ["nadya", "mei", "mateo"]:
		var had_sh := false
		for b_v in (sol1_blks[dirty_cid] as Array):
			var b: Dictionary = b_v as Dictionary
			if str(b.get("pose", "")) == "HYGIENE_SHOWER":
				had_sh = true
		if not had_sh:
			showers_ok = false
	_assert(roster_ok, "Rotating Galley Duty Roster guarantees dinner_cook != dinner_dish per hab across Sols 1..7")
	_assert(showers_ok, "Mandatory Post-Gym showers & dirty-shift showers (Nadya, Mei, Mateo) scheduled cleanly on Sol 1")
	_assert(pod_double_bookings == 0 and gym_double_bookings == 0,
		"ZERO hygiene pod double-bookings (%d) & ZERO gym equipment collisions (%d) across Sols 1..7" % [pod_double_bookings, gym_double_bookings])

	# Sol-7 Rest / Housekeeping / Earth Video-Mail Day Verification (sol = 7)
	var sol7_sched: Dictionary = CrewRoutines.build_sol_schedule(7)
	var sol7_ok := bool(sol7_sched.get("is_rest_day", false))
	var sol7_noisy_ops := 0
	var sol7_videomail_cnt := 0
	var sol7_housekeep_cnt := 0
	var sol7_sleepin_ok := true
	for cid in expected_ids:
		var base_w: float = float((sol7_sched["wake_mins"] as Dictionary)[cid])
		var act_w: float = float((sol7_sched["sleep_in_mins"] as Dictionary)[cid])
		if (act_w - base_w) < 45.0:
			sol7_sleepin_ok = false
		var has_vm := false
		var has_hk := false
		for b_v in ((sol7_sched["blocks"] as Dictionary)[cid] as Array):
			var b: Dictionary = b_v as Dictionary
			var lbl_7: String = str(b["label"])
			var wp_7: String = str(b["wp"])
			var pose_7: String = str(b.get("pose", ""))
			if lbl_7.begins_with("Earth Video-Mail") and wp_7.ends_with("_desk") and pose_7 == "SIT_DESK":
				has_vm = true
			if lbl_7.contains("Housekeeping") or pose_7 == "SWEEP" or pose_7 == "CLEAN_WIPE" or lbl_7.contains("Deep-Clean"):
				has_hk = true
			if wp_7 == "bsmt_fab_cnc" or wp_7 == "h2_kwame_saw" or wp_7 == "h3_mei_crusher":
				sol7_noisy_ops += 1
		if has_vm:
			sol7_videomail_cnt += 1
		if has_hk:
			sol7_housekeep_cnt += 1
	_assert(sol7_ok and sol7_sleepin_ok and sol7_videomail_cnt == 11 and sol7_housekeep_cnt == 11 and sol7_noisy_ops == 0,
		"Sol-7 Rest Day: +48-60m sleep-in, %d/11 housekeeping, %d/11 private desk Earth Video-Mail, %d noisy CNC/saw/crusher runs" % [sol7_housekeep_cnt, sol7_videomail_cnt, sol7_noisy_ops])

	# Audio Integration Contract: get_active_audio_triggers() returns exact keys & fires live!
	var trig_keys_ok := true
	var req_trig_keys: Array[String] = [
		"h1_cnc_active", "h1_gym_treadmill", "h1_gym_bike", "h1_med_centrifuge",
		"h2_keiko_bsc", "h2_tessa_hood", "h2_kwame_saw", "h3_mei_crusher",
		"h1_mateo_guitar", "h3_hifi_active", "showers", "vanities", "toilets", "galley_active",
	]
	# Snap to Nadya's Morning CNC shift (~595 min) & check CNC + BSC + Hood + Crusher triggers
	clock.call("set_time", 1, 595.0)
	crew._snap_all_to_current_time()
	var t_work: Dictionary = crew.get_active_audio_triggers()
	for rk in req_trig_keys:
		if not t_work.has(rk):
			trig_keys_ok = false
	var saw_cnc_trig := bool(t_work.get("h1_cnc_active", false))
	var saw_bsc_trig := bool(t_work.get("h2_keiko_bsc", false))
	var saw_crusher_trig := bool(t_work.get("h3_mei_crusher", false))
	# Snap to Dinner Cook prep (~1084 min) & check galley_active trigger
	clock.call("set_time", 1, 1084.0)
	crew._snap_all_to_current_time()
	var t_galley: Dictionary = crew.get_active_audio_triggers()
	var saw_galley_trig := not (t_galley.get("galley_active", []) as Array).is_empty()
	# Snap to Nadya's morning restroom block & check toilets trigger
	var saw_toilet_trig := false
	for b_v in (sol1_blks["nadya"] as Array):
		var b: Dictionary = b_v as Dictionary
		if str(b["label"]) == "Morning Hygiene (Restroom)":
			clock.call("set_time", 1, (float(b["start"]) + float(b["end"])) * 0.5)
			crew._snap_all_to_current_time()
			var t_hyg: Dictionary = crew.get_active_audio_triggers()
			saw_toilet_trig = not (t_hyg.get("toilets", []) as Array).is_empty()
			break
	# Snap to Nadya's post-shift/post-gym shower & check showers trigger
	var saw_shower_trig := false
	for b_v in (sol1_blks["nadya"] as Array):
		var b: Dictionary = b_v as Dictionary
		if str(b.get("pose", "")) == "HYGIENE_SHOWER":
			clock.call("set_time", 1, (float(b["start"]) + float(b["end"])) * 0.5)
			crew._snap_all_to_current_time()
			var t_sh: Dictionary = crew.get_active_audio_triggers()
			saw_shower_trig = not (t_sh.get("showers", []) as Array).is_empty()
			break
	_assert(trig_keys_ok and saw_cnc_trig and saw_bsc_trig and saw_crusher_trig and saw_galley_trig and saw_toilet_trig and saw_shower_trig,
		"get_active_audio_triggers() contract live & accurate (keys=%s cnc=%s bsc=%s crusher=%s galley=%s toilet=%s shower=%s)" % [
			str(trig_keys_ok), str(saw_cnc_trig), str(saw_bsc_trig), str(saw_crusher_trig), str(saw_galley_trig), str(saw_toilet_trig), str(saw_shower_trig)
		])

	# Multi-station specialist workday movement & ZERO player-room intrusion across daytime samples
	var sample_mins: Array[float] = [540.0, 650.0, 800.0, 910.0, 1020.0]
	var visited_wps_by_cid: Dictionary = {}
	for cid in expected_ids:
		visited_wps_by_cid[cid] = {}
	var any_player_intrusion := false
	for sm in sample_mins:
		clock.call("set_time", 1, sm)
		crew._snap_all_to_current_time()
		for cid in expected_ids:
			var wp_now: String = str((crew._crew_state[cid] as Dictionary).get("target_wp", ""))
			(visited_wps_by_cid[cid] as Dictionary)[wp_now] = true
			var rk_now: String = crew.get_crew_room(cid)
			if rk_now == "H2_PLAYER:berth4" or rk_now == "H2_PLAYER:lab_c" or rk_now == "H2_PLAYER:player_lab":
				any_player_intrusion = true
	var multi_station_crew := 0
	for cid in expected_ids:
		if (visited_wps_by_cid[cid] as Dictionary).size() >= 2:
			multi_station_crew += 1
	_assert(multi_station_crew == 11, "All 11 specialists rotate across >= 2 authentic workday stations (%d/11)" % multi_station_crew)
	_assert(not any_player_intrusion, "ZERO NPC intrusion into Player Berth 4 or Player Executive Suite across multi-station shifts")

	# D-034 H3 Game Night at relocated behind-couch Euro board-game table: world (+24.65, 0.19, +3.90)!
	var h3_game_sol := -1
	for s in range(1, 51):
		var rec := CrewRoutines.compute_evening_rec(s)
		if int((rec["cards_by_hab"] as Dictionary).get("H3", 0)) >= 2:
			h3_game_sol = s
			break
	_assert(h3_game_sol > 0, "Found H3 Game Night sol (%d)" % h3_game_sol)
	if h3_game_sol > 0:
		clock.call("set_time", h3_game_sol, 1210.0)
		crew._snap_all_to_current_time()
		var rec_h3 := CrewRoutines.compute_evening_rec(h3_game_sol)
		var asg_h3: Dictionary = rec_h3["assignments"] as Dictionary
		var h3_table_world := Vector3(24.65, 0.19, 3.90)
		var h3_seated_ok := true
		var h3_seated_cnt := 0
		for cid in ["elena", "lukas", "mei", "ollie"]:
			if str(asg_h3.get(cid, "")) == "CARDS":
				h3_seated_cnt += 1
				var p3: Vector3 = crew.get_crew_node(cid).position
				if p3.distance_to(h3_table_world) > 0.90 or crew.get_crew_pose(cid) != "SIT_GAME":
					h3_seated_ok = false
		_assert(h3_seated_cnt >= 2 and h3_seated_ok,
			"H3 Game Night seats %d crew around behind-couch Euro table (+24.65, +3.90) in SIT_GAME pose" % h3_seated_cnt)

	# SPE Solar-Storm Shelter Reaction
	clock.call("set_time", 1, 540.0)
	crew.set_spe_shelter_override(1)
	crew._snap_all_to_current_time()
	var all_sheltered := true
	for cid in expected_ids:
		if not crew.get_crew_room(cid).ends_with(":storm_haven") or crew.get_crew_activity(cid) != "SPE Storm Shelter":
			all_sheltered = false
	_assert(all_sheltered, "Active SPE storm routes all 11 awake crew into their hab's basement :storm_haven")
	crew.set_spe_shelter_override(-1)
	crew._snap_all_to_current_time()

	# Feature 1: Formal "First Sprout on Mars" Crew Gathering outside H2 Player Lab doorway
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	crew.trigger_first_sprout_gathering({"cultivar": "Buttercrunch Lettuce"})
	_assert(crew.is_first_sprout_gathering_active(), "First Sprout gathering activates cleanly")
	crew._snap_all_to_current_time()
	var sprout_cids: Array[String] = crew.get_first_sprout_participants()
	var sprout_ok := sprout_cids.size() >= 5
	var sprout_intrusion := false
	for scid in sprout_cids:
		var sp_act: String = crew.get_crew_activity(scid)
		var sp_room: String = crew.get_crew_room(scid)
		var sp_pos: Vector3 = crew.get_crew_node(scid).position
		if sp_act != "First Sprout Celebration!":
			sprout_ok = false
		if sp_room == "H2_PLAYER:lab_c" or sp_room == "H2_PLAYER:player_lab" or sp_room == "H2_PLAYER:berth4":
			sprout_intrusion = true
		if sp_pos.x < 5.2 or sp_pos.x > 9.6 or sp_pos.z < -0.45 or sp_pos.y > -2.0:
			sprout_ok = false
	_assert(sprout_ok and not sprout_intrusion,
		"First Sprout rallies %d crew to H2 basement doorway spine with 'First Sprout Celebration!' & ZERO lab intrusion" % sprout_cids.size())
	# Verify minimum 28s real-time wall-clock hold even if 26 sim-minutes elapse faster!
	clock.call("set_time", 1, 566.0)
	crew.step_real(0.5)
	_assert(crew.is_first_sprout_gathering_active(), "First Sprout holds cleanly for minimum 28s real wall-clock duration")
	# Advance past 28s real clock + 25 sim-min -> cleanly expires & restores normal routine!
	for _sr in range(60):
		crew.step_real(0.5)
	_assert(not crew.is_first_sprout_gathering_active(), "First Sprout gathering expires cleanly after 25 sim-min & 28 real-s")
	_assert(crew.get_crew_activity("keiko") != "First Sprout Celebration!", "Crew cleanly resume normal schedule after First Sprout celebration")

	# Feature 2: Guided H2 Arrival Orientation Escort (Airlock -> Berth 4 -> Player Lab doorway -> Complete & Skip)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	var seen_stages: Array[String] = []
	var comp_flags: Array[bool] = []
	var on_stage := func(stage_id: String, _spk: String, _line: String, _tw: Vector3) -> void:
		seen_stages.append(stage_id)
	var on_comp := func(skipped: bool) -> void:
		comp_flags.append(skipped)
	crew.orientation_stage_changed.connect(on_stage)
	crew.orientation_completed.connect(on_comp)

	var started_o: bool = crew.start_h2_arrival_orientation("tessa")
	var st_o1: Dictionary = crew.get_h2_orientation_state()
	_assert(started_o and crew.is_h2_orientation_active() and str(st_o1.get("stage_id", "")) == "airlock_welcome",
		"H2 arrival orientation starts cleanly at 'airlock_welcome' with Tessa")
	var orient_intrusion := false
	# Stage 1 -> Stage 2: Player steps inside H2 living common
	crew.set_orientation_player_pos_override(Vector3(0.0, 0.19, 3.80))
	crew.step_real(0.30)
	var st_o2: Dictionary = crew.get_h2_orientation_state()
	var tessa_r2: String = crew.get_crew_room("tessa")
	if tessa_r2 == "H2_PLAYER:berth4" or tessa_r2 == "H2_PLAYER:lab_c" or tessa_r2 == "H2_PLAYER:player_lab":
		orient_intrusion = true
	_assert(str(st_o2.get("stage_id", "")) == "berth_tour", "Orientation advances airlock_welcome -> berth_tour when player enters H2 living")
	# Stage 2 -> Stage 3: Player approaches Berth 4 doorway & Tessa arrives cleanly outside Berth 4
	crew.set_orientation_player_pos_override(Vector3(2.80, 0.19, -0.60))
	for _oi in range(45):
		crew.step_real(0.25)
		var tr_chk: String = crew.get_crew_room("tessa")
		if tr_chk == "H2_PLAYER:berth4" or tr_chk == "H2_PLAYER:lab_c" or tr_chk == "H2_PLAYER:player_lab":
			orient_intrusion = true
		if str(crew.get_h2_orientation_state().get("stage_id", "")) == "lab_tour":
			break
	var st_o3: Dictionary = crew.get_h2_orientation_state()
	_assert(str(st_o3.get("stage_id", "")) == "lab_tour", "Orientation advances berth_tour -> lab_tour outside H2 Berth 4")
	# Stage 3 -> Completed: Player steps inside H2 Player Lab
	crew.set_orientation_player_pos_override(Vector3(5.00, -2.68, -2.50))
	crew.step_real(0.30)
	var tr_fin: String = crew.get_crew_room("tessa")
	if tr_fin == "H2_PLAYER:berth4" or tr_fin == "H2_PLAYER:lab_c" or tr_fin == "H2_PLAYER:player_lab":
		orient_intrusion = true
	var econ_o: Object = crew._resolve_economy()
	var econ_flag_ok := (econ_o == null) or (not ("arrival_orientation_completed" in econ_o)) or bool(econ_o.get("arrival_orientation_completed"))
	_assert(not crew.is_h2_orientation_active() and comp_flags.size() == 1 and comp_flags[0] == false and econ_flag_ok and not orient_intrusion,
		"Orientation completes cleanly on entering Player Lab (stages=%s, zero Berth 4 / Lab intrusion, econ_flag=%s)" % [str(seen_stages), str(econ_flag_ok)])

	# Test skip_h2_arrival_orientation() clean exit
	crew.start_h2_arrival_orientation("tessa")
	crew.skip_h2_arrival_orientation()
	_assert(not crew.is_h2_orientation_active() and comp_flags.size() == 2 and comp_flags[1] == true,
		"skip_h2_arrival_orientation() exits cleanly & emits orientation_completed(true)")
	crew.set_orientation_player_pos_override(Vector3.INF)
	crew.orientation_stage_changed.disconnect(on_stage)
	crew.orientation_completed.disconnect(on_comp)

	# Low-CPU Frame-Time Benchmark (<= 0.45 ms/frame avg across all 11 crew incl. 3 realistic 53-bone H2 GLBs!)
	clock.call("set_time", 1, 610.0)
	crew._snap_all_to_current_time()
	crew.force_crew_walk_test("kwame", "h2_lab_n01", "h3_lab_c")
	crew.force_crew_walk_test("nadya", "berth_nadya", "bsmt_fab")
	crew.force_crew_walk_test("mateo", "bsmt_util_w", "h2_bsmt_chx")
	var bench_frames := 60
	var t0_us := Time.get_ticks_usec()
	for _fi in range(bench_frames):
		crew.step_real(1.0 / 60.0)
	var elapsed_us := Time.get_ticks_usec() - t0_us
	var avg_ms := float(elapsed_us) / (float(bench_frames) * 1000.0)
	_assert(avg_ms <= 0.45, "Average step_real() CPU time across all 11 crew (incl. 3 53-bone H2 GLBs) = %.3f ms (<= 0.45 ms budget)" % avg_ms)

	# =========================================================================
	# TEST 6: WAVE 2 HAB 2 SPLIT OUTFITS, MODESTY, CHOREOGRAPHED ACTIONS,
	#         ZERO-SLIDE MIXAMO WALK, AUTO-OPEN SLIDEDOORS & [F9] DEBUG DIRECTOR
	# =========================================================================
	print("\n[6/6] Verifying Wave 2 split outfits, modesty, choreographed actions, Mixamo walk, NPC doors & [F9] Debug Director...")
	var h2_rigs_ok := true
	for h2_cid in ["keiko", "tessa", "kwame"]:
		var hn: Node3D = crew.get_crew_node(h2_cid)
		var skel_h2 := hn.find_child("Skeleton3D", true, false) as Skeleton3D
		var body_mi := hn.find_child("Body", true, false) as MeshInstance3D
		var hc_mi := hn.find_child("HairCore", true, false) as MeshInstance3D
		var body_mat_ok := (body_mi != null and body_mi.get_surface_override_material(0) is ShaderMaterial)
		var hair_mat_ok := (hc_mi != null and hc_mi.get_surface_override_material(0) is ShaderMaterial)
		var outfits_present := true
		for om_name in [
			"Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
			"Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
			"Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
			"Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
			"Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
		]:
			if hn.find_child(om_name, true, false) == null:
				push_error("Missing split garment mesh %s on %s" % [om_name, h2_cid])
				outfits_present = false
		if not (bool(hn.call("has_realistic_rig")) and bool(hn.call("has_outfit_variants")) and skel_h2 != null and skel_h2.get_bone_count() == 53 and body_mat_ok and hair_mat_ok and outfits_present):
			push_error("H2 realistic rig FAIL for %s (skel=%s bones=%d body_sh=%s hair_sh=%s outfits=%s)" % [
				h2_cid, str(skel_h2 != null), skel_h2.get_bone_count() if skel_h2 != null else 0, str(body_mat_ok), str(hair_mat_ok), str(outfits_present)
			])
			h2_rigs_ok = false
	_assert(h2_rigs_ok, "All 3 Hab 2 crew load 53-bone Skeleton3D GLBs + NpcUltraMaterials + split garments + Outfit_Underwear + Outfit_Toilet_PantsDown")

	# Verify all 5 outfits switch cleanly with O(1) exclusive visibility AND strict modesty invariants!
	var outfits_seen_h2: Dictionary = {}
	var outfit_exclusive_ok := true
	for s_out in [1, 2, 3, 4]:
		var sc_o: Dictionary = CrewRoutines.build_sol_schedule(s_out)
		for h2_cid in ["keiko", "tessa", "kwame"]:
			var blks_o: Array = (sc_o["blocks"] as Dictionary)[h2_cid] as Array
			for bv in blks_o:
				var o_id := str((bv as Dictionary).get("outfit", ""))
				if not o_id.is_empty():
					outfits_seen_h2[o_id] = true
	var keiko_n: Node3D = crew.get_crew_node("keiko")
	var k_und := keiko_n.find_child("Outfit_Underwear", true, false) as MeshInstance3D
	var k_pd := keiko_n.find_child("Outfit_Toilet_PantsDown", true, false) as MeshInstance3D
	var k_sh := keiko_n.find_child("Outfit_Shower", true, false) as MeshInstance3D
	var k_wb := keiko_n.find_child("Outfit_Work_Bottom", true, false) as MeshInstance3D
	var k_wt := keiko_n.find_child("Outfit_Work_Top", true, false) as MeshInstance3D
	var k_ct := keiko_n.find_child("Outfit_Casual_Top", true, false) as MeshInstance3D
	for test_o in ["work", "casual", "gym", "sleep", "shower"]:
		keiko_n.call("set_outfit_variant", test_o)
		var vis_tops := 0
		for pair_o in [["work", "Outfit_Work_Top"], ["casual", "Outfit_Casual_Top"], ["gym", "Outfit_Gym_Top"], ["sleep", "Outfit_Sleep_Top"], ["shower", "Outfit_Shower"]]:
			var omi := keiko_n.find_child(pair_o[1], true, false) as MeshInstance3D
			if omi != null and omi.visible:
				vis_tops += 1
				if pair_o[0] != test_o:
					outfit_exclusive_ok = false
		if vis_tops != 1 or (k_und != null and k_und.visible) or (k_pd != null and k_pd.visible):
			outfit_exclusive_ok = false
	# Staged changing (top swap independent of bottom), toilet pants_lowered, and shower_active modesty checks!
	keiko_n.call("set_outfit_variant", "work")
	keiko_n.call("set_top_outfit", "casual")
	var staged_swap_ok := (k_ct != null and k_ct.visible and k_wt != null and not k_wt.visible and k_wb != null and k_wb.visible)
	keiko_n.call("set_outfit_variant", "work")
	keiko_n.call("set_pants_lowered", true)
	var toilet_modesty_ok := (bool(keiko_n.call("is_pants_lowered")) and k_wb != null and not k_wb.visible and k_pd != null and k_pd.visible and k_und != null and k_und.visible)
	keiko_n.call("set_pants_lowered", false)
	var toilet_restore_ok := (not bool(keiko_n.call("is_pants_lowered")) and k_wb != null and k_wb.visible and k_pd != null and not k_pd.visible and k_und != null and not k_und.visible)
	keiko_n.call("set_outfit_variant", "shower")
	keiko_n.call("set_shower_active", true)
	var shower_modesty_ok := (bool(keiko_n.call("is_shower_active")) and k_sh != null and not k_sh.visible and k_und != null and k_und.visible and k_wt != null and not k_wt.visible)
	keiko_n.call("set_shower_active", false)
	var shower_restore_ok := (not bool(keiko_n.call("is_shower_active")) and k_sh != null and k_sh.visible and k_und != null and not k_und.visible)
	_assert(outfits_seen_h2.size() == 5 and outfit_exclusive_ok and staged_swap_ok and toilet_modesty_ok and toilet_restore_ok and shower_modesty_ok and shower_restore_ok,
		"Split outfits & strict modesty invariants pass (5 outfits=%s, staged=%s, toilet=%s/%s, shower=%s/%s)" % [
			str(outfit_exclusive_ok), str(staged_swap_ok), str(toilet_modesty_ok), str(toilet_restore_ok), str(shower_modesty_ok), str(shower_restore_ok)
		])

	# Verify ALL 4 JSON Action Packs load & drive real-time HabBedController sheet morphs + HabFixturesController!
	var loaded_seqs: Array = keiko_n.call("get_loaded_action_names") as Array
	_assert(loaded_seqs.size() >= 19 and loaded_seqs.has("get_into_bed") and loaded_seqs.has("change_clothes") and loaded_seqs.has("use_toilet_enter") and loaded_seqs.has("take_shower_enter") and loaded_seqs.has("fridge_grab"),
		"All 4 choreographed ActionSequence JSON packs loaded cleanly (%d sequences)" % loaded_seqs.size())

	var p4_bed: Node = null
	var k_bed: Node = null
	for bn in get_nodes_in_group("hab_beds"):
		var bk_s := str(bn.get("bed_key"))
		if bk_s == "H2_PLAYER:berth4":
			p4_bed = bn
		elif bk_s == "H2_PLAYER:berth2":
			k_bed = bn
	var p4_initial_state: String = str(p4_bed.call("get_bedding_state")) if p4_bed != null else ""
	var seen_bed_states: Dictionary = {}
	for h2_cid in ["keiko", "tessa", "kwame"]:
		var blks_b: Array = (sol1_sched["blocks"] as Dictionary)[h2_cid] as Array
		var bkey_h2 := "H2_PLAYER:berth2" if h2_cid == "keiko" else ("H2_PLAYER:berth1" if h2_cid == "tessa" else "H2_PLAYER:berth3")
		for bv in blks_b:
			var b: Dictionary = bv as Dictionary
			var bs: String = str(b.get("bed_state", ""))
			if not bs.is_empty():
				clock.call("set_time", 1, (float(b["start"]) + float(b["end"])) * 0.5)
				crew._snap_all_to_current_time()
				var live_bs: String = crew.get_bed_state(bkey_h2)
				seen_bed_states[live_bs] = true
	# Live `get_into_bed` continuous sheet morph test on Keiko's bed (peels folded_back >= 0.85 at 1.4 s -> tucked >= 0.99 at 4.6 s!)
	var bed_morph_peel_ok := false
	var bed_morph_tuck_ok := false
	if k_bed != null:
		k_bed.call("set_bedding_state", "made")
		keiko_n.call("play_action_sequence", "get_into_bed", {
			"aisle_sign": 1.0,
			"bed_origin": crew._waypoints["h2_berth_keiko"],
			"bed_controller": k_bed,
			"blend_in": 0.0,
		})
		keiko_n.call("step_action_sequence", 1.40)
		var w_mid: Dictionary = k_bed.call("get_sheet_morph_weights") as Dictionary
		bed_morph_peel_ok = float(w_mid.get("folded", 0.0)) >= 0.85
		keiko_n.call("step_action_sequence", 3.25)
		var w_end: Dictionary = k_bed.call("get_sheet_morph_weights") as Dictionary
		bed_morph_tuck_ok = float(w_end.get("tucked", 0.0)) >= 0.98
	var p4_after_state: String = str(p4_bed.call("get_bedding_state")) if p4_bed != null else ""
	_assert(
		seen_bed_states.has("tucked_occupied") and seen_bed_states.has("messy") and seen_bed_states.has("made")
		and bed_morph_peel_ok and bed_morph_tuck_ok and p4_bed != null and p4_after_state == p4_initial_state,
		"HabBedController states (%s) + live get_into_bed sheet morph (peel=%s tuck=%s) verified; Player H2_PLAYER:berth4 untouched (%s)" % [
			str(seen_bed_states.keys()), str(bed_morph_peel_ok), str(bed_morph_tuck_ok), p4_after_state
		]
	)

	# Verify HabFixturesController + ActionSequence events (wardrobe open/close, toilet lid/pants, shower spray/towel + discrete skip cleanup!)
	var fc_node := get_first_node_in_group("hab_fixtures")
	_assert(fc_node != null, "HabFixturesController present in group 'hab_fixtures'")
	var fix_wardrobe_ok := false
	var fix_toilet_ok := false
	var fix_shower_ok := false
	var fix_skip_clean_ok := false
	if fc_node != null:
		clock.call("set_time", 1, 540.0)
		crew._snap_all_to_current_time()
		# Test wardrobe_actions open/close + staged outfit swap
		crew.command_crew_routine("keiko", "change_clothes", "casual")
		# Advance until wardrobe opens during change_clothes (teleport near wardrobe NOT used; fast-step real seconds!)
		var saw_wd_open := false
		for _wi in range(360):
			crew.step_real(0.10)
			if bool(fc_node.call("is_wardrobe_open", "H2_PLAYER:berth2")):
				saw_wd_open = true
			if str(crew.get_crew_outfit("keiko")) == "casual" and not bool(fc_node.call("is_wardrobe_open", "H2_PLAYER:berth2")) and saw_wd_open:
				fix_wardrobe_ok = true
				break
		# Test use_restroom (toilet lid opens, pants_lowered=true while seated, then pants up & lid closed on exit!)
		crew.command_crew_routine("keiko", "use_restroom")
		var saw_lid := false
		var saw_pants_down := false
		for _ti in range(380):
			crew.step_real(0.10)
			if bool(fc_node.call("is_toilet_lid_open", "H2_PLAYER:hyg_w")):
				saw_lid = true
			if bool(keiko_n.call("is_pants_lowered")):
				saw_pants_down = true
			if saw_lid and saw_pants_down and not bool(keiko_n.call("is_pants_lowered")) and not bool(fc_node.call("is_toilet_lid_open", "H2_PLAYER:hyg_w")):
				fix_toilet_ok = true
				break
		# Test take_shower (shower spray runs, towel hung on hook, shower_active=true, then discrete time skip cleans EVERYTHING!)
		crew.command_crew_routine("keiko", "take_shower")
		var saw_spray := false
		var saw_towel := false
		var saw_sh_modest := false
		for _si in range(420):
			crew.step_real(0.10)
			if bool(fc_node.call("is_shower_running", "H2_PLAYER:hyg_w")):
				saw_spray = true
			if bool(fc_node.call("is_shower_towel_hung", "H2_PLAYER:hyg_w")):
				saw_towel = true
			if bool(keiko_n.call("is_shower_active")):
				saw_sh_modest = true
			if saw_spray and saw_towel and saw_sh_modest:
				fix_shower_ok = true
				break
		# Discrete time jump mid-shower MUST leave zero water, zero lowered pants, zero shower_active!
		clock.call("set_time", 2, 540.0)
		crew._snap_all_to_current_time()
		fix_skip_clean_ok = (
			not bool(fc_node.call("is_shower_running", "H2_PLAYER:hyg_w"))
			and not bool(fc_node.call("is_shower_towel_hung", "H2_PLAYER:hyg_w"))
			and not bool(keiko_n.call("is_shower_active"))
			and not bool(keiko_n.call("is_pants_lowered"))
		)
	_assert(fix_wardrobe_ok and fix_toilet_ok and fix_shower_ok and fix_skip_clean_ok,
		"Choreographed fixtures & modesty verified (wardrobe=%s, toilet=%s, shower=%s, discrete_cleanup=%s)" % [
			str(fix_wardrobe_ok), str(fix_toilet_ok), str(fix_shower_ok), str(fix_skip_clean_ok)
		])

	# Verify Ground-Locked Mixamo Walk Clip advances cleanly across a full stride on all 3 Hab 2 realistic rigs!
	var mixamo_walk_ok := true
	for h2_cid in ["keiko", "tessa", "kwame"]:
		var hn: Node3D = crew.get_crew_node(h2_cid)
		var sk: Skeleton3D = hn.find_child("Skeleton3D", true, false) as Skeleton3D
		var bi_fl: int = sk.find_bone("foot_l")
		hn.call("set_activity_pose", "WALK", 0.05, 1.25, Vector3.INF, 0.0625)
		var p_start: Vector3 = sk.get_bone_global_pose(bi_fl).origin
		var max_span: float = 0.0
		for _wi in range(6):
			hn.call("set_activity_pose", "WALK", 0.20, 1.25, Vector3.INF, 0.25)
			var p_cur: Vector3 = sk.get_bone_global_pose(bi_fl).origin
			max_span = maxf(max_span, p_start.distance_to(p_cur))
		if max_span < 0.20:
			mixamo_walk_ok = false
	_assert(mixamo_walk_ok, "Ground-locked Mixamo walk clip articulates full stride cleanly across Keiko, Tessa & Kwame")

	# Verify SlideDoor NPC Proximity Auto-Open & Delay Close (respecting player _bodies_near!)
	var test_door: Node = d_h2_laba
	var npc_door_ok := false
	if test_door != null and test_door.has_method("set_npc_proximity_open"):
		test_door.call("set_openness", 0.0)
		test_door.call("set_npc_proximity_open", true)
		for _di in range(30):
			test_door._process(0.02)
		var opened_t: float = float(test_door.call("get_openness"))
		test_door.call("set_npc_proximity_open", false)
		for _di in range(60):
			test_door._process(0.02)
		var closed_t: float = float(test_door.call("get_openness"))
		npc_door_ok = (opened_t >= 0.95 and closed_t <= 0.05)
	_assert(npc_door_ok, "SlideDoor opens smoothly via set_npc_proximity_open(true) and auto-closes after close_delay when false")

	# Verify [F9] NPC Routine Debug Director Panel & Real Multi-Step Navigation (NEVER teleports or plays in place!)
	var dbg_panel: Node = crew.call("get_debug_panel") as Node
	_assert(dbg_panel != null and not bool(dbg_panel.get("visible")), "[F9] NpcRoutineDebugPanel mounted and strictly hidden at startup")
	clock.call("set_time", 1, 540.0) # 09:00: Keiko is downstairs in H2 B-01 Lab (y = -2.68)!
	crew._snap_all_to_current_time()
	var k_start_y: float = keiko_n.position.y
	var cmd_bed_ok: bool = crew.command_crew_routine("keiko", "bedtime")
	var k_after_cmd_y: float = keiko_n.position.y
	var k_path_bed_len: int = ((crew._crew_state["keiko"] as Dictionary)["path"] as Array).size()
	var walked_up_stairs := false
	var climbed_into_bed := false
	for _bi in range(420):
		crew.step_real(0.10)
		if keiko_n.position.y > -0.2:
			walked_up_stairs = true
		if str(crew.get_crew_activity("keiko")) == "Sleeping" and crew.get_crew_room("keiko") == "H2_PLAYER:berth2":
			climbed_into_bed = true
			break
	crew.command_crew_routine("keiko", "resume_schedule")
	var snap_dbg: Array = crew.get_crew_debug_snapshot()
	_assert(
		cmd_bed_ok and k_start_y < -2.0 and absf(k_after_cmd_y - k_start_y) < 0.05
		and k_path_bed_len >= 4 and walked_up_stairs and climbed_into_bed and snap_dbg.size() == 11,
		"[F9] Debug Director 'bedtime' from basement lab walks real stair path (no teleport, path=%d, stairs=%s, bed=%s) -> changes -> gets into bed cleanly" % [k_path_bed_len, str(walked_up_stairs), str(climbed_into_bed)]
	)

	# Verify Tessa wears 'work' during Arrival Orientation & First Sprout participants are properly dressed (never sleep/shower)!
	clock.call("set_time", 1, 120.0) # 02:00 (normally sleep!)
	crew._snap_all_to_current_time()
	crew.start_h2_arrival_orientation("tessa")
	crew.step_real(0.30)
	var tessa_orient_outfit: String = crew.get_crew_outfit("tessa")
	crew.skip_h2_arrival_orientation()
	crew.trigger_first_sprout_gathering({"cultivar": "Buttercrunch Lettuce"})
	crew._snap_all_to_current_time()
	var sprout_dressed_ok := true
	for scid in crew.get_first_sprout_participants():
		var so := crew.get_crew_outfit(scid)
		if so == "sleep" or so == "shower":
			sprout_dressed_ok = false
	crew._end_first_sprout_gathering()
	_assert(tessa_orient_outfit == "work" and sprout_dressed_ok,
		"Event outfit overrides enforced (Tessa orientation='%s', First Sprout all dressed=%s)" % [tessa_orient_outfit, str(sprout_dressed_ok)])

	print("\n[7/7] Verifying Wave 1 Overhaul: Stair Kinematics, Strict Same-Side Hygiene Queue & Dijkstra Obstacle-Free Pathing...")
	# 7A. Stair-Climbing Kinematics (UP + DOWN): tread-locked 56.2-deg slope, 0.62 m/s speed, POSE_STAIR_UP/DOWN, ZERO guardrail clip!
	clock.call("set_time", 1, 540.0) # 09:00: Keiko in H2 basement lab (y=-2.68)
	crew._snap_all_to_current_time()
	crew.command_crew_routine("keiko", "bedtime")
	var saw_stair_up := false
	var stair_up_slope_ok := true
	var stair_up_yaw_ok := true
	var guardrail_clip := false
	for _su in range(260):
		crew.step_real(0.10)
		var kp: Vector3 = keiko_n.position
		var kpose: String = str((crew._crew_state["keiko"] as Dictionary).get("pose", ""))
		if kp.y > -2.50 and kp.y < 0.05:
			if kpose == "stair_up":
				saw_stair_up = true
			var u_exp: float = clampf((1.04 - kp.x) / 2.08, 0.0, 1.0)
			var y_exp: float = lerpf(-2.68, 0.19, u_exp)
			if absf(kp.y - y_exp) > 0.04 or absf(kp.z - 1.35) > 0.04:
				stair_up_slope_ok = false
			if absf(wrapf(keiko_n.rotation.y - PI * 0.5, -PI, PI)) > 0.25:
				stair_up_yaw_ok = false
		elif absf(kp.y - 0.19) < 0.05:
			# Living deck: MUST NEVER enter stairwell guardrail box x in [-0.92..+1.08], z in [0.65..2.05]
			if kp.x > -0.92 and kp.x < 1.08 and kp.z > 0.65 and kp.z < 2.05:
				guardrail_clip = true
		if kp.y > 0.15 and kp.x < -3.0:
			break
	crew.command_crew_routine("keiko", "go_to_lab")
	var saw_stair_down := false
	var stair_down_yaw_ok := true
	for _sd in range(260):
		crew.step_real(0.10)
		var kp2: Vector3 = keiko_n.position
		var kpose2: String = str((crew._crew_state["keiko"] as Dictionary).get("pose", ""))
		if kp2.y > -2.50 and kp2.y < 0.05:
			if kpose2 == "stair_down":
				saw_stair_down = true
			if absf(wrapf(keiko_n.rotation.y - (-PI * 0.5), -PI, PI)) > 0.25:
				stair_down_yaw_ok = false
		elif absf(kp2.y - 0.19) < 0.05:
			if kp2.x > -0.92 and kp2.x < 1.08 and kp2.z > 0.65 and kp2.z < 2.05:
				guardrail_clip = true
		if kp2.y < -2.60 and kp2.x < -2.0:
			break
	crew.command_crew_routine("keiko", "resume_schedule")
	_assert(saw_stair_up and saw_stair_down and stair_up_slope_ok and stair_up_yaw_ok and stair_down_yaw_ok and not guardrail_clip,
		"Ship's stair kinematics verified (up=%s, down=%s, slope=%s, yaw_up=%s, yaw_dn=%s, zero_rail_clip=%s)" % [
			str(saw_stair_up), str(saw_stair_down), str(stair_up_slope_ok), str(stair_up_yaw_ok), str(stair_down_yaw_ok), str(not guardrail_clip)
		])

	# 7B. Strict Same-Side Hygiene Assignment Across ALL 11 Crew (Sols 1..7 + [F9] Debug Commands!)
	var same_side_violations := 0
	for s_side in range(1, 8):
		var sc_s: Dictionary = CrewRoutines.build_sol_schedule(s_side)
		var blks_s: Dictionary = sc_s["blocks"] as Dictionary
		for def_s in CrewRoutines.CREW_DEFS:
			var cid_s: String = str(def_s["id"])
			var req_side: String = str(CrewRoutines.CREW_HYGIENE_SIDE[cid_s])
			var bad_side: String = "hyg_e" if req_side == "hyg_w" else "hyg_w"
			for b_v in (blks_s[cid_s] as Array):
				var bwp: String = str((b_v as Dictionary)["wp"])
				if bwp.contains(bad_side):
					same_side_violations += 1
	for def_f9 in CrewRoutines.CREW_DEFS:
		var cid_f9: String = str(def_f9["id"])
		var req_s9: String = str(CrewRoutines.CREW_HYGIENE_SIDE[cid_f9])
		var bad_s9: String = "hyg_e" if req_s9 == "hyg_w" else "hyg_w"
		crew.command_crew_routine(cid_f9, "use_restroom")
		var q9: Array = (crew._crew_state[cid_f9] as Dictionary).get("debug_queue", []) as Array
		var tw9: String = str((crew._crew_state[cid_f9] as Dictionary).get("target_wp", ""))
		if tw9.contains(bad_s9):
			same_side_violations += 1
		for st9 in q9:
			if str((st9 as Dictionary).get("wp", "")).contains(bad_s9):
				same_side_violations += 1
		crew.clear_crew_routine_override(cid_f9)
	_assert(same_side_violations == 0, "ZERO cross-side hygiene violations across all 11 crew x 7 sols + [F9] commands (violations=%d)" % same_side_violations)

	# 7C. Live Per-Fixture Contention & Hallway Wait Queue (Tessa + Keiko simultaneously want H2 West Restroom!)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	var tessa_n: Node3D = crew.get_crew_node("tessa")
	tessa_n.position = crew._waypoints["h2_corridor_w_n"]
	keiko_n.position = crew._waypoints["h2_corridor_w_s"]
	crew.command_crew_routine("tessa", "use_restroom")
	crew.command_crew_routine("keiko", "use_restroom")
	var saw_keiko_waiting := false
	var saw_overlap_in_toilet := false
	var saw_keiko_entered_after := false
	for _wq in range(280):
		crew.step_real(0.10)
		var t_cs: Dictionary = crew._crew_state["tessa"] as Dictionary
		var k_cs: Dictionary = crew._crew_state["keiko"] as Dictionary
		var k_act: String = str(k_cs.get("activity", ""))
		if k_act.contains("Waiting for Restroom"):
			saw_keiko_waiting = true
		if bool(t_cs.get("in_toilet_stall", false)) and bool(k_cs.get("in_toilet_stall", false)):
			saw_overlap_in_toilet = true
		if saw_keiko_waiting and bool(k_cs.get("in_toilet_stall", false)):
			saw_keiko_entered_after = true
			break
	# Independent per-fixture check: Tessa holds H2_PLAYER:hyg_w:shower -> Keiko CAN acquire H2_PLAYER:hyg_w:toilet concurrently!
	crew.clear_crew_routine_override("tessa")
	crew.clear_crew_routine_override("keiko")
	var sh_lock_ok: bool = crew._try_acquire_hygiene_lock("tessa", crew._crew_state["tessa"], "H2_PLAYER:hyg_w:shower")
	var tl_concurrent_ok: bool = crew._try_acquire_hygiene_lock("keiko", crew._crew_state["keiko"], "H2_PLAYER:hyg_w:toilet")
	var sh_blocked_ok: bool = not crew._try_acquire_hygiene_lock("keiko", crew._crew_state["keiko"], "H2_PLAYER:hyg_w:shower")
	crew._release_hygiene_lock("tessa", crew._crew_state["tessa"])
	crew._release_hygiene_lock("keiko", crew._crew_state["keiko"])
	_assert(saw_keiko_waiting and not saw_overlap_in_toilet and saw_keiko_entered_after and sh_lock_ok and tl_concurrent_ok and sh_blocked_ok,
		"Per-fixture hygiene lock & hallway wait queue verified (waited=%s, zero_overlap=%s, entered_after=%s, concurrent_shower_toilet=%s)" % [
			str(saw_keiko_waiting), str(not saw_overlap_in_toilet), str(saw_keiko_entered_after), str(sh_lock_ok and tl_concurrent_ok and sh_blocked_ok)
		])

	# 7D. Automated Geometric Obstacle-Clear Pathing & Dijkstra Audit (ALL living-deck edges across H1, H2, H3!)
	var edge_collisions: Array[String] = []
	var hab_origins := {"": -30.0, "h2_": 0.0, "h3_": 30.0}
	for pfx_v in hab_origins.keys():
		var pfx_s: String = str(pfx_v)
		var hx_o: float = float(hab_origins[pfx_v])
		# Obstacle AABBs in hab-local (x0, x1, z0, z1)
		var obs_aabbs: Array[Array] = [
			["stair_guardrail", -0.92, 1.08, 0.66, 2.04],
			["dining_table", 4.48, 6.62, 3.10, 4.00],
			["lounge_sofa_e", -7.90, -7.14, 2.18, 4.94],
			["hyg_w_sh_wing", -1.07, -0.15, -3.39, -3.31],
			["hyg_w_tl_wing", -1.07, -0.15, -1.29, -1.21],
			["hyg_e_sh_wing", 0.15, 1.07, -3.39, -3.31],
			["hyg_e_tl_wing", 0.15, 1.07, -1.29, -1.21],
		]
		if pfx_s == "h3_":
			obs_aabbs.append(["h3_game_table", -5.80, -4.90, 3.54, 4.26])
		for wp_a_v in crew._edges.keys():
			var wp_a: String = str(wp_a_v)
			if pfx_s == "" and (wp_a.begins_with("h2_") or wp_a.begins_with("h3_") or wp_a.begins_with("tunnel_")):
				continue
			if pfx_s != "" and not wp_a.begins_with(pfx_s):
				continue
			var pa: Vector3 = crew._waypoints[wp_a] as Vector3
			if absf(pa.y - 0.19) > 0.05:
				continue
			for wp_b_v in (crew._edges[wp_a] as Array):
				var wp_b: String = str(wp_b_v)
				if wp_b <= wp_a:
					continue
				var pb: Vector3 = crew._waypoints[wp_b] as Vector3
				if absf(pb.y - 0.19) > 0.05:
					continue
				var ax: float = pa.x - hx_o
				var az: float = pa.z
				var bx: float = pb.x - hx_o
				var bz: float = pb.z
				for ob in obs_aabbs:
					var ob_name: String = str(ob[0])
					# Allow the final front-entry step onto the sofa cushion itself (lounge_front_* -> lounge_tv_1/2 from x < -7.94)
					if ob_name == "lounge_sofa_e" and ((wp_a.contains("lounge_tv_") and wp_b.contains("lounge_front_")) or (wp_b.contains("lounge_tv_") and wp_a.contains("lounge_front_"))):
						continue
					if _seg_intersects_rect(ax, az, bx, bz, float(ob[1]), float(ob[2]), float(ob[3]), float(ob[4])):
						edge_collisions.append("%s->%s hits %s" % [wp_a, wp_b, ob_name])
	# Dijkstra sanity: Berth 2 -> Stairs MUST go via corridor_w_mouth -> stair_approach_w (NEVER overshooting to corridor_w_mid z=2.55!)
	var b2_to_stair: Array = crew._find_path("h2_berth_keiko_door", "h2_stair_lip_top")
	var b2_direct_ok: bool = b2_to_stair.has("h2_corridor_w_mouth") and not b2_to_stair.has("h2_corridor_w_mid")
	# Common East -> Stairs MUST go around North of guardrail via common_center -> common_w -> stair_approach_w!
	var ce_to_stair: Array = crew._find_path("h2_common_e", "h2_stair_lip_top")
	var ce_around_rail_ok: bool = ce_to_stair.has("h2_common_w") and ce_to_stair.has("h2_stair_approach_w")
	_assert(edge_collisions.is_empty() and b2_direct_ok and ce_around_rail_ok,
		"Obstacle-free living graph & Dijkstra verified (collisions=%d %s, b2_direct=%s, around_rail=%s)" % [
			edge_collisions.size(), str(edge_collisions.slice(0, 4)), str(b2_direct_ok), str(ce_around_rail_ok)
		])

	# Sealed-Hab PVS Culling Regression Guard: ALL 11 indoor crew MUST stay visible in tree inside sealed H1
	# (both sleeping at 02:00 AND awake at 10:30) while exterior MarsGround & Starship_Ship4 are PVS-culled!
	var wp_pvs := main_inst.get_node_or_null("WalkPlayer") as CharacterBody3D
	var mg_pvs := main_inst.get_node_or_null("MarsGround") as Node3D
	var ship4_pvs := main_inst.find_child("Starship_Ship4", true, false) as Node3D
	if wp_pvs != null:
		wp_pvs.global_position = Vector3(-30.0, 0.40, 2.20)
		if wp_pvs.has_method("_sync_camera_transform"):
			wp_pvs.call("_sync_camera_transform", false)
		main_inst.call("_update_hab_light_culling", true)
	_assert(mg_pvs != null and not mg_pvs.visible, "Sealed H1 PVS culling hides exterior MarsGround")
	_assert(ship4_pvs != null and not ship4_pvs.is_visible_in_tree(), "Sealed H1 PVS culling hides exterior Starship_Ship4")

	for check_spec in [[120.0, "02:00 sleeping"], [630.0, "10:30 awake"]]:
		clock.call("set_time", 1, float(check_spec[0]))
		crew._snap_all_to_current_time()
		await process_frame
		var vis_cnt := 0
		for cid in expected_ids:
			var cn: Node3D = crew.get_crew_node(cid)
			if cn != null and cn.is_visible_in_tree():
				vis_cnt += 1
		_assert(vis_cnt == 11, "All 11 indoor crew remain visible_in_tree inside sealed H1 at %s (%d/11)" % [String(check_spec[1]), vis_cnt])

	print("==============================================")
	if _failures == 0:
		print("[ALL PASS] test_crew_routines_and_lighting.gd: 0 failures!")
		quit(0)
	else:
		print("[FAILED] test_crew_routines_and_lighting.gd: %d failure(s)" % _failures)
		quit(1)


static func _seg_intersects_rect(
	ax: float, az: float, bx: float, bz: float,
	rx0: float, rx1: float, rz0: float, rz1: float
) -> bool:
	# Liang-Barsky 2D line segment vs AABB intersection test
	var dx: float = bx - ax
	var dz: float = bz - az
	var t0: float = 0.0
	var t1: float = 1.0
	var ps := [-dx, dx, -dz, dz]
	var qs := [ax - rx0, rx1 - ax, az - rz0, rz1 - az]
	for i in range(4):
		var p: float = float(ps[i])
		var q: float = float(qs[i])
		if absf(p) < 1e-6:
			if q < 0.0:
				return false
		else:
			var r: float = q / p
			if p < 0.0:
				if r > t1:
					return false
				if r > t0:
					t0 = r
			else:
				if r < t0:
					return false
				if r < t1:
					t1 = r
	return t0 <= t1
