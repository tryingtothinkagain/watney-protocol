extends SceneTree
## Headless integration test suite for MOB-SEV-01 Landing Pad 2 -> Hab 2 Arrival Shuttle:
## 1. H2 Player Lab startup leaves Pressurized_Rover_SEV1 untouched at original home bay (0 extra GLBs).
## 2. Fresh Sol 1 Pad 2 arrival stages SEV-1 at Pad2_SEV1_Pickup (398.37, gy, 282.92) with Layer-2
##    ArrivalShuttleInteract collider, exact prompt text, and diegetic radio comms + live distance cue.
## 3. Boarding via ArrivalShuttleInteract starts smooth terrain-hugging shuttle ride with panoramic
##    cockpit camera, zero PLSS O2/battery drain, and live radio-comms milestone updates.
## 4. Pressing [Space] calls skip_shuttle_ride(), disembarking WalkPlayer suited with 100% PLSS at
##    H2 Airlock ramp (0.0, gy, 11.8) facing South (0.0), restoring SEV-1 home, setting
##    economy.arrival_shuttle_completed = true, and starting Dr. Tessa's H2 arrival orientation.
## 5. Full unskipped ~18 s ride completes cleanly and spline clears all pads/berms/signpost/cart.
## 6. On-foot arrival into H2 auto-returns SEV-1 home, completes shuttle flag, and triggers Tessa orientation.
## 7. Loading a save with arrival_shuttle_completed == true leaves SEV-1 untouched at home even near Pad 2.

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const MarsLandscapeBuilderScript := preload("res://scripts/site/mars_landscape_builder.gd")
const ArrivalShuttleScript := preload("res://scripts/site/arrival_shuttle_controller.gd")

var _failures: int = 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _resolve_economy(scene: Node) -> Object:
	var hm := scene.get_node_or_null("HydroLabManager")
	if hm != null and "sim" in hm:
		var sim_v: Variant = hm.get("sim")
		if sim_v is Object and "economy" in (sim_v as Object):
			return (sim_v as Object).get("economy") as Object
	return null


