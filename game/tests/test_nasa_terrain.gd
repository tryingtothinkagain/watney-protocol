extends SceneTree
## Verifies genuine NASA MRO HiRISE Arcadia Planitia terrain loading,
## graded Outpost & Starship Olympus pads, real Bullseye Ice Crater relief,
## GPU HiRISE albedo shader binding, and infinite-walk dynamic HeightMapShape3D collision.

const MarsLandscapeBuilder := preload("res://scripts/site/mars_landscape_builder.gd")
const MarsRegolithShader := preload("res://shaders/mars_regolith.gdshader")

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


func _make_test_walker() -> CharacterBody3D:
	var body := CharacterBody3D.new()
	body.collision_layer = 2
	body.collision_mask = 1
	body.floor_stop_on_slope = true
	body.floor_max_angle = deg_to_rad(70.0)
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.7
	col.shape = cap
	col.position = Vector3(0.0, 0.85, 0.0)
	body.add_child(col)
	return body


func _settle_walker(body: CharacterBody3D, x: float, z: float, streamer: Node) -> float:
	var expected_y := MarsLandscapeBuilder.sample_terrain_height(x, z)
	streamer.call("update_for_position", Vector3(x, expected_y, z), true)
	# Let physics server ingest the updated HeightMapShape3D before stepping
	await physics_frame
	await physics_frame
	body.global_position = Vector3(x, expected_y + 0.65, z)
	body.velocity = Vector3.ZERO
	var dt := 1.0 / 60.0
	for _i in range(45):
		body.velocity.y -= 3.71 * dt
		body.move_and_slide()
		await physics_frame
		if body.is_on_floor():
			break
	return expected_y


