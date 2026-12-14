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

	# Load Face & Optical Shaders
	var skin_shader := _load_shader(SHADER_DIR + "/skin_face.gdshader")
	var eye_shader := _load_shader(SHADER_DIR + "/eye_realistic.gdshader")
	var wet_shader := _load_shader(SHADER_DIR + "/eye_wetness.gdshader")
	var lens_shader := _load_shader(SHADER_DIR + "/glasses_lens.gdshader")

	# Load Dual-Pass Marschner Hair Shaders
	var hair_core_shader := _load_shader(SHADER_DIR + "/hair_marschner_core.gdshader")
	var hair_fringe_shader := _load_shader(SHADER_DIR + "/hair_marschner_fringe.gdshader")
	var scalp_shader := _load_shader(SHADER_DIR + "/scalp_cap.gdshader")

	# Load Face Companion Textures
	var micro_normal_tex := _load_texture(tex_base + "/skin_micro_normal.png")
	var skin_mask_tex := _load_texture(tex_base + "/skin_mask.png")
	var sclera_normal_tex := _load_texture(tex_base + "/sclera_normal.png")

	# Load 4K Cycles Real-Strand Hair Atlas Channels
	var tex_alpha := _load_texture(tex_base + "/hair_atlas_alpha.png")
	var tex_id := _load_texture(tex_base + "/hair_atlas_id.png")
	var tex_rt := _load_texture(tex_base + "/hair_atlas_root_tip.png")
	var tex_nrm := _load_texture(tex_base + "/hair_atlas_normal.png")
	var tex_flow := _load_texture(tex_base + "/hair_atlas_flow.png")
	var tex_ao := _load_texture(tex_base + "/hair_atlas_ao.png")

	var meshes: Array[MeshInstance3D] = []
	_collect_meshes(model_root, meshes)

	for mi in meshes:
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		if mi.name in [
			"Eyes", "EyeWetness", "ScalpUnderCap", "HairFringe",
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
						mi.set_surface_override_material(si, sh)

				"EyeWetness":
					if wet_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = wet_shader
						sh.render_priority = 1
						mi.set_surface_override_material(si, sh)

				"ScalpUnderCap":
					if scalp_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = scalp_shader
						sh.render_priority = 0
						sh.set_shader_parameter("max_opacity", 0.90)
						mi.set_surface_override_material(si, sh)

				"HairCore":
					if hair_core_shader != null:
						var sh := ShaderMaterial.new()
						sh.shader = hair_core_shader
						_bind_hair_atlas(sh, tex_alpha, tex_id, tex_rt, tex_nrm, tex_flow, tex_ao)
						sh.set_shader_parameter("alpha_scissor", 0.25)
						sh.set_shader_parameter("alpha_aa_edge", 0.24)
						sh.set_shader_parameter("silver_scale", 1.0)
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
						mi.set_surface_override_material(si, sh)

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
	return true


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
