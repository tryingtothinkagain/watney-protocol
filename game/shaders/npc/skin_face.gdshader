shader_type spatial;
render_mode cull_back, depth_draw_opaque;

// Pure Gemini Neon Ultra v2 — Photogrammetric Digital-Human Skin Shader (Godot 4.8 Forward+)
// Features:
//   1. Reoriented Normal Mapping (RNM) blending 4K Cycles/Meso face normal + 2K biological Voronoi/Poisson micro-pore tile
//   2. Curvature-aware Energy-Conserving Chromatic Pre-Integrated SSS + Backlit Thin-Tissue Translucency
//   3. Dual-Lobe Energy-Conserving GGX Specular (T-zone satin sebum lobe + broad dermal micro-roughness lobe)
//   4. Indoor Blue-Sky IBL Suppression + Grazing Micro-Vellus Peach-Fuzz Rim Scatter
//   5. NaN/Inf/HDR-firefly-hardened math for AMD RDNA2 / Vulkan Forward+ Glow stability

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D micro_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D skin_mask_tex : hint_default_white, filter_linear_mipmap_anisotropic;

uniform float normal_strength : hint_range(0.0, 2.0) = 1.05;
uniform float micro_tile : hint_range(4.0, 64.0) = 28.0;
uniform float micro_strength : hint_range(0.0, 1.5) = 0.62;
uniform float sss_scale : hint_range(0.0, 1.5) = 0.56;
uniform float sss_screen_strength : hint_range(0.0, 1.0) = 0.08;
uniform float dual_spec_scale : hint_range(0.0, 2.0) = 0.54;
uniform float peach_fuzz_strength : hint_range(0.0, 0.4) = 0.042;
uniform vec3 sss_scatter_tint : source_color = vec3(0.92, 0.28, 0.13);
uniform float ao_strength : hint_range(0.0, 1.0) = 0.50;

vec3 safe_normalize(vec3 v, vec3 fallback) {
	float len2 = dot(v, v);
	return (len2 > 1e-12) ? (v * inversesqrt(len2)) : fallback;
}

float safe_pow(float base, float exp_val) {
	return (base > 1e-6) ? pow(base, exp_val) : 0.0;
}

vec3 sanitize_hdr(vec3 c, float max_val) {
	bvec3 bad = bvec3(
		isnan(c.x) || isinf(c.x),
		isnan(c.y) || isinf(c.y),
		isnan(c.z) || isinf(c.z)
	);
	return clamp(mix(c, vec3(0.0), bad), vec3(0.0), vec3(max_val));
}

vec3 rnm_blend(vec3 n1, vec3 n2) {
	vec3 t = n1 + vec3(0.0, 0.0, 1.0);
	vec3 u = n2 * vec3(-1.0, -1.0, 1.0);
	return safe_normalize(t * dot(t, u) - u * t.z, vec3(0.0, 0.0, 1.0));
}

float ggx_d(float ndh, float alpha) {
	float a = clamp(alpha, 0.04, 1.0);
	float a2 = a * a;
	float h = clamp(ndh, 0.0, 1.0);
	float d = (h * h) * (a2 - 1.0) + 1.0;
	return min(a2 / max(PI * d * d, 1e-5), 64.0);
}

float smith_g_vis(float ndv, float ndl, float alpha) {
	float a = clamp(alpha, 0.04, 1.0);
	float a2 = a * a;
	float v = clamp(ndv, 1e-3, 1.0);
	float l = clamp(ndl, 1e-3, 1.0);
	float gv = l * sqrt(max(0.0, v * v * (1.0 - a2) + a2));
	float gl = v * sqrt(max(0.0, l * l * (1.0 - a2) + a2));
	return min(0.5 / max(gv + gl, 1e-4), 16.0);
}

