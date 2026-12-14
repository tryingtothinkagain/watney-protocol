extends SceneTree
## Headless verification for Pipeline B:
## - Shared 53-bone AnimationLibrary (`crew_shared_anims.glb`)
## - Unskinned 53-bone SkeletonReviewRig (lean draw calls, full clip playback, scrub/speed/pause, look-at)
## - HumanNpcRig shared AnimationLibrary mounting (Harlan plays shared + 02_crew clips!)
## - Live First-Person Skeleton & Behavior Review Sandbox (`skeleton_review_sandbox.tscn`)

const SHARED_GLB := "res://assets/npc/animations/crew_shared_anims.glb"
const SKEL_RIG_SCENE := "res://scenes/npc/skeleton_review_rig.tscn"
const HARLAN_RIG_SCENE := "res://scenes/npc/harlan_reeves_rig.tscn"
const SANDBOX_SCENE := "res://scenes/npc/skeleton_review_sandbox.tscn"


func _initialize() -> void:
	call_deferred("_run_suite")


func _run_suite() -> void:
	var failures: Array[String] = []
	print("=== Pipeline B: Shared Animation Library & Skeleton Review Verification ===")

	# 1. Shared 53-bone GLB loads cleanly with all expected clips
	var shared_ps := load(SHARED_GLB) as PackedScene
	_assert(shared_ps != null, "Loaded %s cleanly" % SHARED_GLB, failures)
	if shared_ps != null:
		var inst := shared_ps.instantiate()
		var sk := inst.find_child("Skeleton3D", true, false) as Skeleton3D
		var ap := inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
		_assert(sk != null and sk.get_bone_count() == 53, "crew_shared_anims.glb has exact 53-bone rig.game_engine (%d)" % (sk.get_bone_count() if sk else 0), failures)
		_assert(ap != null, "crew_shared_anims.glb has AnimationPlayer", failures)
		if ap != null:
			var list := ap.get_animation_list()
			for req in ["idle_standing", "explain_gesture", "nod_approve", "walk", "walk_start", "crew_walk_normal_start"]:
				var found := false
				for an in list:
					if an == req or an.ends_with("/" + req):
						found = true
						break
				_assert(found, "Shared library contains clip '%s'" % req, failures)
		inst.free()

	# 2. SkeletonReviewRig instantiates, builds lean bone visuals, plays every clip, scrubs & pauses
	var skel_ps := load(SKEL_RIG_SCENE) as PackedScene
	_assert(skel_ps != null, "Loaded skeleton_review_rig.tscn", failures)
	if skel_ps != null:
		var srig := skel_ps.instantiate() as Node3D
		root.add_child(srig)
		await process_frame
		await process_frame
		var stats: Dictionary = srig.call("get_mesh_stats")
		_assert(int(stats.get("bone_count", 0)) == 53, "SkeletonReviewRig bound 53 bones", failures)
		_assert(int(stats.get("rod_segments", 0)) >= 45, "SkeletonReviewRig built articulated bone rods (%d)" % int(stats.get("rod_segments", 0)), failures)
		_assert(int(stats.get("active_draw_calls", 99)) <= 10, "SkeletonReviewRig ultra-lean draw calls (%d <= 10)" % int(stats.get("active_draw_calls", 99)), failures)
		var avail: PackedStringArray = srig.call("get_available_states")
		_assert(avail.size() >= 6, "SkeletonReviewRig exposes >= 6 shared clips (%d)" % avail.size(), failures)
		for clip in avail:
			srig.call("play_state", clip, 0.0)
			_assert(String(srig.call("get_current_state")) == clip, "SkeletonReviewRig plays '%s'" % clip, failures)
		srig.call("set_playback_speed", 0.25)
		_assert(absf(float(srig.call("get_playback_speed")) - 0.25) < 0.001, "SkeletonReviewRig speed control works (0.25x)", failures)
		srig.call("set_paused", true)
		_assert(bool(srig.call("is_paused")), "SkeletonReviewRig pause works", failures)
		srig.call("seek_normalized", 0.5)
		_assert(absf(float(srig.call("get_current_time_normalized")) - 0.5) < 0.02, "SkeletonReviewRig timeline scrub works (0.50)", failures)
		var dummy_target := Node3D.new()
		dummy_target.position = Vector3(0.8, 1.75, -2.5)
		root.add_child(dummy_target)
		srig.call("set_look_at_target", dummy_target)
		await process_frame
		dummy_target.queue_free()
		srig.queue_free()
		await process_frame

	# 3. HumanNpcRig (Dr. Harlan Reeves) mounts shared AnimationLibrary cleanly
	var harlan_ps := load(HARLAN_RIG_SCENE) as PackedScene
	_assert(harlan_ps != null, "Loaded harlan_reeves_rig.tscn", failures)
	if harlan_ps != null:
		var hrig := harlan_ps.instantiate() as Node3D
		root.add_child(hrig)
		await process_frame
		var shared_cnt := int(hrig.call("get_shared_clip_count"))
		_assert(shared_cnt >= 6, "HumanNpcRig mounted shared AnimationLibrary (%d clips)" % shared_cnt, failures)
		hrig.call("play_state", "crew_walk_normal_start", 0.0)
		_assert(String(hrig.call("get_current_state")) == "crew_walk_normal_start", "HumanNpcRig plays auto-discovered 02_crew clip 'crew_walk_normal_start'", failures)
		hrig.queue_free()
		await process_frame

	# 4. Live Review Sandbox scene instantiates cleanly with both actors & mockups
	var sb_ps := load(SANDBOX_SCENE) as PackedScene
	_assert(sb_ps != null, "Loaded skeleton_review_sandbox.tscn", failures)
	if sb_ps != null:
		var sb := sb_ps.instantiate() as Node3D
		root.add_child(sb)
		await process_frame
		await process_frame
		_assert(sb.call("get_skeleton_rig") != null, "Sandbox spawned UnskinnedSkeleton", failures)
		_assert(sb.call("get_harlan_rig") != null, "Sandbox spawned SkinnedHarlan for side-by-side comparison", failures)
		_assert(sb.get_node_or_null("MarsHab56DegStairMockup") != null, "Sandbox built 56.2 deg Mars Hab ship stair mockup", failures)
		_assert(sb.get_node_or_null("SlidingDoorframeMockup") != null, "Sandbox built sliding doorframe mockup", failures)
		_assert(sb.get_node_or_null("NftLabBenchMockup") != null, "Sandbox built NFT lab bench mockup", failures)
		sb.queue_free()
		await process_frame

	_finish(failures)


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if cond:
		print("  OK: " + msg)
	else:
		failures.append(msg)


func _finish(failures: Array[String]) -> void:
	if failures.is_empty():
		print("PASS: all Pipeline B shared animation & skeleton review checks succeeded.")
		quit(0)
	else:
		for f in failures:
			push_error("FAIL: " + f)
		quit(1)
