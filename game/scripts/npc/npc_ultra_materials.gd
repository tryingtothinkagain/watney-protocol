class_name NpcUltraMaterials
extends RefCounted
## Pure Gemini Neon Ultra v2 — Self-Contained `res://` Face + Dual-Pass Marschner Hair
## Material Applicator for Watney Protocol (Godot 4.8 Forward+ Vulkan).
##
## Zero scratch-path dependencies: loads all 7 `.gdshader` files from `res://shaders/npc/`
## and all companion face/hair-atlas textures from `res://assets/npc/textures/harlan_v2/`.

const SHADER_DIR := "res://shaders/npc"
const TEXTURE_DIR := "res://assets/npc/textures/harlan_v2"


static func is_ultra_rig(model_root: Node3D) -> bool:
	if model_root == null:
		return false
	return (
		model_root.find_child("ScalpUnderCap", true, false) != null
		or model_root.find_child("HairCore", true, false) != null
		or model_root.find_child("EyeWetness", true, false) != null
	)


static func apply(model_root: Node3D, texture_dir: String = TEXTURE_DIR) -> bool:
	if model_root == null or not is_ultra_rig(model_root):
		return false

	var tex_base := texture_dir.rstrip("/\\")
	var cfg: Dictionary = _load_config(tex_base + "/ultra_config.json")
	var fallback_base := str(cfg.get("fallback_texture_dir", TEXTURE_DIR)).rstrip("/\\")
	if fallback_base.is_empty():
		fallback_base = TEXTURE_DIR

	# Resolve hair atlas directory (supports per-character coiled atlas like Kwame OR shared 4K Harlan atlas!)
	var hair_atlas_base := _resolve_hair_atlas_dir(cfg, tex_base, fallback_base)

	# Load Face & Optical Shaders
	var skin_shader := _load_shader(SHADER_DIR + "/skin_face.gdshader")
	var eye_shader := _load_shader(SHADER_DIR + "/eye_realistic.gdshader")
	var wet_shader := _load_shader(SHADER_DIR + "/eye_wetness.gdshader")
	var lens_shader := _load_shader(SHADER_DIR + "/glasses_lens.gdshader")

	# Load Dual-Pass Marschner Hair Shaders
	var hair_core_shader := _load_shader(SHADER_DIR + "/hair_marschner_core.gdshader")
	var hair_fringe_shader := _load_shader(SHADER_DIR + "/hair_marschner_fringe.gdshader")
	var scalp_shader := _load_shader(SHADER_DIR + "/scalp_cap.gdshader")

	# Load Face Companion Textures (character-specific override -> config path -> Harlan v2 fallback)
	var comp_cfg: Dictionary = cfg.get("companion_textures", {}) as Dictionary
	var micro_normal_tex := _load_texture_with_fallback([
		str(comp_cfg.get("micro_normal_tex", "")),
		str(cfg.get("shared_micro_normal", "")),
		tex_base + "/skin_micro_normal.png",
		fallback_base + "/skin_micro_normal.png",
		TEXTURE_DIR + "/skin_micro_normal.png",
	])
	var skin_mask_tex := _load_texture_with_fallback([
		str(comp_cfg.get("skin_mask_tex", "")),
		str(cfg.get("skin_mask", "")),
		tex_base + "/skin_mask.png",
		fallback_base + "/skin_mask.png",
		TEXTURE_DIR + "/skin_mask.png",
	])
	var sclera_normal_tex := _load_texture_with_fallback([
		str(comp_cfg.get("sclera_normal_tex", "")),
		str(cfg.get("sclera_normal", "")),
		tex_base + "/sclera_normal.png",
		fallback_base + "/sclera_normal.png",
		TEXTURE_DIR + "/sclera_normal.png",
	])

	# Load 4K Cycles Real-Strand Hair Atlas Channels
	var tex_alpha := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_alpha.png", TEXTURE_DIR + "/hair_atlas_alpha.png"])
	var tex_id := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_id.png", TEXTURE_DIR + "/hair_atlas_id.png"])
	var tex_rt := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_root_tip.png", TEXTURE_DIR + "/hair_atlas_root_tip.png"])
	var tex_nrm := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_normal.png", TEXTURE_DIR + "/hair_atlas_normal.png"])
	var tex_flow := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_flow.png", TEXTURE_DIR + "/hair_atlas_flow.png"])
	var tex_ao := _load_texture_with_fallback([hair_atlas_base + "/hair_atlas_ao.png", TEXTURE_DIR + "/hair_atlas_ao.png"])

	var meshes: Array[MeshInstance3D] = []
	_collect_meshes(model_root, meshes)

	for mi in meshes:
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		if mi.name in [
			"Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Hairband",
			"Eyebrows", "Eyelashes", "Spectacles", "SpectaclesLenses", "FieldAccessories"
		]:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

		if mi.mesh == null:
			continue

		for si in range(mi.mesh.get_surface_count()):
			var src_mat := mi.mesh.surface_get_material(si)
			if src_mat == null:
				src_mat = mi.get_active_material(si)

			match mi.name:
				"Body":
					if skin_shader != null and src_mat is StandardMaterial3D:
						var sm := src_mat as StandardMaterial3D
						var sh := ShaderMaterial.new()
						sh.shader = skin_shader
						if sm.albedo_texture != null:
							sh.set_shader_parameter("albedo_tex", sm.albedo_texture)
						if sm.normal_texture != null:
							sh.set_shader_parameter("normal_tex", sm.normal_texture)
						var orm := sm.roughness_texture if sm.roughness_texture != null else sm.ao_texture
						if orm != null:
							sh.set_shader_parameter("orm_tex", orm)
						if micro_normal_tex != null:
							sh.set_shader_parameter("micro_normal_tex", micro_normal_tex)
						if skin_mask_tex != null:
							sh.set_shader_parameter("skin_mask_tex", skin_mask_tex)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "skin", "Body"))
						mi.set_surface_override_material(si, sh)

				"Eyes":
					if eye_shader != null and src_mat is StandardMaterial3D:
						var sm := src_mat as StandardMaterial3D
						var sh := ShaderMaterial.new()
						sh.shader = eye_shader
						if sm.albedo_texture != null:
							sh.set_shader_parameter("albedo_tex", sm.albedo_texture)
						if sclera_normal_tex != null:
							sh.set_shader_parameter("sclera_normal_tex", sclera_normal_tex)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "eyes", "Eyes"))
						mi.set_surface_override_material(si, sh)

				"EyeWetness":
					if wet_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = wet_shader
						sh.render_priority = 1
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "eye_wetness", "EyeWetness"))
						mi.set_surface_override_material(si, sh)

				"ScalpUnderCap":
					if scalp_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = scalp_shader
						sh.render_priority = 0
						sh.set_shader_parameter("max_opacity", 0.90)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "scalp_cap", "ScalpUnderCap"))
						mi.set_surface_override_material(si, sh)

				"HairCore":
					if hair_core_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = hair_core_shader
						_bind_hair_atlas(sh, tex_alpha, tex_id, tex_rt, tex_nrm, tex_flow, tex_ao)
						sh.set_shader_parameter("alpha_scissor", 0.25)
						sh.set_shader_parameter("alpha_aa_edge", 0.24)
						sh.set_shader_parameter("silver_scale", 1.0)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "hair_core", "HairCore"))
						mi.set_surface_override_material(si, sh)

				"HairFringe":
					if hair_fringe_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = hair_fringe_shader
						sh.render_priority = 1
						_bind_hair_atlas(sh, tex_alpha, tex_id, tex_rt, tex_nrm, tex_flow, tex_ao)
						sh.set_shader_parameter("opacity_scale", 0.96)
						sh.set_shader_parameter("alpha_gamma", 0.90)
						sh.set_shader_parameter("silver_scale", 1.0)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "hair_fringe", "HairFringe"))
						mi.set_surface_override_material(si, sh)

				"Hairband":
					if src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						sm.roughness = 0.58 if sm.roughness_texture == null else 1.0
						sm.metallic = 0.0
						sm.metallic_specular = 0.22
						sm.ao_light_affect = 0.36
						mi.set_surface_override_material(si, sm)

				"Eyebrows":
					if hair_fringe_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = hair_fringe_shader
						sh.render_priority = 2
						_bind_hair_atlas(sh, tex_alpha, tex_id, tex_rt, tex_nrm, tex_flow, tex_ao)
						sh.set_shader_parameter("color_dark", Color(0.068, 0.053, 0.041))
						sh.set_shader_parameter("color_mid", Color(0.135, 0.106, 0.082))
						sh.set_shader_parameter("color_pewter", Color(0.248, 0.228, 0.208))
						sh.set_shader_parameter("color_silver", Color(0.455, 0.438, 0.414))
						sh.set_shader_parameter("silver_scale", 0.92)
						sh.set_shader_parameter("opacity_scale", 1.06)
						sh.set_shader_parameter("alpha_gamma", 0.84)
						sh.set_shader_parameter("spec_intensity_primary", 0.065)
						sh.set_shader_parameter("spec_intensity_secondary", 0.095)
						sh.set_shader_parameter("rim_scatter", 0.025)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "eyebrows", "Eyebrows"))
						mi.set_surface_override_material(si, sh)

				"Eyelashes":
					if hair_fringe_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = hair_fringe_shader
						sh.render_priority = 2
						_bind_hair_atlas(sh, tex_alpha, tex_id, tex_rt, tex_nrm, tex_flow, tex_ao)
						sh.set_shader_parameter("color_dark", Color(0.032, 0.025, 0.020))
						sh.set_shader_parameter("color_mid", Color(0.062, 0.048, 0.038))
						sh.set_shader_parameter("silver_scale", 0.0)
						sh.set_shader_parameter("opacity_scale", 1.24)
						sh.set_shader_parameter("alpha_gamma", 0.78)
						sh.set_shader_parameter("spec_intensity_primary", 0.045)
						sh.set_shader_parameter("spec_intensity_secondary", 0.055)
						sh.set_shader_parameter("rim_scatter", 0.015)
						_apply_shader_overrides(sh, _get_cfg_section(cfg, "eyelashes", "Eyelashes"))
						mi.set_surface_override_material(si, sh)

				"Spectacles":
					if src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						sm.roughness = 0.42
						sm.metallic = 0.36
						sm.metallic_specular = 0.24
						mi.set_surface_override_material(si, sm)

				"SpectaclesLenses":
					if lens_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = lens_shader
						sh.render_priority = 3
						mi.set_surface_override_material(si, sh)

				"Outfit_ShirtAndTee", "Outfit_Chinos":
					if src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						sm.roughness = 1.0
						sm.metallic_specular = 0.16
						sm.normal_scale = 0.88
						sm.ao_light_affect = 0.42
						sm.cull_mode = BaseMaterial3D.CULL_DISABLED
						mi.set_surface_override_material(si, sm)

				"Outfit_Boots":
					if src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						sm.roughness = 1.0
						sm.metallic = 0.0
						sm.metallic_specular = 0.34
						sm.normal_scale = 0.85
						sm.ao_light_affect = 0.38
						mi.set_surface_override_material(si, sm)

				"FieldAccessories":
					if src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						sm.roughness = 1.0 if sm.roughness_texture != null else 0.38
						sm.metallic_specular = 0.45
						sm.ao_light_affect = 0.30
						mi.set_surface_override_material(si, sm)

				_:
					if mi.name.begins_with("Outfit_Shoes_") and src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						if sm.roughness_texture != null:
							sm.roughness = 1.0
						sm.metallic = 0.0
						sm.metallic_specular = 0.30
						sm.normal_scale = 0.85
						sm.ao_light_affect = 0.38
						mi.set_surface_override_material(si, sm)
					elif mi.name.begins_with("Outfit_") and src_mat is StandardMaterial3D:
						var sm := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						if sm.roughness_texture != null:
							sm.roughness = 1.0
						else:
							sm.roughness = maxf(sm.roughness, 0.72)
						sm.metallic = 0.0
						sm.metallic_specular = 0.16
						sm.normal_scale = 0.88
						sm.ao_light_affect = 0.40
						sm.cull_mode = BaseMaterial3D.CULL_DISABLED
						mi.set_surface_override_material(si, sm)
	return true


