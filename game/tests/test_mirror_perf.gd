extends SceneTree
## Headless performance & safety verification for PlanarMirror (game/scripts/site/planar_mirror.gd):
## - Zero positional shadow atlas, zero MSAA/TAA/SSAA/AF, <=256p vanity resolution, clip_far <= 4.5 m
## - Stripped zero-GI / zero-SSAO / zero-SSIL / zero-SSR / zero-Glow / zero-Fog mirror Environment
## - Strictly finite clamped frustum math even at 0.02 m from glass & sharp grazing angles (zero NaN/negative near)
## - Strict floor-band gating (basement directly beneath mirror stays UPDATE_DISABLED)
## - On-demand UPDATE_ONCE throttling (never UPDATE_ALWAYS; <=30 Hz moving, stationary skip <0.25s)
## - Global single-active-mirror lock across all 6 hab mirrors & synthetic multi-mirror contention

const PlanarMirrorScript := preload("res://scripts/site/planar_mirror.gd")

var _failures := 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _find_mirrors(n: Node, out: Array[Node3D]) -> void:
	if n.get_script() == PlanarMirrorScript:
		out.append(n as Node3D)
	for c in n.get_children():
		_find_mirrors(c, out)


func _is_vec3_finite(v: Vector3) -> bool:
	return is_finite(v.x) and is_finite(v.y) and is_finite(v.z)


