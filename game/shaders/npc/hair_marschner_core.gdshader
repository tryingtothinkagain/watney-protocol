shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

// Pure Gemini Neon — AAA Marschner Dual-Lobe Hair Shader (CORE PASS)
// Depth-tested with ALPHA_SCISSOR + ALPHA_ANTIALIASING_EDGE (ZERO ALPHA_HASH stipple dots!).
// Reads Cycles-baked 4K Real-Strand Atlas (Alpha, Strand ID, Root-Tip, Normal, Flow, Inter-Strand AO)
// + per-vertex COLOR_0 (R=Silver Salt-and-Pepper Weight, G=Mass Depth AO, B=Warmth Bias, A=Card Fade).

uniform sampler2D alpha_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D id_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D root_tip_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D flow_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D ao_tex : hint_default_white, filter_linear_mipmap_anisotropic;

uniform vec3 color_dark : source_color = vec3(0.094, 0.073, 0.056);
uniform vec3 color_mid : source_color = vec3(0.182, 0.144, 0.110);
uniform vec3 color_pewter : source_color = vec3(0.275, 0.252, 0.228);
uniform vec3 color_silver : source_color = vec3(0.485, 0.468, 0.442);

uniform float silver_scale : hint_range(0.0, 1.5) = 1.0;
uniform float alpha_scissor : hint_range(0.05, 0.85) = 0.25;
uniform float alpha_aa_edge : hint_range(0.0, 0.6) = 0.24;
uniform float normal_strength : hint_range(0.0, 2.0) = 0.78;
uniform float root_occlusion : hint_range(0.2, 1.0) = 0.68;
uniform float ao_strength : hint_range(0.0, 1.0) = 0.50;

uniform float shift_primary : hint_range(-0.6, 0.6) = -0.10;
uniform float shift_secondary : hint_range(-0.6, 0.6) = 0.16;
uniform float spec_power_primary : hint_range(16.0, 180.0) = 86.0;
uniform float spec_power_secondary : hint_range(6.0, 96.0) = 24.0;
uniform float spec_intensity_primary : hint_range(0.0, 0.6) = 0.095;
uniform float spec_intensity_secondary : hint_range(0.0, 0.8) = 0.155;
uniform float rim_scatter : hint_range(0.0, 0.4) = 0.055;
uniform float max_spec_clamp : hint_range(0.05, 1.0) = 0.24;
uniform float shadow_transmission : hint_range(0.0, 0.7) = 0.42;

varying vec3 v_tan_view;
varying vec3 v_bin_view;
varying vec4 v_vcol;
varying float v_silver_mask;
varying float v_total_ao;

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

void vertex() {
	v_tan_view = safe_normalize(MODELVIEW_NORMAL_MATRIX * TANGENT, vec3(1.0, 0.0, 0.0));
	v_bin_view = safe_normalize(MODELVIEW_NORMAL_MATRIX * BINORMAL, vec3(0.0, 1.0, 0.0));
	v_vcol = clamp(COLOR, vec4(0.0), vec4(1.0));
}

float marschner_lobe(vec3 T, vec3 H, float exponent) {
	float tdoth = clamp(dot(T, H), -1.0, 1.0);
	float sin_th = sqrt(max(0.0, 1.0 - tdoth * tdoth));
	float dir_att = smoothstep(-0.95, 0.05, tdoth);
	return dir_att * safe_pow(sin_th, max(exponent, 1.0));
}

