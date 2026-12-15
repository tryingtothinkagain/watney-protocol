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
	var player_space_violations: int = 0
	for sol_i in [1, 2, 3, 7, 14]:
		for min_t in [120.0, 360.0, 410.0, 540.0, 740.0, 900.0, 1110.0, 1210.0, 1300.0, 1400.0]:
			clock.call("set_time", sol_i, min_t)
			crew._snap_all_to_current_time()
			for cid in expected_ids:
				var rkey: String = crew.get_crew_room(cid)
				if rkey == "H2_PLAYER:berth4" or rkey == "H2_PLAYER:player_lab":
					player_space_violations += 1
					push_error("Violation: %s in %s at Sol %d %.0f min" % [cid, rkey, sol_i, min_t])
	_assert(player_space_violations == 0, "ZERO NPCs ever enter Player Bedroom (H2 berth4) or Player Agronomy Lab (H2 B-04)")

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

	# Explicit brick-tunnel pathfinding check: H2 -> H3 & H3 -> H1 Gym
	crew.force_crew_walk_test("kwame", "h2_lab_c", "h3_lab_c")
	var kw_path: Array = (crew._crew_state["kwame"] as Dictionary)["path"] as Array
	_assert(kw_path.has("tunnel_h2_h3_mid"), "Kwame H2->H3 path routes cleanly through tunnel_h2_h3_mid (path=%s)" % [str(kw_path)])

	crew.force_crew_walk_test("elena", "h3_lab_a", "bsmt_gym_treadmill")
	var el_path: Array = (crew._crew_state["elena"] as Dictionary)["path"] as Array
	_assert(el_path.has("tunnel_h2_h3_mid") and el_path.has("tunnel_h1_h2_mid"),
		"Elena H3->H1 Gym path routes cleanly through BOTH brick tunnels (tunnel_h2_h3_mid & tunnel_h1_h2_mid)")

	# Real-time speed test under 60x clock scale for H2 crewmember (kwame)
	var orig_scale: float = float(clock.get("time_scale_min_per_sec"))
	clock.set("time_scale_min_per_sec", 3.3 * 60.0)
	clock.call("set_time", 1, 540.0)
	crew._snap_all_to_current_time()
	crew.force_crew_walk_test("kwame", "h2_berth_kwame", "h2_lab_c")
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

	# Verify H1 merged NOC bay (B-03 + B-04): opening West NOC door lights BOTH halves!
	sb.call("update_room_occupancy_lighting", true, Vector3(-27.2, -1.2, 0.0))
	_assert(not l_h1_labc.visible and not l_h1_plab.visible,
		"H1 merged NOC stays technically OFF behind closed doors")
	_open_door_instant(d_h1_labc, 1.0)
	sb.call("update_room_occupancy_lighting", true, Vector3(-27.2, -1.2, 0.0))
	_assert(l_h1_labc.visible and l_h1_plab.visible,
		"Opening H1 NOC door lights BOTH halves of merged NOC bay when Nadya/Cal are working")
	_open_door_instant(d_h1_labc, 0.0)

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

	print("==============================================")
	if _failures == 0:
		print("[ALL PASS] test_crew_routines_and_lighting.gd: 0 failures!")
		quit(0)
	else:
		print("[FAILED] test_crew_routines_and_lighting.gd: %d failure(s)" % _failures)
		quit(1)