func _run() -> void:
	print("[1/5] Verifying NASA MRO HiRISE assets, metadata & shader albedo binding...")
	var has_dtm := MarsLandscapeBuilder.has_nasa_dtm()
	var world_size := MarsLandscapeBuilder.get_nasa_world_size()
	var meta := MarsLandscapeBuilder.get_nasa_dtm_meta()
	_assert(has_dtm, "NASA HiRISE stereo DTM loaded cleanly (has_nasa_dtm == true)")
	_assert(is_equal_approx(world_size, 8192.0), "NASA HiRISE world_size_m == 8192.0 (got %.1f)" % world_size)
	_assert(str(meta.get("dtm_id", "")) == "DTEEC_035690_2240_035189_2240_A01", "Metadata dtm_id matches NASA PDS product DTEEC_035690_2240_035189_2240_A01")

	var mat := ShaderMaterial.new()
	mat.shader = MarsRegolithShader
	var host := Node3D.new()
	root.add_child(host)
	var t0 := Time.get_ticks_msec()
	var res := MarsLandscapeBuilder.build_landscape(host, mat)
	var build_ms := Time.get_ticks_msec() - t0
	print("  build_landscape() completed in %d ms" % build_ms)

	_assert(bool(res.get("has_nasa_dtm", false)), "build_landscape() reports has_nasa_dtm == true")
	_assert(bool(mat.get_shader_parameter("has_hirise_albedo")), "Co-registered 4K NASA HiRISE albedo bound to mars_regolith.gdshader")
	_assert(mat.get_shader_parameter("hirise_albedo_tex") is Texture2D, "hirise_albedo_tex is a valid Texture2D")
	_assert(is_equal_approx(float(mat.get_shader_parameter("hirise_world_size")), 8192.0), "Shader hirise_world_size == 8192.0")

	var near_mi: MeshInstance3D = res["terrain_mesh"]
	var mid_mi: MeshInstance3D = res["terrain_mid_mesh"]
	var far_mi: MeshInstance3D = res["terrain_far_mesh"]
	var near_tris := (near_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	var mid_tris := (mid_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	var far_tris := (far_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	print("  Horizon mesh shells (3 draw calls): Near=%d (shadow=%d), Mid=%d (shadow=%d), Far=%d (shadow=%d), Total=%d tris" % [
		near_tris, near_mi.cast_shadow, mid_tris, mid_mi.cast_shadow, far_tris, far_mi.cast_shadow, near_tris + mid_tris + far_tris
	])
	var far_v: PackedVector3Array = far_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var max_r := 0.0
	for v in far_v:
		max_r = maxf(max_r, Vector2(v.x, v.z).length())
	_assert(max_r >= 9950.0, "Horizon terrain reaches >= 10 km radius (got %.1f m)" % max_r)
	_assert(near_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON, "TerrainNear casts directional shadows")
	_assert(mid_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and far_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "TerrainMid and TerrainFar skip shadow passes for 144Hz FPS")

	print("[2/5] Verifying strictly flat Outpost Pad, Starship Olympus Pad & East Solar Terrace...")
	for pt: Vector2 in [
		Vector2(0.0, 0.0), Vector2(-54.0, -24.0), Vector2(54.0, 28.0),
		Vector2(-30.0, 5.5), Vector2(30.0, 11.2), Vector2(0.0, 20.0),
	]:
		var h := MarsLandscapeBuilder.sample_terrain_height(pt.x, pt.y)
		_assert(absf(h - MarsLandscapeBuilder.PAD_Y) < 1e-5, "Outpost pad (%.1f, %.1f) == PAD_Y (-0.02), got %.5f" % [pt.x, pt.y, h])

	var sp_max_err := 0.0
	for ri in range(0, 37, 6):
		for ai in range(0, 12):
			var ang := float(ai) / 12.0 * TAU
			var sx := MarsLandscapeBuilder.STARSHIP_PAD_CX + cos(ang) * float(ri)
			var sz := MarsLandscapeBuilder.STARSHIP_PAD_CZ + sin(ang) * float(ri)
			sp_max_err = maxf(sp_max_err, absf(MarsLandscapeBuilder.sample_terrain_height(sx, sz) - MarsLandscapeBuilder.STARSHIP_PAD_Y))
	_assert(sp_max_err < 1e-5, "Starship Olympus Pad (180, 300) strictly returns 0.40 m across r <= 36 m (err=%.6f)" % sp_max_err)

	var solar_max_slope := 0.0
	for sx_i in range(70, 121, 5):
		for sz_i in range(-18, 25, 4):
			var sn := MarsLandscapeBuilder.sample_terrain_normal(float(sx_i), float(sz_i), 1.0)
			solar_max_slope = maxf(solar_max_slope, rad_to_deg(acos(clampf(sn.y, -1.0, 1.0))))
	_assert(solar_max_slope <= 1.5, "East Solar Terrace stays smoothly graded (max slope %.2f deg <= 1.5 deg)" % solar_max_slope)

	print("[3/5] Verifying genuine NASA Arcadia Bullseye Ice Crater & East Escarpment relief...")
	# Real NASA Bullseye Ice Crater at (-717.6, -1189.9), 1.39 km NW of Outpost
	var bullseye_h := MarsLandscapeBuilder.sample_terrain_height(-717.6, -1189.9)
	_assert(bullseye_h < -35.0, "Arcadia Bullseye Ice Crater (-717.6, -1189.9) exhibits deep real relief (%.2f m < -35.0 m)" % bullseye_h)
	# Real NASA East Escarpment Peak at (1965.5, -3784.9)
	var scarp_h := MarsLandscapeBuilder.sample_terrain_height(1965.5, -3784.9)
	_assert(scarp_h > 12.0, "Arcadia East Escarpment Peak (1965.5, -3784.9) exhibits real highland relief (%.2f m > +12.0 m)" % scarp_h)
	# Seamless continuation past ±4,096 m out to 8,000 m (no NaN / cliff)
	var edge_in := MarsLandscapeBuilder.sample_terrain_height(4090.0, 0.0)
	var edge_out := MarsLandscapeBuilder.sample_terrain_height(4102.0, 0.0)
	var far_8km := MarsLandscapeBuilder.sample_terrain_height(6000.0, 5200.0)
	_assert(absf(edge_out - edge_in) < 1.5, "Seamless C1 continuation across 4,096 m HiRISE boundary (delta=%.3f m over 12 m)" % absf(edge_out - edge_in))
	_assert(not is_nan(far_8km) and absf(far_8km) < 120.0, "8 km outer Arcadia Planitia height finite and smooth (%.2f m)" % far_8km)

	print("[4/5] Verifying infinite-walk dynamic HeightMapShape3D collider at 1.39 km, 3.5 km & 6.0 km...")
	var streamer: Node = res["streamer"]
	_assert(streamer != null, "MarsTerrainStreamer attached under MarsLandscape")
	var walker := _make_test_walker()
	root.add_child(walker)

	# 4a. Inside the real -50 m Arcadia Bullseye Ice Crater (~1,390 m from Outpost)
	var exp_crater_y := await _settle_walker(walker, -717.6, -1189.9, streamer)
	var rebuild_crater_ms := float(streamer.get("last_collider_rebuild_usec")) / 1000.0
	var err_crater := absf(walker.global_position.y - exp_crater_y)
	_assert(walker.is_on_floor(), "CharacterBody3D stands solidly on real Bullseye Crater floor (1.39 km, y=%.2f m)" % walker.global_position.y)
	_assert(err_crater < 0.35, "Bullseye Crater collider matches sample_terrain_height (err=%.3f m, rebuild=%.2f ms)" % [err_crater, rebuild_crater_ms])

	# 4b. 3,500 m out across Arcadia Planitia plains
	var exp_3500_y := await _settle_walker(walker, 2475.0, 2475.0, streamer)
	var rebuild_3500_ms := float(streamer.get("last_collider_rebuild_usec")) / 1000.0
	var err_3500 := absf(walker.global_position.y - exp_3500_y)
	_assert(walker.is_on_floor(), "CharacterBody3D stands solidly 3.5 km out on Arcadia Planitia (y=%.2f m)" % walker.global_position.y)
	_assert(err_3500 < 0.25, "3.5 km dynamic collider matches sample_terrain_height (err=%.3f m, rebuild=%.2f ms)" % [err_3500, rebuild_3500_ms])

	# 4c. 6,000 m out beyond the 4,096 m HiRISE boundary (walk-until-O2-runs-out!)
	var exp_6000_y := await _settle_walker(walker, -4240.0, 4240.0, streamer)
	var rebuild_6000_ms := float(streamer.get("last_collider_rebuild_usec")) / 1000.0
	var err_6000 := absf(walker.global_position.y - exp_6000_y)
	_assert(walker.is_on_floor(), "CharacterBody3D stands solidly 6.0 km out beyond HiRISE tile (y=%.2f m)" % walker.global_position.y)
	_assert(err_6000 < 0.25, "6.0 km outer dynamic collider matches sample_terrain_height (err=%.3f m, rebuild=%.2f ms)" % [err_6000, rebuild_6000_ms])

	# 4d. Streaming far basalt rocks activate cleanly past 350 m and hide near base
	var far_rocks: MultiMeshInstance3D = streamer.get("far_rocks_mmi")
	_assert(far_rocks != null and far_rocks.visible and int(streamer.get("rock_rebuild_count")) >= 3, "StreamingFarRocks active and chunk-streamed across distant zones")
	streamer.call("update_for_position", Vector3(0.0, 0.0, 0.0), false)
	_assert(not bool(streamer.get("patch_active")) and not far_rocks.visible, "Dynamic outer collider & far rocks deactivate cleanly when returning to base")

	print("[5/5] Checking main.tscn Camera3D.far >= 12000.0 for full 10 km Martian horizon...")
	var main_packed := load("res://scenes/main.tscn") as PackedScene
	var main_inst := main_packed.instantiate()
	var cam := main_inst.get_node_or_null("WalkPlayer/Pivot/Camera3D") as Camera3D
	_assert(cam != null and cam.far >= 12000.0, "main.tscn Camera3D.far >= 12000.0 (got %.1f)" % (cam.far if cam != null else 0.0))
	main_inst.free()

	if _failures == 0:
		print("PASS: all NASA MRO HiRISE Arcadia Planitia terrain, shader & infinite-walk collider checks succeeded.")
		quit(0)
	else:
		print("FAIL: %d NASA terrain assertion(s) failed." % _failures)
		quit(1)