func _count_nodes_named(node: Node, target_name: String) -> int:
	var cnt := 1 if String(node.name) == target_name else 0
	for ch in node.get_children():
		cnt += _count_nodes_named(ch, target_name)
	return cnt


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	var player := scene.get_node_or_null("WalkPlayer") as CharacterBody3D
	var shuttle := scene.get_node_or_null("ArrivalShuttleController") as ArrivalShuttleScript
	var rover: Node3D = shuttle.get_rover_node() if shuttle != null else null
	var econ := _resolve_economy(scene)
	var routines := get_first_node_in_group("hab1_crew_routines")

	_assert(player != null, "Loaded WalkPlayer from main.tscn")
	_assert(shuttle != null, "ArrivalShuttleController mounted as child of Main in main.tscn")
	_assert(rover != null, "Resolved existing Pressurized_Rover_SEV1 inside MarsSurfaceInfrastructure")
	_assert(econ != null, "Resolved MartianEconomy from HydroLabManager.sim")
	_assert(routines != null, "Resolved Hab1CrewRoutines in group 'hab1_crew_routines'")
	if player == null or shuttle == null or rover == null or econ == null or routines == null:
		quit(1)
		return

	# Keep physics deterministic while still allowing explicit stepping
	player.set_physics_process(false)
	player.set_process(false)
	shuttle.set_process(false)

	var home_pos := shuttle.home_transform.origin
	_test_h2_lab_startup_untouched(scene, shuttle, rover, home_pos)
	_test_pad2_staging_and_comms(player, shuttle, rover)
	_test_board_ride_and_space_skip(player, shuttle, rover, econ, routines, home_pos)
	_test_full_unskipped_ride_and_spline_clearance(player, shuttle, rover, econ, routines, home_pos)
	_test_on_foot_arrival_fallback(player, shuttle, rover, econ, routines, home_pos)
	_test_loaded_save_completed_leaves_sev1_home(player, shuttle, rover, econ, home_pos)

	scene.queue_free()
	await process_frame

	if _failures == 0:
		print("PASS: all MOB-SEV-01 Arrival Shuttle staging, terrain-snapped ride, zero PLSS drain, [Space] skip, H2 orientation handoff, on-foot fallback, and save-load checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)


func _test_h2_lab_startup_untouched(scene: Node, shuttle: ArrivalShuttleScript, rover: Node3D, home_pos: Vector3) -> void:
	print("[Test 1] H2 Player Lab startup keeps Pressurized_Rover_SEV1 untouched at home (0 extra GLBs)...")
	_assert(not shuttle.is_staged_at_pad2() and not shuttle.is_riding(), "Shuttle starts IDLE_AT_HOME when WalkPlayer spawns in H2 Player Lab")
	_assert(absf(home_pos.x - (-17.5)) < 0.1 and absf(home_pos.z - 16.0) < 0.1, "Cached SEV-1 home bay is (-17.5, +16.0) (got %s)" % str(home_pos))
	_assert(rover.global_position.distance_to(home_pos) < 0.05, "Pressurized_Rover_SEV1 remains parked at home bay")
	_assert(shuttle.get_interact_node() == null, "No boarding interactable attached while parked at home")
	_assert(_count_nodes_named(scene, "MOB_SEV_01_Model") == 1, "Zero GLB duplication (strictly 1 MOB_SEV_01_Model in scene)")


func _test_pad2_staging_and_comms(player: CharacterBody3D, shuttle: ArrivalShuttleScript, rover: Node3D) -> void:
	print("[Test 2] Fresh Sol 1 Pad 2 arrival stages SEV-1 at Pad2_SEV1_Pickup with Layer-2 interactable & comms cue...")
	var spawn: Dictionary = SaveManagerScript.get_starship_arrival_spawn()
	player.call("deserialize_player_state", spawn)

	_assert(shuttle.is_staged_at_pad2(), "ArrivalShuttleController stages SEV-1 at Pad 2 on fresh Sol 1 arrival")
	var expected_pickup := Vector3(398.37, MarsLandscapeBuilderScript.sample_terrain_height(398.37, 282.92), 282.92)
	var dist_pickup := Vector2(rover.global_position.x - expected_pickup.x, rover.global_position.z - expected_pickup.z).length()
	_assert(dist_pickup < 0.25, "SEV-1 staged at Pad2_SEV1_Pickup (398.37, 282.92) (err=%.3f m)" % dist_pickup)
	_assert(absf(rover.global_position.y - expected_pickup.y) < 0.25, "Staged SEV-1 rests flush on terrain (y=%.3f vs gy=%.3f)" % [rover.global_position.y, expected_pickup.y])

	# Verify SEV-1 (+Z cockpit forward) faces SW toward departure waypoint (360, 240)
	var rover_fwd := Vector2(rover.global_transform.basis.z.x, rover.global_transform.basis.z.z).normalized()
	var depart_dir := Vector2(360.0 - expected_pickup.x, 240.0 - expected_pickup.z).normalized()
	_assert(rover_fwd.dot(depart_dir) > 0.85, "Staged SEV-1 nose faces SW departure heading toward outpost (dot=%.3f)" % rover_fwd.dot(depart_dir))

	# Verify Layer-2 ArrivalShuttleInteract collider & exact prompt text
	var interact_node := shuttle.get_interact_node()
	_assert(interact_node != null and interact_node.name == "ArrivalShuttleInteract", "ArrivalShuttleInteract attached cleanly to staged SEV-1")
	_assert(interact_node != null and interact_node.collision_layer == 2, "ArrivalShuttleInteract uses Layer-2 raycast collision")
	var prompt_txt := String(interact_node.call("get_prompt_text")) if interact_node != null else ""
	_assert(
		prompt_txt == "[F] / Click: Board MOB-SEV-01 Shuttle → Hab 2 (Arcadia Outpost)",
		"ArrivalShuttleInteract.get_prompt_text() matches spec ('%s')" % prompt_txt
	)

	# Verify diegetic Pad 2 radio comms prompt & live distance cue
	var comms_panel := shuttle.get_node_or_null("ArrivalShuttleHUD/ShuttleCommsPanel") as Control
	var meta_lbl := shuttle.get("_comms_meta_lbl") as Label
	var body_lbl := shuttle.get("_comms_body_lbl") as Label
	_assert(comms_panel != null and comms_panel.visible, "Pad 2 radio comms panel visible on Sol 1 arrival")
	_assert(meta_lbl != null and meta_lbl.text.find("SEV-1 SHUTTLE") >= 0 and meta_lbl.text.find("m") >= 0, "Live distance cue shown ('%s')" % (meta_lbl.text if meta_lbl != null else ""))
	_assert(body_lbl != null and body_lbl.text.find("Pad 2 berm chicane") >= 0, "Dr. Tessa Pad 2 chicane radio guidance shown")


func _test_board_ride_and_space_skip(
	player: CharacterBody3D,
	shuttle: ArrivalShuttleScript,
	rover: Node3D,
	econ: Object,
	routines: Node,
	home_pos: Vector3
) -> void:
	print("[Test 3] Boarding SEV-1, smooth terrain-snapped ride with zero PLSS O2 drain & [Space] skip -> H2 orientation...")
	var eva: Object = player.call("get_eva_suit_controller") as Object
	_assert(eva != null, "Resolved EvaSuitController on WalkPlayer")
	if eva != null:
		eva.set("o2_kg", 0.80)
		eva.set("battery_wh", 1120.0)

	var started_sig := [0]
	var completed_sig := [0]
	var skipped_flag := [false]
	var on_start := func() -> void: started_sig[0] += 1
	var on_done := func(sk: bool) -> void:
		completed_sig[0] += 1
		skipped_flag[0] = sk
	shuttle.connect("shuttle_ride_started", on_start)
	shuttle.connect("shuttle_ride_completed", on_done)

	# Trigger boarding via ArrivalShuttleInteract.interact() (exact click / [F] path!)
	var interact_node := shuttle.get_interact_node()
	interact_node.call("interact")

	_assert(started_sig[0] == 1 and shuttle.is_riding(), "Boarding via interact() starts MOB-SEV-01 shuttle ride")
	_assert(bool(player.call("is_shuttle_ride_active")), "WalkPlayer locks walking cleanly during shuttle ride")
	var shut_cam := shuttle.get_node_or_null("ShuttlePanoramicCamera") as Camera3D
	_assert(shut_cam != null and shut_cam.current, "Panoramic rover cockpit brow camera activated during ride")

	# Advance halfway (~9.0 s) while also stepping WalkPlayer._physics_process to prove zero PLSS O2 drain!
	var start_rover_xz := Vector2(rover.global_position.x, rover.global_position.z)
	var max_terrain_err := 0.0
	var monotonic_closer := true
	var prev_dist_h2 := start_rover_xz.length()
	for _step in range(18):
		shuttle.step_ride(0.5)
		player.call("_physics_process", 0.5)
		var rx := rover.global_position.x
		var rz := rover.global_position.z
		var gy := MarsLandscapeBuilderScript.sample_terrain_height(rx, rz)
		max_terrain_err = maxf(max_terrain_err, absf(rover.global_position.y - gy))
		var cur_d := Vector2(rx, rz).length()
		if cur_d > prev_dist_h2 + 5.0:
			monotonic_closer = false
		prev_dist_h2 = cur_d

	var mid_dist_moved := Vector2(rover.global_position.x, rover.global_position.z).distance_to(start_rover_xz)
	_assert(mid_dist_moved > 180.0 and monotonic_closer, "SEV-1 smoothly advances toward Hab 2 along spline (moved=%.1f m, rem=%.1f m)" % [mid_dist_moved, prev_dist_h2])
	_assert(max_terrain_err < 0.35, "SEV-1 hugs Martian terrain cleanly during ride (max_y_err=%.3f m)" % max_terrain_err)

	# Verify ZERO PLSS O2 or battery drain during pressurized cabin ride!
	if eva != null:
		_assert(
			absf(float(eva.get("o2_kg")) - 0.80) < 0.0001 and absf(float(eva.get("battery_wh")) - 1120.0) < 0.01,
			"Zero PLSS O2/battery drain while riding inside pressurized MOB-SEV-01 cabin"
		)

	# Verify [Space] Skip Ride hint visible in HUD
	var meta_lbl := shuttle.get("_comms_meta_lbl") as Label
	_assert(meta_lbl != null and meta_lbl.text.find("[Space] Skip Ride") >= 0, "Shuttle HUD shows '[Space] Skip Ride' hint")

	# Simulate real [Space] key press through WalkCamera._unhandled_input!
	var sp_ev := InputEventKey.new()
	sp_ev.keycode = KEY_SPACE
	sp_ev.pressed = true
	sp_ev.echo = false
	player.call("_unhandled_input", sp_ev)

	_assert(completed_sig[0] == 1 and skipped_flag[0], "Pressing [Space] triggers skip_shuttle_ride() and completes cleanly")
	_assert(shuttle.is_completed() and not shuttle.is_riding(), "Shuttle transitions to COMPLETED state")
	_assert(not bool(player.call("is_shuttle_ride_active")), "WalkPlayer movement unlocked after disembark")
	var player_cam := player.get_node_or_null("Pivot/Camera3D") as Camera3D
	_assert(player_cam != null and player_cam.current and (shut_cam == null or not shut_cam.current), "Restored WalkPlayer 144 Hz camera on disembark")

	# Verify disembark pose right in front of H2 Airlock ramp (0.0, gy, 11.8) facing South (0.0), suited w/ 100% PLSS!
	var h2_gy := MarsLandscapeBuilderScript.sample_terrain_height(0.0, 11.8)
	var dist_h2_ramp := Vector2(player.global_position.x - 0.0, player.global_position.z - 11.8).length()
	_assert(
		dist_h2_ramp < 0.10 and player.global_position.y >= h2_gy - 0.1,
		"WalkPlayer disembarks cleanly on solid ground at H2 Airlock ramp (pos=%s, gy=%.3f)" % [str(player.global_position), h2_gy]
	)
	_assert(absf(float(player.get("_yaw"))) < 0.02, "WalkPlayer faces South (yaw=0.0) straight at H2 Airlock hatch")
	if eva != null:
		_assert(
			bool(eva.get("suit_donned")) and absf(float(eva.get("o2_kg")) - 0.85) < 0.001,
			"Disembarked player is suited outdoors with full 100%% PLSS (0.85 kg O2)"
		)

	# Verify SEV-1 returned home, economy flag set, and Dr. Tessa H2 orientation started!
	_assert(rover.global_position.distance_to(home_pos) < 0.05, "Pressurized_Rover_SEV1 restored cleanly to original home bay")
	_assert(bool(econ.get("arrival_shuttle_completed")), "economy.arrival_shuttle_completed set to true")
	_assert(bool(routines.call("is_h2_orientation_active")), "Hab1CrewRoutines.start_h2_arrival_orientation('tessa') activated automatically")
	var o_state: Dictionary = routines.call("get_h2_orientation_state")
	_assert(
		String(o_state.get("guide_id", "")) == "tessa" and String(o_state.get("stage_id", "")) == "airlock_welcome",
		"Dr. Tessa waiting at H2 Airlock welcome stage (guide=%s, stage=%s)" % [String(o_state.get("guide_id", "")), String(o_state.get("stage_id", ""))]
	)

	shuttle.disconnect("shuttle_ride_started", on_start)
	shuttle.disconnect("shuttle_ride_completed", on_done)


func _test_full_unskipped_ride_and_spline_clearance(
	player: CharacterBody3D,
	shuttle: ArrivalShuttleScript,
	rover: Node3D,
	econ: Object,
	routines: Node,
	home_pos: Vector3
) -> void:
	print("[Test 4] Full ~18 s unskipped shuttle ride & obstacle-free spline clearance verification...")
	# Verify every sampled spline point stays clear of Pad 1 berm, Trailhead Signpost, and Utility Cart
	var pts := shuttle.get_route_points()
	_assert(pts.size() >= 100, "Route spline densely sampled (%d points)" % pts.size())
	var min_pad1 := 999.0
	var min_sign := 999.0
	var min_cart := 999.0
	for p: Vector3 in pts:
		var p2 := Vector2(p.x, p.z)
		min_pad1 = minf(min_pad1, p2.distance_to(Vector2(180.0, 300.0)))
		min_sign = minf(min_sign, p2.distance_to(Vector2(4.2, 15.2)))
		min_cart = minf(min_cart, p2.distance_to(Vector2(15.5, 16.0)))
	_assert(min_pad1 > 55.0, "Spline clears Pad 1 outer berm cleanly (min_dist=%.1f m > 55 m)" % min_pad1)
	_assert(min_sign > 3.5, "Spline clears MarsTrailheadSignpost (4.2, 15.2) cleanly (min_dist=%.2f m > 3.5 m)" % min_sign)
	_assert(min_cart > 3.5, "Spline clears Utility_Cart (15.5, 16.0) cleanly (min_dist=%.2f m > 3.5 m)" % min_cart)

	# Reset for a full unskipped 18 s ride
	routines.call("skip_h2_arrival_orientation")
	econ.set("arrival_shuttle_completed", false)
	econ.set("arrival_orientation_completed", false)
	shuttle.state = ArrivalShuttleScript.ShuttleState.IDLE_AT_HOME
	player.call("deserialize_player_state", SaveManagerScript.get_starship_arrival_spawn())
	_assert(shuttle.is_staged_at_pad2(), "Re-staged SEV-1 cleanly at Pad 2 for full ride test")

	var started := shuttle.start_shuttle_ride()
	_assert(started and shuttle.is_riding(), "start_shuttle_ride() launched full 18 s ride")
	# Step 18.5 s in 0.25 s increments
	var saw_all_milestones := [false, false, false]
	for _i in range(74):
		if not shuttle.is_riding():
			break
		shuttle.step_ride(0.25)
		var midx := int(shuttle.get("_last_milestone_idx"))
		if midx >= 0 and midx < 3:
			saw_all_milestones[midx] = true
	_assert(saw_all_milestones[0] and saw_all_milestones[1] and saw_all_milestones[2], "Displayed all 3 radio-comms milestones across the 18 s ride")
	_assert(shuttle.is_completed(), "Full 18 s ride completed automatically on reaching Hab 2 Airlock Porch")
	_assert(rover.global_position.distance_to(home_pos) < 0.05, "SEV-1 restored home after full unskipped ride")
	_assert(bool(econ.get("arrival_shuttle_completed")), "arrival_shuttle_completed marked true after full ride")


func _test_on_foot_arrival_fallback(
	player: CharacterBody3D,
	shuttle: ArrivalShuttleScript,
	rover: Node3D,
	econ: Object,
	routines: Node,
	home_pos: Vector3
) -> void:
	print("[Test 5] On-foot 470 m hike fallback into H2 auto-returns SEV-1 home & starts Tessa orientation...")
	routines.call("skip_h2_arrival_orientation")
	econ.set("arrival_shuttle_completed", false)
	econ.set("arrival_orientation_completed", false)
	shuttle.state = ArrivalShuttleScript.ShuttleState.IDLE_AT_HOME
	player.call("deserialize_player_state", SaveManagerScript.get_starship_arrival_spawn())
	_assert(shuttle.is_staged_at_pad2(), "SEV-1 staged at Pad 2 prior to on-foot hike")

	# Simulate player hiking on foot all the way into H2 living deck (indoors, dist < 14 m)
	player.global_position = Vector3(0.0, 0.25, 2.5)
	var eva: Object = player.call("get_eva_suit_controller") as Object
	if eva != null and eva.has_method("reset_position_tracking"):
		eva.call("reset_position_tracking", player.global_position)
	shuttle.evaluate_arrival_staging()

	_assert(shuttle.is_completed(), "On-foot arrival inside H2 marks shuttle completed")
	_assert(rover.global_position.distance_to(home_pos) < 0.05, "On-foot fallback returns SEV-1 cleanly to home bay")
	_assert(bool(econ.get("arrival_shuttle_completed")), "On-foot fallback sets economy.arrival_shuttle_completed = true")
	_assert(bool(routines.call("is_h2_orientation_active")), "On-foot fallback launches Dr. Tessa's H2 orientation")


func _test_loaded_save_completed_leaves_sev1_home(
	player: CharacterBody3D,
	shuttle: ArrivalShuttleScript,
	rover: Node3D,
	econ: Object,
	home_pos: Vector3
) -> void:
	print("[Test 6] Loading a save with arrival_shuttle_completed == true leaves SEV-1 untouched at home...")
	econ.set("arrival_shuttle_completed", true)
	shuttle.state = ArrivalShuttleScript.ShuttleState.IDLE_AT_HOME

	# Even if the loaded player happens to be standing right on Pad 2!
	player.call("deserialize_player_state", {
		"pos": [362.0, 0.56, 302.0],
		"yaw": 0.0,
		"pitch": 0.0,
		"crouching": false,
	})

	_assert(not shuttle.is_staged_at_pad2() and shuttle.is_completed(), "Completed save never re-stages SEV-1 at Pad 2")
	_assert(rover.global_position.distance_to(home_pos) < 0.05, "Pressurized_Rover_SEV1 stays untouched at home bay on completed save")
	_assert(shuttle.get_interact_node() == null, "No boarding interactable attached on completed save")
