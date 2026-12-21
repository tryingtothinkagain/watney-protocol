shader_type spatial;
render_mode cull_back, depth_draw_opaque;

// Pure Gemini Neon Ultra v2 — Photorealistic Human Eye Shader (Godot 4.8 Forward+)
// Features:
//   1. Corneal Snell Parallax Refraction over concave iris bowl (true 3D anterior chamber depth)
//   2. Opposite-side corneal caustic iris brightening
//   3. Indoor blue-sky IBL suppression (keeps iris rich indoors!)
//   4. Razor-sharp dual-lobe wet corneal catchlights (NaN/Inf/firefly-hardened)

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D sclera_normal_tex : hint_normal, filter_linear_mipmap_anisotropic;

uniform vec2 iris_center_a = vec2(0.7063, 0.2957);
uniform vec2 iris_center_b = vec2(0.2933, 0.7015);
uniform float iris_radius_uv = 0.114;
uniform float parallax_depth : hint_range(0.0, 0.06) = 0.024;
uniform float caustic_strength : hint_range(0.0, 1.2) = 0.55;
uniform float cornea_roughness : hint_range(0.01, 0.12) = 0.020;
uniform float sclera_roughness : hint_range(0.04, 0.28) = 0.095;
uniform float iris_brightness : hint_range(0.5, 1.8) = 1.24;

varying vec3 v_tan_v;
varying vec3 v_bin_v;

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
	v_tan_v = safe_normalize(MODELVIEW_NORMAL_MATRIX * TANGENT, vec3(1.0, 0.0, 0.0));
	v_bin_v = safe_normalize(MODELVIEW_NORMAL_MATRIX * BINORMAL, vec3(0.0, 1.0, 0.0));
}

void fragment() {
	vec2 d_a = UV - iris_center_a;
	vec2 d_b = UV - iris_center_b;
	float r_iris = min(length(d_a), length(d_b));
	float r_norm = r_iris / max(iris_radius_uv, 1e-4);
	float iris_mask = 1.0 - smoothstep(0.92, 1.06, r_norm);

	vec3 N_f = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V_f = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	vec3 T_f = safe_normalize(TANGENT, vec3(1.0, 0.0, 0.0));
	vec3 B_f = safe_normalize(BINORMAL, vec3(0.0, 1.0, 0.0));

	vec3 view_ts = safe_normalize(vec3(dot(V_f, T_f), dot(V_f, B_f), max(dot(V_f, N_f), 0.18)), vec3(0.0, 0.0, 1.0));
	vec2 refract_xy = -view_ts.xy * (0.727 / max(view_ts.z, 0.35));
	float bowl_depth = max(0.0, 1.0 - r_norm * r_norm);
	vec2 sample_uv = clamp(UV + refract_xy * parallax_depth * bowl_depth * iris_mask, vec2(0.0), vec2(1.0));

	vec3 alb = texture(albedo_tex, sample_uv).rgb;
	alb = mix(alb, alb * iris_brightness, iris_mask);

	vec3 n_sclera = texture(sclera_normal_tex, UV).xyz * 2.0 - 1.0;
	n_sclera.xy *= (1.0 - iris_mask) * 0.22;
	NORMAL_MAP = safe_normalize(n_sclera, vec3(0.0, 0.0, 1.0)) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	ALBEDO = sanitize_hdr(alb, 4.0);
	METALLIC = 0.0;
	// Suppress blue outdoor-sky IBL wash indoors; crisp wet catchlights come from light()!
	ROUGHNESS = mix(0.34, 0.24, iris_mask);
	SPECULAR = mix(0.12, 0.16, iris_mask);
	CLEARCOAT = 0.0;
}

void light() {
	vec2 d_a = UV - iris_center_a;
	vec2 d_b = UV - iris_center_b;
	float r_a = length(d_a);
	float r_b = length(d_b);
	vec2 d_iris = (r_a < r_b) ? d_a : d_b;
	float r_iris = min(r_a, r_b);
	float r_norm = r_iris / max(iris_radius_uv, 1e-4);
	float iris_mask = 1.0 - smoothstep(0.92, 1.06, r_norm);
	vec2 iris_dir = (r_iris > 1e-4) ? (d_iris / r_iris) : vec2(0.0);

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

	float wrap_sclera = clamp((raw_ndl + 0.22) / 1.22, 0.0, 1.0);

	vec3 Tv = safe_normalize(v_tan_v, vec3(1.0, 0.0, 0.0));
	vec3 Bv = safe_normalize(v_bin_v, vec3(0.0, 1.0, 0.0));
	vec2 lt_raw = vec2(dot(L, Tv), -dot(L, Bv));
	float lt_len2 = dot(lt_raw, lt_raw);
	vec2 light_ts = (lt_len2 > 1e-10) ? (lt_raw * inversesqrt(lt_len2)) : vec2(0.0, 1.0);
	float caustic = clamp(dot(iris_dir, -light_ts) * 0.5 + 0.5, 0.0, 1.0);
	caustic = safe_pow(caustic, 1.8) * iris_mask * clamp(raw_ndl + 0.35, 0.0, 1.0);

	float diff = mix(wrap_sclera, clamp(ndl * 0.85 + 0.15, 0.0, 1.0) + caustic * caustic_strength, iris_mask);
	vec3 diff_contrib = vec3(diff) * att * lcol / PI;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(diff_contrib, 6.0), 10.0);

	if (ndl > 0.0) {
		float r = clamp(mix(sclera_roughness, cornea_roughness, iris_mask), 0.025, 0.5);
		float a = max(r * r, 0.0006);
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = min(a2 / max(PI * d_den * d_den, 1e-5), 48.0);
		float gv = ndl * sqrt(max(0.0, ndv * ndv * (1.0 - a2) + a2));
		float gl = ndv * sqrt(max(0.0, ndl * ndl * (1.0 - a2) + a2));
		float V_smith = min(0.5 / max(gv + gl, 1e-3), 12.0);
		float f0 = mix(0.025, 0.055, iris_mask);
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float F = f0 + (1.0 - f0) * (omv2 * omv2 * omv);

		float r_sec = mix(0.18, 0.070, iris_mask);
		float a_sec = r_sec * r_sec;
		float a2_sec = a_sec * a_sec;
		float d_sec = (ndh * ndh) * (a2_sec - 1.0) + 1.0;
		float D_sec = min(a2_sec / max(PI * d_sec * d_sec, 1e-5), 24.0);
		vec3 spec_contrib = vec3((D * V_smith * 1.75 + D_sec * 0.09) * F * ndl * att) * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 3.0), 5.0);
	}
}