static func _load_config(cfg_path: String) -> Dictionary:
	if not FileAccess.file_exists(cfg_path):
		return {}
	var txt := FileAccess.get_file_as_string(cfg_path)
	if txt.is_empty():
		return {}
	var parsed: Variant = JSON.parse_string(txt)
	if parsed is Dictionary:
		return parsed as Dictionary
	push_warning("NpcUltraMaterials: failed to parse JSON config '%s'" % cfg_path)
	return {}


static func _resolve_hair_atlas_dir(cfg: Dictionary, tex_base: String, fallback_base: String) -> String:
	var explicit_dir := str(cfg.get("hair_atlas_dir", "")).rstrip("/\\")
	if not explicit_dir.is_empty():
		return explicit_dir
	var shared_dir := str(cfg.get("shared_hair_atlas_dir", "")).rstrip("/\\")
	if not shared_dir.is_empty():
		return shared_dir
	if _path_exists(tex_base + "/hair_atlas_alpha.png"):
		return tex_base
	if _path_exists(fallback_base + "/hair_atlas_alpha.png"):
		return fallback_base
	return TEXTURE_DIR


static func _get_cfg_section(cfg: Dictionary, top_key: String, mesh_key: String) -> Dictionary:
	if cfg.is_empty():
		return {}
	var top_val: Variant = cfg.get(top_key, null)
	if top_val is Dictionary:
		return top_val as Dictionary
	var shaders_val: Variant = cfg.get("shaders", null)
	if shaders_val is Dictionary:
		var sd := shaders_val as Dictionary
		var mesh_val: Variant = sd.get(mesh_key, null)
		if mesh_val is Dictionary:
			return mesh_val as Dictionary
		var alt_val: Variant = sd.get(top_key, null)
		if alt_val is Dictionary:
			return alt_val as Dictionary
	return {}


