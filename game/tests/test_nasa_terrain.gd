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
	print("[1/7] Verifying NASA MRO HiRISE assets, metadata & shader albedo binding...")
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
	_assert(bool(mat.get_shader_parameter("has_hirise_sfs_normal")), "Co-registered 4K NASA HiRISE SfS normal map bound to mars_regolith.gdshader")
	var sfs_tex: Variant = mat.get_shader_parameter("hirise_sfs_normal_tex")
	_assert(sfs_tex is Texture2D and (sfs_tex as Texture2D).get_width() == 4096, "hirise_sfs_normal_tex is a valid 4096x4096 Texture2D")
	_assert(bool(res.get("has_pbr_detail", false)) and bool(mat.get_shader_parameter("has_pbr_detail")), "4 photographed CC0 PBR sets loaded and bound to mars_regolith.gdshader")
	_assert(mat.get_shader_parameter("sand_albedo_tex") is Texture2D and mat.get_shader_parameter("gravel_albedo_tex") is Texture2D and mat.get_shader_parameter("silt_albedo_tex") is Texture2D, "sand_ripples, gravel_regolith, and silt_crust CC0 textures bound")
	_assert(bool(res.get("has_sculpted_rocks", false)) and int(res.get("sculpted_rock_count", 0)) == 6, "All 6 sculpted Blender meshes extracted from mars_basalt_rocks.glb")
	var rock_mats: Array = res.get("rock_shader_mats", [])
	_assert(rock_mats.size() == 6 and (rock_mats[0] as ShaderMaterial).shader.resource_path.ends_with("mars_rock.gdshader"), "All 6 sculpted rocks bound with dusty-top mars_rock.gdshader")
	var dust_gp: GPUParticles3D = res.get("dust_particles")
	_assert(dust_gp != null and dust_gp.name == "MarsWindDustParticles", "MarsWindDustParticles GPUParticles3D created")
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
	_assert(near_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "TerrainNear skips self-shadow casting to eliminate CSM shadow acne & save 4x shadow passes")
	_assert(mid_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and far_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "TerrainMid and TerrainFar skip shadow passes for 144Hz FPS")

	print("[2/7] Verifying strictly flat Block 1 + Block 2 Outpost Pad, Starship Olympus Pad & East Solar Terrace...")
	for pt: Vector2 in [
		Vector2(0.0, 0.0), Vector2(-54.0, -24.0), Vector2(54.0, 28.0),
		Vector2(-30.0, 5.5), Vector2(30.0, 11.2), Vector2(0.0, 20.0),
		Vector2(-30.0, 30.0), Vector2(0.0, 30.0), Vector2(30.0, 30.0),
		Vector2(-52.0, 30.0), Vector2(-64.0, 44.0), Vector2(48.0, 44.0),
	]:
		var h := MarsLandscapeBuilder.sample_terrain_height(pt.x, pt.y)
		_assert(absf(h - MarsLandscapeBuilder.PAD_Y) < 1e-5, "Outpost pad (%.1f, %.1f) == PAD_Y (-0.02), got %.5f" % [pt.x, pt.y, h])

	# Verify zero rocks spawn inside Block 1 + Block 2 (H4-H6) + West Roof Casting Apron (-64..+54, -24..+44)
	var base_rocks: Array = (res["streamer"] as Node).call("get_active_rock_records")
	var pad_intruders := 0
	for rec: Dictionary in base_rocks:
		var rx: float = float(rec["x"])
		var rz: float = float(rec["z"])
		if rx >= -64.0 and rx <= 54.0 and rz >= -24.0 and rz <= 44.0:
			pad_intruders += 1
	_assert(pad_intruders == 0, "Zero rocks inside extended Block 1 + Block 2 pad & West Casting Apron (intruders=%d)" % pad_intruders)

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

	print("[3/7] Verifying genuine NASA Arcadia Bullseye Ice Crater & East Escarpment relief...")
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

	print("[4/7] Verifying infinite-walk dynamic HeightMapShape3D collider at 1.39 km, 3.5 km & 6.0 km...")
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

	# 4d. Unified 6-draw-call fixed-slot rock pool & 2-tier 1,024 m visual clipmap active beyond base
	var far_rocks: MultiMeshInstance3D = streamer.get("far_rocks_mmi")
	var rock_mmis: Array = streamer.get("streaming_rock_mmis")
	var vis_patch: MeshInstance3D = streamer.get("visual_patch_mi")
	var mid_patch: MeshInstance3D = streamer.get("visual_mid_patch_mi")
	var all_no_interp := rock_mmis.size() == 6
	for mmi_v: Variant in rock_mmis:
		var mmi_n := mmi_v as MultiMeshInstance3D
		if mmi_n == null or mmi_n.physics_interpolation_mode != Node.PHYSICS_INTERPOLATION_MODE_OFF:
			all_no_interp = false
	_assert(all_no_interp, "All 6 unified rock MultiMeshes disable physics interpolation (zero teleporting)")
	_assert(far_rocks != null and far_rocks.visible and int(streamer.get("rock_rebuild_count")) >= 3, "Unified fixed-slot rock pool active across distant zones")
	_assert(vis_patch != null and vis_patch.visible and bool(streamer.get("visual_patch_active")), "ClipmapInner (256 m @ 4 m) active beyond base")
	_assert(mid_patch != null and mid_patch.visible and bool(streamer.get("mid_patch_active")), "ClipmapMid (1,024 m @ 8 m) active beyond r > 720 m")

	print("[5/7] Verifying FIXED SLOT-INDEX IMMUTABILITY & < 10 cm realistic stone distribution...")
	# Step A: stand at (500, 0)
	streamer.call("update_for_position", Vector3(500.0, 0.0, 0.0), true)
	var rocks_a: Array = streamer.call("get_active_rock_records")
	_assert(rocks_a.size() >= 150, "Active unified rock window populated at (500, 0) (%d rock records)" % rocks_a.size())
	var small_10cm := 0
	var map_a: Dictionary = {}
	for rec: Dictionary in rocks_a:
		var rkey := "%d_%d_%d" % [rec["cell"].x, rec["cell"].y, int(rec["id"])]
		map_a[rkey] = rec
		if float(rec["size_m"]) <= 0.105:
			small_10cm += 1
	var small_ratio := float(small_10cm) / float(maxi(rocks_a.size(), 1))
	_assert(small_ratio >= 0.72, "Realistic stone size distribution: %.1f%% <= 10 cm (%d/%d records)" % [small_ratio * 100.0, small_10cm, rocks_a.size()])

	# Step B: cross cell boundaries to (555, 52) (shifts both gx and gz by +1 cell!)
	# Assert EVERY staying rock keeps the EXACT SAME slot_id, EXACT SAME MultiMesh mm_index,
	# ZERO writes to that GPU slot (identical write_gen), AND bit-identical Transform3D!
	streamer.call("update_for_position", Vector3(555.0, 0.0, 52.0), false)
	var rocks_b: Array = streamer.call("get_active_rock_records")
	var overlap_checked := 0
	var slot_mismatches := 0
	var gen_mismatches := 0
	var max_gpu_drift := 0.0
	for rec: Dictionary in rocks_b:
		var rkey := "%d_%d_%d" % [rec["cell"].x, rec["cell"].y, int(rec["id"])]
		if map_a.has(rkey):
			overlap_checked += 1
			var prev: Dictionary = map_a[rkey]
			var tier_i: int = int(rec["tier"])
			var mm_idx: int = int(rec["mm_index"])
			if int(prev["slot_id"]) != int(rec["slot_id"]) or int(prev["mm_index"]) != mm_idx:
				slot_mismatches += 1
			var cur_gen: int = int(streamer.call("get_slot_write_gen", tier_i, mm_idx))
			if cur_gen != int(prev["write_gen"]):
				gen_mismatches += 1
			var cur_xf: Transform3D = streamer.call("get_slot_transform", tier_i, mm_idx)
			var prev_xf: Transform3D = prev["transform"]
			max_gpu_drift = maxf(max_gpu_drift, cur_xf.origin.distance_to(prev_xf.origin))
	_assert(overlap_checked >= 80, "Checked %d staying rocks across (500,0) -> (555,52) cell crossing" % overlap_checked)
	_assert(
		slot_mismatches == 0 and gen_mismatches == 0 and max_gpu_drift < 0.0001,
		"FIXED SLOT-INDEX IMMUTABILITY verified: 0 index shifts, 0 slot rewrites, drift=%.6f m" % max_gpu_drift
	)

	# Step C: hike 3+ km away to (2800, -1400), then return to (500, 0) -> MUST regenerate bit-identical rock set!
	streamer.call("update_for_position", Vector3(2800.0, 0.0, -1400.0), false)
	streamer.call("update_for_position", Vector3(500.0, 0.0, 0.0), false)
	var rocks_return: Array = streamer.call("get_active_rock_records")
	var return_max_drift := 0.0
	var return_missing := 0
	for rec: Dictionary in rocks_return:
		var rkey := "%d_%d_%d" % [rec["cell"].x, rec["cell"].y, int(rec["id"])]
		if not map_a.has(rkey):
			return_missing += 1
		else:
			var prev: Dictionary = map_a[rkey]
			var p_prev := Vector3(prev["x"], prev["y"], prev["z"])
			var p_now := Vector3(rec["x"], rec["y"], rec["z"])
			return_max_drift = maxf(return_max_drift, p_prev.distance_to(p_now))
	_assert(
		rocks_return.size() == rocks_a.size() and return_missing == 0 and return_max_drift < 0.001,
		"Returning from 3 km away restores IDENTICAL rock set (%d/%d rocks, max_drift=%.6f m)" % [rocks_return.size(), rocks_a.size(), return_max_drift]
	)

	print("[6/7] Verifying ZERO floating rocks on steep Bullseye Crater rim & 2-tier 1,024 m clipmap...")
	for crater_pt: Vector2 in [Vector2(-550.0, -1100.0), Vector2(-717.6, -1189.9)]:
		var cy := MarsLandscapeBuilder.sample_terrain_height(crater_pt.x, crater_pt.y)
		streamer.call("update_for_position", Vector3(crater_pt.x, cy, crater_pt.y), false)
		var patch_center: Vector2 = streamer.get("patch_center_xz")
		var vis_ms := float(streamer.get("last_visual_rebuild_usec")) / 1000.0
		var mid_ms := float(streamer.get("last_mid_rebuild_usec")) / 1000.0
		var crater_rocks: Array = streamer.call("get_active_rock_records")
		var floating_center := 0
		var floating_downhill := 0
		var outside_clipmap := 0
		var max_bottom_margin := -INF
		for rec: Dictionary in crater_rocks:
			var bottom_y: float = float(rec["bottom_y"])
			var ground_y: float = float(rec["ground_y"])
			var dh_ground_y: float = float(rec["downhill_ground_y"])
			var margin := bottom_y - ground_y
			max_bottom_margin = maxf(max_bottom_margin, margin)
			if bottom_y > ground_y - 0.015:
				floating_center += 1
			if bottom_y > dh_ground_y + 0.02:
				floating_downhill += 1
			var dx_c := absf(float(rec["x"]) - patch_center.x)
			var dz_c := absf(float(rec["z"]) - patch_center.y)
			# All active rocks (r <= 166 m) lie deep inside the 832 m x 832 m pure HiRISE ClipmapMid core (+-416 m)!
			if maxf(dx_c, dz_c) > 416.0:
				outside_clipmap += 1
		_assert(
			crater_rocks.size() >= 150 and floating_center == 0 and floating_downhill == 0 and outside_clipmap == 0,
			"Bullseye Crater (%.0f, %.0f): %d rocks firmly buried (float_c=%d, float_dh=%d, out_clip=%d, worst=%.3f m, inner=%.2f ms, mid=%.2f ms)" % [
				crater_pt.x, crater_pt.y, crater_rocks.size(), floating_center, floating_downhill, outside_clipmap, max_bottom_margin, vis_ms, mid_ms
			]
		)

	# Verify ClipmapInner (8,192 tris) & ClipmapMid (30,720 tris) have 0 inverted tris & 1:1 water-tight border stitch!
	var patch_arr := vis_patch.mesh.surface_get_arrays(0)
	var pv: PackedVector3Array = patch_arr[Mesh.ARRAY_VERTEX]
	var pi: PackedInt32Array = patch_arr[Mesh.ARRAY_INDEX]
	var patch_inv := 0
	for ti in range(0, pi.size(), 3):
		var fn := (pv[pi[ti + 2]] - pv[pi[ti]]).cross(pv[pi[ti + 1]] - pv[pi[ti]])
		if fn.y <= 0.0:
			patch_inv += 1
	_assert(patch_inv == 0 and pi.size() / 3 == 8192, "ClipmapInner valid (%d tris, %d inverted)" % [pi.size() / 3, patch_inv])

	var mid_arr := mid_patch.mesh.surface_get_arrays(0)
	var mv: PackedVector3Array = mid_arr[Mesh.ARRAY_VERTEX]
	var mi_idx: PackedInt32Array = mid_arr[Mesh.ARRAY_INDEX]
	var mid_inv := 0
	for ti in range(0, mi_idx.size(), 3):
		var fn := (mv[mi_idx[ti + 2]] - mv[mi_idx[ti]]).cross(mv[mi_idx[ti + 1]] - mv[mi_idx[ti]])
		if fn.y <= 0.0:
			mid_inv += 1
	_assert(mid_inv == 0 and mi_idx.size() / 3 == 23040, "ClipmapMid (896 m @ 8 m) valid (%d tris, %d inverted)" % [mi_idx.size() / 3, mid_inv])

	# Verify exact water-tight stitch along North/South/West/East ClipmapInner <-> ClipmapMid shared border
	var max_stitch_err := 0.0
	for e in range(0, 65, 2):
		var me := e >> 1
		max_stitch_err = maxf(max_stitch_err, pv[e].distance_to(mv[40 * 113 + (40 + me)]))
		max_stitch_err = maxf(max_stitch_err, pv[64 * 65 + e].distance_to(mv[72 * 113 + (40 + me)]))
		max_stitch_err = maxf(max_stitch_err, pv[e * 65].distance_to(mv[(40 + me) * 113 + 40]))
		max_stitch_err = maxf(max_stitch_err, pv[e * 65 + 64].distance_to(mv[(40 + me) * 113 + 72]))
	_assert(max_stitch_err < 0.0001, "ClipmapInner <-> ClipmapMid border stitch water-tight (err=%.6f m)" % max_stitch_err)

	var bullseye_ejecta := MarsLandscapeBuilder.compute_crater_ejecta_boost(-550.0, -1100.0)
	var plain_ejecta := MarsLandscapeBuilder.compute_crater_ejecta_boost(500.0, 0.0)
	_assert(bullseye_ejecta > 1.5 and is_equal_approx(plain_ejecta, 1.0), "Crater ejecta boulder boost active on Bullseye Crater rim (%.2fx vs %.2fx open plain)" % [bullseye_ejecta, plain_ejecta])

	# Verify MarsWindDustParticles intermittent gust envelope (dead calm by default, gentle during brief gust, muted indoors/orbit)
	streamer.call("set_wind_gust_active", false)
	streamer.call("update_for_position", Vector3(0.0, 1.7, 24.0), false) # outdoors during calm interval
	_assert(not dust_gp.emitting, "MarsWindDustParticles stays dead calm outdoors between intermittent gusts")
	streamer.call("set_wind_gust_active", true)
	streamer.call("update_for_position", Vector3(0.0, 1.5, 0.0), false) # inside H2 living room during gust
	_assert(not dust_gp.visible and not dust_gp.emitting, "MarsWindDustParticles suppressed indoors inside H2 even during gust")
	streamer.call("update_for_position", Vector3(-97.4, 83.0, -233.2), false) # Main Menu Cam 01 orbit during gust
	_assert(not dust_gp.visible and not dust_gp.emitting, "MarsWindDustParticles suppressed at 83 m Cam 01 orbit")
	streamer.call("update_for_position", Vector3(0.0, 1.7, 24.0), false) # outdoors during brief intermittent gust
	var dust_pmat := dust_gp.process_material as ParticleProcessMaterial
	_assert(
		dust_gp.visible and dust_gp.emitting and dust_gp.amount <= 24 and dust_pmat != null and dust_pmat.initial_velocity_max <= 2.8,
		"MarsWindDustParticles emits gentle slow (%.1f-%.1f m/s, n=%d) dust veil only during intermittent outdoor gusts" % [
			dust_pmat.initial_velocity_min if dust_pmat != null else 0.0,
			dust_pmat.initial_velocity_max if dust_pmat != null else 0.0,
			dust_gp.amount
		]
	)
	streamer.call("set_wind_gust_active", false)

	streamer.call("update_for_position", Vector3(0.0, 0.0, 0.0), false)
	_assert(
		not bool(streamer.get("patch_active")) and not bool(streamer.get("visual_patch_active")) and not bool(streamer.get("mid_patch_active")) and not vis_patch.visible and not mid_patch.visible,
		"Dynamic outer collider & 2-tier visual clipmap deactivate cleanly when returning to base"
	)

	print("[7/8] Checking main.tscn Camera3D.far >= 12000.0, Solar Carpet & outer terrain physics, 5x hyperspeed & underground clearance...")
	# Free standalone test landscape & walker before instantiating full main.tscn so physics worlds stay 100% clean!
	walker.queue_free()
	host.queue_free()
	await process_frame
	await physics_frame

	var main_packed := load("res://scenes/main.tscn") as PackedScene
	var main_inst := main_packed.instantiate()
	root.add_child(main_inst)
	for _f in range(4):
		await physics_frame

	var cam := main_inst.get_node_or_null("WalkPlayer/Pivot/Camera3D") as Camera3D
	_assert(cam != null and cam.far >= 12000.0, "main.tscn Camera3D.far >= 12000.0 (got %.1f)" % (cam.far if cam != null else 0.0))

	var main_player := main_inst.get_node_or_null("WalkPlayer") as CharacterBody3D
	var main_streamer := main_inst.find_child("MarsTerrainStreamer", true, false)
	var main_menu := main_inst.get_node_or_null("MainMenuController")
	_assert(main_player != null and main_streamer != null, "main.tscn provides WalkPlayer and MarsTerrainStreamer")
	if main_menu != null:
		main_menu.set("_menu_active", false)
		main_menu.set("_pause_active", false)
		main_menu.visible = false
	if cam != null:
		cam.make_current()
	if main_player.get("eva_suit") != null:
		main_player.get("eva_suit").set("suit_donned", true)
	main_player.set_physics_process(false)

	var col_body: StaticBody3D = main_streamer.get("collider_body") as StaticBody3D
	_assert(
		col_body != null and col_body.physics_interpolation_mode == Node.PHYSICS_INTERPOLATION_MODE_OFF,
		"DynamicOuterTerrainCollider disables physics interpolation to prevent mid-tick relocation glitches"
	)

	# 7a. Verify fill_heightmap_patch() matches sample_terrain_height() to < 0.001 m across ALL Solar Carpet & Pad 2 boundaries!
	var patch_buf := PackedFloat32Array()
	patch_buf.resize(65 * 65)
	var patch_check_centers: Array[Vector2] = [
		Vector2(248.0, 592.0), Vector2(248.0, 608.0), Vector2(248.0, 616.0),
		Vector2(360.0, 536.0), Vector2(368.0, 608.0), Vector2(360.0, 304.0),
		Vector2(-280.0, 304.0), Vector2(-720.0, -1192.0),
	]
	var worst_patch_err := 0.0
	for pc: Vector2 in patch_check_centers:
		MarsLandscapeBuilder.fill_heightmap_patch(patch_buf, 65, pc.x, pc.y, 4.0)
		for iz in range(65):
			var wz := pc.y - 128.0 + float(iz) * 4.0
			for ix in range(65):
				var wx := pc.x - 128.0 + float(ix) * 4.0
				var exact_h := MarsLandscapeBuilder.sample_terrain_height(wx, wz)
				worst_patch_err = maxf(worst_patch_err, absf(patch_buf[iz * 65 + ix] * 4.0 - exact_h))
	_assert(worst_patch_err < 0.001, "fill_heightmap_patch() matches sample_terrain_height() across Solar Carpet, Pad 2 & Bullseye (max_err=%.6f m)" % worst_patch_err)

	# 7b. Raycast + WalkPlayer ground-support checks at EVERY edge of 4.60 ha Solar Carpet (+0, +50, +250, +600 m N/E/S/W),
	#     SHIP-05, SHIP-01/02/03, Bullseye Crater, and +-1,250 m outer Mars!
	var space := main_player.get_world_3d().direct_space_state
	var probe_pts: Array[Array] = [
		# Solar Propellant Carpet North edge (Z=610) + 50, +250, +600 m
		["SolarCarpet_N_edge", 245.0, 610.0], ["SolarCarpet_N_+50m", 245.0, 660.0],
		["SolarCarpet_N_+250m", 245.0, 860.0], ["SolarCarpet_N_+600m", 245.0, 1210.0],
		# Solar Propellant Carpet East edge (X=360) + 50, +250, +600 m
		["SolarCarpet_E_edge", 360.0, 510.0], ["SolarCarpet_E_+50m", 410.0, 510.0],
		["SolarCarpet_E_+250m", 610.0, 510.0], ["SolarCarpet_E_+600m", 960.0, 510.0],
		# Solar Propellant Carpet South edge (Z=410) + 50, +250, +600 m
		["SolarCarpet_S_edge", 245.0, 410.0], ["SolarCarpet_S_+50m", 245.0, 360.0],
		["SolarCarpet_S_+250m", 245.0, 160.0], ["SolarCarpet_S_+600m", 245.0, -190.0],
		# Solar Propellant Carpet West edge (X=130) + 50, +250, +600 m
		["SolarCarpet_W_edge", 130.0, 510.0], ["SolarCarpet_W_+50m", 80.0, 510.0],
		["SolarCarpet_W_+250m", -120.0, 510.0], ["SolarCarpet_W_+600m", -470.0, 510.0],
		# Key landmarks & +-1,250 m outer compass points
		["SHIP05_Pad2_InnerApron", 360.0, 314.0], ["SHIP05_Pad2_OuterApron", 360.0, 348.0],
		["SHIP01_Precursor_Clear", -196.0, 290.0],
		["SHIP02_Precursor_Clear", -261.0, 315.0], ["SHIP03_Precursor_Clear", -326.0, 295.0],
		["Bullseye_Crater_Floor", -717.6, -1189.9],
		["Outer_East_1250m", 1250.0, 0.0], ["Outer_West_1250m", -1250.0, 0.0],
		["Outer_North_1250m", 0.0, 1250.0], ["Outer_South_1250m", 0.0, -1250.0],
	]
	var probe_failures := 0
	for item: Array in probe_pts:
		var lbl: String = str(item[0])
		var px: float = float(item[1])
		var pz: float = float(item[2])
		var ty := MarsLandscapeBuilder.sample_terrain_height(px, pz)
		main_player.global_position = Vector3(px, ty + 0.35, pz)
		main_player.velocity = Vector3.ZERO
		# Let streamer's _physics_process automatically update DynamicOuterTerrainCollider for main_player!
		await physics_frame
		await physics_frame
		var q := PhysicsRayQueryParameters3D.create(Vector3(px, ty + 25.0, pz), Vector3(px, ty - 25.0, pz), 1)
		q.exclude = [main_player.get_rid()]
		var hit := space.intersect_ray(q)
		var ray_ok := not hit.is_empty() and absf(float((hit["position"] as Vector3).y) - ty) < 0.45
		var settled := false
		for _s in range(36):
			main_player.call("step_movement", Vector3.ZERO, false, false, 1.0 / 60.0)
			await physics_frame
			if main_player.is_on_floor():
				settled = true
				break
		var pos_err := absf(main_player.global_position.y - ty)
		if not ray_ok or not settled or pos_err > 0.45:
			probe_failures += 1
			print("  PROBE FAIL %s (%.0f, %.0f): ray_ok=%s settled=%s py=%.3f ty=%.3f hit=%s" % [
				lbl, px, pz, str(ray_ok), str(settled), main_player.global_position.y, ty, str(hit.get("position", "NONE"))
			])
	_assert(probe_failures == 0, "All %d raycast + WalkPlayer ground-support probes passed across Solar Carpet edges (+0/+50/+250/+600 m), Starships, Bullseye & +-1,250 m" % probe_pts.size())

	print("[8/8] Verifying 5x hyperspeed sprint across Solar Carpet boundary, outdoor safety clamp & H1-H6 underground clearance...")
	# 8a. Continuous 5x hyperspeed sprint North across (245, 560) -> (245, 700) AND East across (320, 540) -> (450, 540)
	main_player.call("set_hyperspeed", true)
	var sprint_runs: Array[Array] = [
		["North_across_Z610", Vector2(245.0, 560.0), Vector3(0.0, 0.0, 1.0), 170],
		["East_across_X360", Vector2(320.0, 540.0), Vector3(1.0, 0.0, 0.0), 160],
	]
	for srun: Array in sprint_runs:
		var sname: String = str(srun[0])
		var s0: Vector2 = srun[1] as Vector2
		var sdir: Vector3 = srun[2] as Vector3
		var steps: int = int(srun[3])
		var sy0 := MarsLandscapeBuilder.sample_terrain_height(s0.x, s0.y)
		main_player.global_position = Vector3(s0.x, sy0 + 0.04, s0.y)
		main_player.velocity = Vector3.ZERO
		await physics_frame
		await physics_frame
		var floor_ticks := 0
		var worst_drop := 0.0
		for _st in range(steps):
			main_player.call("step_movement", sdir, true, false, 1.0 / 60.0)
			await physics_frame
			var cur_ty := MarsLandscapeBuilder.sample_terrain_height(main_player.global_position.x, main_player.global_position.z)
			worst_drop = minf(worst_drop, main_player.global_position.y - cur_ty)
			if main_player.is_on_floor():
				floor_ticks += 1
		var end_dist := Vector2(main_player.global_position.x, main_player.global_position.z).distance_to(s0)
		_assert(
			end_dist >= 80.0 and floor_ticks >= int(float(steps) * 0.85) and worst_drop > -0.30,
			"5x hyperspeed sprint %s covered %.1f m cleanly (on_floor=%d/%d ticks, worst_drop=%.3f m)" % [sname, end_dist, floor_ticks, steps, worst_drop]
		)
	main_player.call("set_hyperspeed", false)

	# 8b. Outdoor anti-tunneling safety floor clamp & 9.2 km perimeter guard
	var test_ox := 820.0
	var test_oz := 820.0
	var test_oty := MarsLandscapeBuilder.sample_terrain_height(test_ox, test_oz)
	main_player.global_position = Vector3(test_ox, test_oty - 3.5, test_oz)
	main_player.velocity = Vector3(0.0, -8.0, 0.0)
	main_player.call("step_movement", Vector3.ZERO, false, false, 1.0 / 60.0)
	_assert(
		main_player.global_position.y >= test_oty - 0.05 and main_player.velocity.y >= 0.0,
		"Outdoor anti-tunneling floor clamp rescues below-ground drop (y=%.3f vs ground=%.3f)" % [main_player.global_position.y, test_oty]
	)

	main_player.global_position = Vector3(9500.0, MarsLandscapeBuilder.sample_terrain_height(9500.0, 0.0) + 0.1, 0.0)
	main_player.velocity = Vector3(25.0, 0.0, 0.0)
	main_player.call("step_movement", Vector3(1.0, 0.0, 0.0), true, false, 1.0 / 60.0)
	var perim_r := Vector2(main_player.global_position.x, main_player.global_position.z).length()
	_assert(perim_r <= 9200.5, "Soft Mars exploration perimeter holds player inside 9.2 km (r=%.1f m)" % perim_r)

	# 8c. Verify H1-H3 basements, buried tunnels (H1<->H2<->H3), and Block 2 excavated pits (H4-H6) remain 100% unblocked!
	var underground_zones: Array[Array] = [
		["H1_Basement", -30.0, -2.55, 0.2],
		["H2_Basement", 0.0, -2.55, 0.2],
		["H3_Basement", 30.0, -2.55, 0.2],
		["Tunnel_H1_H2", -15.0, -2.55, 0.0],
		["Tunnel_H2_H3", 15.0, -2.55, 0.0],
		["H4_Block2_Pit", -30.0, -2.60, 30.0],
		["H5_Block2_Pit", 0.0, -2.60, 30.0],
		["H6_Block2_Pit", 30.0, -2.60, 30.0],
	]
	var ug_blocked := 0
	for uz: Array in underground_zones:
		var uname: String = str(uz[0])
		var ux: float = float(uz[1])
		var uy: float = float(uz[2])
		var uz_pos: float = float(uz[3])
		# Confirm safety clamp does NOT push player up out of basements/tunnels/pits!
		main_player.global_position = Vector3(ux, uy, uz_pos)
		main_player.velocity = Vector3.ZERO
		main_player.call("step_movement", Vector3.ZERO, false, false, 1.0 / 60.0)
		if main_player.global_position.y > -1.0:
			ug_blocked += 1
			print("  UNDERGROUND FAIL %s: player erroneously clamped up to y=%.3f" % [uname, main_player.global_position.y])
		# Confirm NO PadCollision / TerrainCollisionNear slab blocks the Block 2 pit cutouts at y = -0.02!
		if uname.ends_with("_Pit"):
			var pq := PhysicsRayQueryParameters3D.create(Vector3(ux, 0.4, uz_pos), Vector3(ux, -1.5, uz_pos), 1)
			pq.exclude = [main_player.get_rid()]
			var phit := space.intersect_ray(pq)
			if not phit.is_empty():
				var pcol: Object = phit.get("collider", null)
				var pname := str((pcol as Node).name) if pcol is Node else ""
				if pname == "PadCollision" or pname == "TerrainCollisionNear" or pname == "DynamicOuterTerrainCollider":
					ug_blocked += 1
					print("  PIT BLOCKED FAIL %s: terrain collider %s hit at y=%.3f" % [uname, pname, float((phit["position"] as Vector3).y)])
	_assert(ug_blocked == 0, "All 8 underground zones (H1-H3 basements, H1-H2-H3 tunnels, H4-H6 Block 2 pits) remain 100% unblocked & un-clamped")

	main_inst.queue_free()
	await process_frame

	if _failures == 0:
		print("PASS: all NASA MRO HiRISE Arcadia Planitia terrain, shader & infinite-walk collider checks succeeded.")
		quit(0)
	else:
		print("FAIL: %d NASA terrain assertion(s) failed." % _failures)
		quit(1)
