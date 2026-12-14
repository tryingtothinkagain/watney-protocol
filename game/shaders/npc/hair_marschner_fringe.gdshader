shader_type spatial;
render_mode cull_disabled, depth_draw_never, blend_mix;

// Pure Gemini Neon — AAA Marschner Dual-Lobe Hair Shader (FRINGE / VELLUS / BROWS / LASHES PASS)
// Smooth alpha-blended pass with IDENTICAL Marschner lighting to Core Pass so soft baby-hair
// forehead hairlines, silhouette flyaways, 3D feathered eyebrows, and curved eyelashes melt
// seamlessly into skin with ZERO sawtooth alpha-scissor artifacts!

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
uniform float opacity_scale : hint_range(0.0, 2.0) = 1.0;
uniform float alpha_gamma : hint_range(0.4, 2.2) = 0.90;
uniform float normal_strength : hint_range(0.0, 2.0) = 0.72;
uniform float root_occlusion : hint_range(0.2, 1.0) = 0.72;
uniform float ao_strength : hint_range(0.0, 1.0) = 0.44;

uniform float shift_primary : hint_range(-0.6, 0.6) = -0.10;
uniform float shift_secondary : hint_range(-0.6, 0.6) = 0.16;
uniform float spec_power_primary : hint_range(16.0, 180.0) = 84.0;
uniform float spec_power_secondary : hint_range(6.0, 96.0) = 24.0;
uniform float spec_intensity_primary : hint_range(0.0, 0.6) = 0.085;
uniform float spec_intensity_secondary : hint_range(0.0, 0.8) = 0.140;
uniform float rim_scatter : hint_range(0.0, 0.4) = 0.060;
uniform float max_spec_clamp : hint_range(0.05, 1.0) = 0.24;
uniform float shadow_transmission : hint_range(0.0, 0.7) = 0.42;

varying vec3 v_tan_view;
varying vec3 v_bin_view;
varying vec4 v_vcol;
varying float v_silver_mask;
varying float v_total_ao;

void vertex() {
	v_tan_view = normalize(MODELVIEW_NORMAL_MATRIX * TANGENT);
	v_bin_view = normalize(MODELVIEW_NORMAL_MATRIX * BINORMAL);
	v_vcol = COLOR;
}

float marschner_lobe(vec3 T, vec3 H, float exponent) {
	float tdoth = clamp(dot(T, H), -1.0, 1.0);
	float sin_th = sqrt(max(0.0, 1.0 - tdoth * tdoth));
	float dir_att = smoothstep(-0.95, 0.05, tdoth);
	return dir_att * pow(sin_th, exponent);
}

void fragment() {
	float cov = texture(alpha_tex, UV).r;
	float sid = texture(id_tex, UV).r;
	float rt = texture(root_tip_tex, UV).r;
	float strand_ao_raw = texture(ao_tex, UV).r;

	float silver_w = clamp(v_vcol.r * silver_scale, 0.0, 0.85);
	float silver_mask = smoothstep(1.0 - silver_w - 0.030, 1.0 - silver_w + 0.030, sid);
	float pewter_w = silver_w * 0.30;
	float pewter_mask = smoothstep(1.0 - silver_w - pewter_w - 0.042, 1.0 - silver_w - pewter_w + 0.042, sid) * (1.0 - silver_mask);

	float mel_var = fract(sid * 7.371 + 0.19);
	float warm_bias = clamp((v_vcol.b - 0.5) * 0.35 + mel_var * 0.78, 0.0, 1.0);
	vec3 brown_col = mix(color_dark, color_mid, warm_bias);
	brown_col *= mix(0.92, 1.12, smoothstep(0.35, 0.95, rt));

	vec3 hair_col = mix(brown_col, color_pewter * mix(0.88, 1.10, mel_var), pewter_mask);
	hair_col = mix(hair_col, color_silver * mix(0.90, 1.08, mel_var), silver_mask);

	float root_ao = mix(root_occlusion, 1.0, smoothstep(0.0, 0.48, rt));
	float cyl_ao = mix(1.0, strand_ao_raw, ao_strength);
	float mass_ao = mix(0.72, 1.0, v_vcol.g);
	float total_ao = clamp(root_ao * cyl_ao * mass_ao, 0.42, 1.0);

	v_silver_mask = silver_mask;
	v_total_ao = total_ao;

	ALBEDO = hair_col * mix(0.82, 1.0, total_ao);
	float soft_a = pow(clamp(cov, 0.0, 1.0), alpha_gamma) * v_vcol.a * opacity_scale;
	ALPHA = clamp(soft_a, 0.0, 0.96);

	vec3 n_map = texture(normal_tex, UV).xyz * 2.0 - 1.0;
	n_map.xy *= normal_strength;
	NORMAL_MAP = normalize(n_map) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	ROUGHNESS = 0.88;
	METALLIC = 0.0;
	SPECULAR = 0.035;
	AO = total_ao;
	AO_LIGHT_AFFECT = 0.50;
}

