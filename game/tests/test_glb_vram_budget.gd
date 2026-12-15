extends SceneTree
## Headless verification for GlbAssetCache VRAM budget, deduplication, S3TC/RGTC compression,
## 2K berth typography preservation, persistent .res disk cache, and Reflection Atlas cap.

const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")

const TEST_REACTOR_GLB := "res://assets/infra/pwr_fsp_01_reactor.glb"
const TEST_EXCAVATOR_GLB := "res://assets/vehicles/con_exc_01.glb"
const TEST_BERTH_PLAYER_GLB := "res://assets/props/berths/berth_h2_b4_player_props.glb"
const TEST_ROCKS_GLB := "res://assets/terrain/rocks/mars_basalt_rocks.glb"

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


func _collect_mesh_and_tex_info(root_node: Node) -> Dictionary:
	var mesh_ids: Array[int] = []
	var tex_ids: Dictionary = {}
	var tex_count := 0
	var compressed_count := 0
	var mipmap_count := 0
	var max_dim := 0
	var normal_rgtc_count := 0
	var normal_total_count := 0
	var compressed_bytes := 0
	var raw_rgba_mip_bytes := 0

	var stack: Array[Node] = []
	if root_node != null:
		stack.append(root_node)
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mi.mesh != null:
				mesh_ids.append(mi.mesh.get_instance_id())
				var sc := mi.mesh.get_surface_count()
				for si in range(sc):
					var mats: Array[Material] = []
					var ov := mi.get_surface_override_material(si)
					if ov != null:
						mats.append(ov)
					var sm := mi.mesh.surface_get_material(si)
					if sm != null:
						mats.append(sm)
					if mi.material_override != null:
						mats.append(mi.material_override)
					for mat in mats:
						if mat is StandardMaterial3D:
							var smat := mat as StandardMaterial3D
							var props: Array[StringName] = [
								&"albedo_texture", &"metallic_texture", &"roughness_texture",
								&"ao_texture", &"emission_texture", &"normal_texture",
							]
							for prop in props:
								var tv: Variant = smat.get(prop)
								if tv is Texture2D:
									var t := tv as Texture2D
									var tid := t.get_instance_id()
									if not tex_ids.has(tid):
										tex_ids[tid] = true
										tex_count += 1
										var img := t.get_image()
										if img != null and not img.is_empty():
											var w := img.get_width()
											var h := img.get_height()
											max_dim = maxi(max_dim, maxi(w, h))
											if img.is_compressed():
												compressed_count += 1
											if img.has_mipmaps():
												mipmap_count += 1
											compressed_bytes += img.get_data_size()
											raw_rgba_mip_bytes += int(float(w) * float(h) * 4.0 * 1.3333)
											if prop == &"normal_texture":
												normal_total_count += 1
												if img.get_format() == Image.FORMAT_RGTC_RG:
													normal_rgtc_count += 1
		for ch in cur.get_children():
			stack.append(ch)

	return {
		"mesh_ids": mesh_ids,
		"tex_ids": tex_ids,
		"tex_count": tex_count,
		"compressed_count": compressed_count,
		"mipmap_count": mipmap_count,
		"max_dim": max_dim,
		"normal_rgtc_count": normal_rgtc_count,
		"normal_total_count": normal_total_count,
		"compressed_bytes": compressed_bytes,
		"raw_rgba_mip_bytes": raw_rgba_mip_bytes,
	}