func _is_vec2_finite(v: Vector2) -> bool:
	return is_finite(v.x) and is_finite(v.y)


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(6):
		await physics_frame
		await process_frame

	var player := scene.get_node("WalkPlayer") as CharacterBody3D
	var pivot := player.get_node("Pivot") as Node3D
	_assert(player != null and pivot != null, "Loaded WalkPlayer and Pivot from main.tscn")
	player.set_physics_process(false)
	player.set_process(false)
	player.set_process_input(false)
	player.set_process_unhandled_input(false)

	var mirrors: Array[Node3D] = []
	_find_mirrors(scene, mirrors)
	_assert(mirrors.size() == 6, "Found all 6 hab hygiene PlanarMirrors (got %d)" % mirrors.size())

	print("[Test 1] SubViewport & stripped Environment audit across all 6 mirrors...")
	var h2_east: Node3D = null
	for m: Node3D in mirrors:
		var sv: SubViewport = m.get("_sub_vp")
		var cam: Camera3D = m.get("_mirror_cam")
		var env: Environment = cam.environment if cam != null else null
		var mpath := String(m.get_path())
		if mpath.find("H2_PLAYER") >= 0 and m.name == "VanityMirror_E":
			h2_east = m

		_assert(sv != null and cam != null and env != null, "%s built SubViewport, Camera3D & stripped Environment" % m.name)
		_assert(sv.positional_shadow_atlas_size == 0, "%s positional_shadow_atlas_size == 0 (got %d)" % [m.name, sv.positional_shadow_atlas_size])
		_assert(
			sv.positional_shadow_atlas_quad_0 == Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
			and sv.positional_shadow_atlas_quad_1 == Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
			and sv.positional_shadow_atlas_quad_2 == Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
			and sv.positional_shadow_atlas_quad_3 == Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED,
			"%s all 4 shadow atlas quadrants DISABLED" % m.name
		)
		_assert(
			sv.msaa_3d == Viewport.MSAA_DISABLED
			and sv.screen_space_aa == Viewport.SCREEN_SPACE_AA_DISABLED
			and not sv.use_taa
			and not sv.use_debanding
			and sv.anisotropic_filtering_level == Viewport.ANISOTROPY_DISABLED,
			"%s MSAA/SSAA/TAA/Debanding/AF all DISABLED" % m.name
		)
		_assert(sv.size.y <= 256 and sv.size.x <= 512, "%s resolution capped <=256p (got %dx%d)" % [m.name, sv.size.x, sv.size.y])
		_assert(float(m.get("max_active_distance")) <= 3.5 and float(m.get("clip_far")) <= 4.5, "%s range <=3.5m & clip_far <=4.5m" % m.name)
		_assert(sv.render_target_update_mode != SubViewport.UPDATE_ALWAYS, "%s never uses UPDATE_ALWAYS" % m.name)
		_assert(
			env.background_mode == Environment.BG_COLOR
			and not env.sdfgi_enabled
			and not env.ssao_enabled
			and not env.ssil_enabled
			and not env.ssr_enabled
			and not env.glow_enabled
			and not env.fog_enabled
			and not env.volumetric_fog_enabled
			and env.reflected_light_source == Environment.REFLECTION_SOURCE_DISABLED,
			"%s Environment stripped of SkyShader/SDFGI/SSAO/SSIL/SSR/Glow/Fog" % m.name
		)

	_assert(h2_east != null, "Located H2_PLAYER VanityMirror_E")
	if h2_east == null:
		print("FAILED: H2_PLAYER VanityMirror_E missing (site_builder may have failed to load).")
		quit(1)
		return

	print("[Test 2] Clamped frustum math at extreme close range (0.02 m, 0.00 m, grazing angle)...")
	var m_pos := h2_east.global_position
	var m_basis := h2_east.global_transform.basis.orthonormalized()
	var m_normal := m_basis.z
	var m_right := m_basis.x
	var extreme_positions: Array[Vector3] = [
		m_pos + m_normal * 0.02, # 2 cm from glass straight-on
		m_pos + m_normal * 0.02 + m_right * 1.80, # 2 cm from glass at extreme grazing edge
		m_pos, # literally touching glass plane (dist = 0.0)
		m_pos - m_normal * 0.15, # behind mirror plane
		m_pos + m_normal * 1.00, # normal vanity viewing distance
	]
	for ep: Vector3 in extreme_positions:
		var fr: Dictionary = h2_east.call("compute_safe_frustum", ep)
		var xf: Transform3D = fr["transform"]
		var sz: float = float(fr["size"])
		var off: Vector2 = fr["offset"]
		var near_d: float = float(fr["near"])
		var far_d: float = float(fr["far"])
		var max_off := near_d * 2.2 + 0.001
		_assert(
			_is_vec3_finite(xf.origin) and _is_vec2_finite(off)
			and is_finite(sz) and is_finite(near_d) and is_finite(far_d)
			and near_d >= 0.08 and far_d > near_d and far_d <= 4.5
			and sz > 0.04 and sz <= 4.0
			and absf(off.x) <= max_off and absf(off.y) <= max_off,
			"Safe frustum at %s -> near=%.3f far=%.2f size=%.3f off=%s" % [str(ep), near_d, far_d, sz, str(off)]
		)

	print("[Test 3] Basement floor-band gating (directly beneath H2 VanityMirror_E stays OFF)...")
	player.global_position = Vector3(1.15, -2.55, -2.25)
	pivot.rotation = Vector3(0.15, PI * 0.5, 0.0)
	player.reset_physics_interpolation()
	for _i in range(4):
		await process_frame
	var any_active_basement := false
	for m: Node3D in mirrors:
		var sv: SubViewport = m.get("_sub_vp")
		if bool(m.get("_is_active")) or sv.render_target_update_mode != SubViewport.UPDATE_DISABLED:
			any_active_basement = true
	_assert(not any_active_basement, "All 6 mirrors stay UPDATE_DISABLED when standing in basement below vanity")

	print("[Test 4] UPDATE_ONCE 30 Hz throttle, stationary skip & single-active-mirror lock inside H2 hygiene pod...")
	# Pause auto _process on all mirrors so we can drive deterministic 144 Hz frame deltas
	for m: Node3D in mirrors:
		m.set_process(false)
	player.global_position = Vector3(1.15, 0.20, -2.25)
	pivot.rotation = Vector3(0.0, PI * 0.5, 0.0)
	player.reset_physics_interpolation()
	await process_frame

	var dt_144 := 1.0 / 144.0
	var start_triggers := int(h2_east.get("_render_trigger_count"))

	# Frame 0: immediate first render upon facing mirror
	for m: Node3D in mirrors:
		m.call("_process", dt_144)
	var active_count := 0
	var any_update_always := false
	for m: Node3D in mirrors:
		var sv: SubViewport = m.get("_sub_vp")
		if bool(m.get("_is_active")):
			active_count += 1
		if sv.render_target_update_mode == SubViewport.UPDATE_ALWAYS:
			any_update_always = true
	var after_first := int(h2_east.get("_render_trigger_count")) - start_triggers
	_assert(active_count == 1 and bool(h2_east.get("_is_active")), "Exactly 1 mirror active inside H2 East hygiene pod (count=%d)" % active_count)
	_assert(not any_update_always, "No mirror ever uses UPDATE_ALWAYS")
	_assert(after_first == 1, "First active frame renders immediately with UPDATE_ONCE (triggers=%d)" % after_first)
	_assert((h2_east.get("_sub_vp") as SubViewport).render_target_update_mode == SubViewport.UPDATE_ONCE, "Active mirror uses SubViewport.UPDATE_ONCE")

	# Next 28 frames at 144 Hz (~0.194 s < 0.25 s idle interval) while stationary -> 0 extra renders!
	var before_still := int(h2_east.get("_render_trigger_count"))
	for _f in range(28):
		await process_frame
		for m: Node3D in mirrors:
			m.call("_process", dt_144)
	var still_triggers := int(h2_east.get("_render_trigger_count")) - before_still
	_assert(still_triggers == 0, "Stationary camera skips redundant renders for 0.194s at 144 Hz (triggers=%d)" % still_triggers)

	# Advance past 0.25 s idle threshold -> triggers 1 gentle idle refresh
	for _f in range(10):
		await process_frame
		for m: Node3D in mirrors:
			m.call("_process", dt_144)
	var idle_triggers := int(h2_east.get("_render_trigger_count")) - before_still
	_assert(idle_triggers == 1, "Stationary camera refreshes gently at ~4 Hz after 0.25s (triggers=%d)" % idle_triggers)

	# 30 frames at 144 Hz (~0.208 s) moving camera every single frame -> capped at <= 30 Hz (<= 7 triggers, NOT 30!)
	var before_move := int(h2_east.get("_render_trigger_count"))
	for f in range(30):
		player.global_position = Vector3(1.15 + sin(float(f) * 0.2) * 0.15, 0.20, -2.25 + cos(float(f) * 0.2) * 0.15)
		pivot.rotation = Vector3(0.0, PI * 0.5 + sin(float(f) * 0.2) * 0.12, 0.0)
		await process_frame
		for m: Node3D in mirrors:
			m.call("_process", dt_144)
	var move_triggers := int(h2_east.get("_render_trigger_count")) - before_move
	_assert(move_triggers >= 4 and move_triggers <= 7, "Moving camera at 144 Hz for 0.208s throttled cleanly to ~30 Hz (triggers=%d in [4..7])" % move_triggers)

	print("[Test 5] Synthetic dual-mirror contention verifies strict global single-active-mirror lock...")
	var test_root := Node3D.new()
	test_root.name = "MirrorLockTestRoot"
	scene.add_child(test_root)
	# Place two mirrors outdoors facing the same camera at 1.2 m (near) and 2.1 m (far)
	var cam_outdoor := Vector3(0.0, 2.0, 30.0)
	player.global_position = cam_outdoor - Vector3(0.0, 1.55, 0.0)
	pivot.rotation = Vector3(0.0, 0.0, 0.0) # looking toward -Z

	var mir_near: Node3D = PlanarMirrorScript.new()
	mir_near.name = "TestMirrorNear"
	mir_near.position = cam_outdoor + Vector3(0.0, 0.0, -1.2)
	mir_near.rotation = Vector3.ZERO # +Z faces camera at +Z
	mir_near.call("setup", Vector2(0.92, 0.72), 400, 5.5)
	test_root.add_child(mir_near)
	mir_near.set_process(false)

	var mir_far: Node3D = PlanarMirrorScript.new()
	mir_far.name = "TestMirrorFar"
	mir_far.position = cam_outdoor + Vector3(0.45, 0.0, -2.1)
	mir_far.rotation = Vector3.ZERO
	mir_far.call("setup", Vector2(0.92, 0.72), 400, 5.5)
	test_root.add_child(mir_far)
	mir_far.set_process(false)

	await process_frame
	for m: Node3D in mirrors:
		m.call("_process", dt_144)
	mir_near.call("_process", dt_144)
	mir_far.call("_process", dt_144)

	var near_on := bool(mir_near.get("_is_active"))
	var far_on := bool(mir_far.get("_is_active"))
	var far_mode := (mir_far.get("_sub_vp") as SubViewport).render_target_update_mode
	_assert(near_on and not far_on and far_mode == SubViewport.UPDATE_DISABLED, "Single-active-mirror lock activates ONLY closest mirror (near=%s, far=%s, far_mode=%d)" % [str(near_on), str(far_on), far_mode])

	test_root.queue_free()
	await process_frame

	if _failures == 0:
		print("PASS: all PlanarMirror performance, shadow-free, frustum-safety, throttling & single-lock checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)