static func _apply_shader_overrides(mat: ShaderMaterial, params: Dictionary) -> void:
	if mat == null or params.is_empty():
		return
	for k_v in params.keys():
		var key := str(k_v)
		var val: Variant = params[k_v]
		if val is Array:
			var arr := val as Array
			if arr.size() == 2:
				mat.set_shader_parameter(key, Vector2(float(arr[0]), float(arr[1])))
			elif arr.size() == 3:
				mat.set_shader_parameter(key, Color(float(arr[0]), float(arr[1]), float(arr[2])))
			elif arr.size() == 4:
				mat.set_shader_parameter(key, Color(float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3])))
		elif val is float or val is int:
			mat.set_shader_parameter(key, float(val))
		elif val is bool:
			mat.set_shader_parameter(key, bool(val))


static func _path_exists(path: String) -> bool:
	if path.is_empty():
		return false
	return ResourceLoader.exists(path) or FileAccess.file_exists(path)


static func _load_texture_with_fallback(candidates: Array[String]) -> Texture2D:
	for p in candidates:
		if p.is_empty():
			continue
		if _path_exists(p):
			return _load_texture(p)
	if not candidates.is_empty():
		push_error("NpcUltraMaterials: missing texture (checked %s)" % str(candidates))
	return null


static func _bind_hair_atlas(
	mat: ShaderMaterial,
	tex_alpha: Texture2D,
	tex_id: Texture2D,
	tex_rt: Texture2D,
	tex_nrm: Texture2D,
	tex_flow: Texture2D,
	tex_ao: Texture2D,
) -> void:
	if tex_alpha != null:
		mat.set_shader_parameter("alpha_tex", tex_alpha)
	if tex_id != null:
		mat.set_shader_parameter("id_tex", tex_id)
	if tex_rt != null:
		mat.set_shader_parameter("root_tip_tex", tex_rt)
	if tex_nrm != null:
		mat.set_shader_parameter("normal_tex", tex_nrm)
	if tex_flow != null:
		mat.set_shader_parameter("flow_tex", tex_flow)
	if tex_ao != null:
		mat.set_shader_parameter("ao_tex", tex_ao)


static func _collect_meshes(node: Node, out: Array[MeshInstance3D]) -> void:
	if node is MeshInstance3D:
		out.append(node as MeshInstance3D)
	for child in node.get_children():
		_collect_meshes(child, out)


static func _load_shader(path: String) -> Shader:
	if ResourceLoader.exists(path):
		var res := ResourceLoader.load(path)
		if res is Shader:
			return res as Shader
	push_error("NpcUltraMaterials: missing shader '%s'" % path)
	return null


static func _load_texture(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		var res := ResourceLoader.load(path)
		if res is Texture2D:
			return res as Texture2D
	if FileAccess.file_exists(path):
		var img := Image.load_from_file(ProjectSettings.globalize_path(path))
		if img != null and not img.is_empty():
			if not img.has_mipmaps():
				img.generate_mipmaps()
			return ImageTexture.create_from_image(img)
	push_error("NpcUltraMaterials: missing texture '%s'" % path)
	return null