void fragment() {
	vec3 alb = texture(albedo_tex, UV).rgb;
	vec3 orm = texture(orm_tex, UV).rgb;
	vec4 smask = texture(skin_mask_tex, UV);

	float curvature = clamp(smask.r, 0.0, 1.0);
	float pore_mask = clamp(smask.g, 0.0, 1.0);
	float cavity = clamp(smask.a, 0.0, 1.0);

	vec3 n_macro = texture(normal_tex, UV).xyz * 2.0 - 1.0;
	n_macro.xy *= normal_strength;
	n_macro = safe_normalize(n_macro, vec3(0.0, 0.0, 1.0));

	float cam_dist = length(VERTEX);
	float dist_fade = 1.0 - smoothstep(1.2, 3.8, cam_dist);
	vec3 n_micro = texture(micro_normal_tex, UV * micro_tile).xyz * 2.0 - 1.0;
	n_micro.xy *= micro_strength * pore_mask * dist_fade;
	n_micro = safe_normalize(n_micro, vec3(0.0, 0.0, 1.0));

	vec3 n_combined = rnm_blend(n_macro, n_micro);
	NORMAL_MAP = n_combined * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	ALBEDO = sanitize_hdr(alb, 4.0);
	// Restrained IBL specular so outdoor procedural sky never turns indoor skin waxy/plastic
	ROUGHNESS = clamp(orm.g + 0.14, 0.44, 0.84);
	METALLIC = 0.0;
	SPECULAR = 0.17 * (0.76 + 0.24 * cavity);
	AO = clamp(mix(1.0, orm.r, ao_strength), 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.44;

	SSS_STRENGTH = clamp(sss_screen_strength * mix(0.45, 1.0, curvature), 0.0, 1.0);
	SSS_TRANSMITTANCE_COLOR = vec4(sanitize_hdr(sss_scatter_tint, 1.0), 1.0);
	SSS_TRANSMITTANCE_DEPTH = 0.12;
	SSS_TRANSMITTANCE_BOOST = 0.14;
}

void light() {
	vec4 smask = texture(skin_mask_tex, UV);
	float curvature = clamp(smask.r, 0.0, 1.0);
	float sebum = clamp(smask.b, 0.0, 1.0);
	float cavity = clamp(smask.a, 0.0, 1.0);

	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	vec3 L = safe_normalize(LIGHT, N);
	vec3 H = safe_normalize(V + L, N);

	float raw_ndl = clamp(dot(N, L), -1.0, 1.0);
	float ndl = clamp(raw_ndl, 0.0, 1.0);
	float ndv = clamp(dot(N, V), 1e-3, 1.0);
	float ndh = clamp(dot(N, H), 0.0, 1.0);
	float vdh = clamp(dot(V, H), 0.0, 1.0);
	float att = clamp(ATTENUATION, 0.0, 1.0);
	vec3 lcol = sanitize_hdr(LIGHT_COLOR, 16.0);

	// 1. Energy-Conserving Chromatic Pre-Integrated Subsurface Diffuse
	float wrap_r = mix(0.20, 0.50, curvature) * sss_scale;
	float wrap_g = mix(0.08, 0.22, curvature) * sss_scale;
	float wrap_b = mix(0.03, 0.10, curvature) * sss_scale;

	vec3 sss_diff = vec3(
		clamp((raw_ndl + wrap_r) / (1.0 + wrap_r), 0.0, 1.0) / (1.0 + 0.44 * wrap_r),
		clamp((raw_ndl + wrap_g) / (1.0 + wrap_g), 0.0, 1.0) / (1.0 + 0.44 * wrap_g),
		clamp((raw_ndl + wrap_b) / (1.0 + wrap_b), 0.0, 1.0) / (1.0 + 0.44 * wrap_b)
	);

	// Use explicit squaring (never pow(negative, 2.0) which is undefined -> NaN in SPIR-V!)
	float term_x = (raw_ndl - 0.04) / max(mix(0.24, 0.36, curvature), 0.05);
	float term_band = exp(-(term_x * term_x));
	sss_diff += sss_scatter_tint * term_band * (0.06 + 0.11 * curvature) * sss_scale;

	// Warm backlit translucency through thin ears, nostrils & lips
	float bd = clamp(dot(V, -L + N * 0.35), 0.0, 1.0);
	float back_dot = bd * bd * bd;
	float thin_mask = smoothstep(0.56, 0.95, curvature);
	vec3 back_trans = sss_scatter_tint * back_dot * thin_mask * 0.18 * sss_scale;

	vec3 shadow_att = mix(vec3(att), pow(vec3(max(att, 1e-4)), vec3(0.75, 0.90, 0.97)), 0.36 * curvature * sss_scale);
	vec3 diff_contrib = (sss_diff * shadow_att + back_trans * att) * lcol / PI;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(diff_contrib, 6.0), 10.0);

	// 2. Dual-Lobe Energy-Conserving GGX Specular (natural satin skin, zero greasy blobs)
	if (ndl > 0.0) {
		float f0 = 0.025;
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float fresnel = f0 + (1.0 - f0) * (omv2 * omv2 * omv);

		float r1 = clamp(mix(0.46, 0.29, sebum), 0.27, 0.50);
		float a1 = r1 * r1;
		float spec1 = ggx_d(ndh, a1) * smith_g_vis(ndv, ndl, a1);

		float r2 = clamp(mix(0.68, 0.54, sebum), 0.52, 0.86);
		float a2 = r2 * r2;
		float spec2 = ggx_d(ndh, a2) * smith_g_vis(ndv, ndl, a2);

		float w1 = mix(0.15, 0.32, sebum);
		float w2 = 1.0 - w1;
		float spec_brdf = (w1 * spec1 + w2 * spec2) * fresnel;

		float cav_spec = mix(0.40, 1.0, cavity);
		vec3 spec_contrib = vec3(spec_brdf * ndl * cav_spec * dual_spec_scale * att) * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 4.0), 8.0);
	}

	// 3. Subtle Grazing Micro-Vellus Peach-Fuzz Rim Scatter
	float fuzz = safe_pow(clamp(1.0 - ndv, 0.0, 1.0), 4.5) * clamp(raw_ndl * 0.6 + 0.4, 0.0, 1.0);
	vec3 fuzz_contrib = vec3(0.98, 0.88, 0.80) * fuzz * peach_fuzz_strength * att * lcol / PI;
	SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(fuzz_contrib, 2.0), 8.0);
}