void light() {
	vec3 N = normalize(NORMAL);
	vec3 V = normalize(VIEW);
	vec3 L = normalize(LIGHT);
	vec3 H = normalize(V + L);

	vec3 fl = texture(flow_tex, UV).xyz * 2.0 - 1.0;
	vec3 strand_T = normalize(v_tan_view * fl.x - v_bin_view * fl.y + N * fl.z * 0.30);

	float sid = texture(id_tex, UV).r;
	float shift_jitter = (sid - 0.5) * 0.24;

	vec3 T_R = normalize(strand_T + N * (shift_primary + shift_jitter));
	vec3 T_TRT = normalize(strand_T + N * (shift_secondary + shift_jitter * 1.25));

	float raw_ndl = dot(N, L);
	float wrap_diff = clamp((raw_ndl + 0.52) / 1.52, 0.0, 1.0) * 0.95;
	wrap_diff = mix(wrap_diff, wrap_diff * wrap_diff, 0.18);

	float ndv = clamp(dot(N, V), 0.0, 1.0);
	float back_rim = pow(clamp(dot(-V, L), 0.0, 1.0), 3.2) * pow(1.0 - ndv, 2.0);
	vec3 rim_col = mix(ALBEDO * 1.65 + vec3(0.04, 0.025, 0.015), vec3(0.45, 0.43, 0.40), v_silver_mask);
	float ao_lit = mix(0.66, 1.0, v_total_ao);

	float diff_atten = mix(shadow_transmission * (0.55 + 0.45 * v_total_ao), 1.0, ATTENUATION);
	float spec_atten = mix(shadow_transmission * 0.40, 1.0, ATTENUATION);

	DIFFUSE_LIGHT += (vec3(wrap_diff) + rim_col * (back_rim * rim_scatter)) * ao_lit * diff_atten * LIGHT_COLOR / PI;

	float lit_mask = smoothstep(-0.08, 0.42, raw_ndl);
	float studio_crown_guard = mix(0.52, 1.0, pow(ndv, 0.45));

	float s_R = marschner_lobe(T_R, H, spec_power_primary) * spec_intensity_primary * mix(0.85, 1.15, v_silver_mask);
	float s_TRT = marschner_lobe(T_TRT, H, spec_power_secondary) * spec_intensity_secondary;

	vec3 tint_R = vec3(0.95, 0.92, 0.88);
	vec3 tint_TRT = mix(ALBEDO * 2.1 + vec3(0.035, 0.022, 0.012), vec3(0.55, 0.53, 0.50), v_silver_mask);

	vec3 spec_total = (tint_R * s_R + tint_TRT * s_TRT) * lit_mask * studio_crown_guard * ao_lit;
	spec_total = min(spec_total, vec3(max_spec_clamp));
	SPECULAR_LIGHT += spec_total * spec_atten * LIGHT_COLOR / PI;
}