void fragment() {
	float cov = clamp(texture(alpha_tex, UV).r, 0.0, 1.0);
	float sid = clamp(texture(id_tex, UV).r, 0.0, 1.0);
	float rt = clamp(texture(root_tip_tex, UV).r, 0.0, 1.0);
	float strand_ao_raw = clamp(texture(ao_tex, UV).r, 0.0, 1.0);

	// Continuous per-strand salt-and-pepper thresholding:
	// Individual 3D fibers become silver/pewter while adjacent fibers remain rich espresso brown!
	float silver_w = clamp(v_vcol.r * silver_scale, 0.0, 0.85);
	float silver_mask = smoothstep(1.0 - silver_w - 0.030, 1.0 - silver_w + 0.030, sid);
	float pewter_w = silver_w * 0.30;
	float pewter_mask = smoothstep(1.0 - silver_w - pewter_w - 0.042, 1.0 - silver_w - pewter_w + 0.042, sid) * (1.0 - silver_mask);

	// Organic melanin variation across dark espresso-brown strands
	float mel_var = fract(sid * 7.371 + 0.19);
	float warm_bias = clamp((v_vcol.b - 0.5) * 0.35 + mel_var * 0.78, 0.0, 1.0);
	vec3 brown_col = mix(color_dark, color_mid, warm_bias);
	// Slight natural warm sun-tip brightening on non-silver hair
	brown_col *= mix(0.92, 1.12, smoothstep(0.35, 0.95, rt));

	vec3 hair_col = mix(brown_col, color_pewter * mix(0.88, 1.10, mel_var), pewter_mask);
	hair_col = mix(hair_col, color_silver * mix(0.90, 1.08, mel_var), silver_mask);

	// Physical root occlusion + Cycles inter-strand AO + scalp mass depth AO (calibrated so espresso NEVER crushes to coal black!)
	float root_ao = mix(root_occlusion, 1.0, smoothstep(0.0, 0.48, rt));
	float cyl_ao = mix(1.0, strand_ao_raw, ao_strength);
	float mass_ao = mix(0.68, 1.0, v_vcol.g);
	float total_ao = clamp(root_ao * cyl_ao * mass_ao, 0.38, 1.0);

	v_silver_mask = silver_mask;
	v_total_ao = total_ao;

	ALBEDO = sanitize_hdr(hair_col * mix(0.80, 1.0, total_ao), 4.0);
	ALPHA = clamp(cov * v_vcol.a, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = alpha_scissor;
	ALPHA_ANTIALIASING_EDGE = alpha_aa_edge;

	vec3 n_map = texture(normal_tex, UV).xyz * 2.0 - 1.0;
	n_map.xy *= normal_strength;
	NORMAL_MAP = safe_normalize(n_map, vec3(0.0, 0.0, 1.0)) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	// Strict Indoor Blue-Sky IBL Clamp: matte IBL base so bright sky/studio env NEVER turns hair silver/blue!
	ROUGHNESS = 0.88;
	METALLIC = 0.0;
	SPECULAR = 0.035;
	AO = total_ao;
	AO_LIGHT_AFFECT = 0.55;
}

void light() {
	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	vec3 L = safe_normalize(LIGHT, N);
	vec3 H = safe_normalize(V + L, N);
	float att = clamp(ATTENUATION, 0.0, 1.0);
	vec3 lcol = sanitize_hdr(LIGHT_COLOR, 16.0);

	// Reconstruct true 3D curved Bezier strand tangent from Cycles flow map (NaN-proof if fl == 0!)
	vec3 Tv = safe_normalize(v_tan_view, vec3(1.0, 0.0, 0.0));
	vec3 Bv = safe_normalize(v_bin_view, vec3(0.0, 1.0, 0.0));
	vec3 fl = texture(flow_tex, UV).xyz * 2.0 - 1.0;
	vec3 strand_T = safe_normalize(Tv * fl.x - Bv * fl.y + N * fl.z * 0.30, Tv);

	float sid = clamp(texture(id_tex, UV).r, 0.0, 1.0);
	float shift_jitter = (sid - 0.5) * 0.24;

	vec3 T_R = safe_normalize(strand_T + N * (shift_primary + shift_jitter), strand_T);
	vec3 T_TRT = safe_normalize(strand_T + N * (shift_secondary + shift_jitter * 1.25), strand_T);

	// Wrapped cylindrical multi-scattering diffuse (warm natural readability in BOTH Earth Bay & Studio!)
	float raw_ndl = clamp(dot(N, L), -1.0, 1.0);
	float wrap_diff = clamp((raw_ndl + 0.52) / 1.52, 0.0, 1.0) * 0.95;
	wrap_diff = mix(wrap_diff, wrap_diff * wrap_diff, 0.18);

	// Gentle backlit translucency on silhouette tips (strictly clamped against studio rim blowout!)
	float ndv = clamp(dot(N, V), 0.0, 1.0);
	float back_rim = safe_pow(clamp(dot(-V, L), 0.0, 1.0), 3.4) * safe_pow(clamp(1.0 - ndv, 0.0, 1.0), 2.2);
	vec3 rim_col = mix(ALBEDO * 1.65 + vec3(0.04, 0.025, 0.015), vec3(0.45, 0.43, 0.40), v_silver_mask);
	float ao_lit = mix(0.64, 1.0, v_total_ao);

	// Dual-Scattering Hair Shadow Transmission: real hair multi-scatters light through overlapping locks
	// instead of crushing into pitch-black binary shadow under overhead indoor fixtures!
	float diff_atten = mix(shadow_transmission * (0.55 + 0.45 * v_total_ao), 1.0, att);
	float spec_atten = mix(shadow_transmission * 0.40, 1.0, att);

	vec3 diff_contrib = (vec3(wrap_diff) + rim_col * (back_rim * rim_scatter)) * ao_lit * diff_atten * lcol / PI;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(diff_contrib, 6.0), 8.0);

	// Marschner Dual Shifted Specular Lobes (R crisp cuticle + TRT warm pigment-tinted transmission)
	// View-angle & front-lit guard prevents top-crown Rim light from turning dark brown hair metallic grey!
	float lit_mask = smoothstep(-0.08, 0.42, raw_ndl);
	float studio_crown_guard = mix(0.52, 1.0, safe_pow(ndv, 0.45));

	float s_R = marschner_lobe(T_R, H, spec_power_primary) * spec_intensity_primary * mix(0.85, 1.15, v_silver_mask);
	float s_TRT = marschner_lobe(T_TRT, H, spec_power_secondary) * spec_intensity_secondary;

	vec3 tint_R = vec3(0.95, 0.92, 0.88);
	vec3 tint_TRT = mix(ALBEDO * 2.1 + vec3(0.035, 0.022, 0.012), vec3(0.55, 0.53, 0.50), v_silver_mask);

	vec3 spec_total = (tint_R * s_R + tint_TRT * s_TRT) * lit_mask * studio_crown_guard * ao_lit;
	spec_total = sanitize_hdr(spec_total, max_spec_clamp);
	vec3 spec_contrib = spec_total * spec_atten * lcol / PI;
	SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 3.0), 5.0);
}