func _run() -> void:
	print("=== GlbAssetCache & VRAM Budget Verification ===")

	# 1. Reflection Atlas size budget in project.godot (256x64 required by Godot 4.8 UPDATE_ALWAYS probe priming;
	#    strictly capped <= 256px & <= 64 slots so all 61 hab/tunnel ambient probes stay cached under ~256 MB VRAM)
	print("[Test 1] Reflection Atlas budget in project.godot...")
	var refl_size := int(ProjectSettings.get_setting("rendering/reflections/reflection_atlas/reflection_size", 256))
	var refl_count := int(ProjectSettings.get_setting("rendering/reflections/reflection_atlas/reflection_count", 64))
	_assert(refl_size <= 256 and refl_size >= 64,
		"reflection_atlas/reflection_size is %d (expected 64..256 for Godot 4.8 ambient probe priming)" % refl_size)
	_assert(refl_count <= 64 and refl_count >= 32,
		"reflection_atlas/reflection_count is %d (expected 32..64 slots)" % refl_count)

	# 2. Deduplication + Forced S3TC/RGTC compression across 4K infra, vehicle, rocks, and 2K berth
	print("[Test 2] Forced S3TC/RGTC compression & shared resource deduplication...")
	GlbAssetCacheScript.clear_memory_cache()
	GlbAssetCacheScript.reset_stats()

	# Remove any stale reactor disk cache first so we deterministically test cold build + disk round-trip
	var reactor_cache_path := GlbAssetCacheScript.get_cache_path(TEST_REACTOR_GLB, 2048)
	_assert(reactor_cache_path != "", "Resolved disk cache path for reactor GLB: %s" % reactor_cache_path)
	var reactor_cache_abs := ProjectSettings.globalize_path(reactor_cache_path)
	if FileAccess.file_exists(reactor_cache_abs):
		DirAccess.remove_absolute(reactor_cache_abs)

	var reactor_a := GlbAssetCacheScript.instantiate_glb(TEST_REACTOR_GLB, 2048, true)
	var reactor_b := GlbAssetCacheScript.instantiate_glb(TEST_REACTOR_GLB, 2048, true)
	_assert(reactor_a != null and reactor_b != null, "Instantiated two pwr_fsp_01_reactor.glb copies")

	var st_after_reactor := GlbAssetCacheScript.get_stats()
	_assert(int(st_after_reactor["cold_builds"]) == 1,
		"Reactor cold_builds == 1 (got %d)" % int(st_after_reactor["cold_builds"]))
	_assert(int(st_after_reactor["mem_hits"]) == 1,
		"Second reactor hit memory cache (mem_hits == %d)" % int(st_after_reactor["mem_hits"]))

	var info_a := _collect_mesh_and_tex_info(reactor_a)
	var info_b := _collect_mesh_and_tex_info(reactor_b)
	_assert(int(info_a["tex_count"]) > 0,
		"Reactor has %d unique textures" % int(info_a["tex_count"]))
	_assert(int(info_a["compressed_count"]) == int(info_a["tex_count"]),
		"All reactor textures S3TC/RGTC compressed (%d/%d)" % [int(info_a["compressed_count"]), int(info_a["tex_count"])])
	_assert(int(info_a["mipmap_count"]) == int(info_a["tex_count"]),
		"All reactor textures have mipmaps (%d/%d)" % [int(info_a["mipmap_count"]), int(info_a["tex_count"])])
	_assert(int(info_a["max_dim"]) <= 2048 and int(info_a["max_dim"]) >= 1024,
		"Reactor 4K textures capped cleanly to <= 2048 (max_dim=%d)" % int(info_a["max_dim"]))
	_assert(int(info_a["normal_total_count"]) > 0 and int(info_a["normal_rgtc_count"]) == int(info_a["normal_total_count"]),
		"All reactor normal maps compressed to BC5/RGTC (%d/%d)" % [int(info_a["normal_rgtc_count"]), int(info_a["normal_total_count"])])

	var comp_mb := float(info_a["compressed_bytes"]) / (1024.0 * 1024.0)
	var ratio_vs_2k_raw := float(info_a["raw_rgba_mip_bytes"]) / maxf(1.0, float(info_a["compressed_bytes"]))
	_assert(comp_mb < 80.0 and ratio_vs_2k_raw >= 4.0,
		"Reactor compressed texture footprint is %.1f MB (%.1fx smaller than 2K RGBA8+mips)" % [comp_mb, ratio_vs_2k_raw])

	# Verify exact shared Mesh & Texture2D IDs between reactor_a and reactor_b
	var shared_meshes := 0
	var mesh_ids_b: Array = info_b["mesh_ids"]
	for mid in info_a["mesh_ids"]:
		if mesh_ids_b.has(mid):
			shared_meshes += 1
	var shared_tex := 0
	var tex_ids_b: Dictionary = info_b["tex_ids"]
	for tid in (info_a["tex_ids"] as Dictionary).keys():
		if tex_ids_b.has(tid):
			shared_tex += 1
	_assert(shared_meshes == (info_a["mesh_ids"] as Array).size() and shared_meshes > 0,
		"Duplicate reactor shares 100%% of Mesh resources (%d/%d)" % [shared_meshes, (info_a["mesh_ids"] as Array).size()])
	_assert(shared_tex == int(info_a["tex_count"]),
		"Duplicate reactor shares 100%% of Texture2D resources (%d/%d)" % [shared_tex, int(info_a["tex_count"])])

	# 3. Excavator & Basalt Rocks deduplication + compression
	print("[Test 3] Excavator & Basalt Rocks deduplication + compression...")
	var exc_a := GlbAssetCacheScript.instantiate_glb(TEST_EXCAVATOR_GLB, 2048, true)
	var exc_b := GlbAssetCacheScript.instantiate_glb(TEST_EXCAVATOR_GLB, 2048, true)
	var rocks_a := GlbAssetCacheScript.instantiate_glb(TEST_ROCKS_GLB, 2048, true)
	var rocks_b := GlbAssetCacheScript.instantiate_glb(TEST_ROCKS_GLB, 2048, true)
	_assert(exc_a != null and exc_b != null and rocks_a != null and rocks_b != null,
		"Instantiated duplicated excavator and basalt rocks cleanly")
	var exc_info := _collect_mesh_and_tex_info(exc_a)
	var rocks_info := _collect_mesh_and_tex_info(rocks_a)
	_assert(int(exc_info["compressed_count"]) == int(exc_info["tex_count"]) and int(exc_info["max_dim"]) <= 2048,
		"Excavator textures compressed & <= 2048 (%d/%d, max=%d)" % [int(exc_info["compressed_count"]), int(exc_info["tex_count"]), int(exc_info["max_dim"])])
	_assert(int(rocks_info["compressed_count"]) == int(rocks_info["tex_count"]) and int(rocks_info["max_dim"]) <= 2048,
		"Basalt rocks textures compressed & <= 2048 (%d/%d, max=%d)" % [int(rocks_info["compressed_count"]), int(rocks_info["tex_count"]), int(rocks_info["max_dim"])])
	_assert(int(rocks_info["normal_rgtc_count"]) == int(rocks_info["normal_total_count"]) and int(rocks_info["normal_total_count"]) > 0,
		"Basalt rocks normal maps compressed to BC5/RGTC (%d/%d)" % [int(rocks_info["normal_rgtc_count"]), int(rocks_info["normal_total_count"])])

	# 4. Player B4 Berth GLB preserves crisp 2048px resolution (NOT capped to 1024)
	print("[Test 4] Berth 2K typography preservation (max_dim == 2048)...")
	var berth := GlbAssetCacheScript.instantiate_glb(TEST_BERTH_PLAYER_GLB, 2048, true)
	_assert(berth != null, "Instantiated berth_h2_b4_player_props.glb")
	var berth_info := _collect_mesh_and_tex_info(berth)
	_assert(int(berth_info["max_dim"]) == 2048,
		"Berth GLB preserves full 2048px textures for crisp poster/SOP text (max_dim=%d)" % int(berth_info["max_dim"]))
	_assert(int(berth_info["compressed_count"]) == int(berth_info["tex_count"]) and int(berth_info["mipmap_count"]) == int(berth_info["tex_count"]),
		"All berth textures S3TC/RGTC compressed with mipmaps (%d/%d)" % [int(berth_info["compressed_count"]), int(berth_info["tex_count"])])

	# 5. Persistent binary disk cache round-trip
	print("[Test 5] Persistent binary .res disk cache round-trip...")
	_assert(FileAccess.file_exists(reactor_cache_abs),
		"Disk cache .res file written: %s" % reactor_cache_path)

	reactor_a.free()
	reactor_b.free()
	exc_a.free()
	exc_b.free()
	rocks_a.free()
	rocks_b.free()
	berth.free()
	GlbAssetCacheScript.clear_memory_cache()

	var disk_hits_before := int(GlbAssetCacheScript.get_stats()["disk_hits"])
	var reactor_disk := GlbAssetCacheScript.instantiate_glb(TEST_REACTOR_GLB, 2048, true)
	_assert(reactor_disk != null, "Reloaded reactor GLB from persistent disk cache")
	var disk_hits_after := int(GlbAssetCacheScript.get_stats()["disk_hits"])
	_assert(disk_hits_after == disk_hits_before + 1,
		"Disk cache hit incremented (%d -> %d)" % [disk_hits_before, disk_hits_after])
	var disk_info := _collect_mesh_and_tex_info(reactor_disk)
	_assert(int(disk_info["tex_count"]) == int(info_a["tex_count"])
		and int(disk_info["compressed_count"]) == int(disk_info["tex_count"])
		and int(disk_info["mipmap_count"]) == int(disk_info["tex_count"])
		and int(disk_info["max_dim"]) <= 2048,
		"Disk-cached reactor retains %d compressed mipmapped <=2048 textures" % int(disk_info["tex_count"]))

	reactor_disk.free()
	GlbAssetCacheScript.clear_memory_cache()

	print("=== Result: %d failure(s) ===" % _failures)
	quit(0 if _failures == 0 else 1)
