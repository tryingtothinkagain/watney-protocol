shader_type spatial;
render_mode cull_back, depth_draw_opaque;

// Pure Gemini Neon Ultra v2 — Photorealistic Human Eye Shader (Godot 4.8 Forward+)
// Features:
//   1. Vertex-shader-free orthonormal corneal tangent frame (immune to Godot 4.8 skinned-mesh
//      vertex TANGENT/BINORMAL interpolation corruption that caused black cow-spot eyeballs!)
//   2. Corneal Snell Parallax Refraction over concave iris bowl + opposite-side corneal caustic
//   3. Sclera orbital-AO de-vignetting (natural warm ivory sclera, never dark charcoal gray)
//   4. Adaptive iris-stroma lift preserving jet-black pupils & crisp limbal rings
//   5. Zero-bleed orbital shadow penumbra lift + multi-scale wet corneal catchlights (NaN/Inf-proof)

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D sclera_normal_tex : hint_normal, filter_linear_mipmap;

uniform vec2 iris_center_a = vec2(0.7063, 0.2957);
uniform vec2 iris_center_b = vec2(0.2933, 0.7015);
uniform float iris_radius_uv = 0.114;
uniform float parallax_depth : hint_range(0.0, 0.06) = 0.024;
uniform float caustic_strength : hint_range(0.0, 1.2) = 0.55;
uniform float cornea_roughness : hint_range(0.01, 0.12) = 0.020;
uniform float sclera_roughness : hint_range(0.04, 0.28) = 0.095;
uniform float iris_brightness : hint_range(0.5, 1.8) = 1.24;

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

void build_eye_basis(vec3 N, out vec3 T_out, out vec3 B_out) {
	vec3 up_ref = (abs(N.y) < 0.95) ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
	T_out = safe_normalize(cross(up_ref, N), vec3(1.0, 0.0, 0.0));
	B_out = safe_normalize(cross(N, T_out), vec3(0.0, 1.0, 0.0));
}

void fragment() {
	vec2 d_a = UV - iris_center_a;
	vec2 d_b = UV - iris_center_b;
	float r_iris = min(length(d_a), length(d_b));
	float r_norm = r_iris / max(iris_radius_uv, 1e-4);
	float iris_mask = 1.0 - smoothstep(0.92, 1.06, r_norm);

	vec3 N_f = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V_f = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	vec3 T_f;
	vec3 B_f;
	build_eye_basis(N_f, T_f, B_f);

	vec3 view_ts = safe_normalize(vec3(dot(V_f, T_f), dot(V_f, B_f), max(dot(V_f, N_f), 0.18)), vec3(0.0, 0.0, 1.0));
	vec2 refract_xy = -view_ts.xy * (0.727 / max(view_ts.z, 0.35));
	float bowl_depth = max(0.0, 1.0 - r_norm * r_norm);
	vec2 sample_uv = clamp(UV + refract_xy * parallax_depth * bowl_depth * iris_mask, vec2(0.0), vec2(1.0));

	vec3 raw_alb = sanitize_hdr(texture(albedo_tex, sample_uv).rgb, 4.0);
	float raw_lum = dot(raw_alb, vec3(0.2126, 0.7152, 0.0722));

	// 1. Sclera de-vignetting: lift dark-gray baked orbital AO up to healthy warm ivory
	//    while preserving subtle capillary tint & soft natural limbal transition
	float scl_lum_safe = max(raw_lum, 0.02);
	float target_scl_lum = mix(0.60, 0.80, smoothstep(0.06, 0.65, raw_lum));
	vec3 sclera_col = raw_alb * (target_scl_lum / scl_lum_safe);
	float limbus_outer = smoothstep(0.96, 1.18, r_norm);
	sclera_col = mix(sclera_col * 0.78, sclera_col, limbus_outer);

	// 2. Adaptive iris-stroma lift: keeps pupil strictly jet-black while making dark-brown
	//    (Keiko/Kwame), ice-blue (Tessa), and hazel (Harlan) irises unmistakably readable indoors
	float pupil_clear = smoothstep(0.27, 0.39, r_norm) * smoothstep(0.0018, 0.0085, raw_lum);
	float bright_t = clamp((iris_brightness - 0.95) / 0.45, 0.0, 1.0);
	float iris_gain = mix(0.68, 0.84, bright_t);
	vec3 iris_lifted = vec3(
		safe_pow(raw_alb.r, 0.56),
		safe_pow(raw_alb.g, 0.56),
		safe_pow(raw_alb.b, 0.56)
	) * iris_gain;
	float il_lum = dot(iris_lifted, vec3(0.2126, 0.7152, 0.0722));
	iris_lifted = max(mix(vec3(il_lum), iris_lifted, 1.16), vec3(0.0));
	float limbus_ring = mix(1.0, 0.62, smoothstep(0.83, 0.98, r_norm));
	iris_lifted *= limbus_ring;
	vec3 iris_col = mix(raw_alb * 0.55, iris_lifted, pupil_clear);

	vec3 alb = mix(sclera_col, iris_col, iris_mask);

	vec3 n_sclera = texture(sclera_normal_tex, UV).xyz * 2.0 - 1.0;
	n_sclera.xy *= (1.0 - iris_mask) * 0.18;
	NORMAL_MAP = safe_normalize(n_sclera, vec3(0.0, 0.0, 1.0)) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	ALBEDO = sanitize_hdr(alb, 1.4);
	METALLIC = 0.0;
	ROUGHNESS = mix(0.30, 0.20, iris_mask);
	SPECULAR = mix(0.20, 0.28, iris_mask);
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

	// Zero-bleed orbital shadow penumbra lift: strictly 0.0 when att == 0.0 (zero outdoor sun
	// bleed into dark sealed hab rooms!), softly lifting partial brow-shadow penumbra indoors.
	float diff_att = (att > 1e-4) ? mix(att, safe_pow(att, 0.55), 0.62) : 0.0;
	float spec_att = (att > 1e-4) ? mix(att, safe_pow(att, 0.70), 0.40) : 0.0;

	float wrap_sclera = clamp((raw_ndl + 0.42) / 1.42, 0.0, 1.0);

	vec3 Tv;
	vec3 Bv;
	build_eye_basis(N, Tv, Bv);
	vec2 lt_raw = vec2(dot(L, Tv), -dot(L, Bv));
	float lt_len2 = dot(lt_raw, lt_raw);
	vec2 light_ts = (lt_len2 > 1e-10) ? (lt_raw * inversesqrt(lt_len2)) : vec2(0.0, 1.0);
	float caustic = clamp(dot(iris_dir, -light_ts) * 0.5 + 0.5, 0.0, 1.0);
	caustic = safe_pow(caustic, 1.6) * iris_mask * clamp(raw_ndl + 0.40, 0.0, 1.0);

	float iris_diff = clamp((raw_ndl + 0.36) / 1.36, 0.0, 1.0) * 0.90 + 0.14 + caustic * caustic_strength * 0.85;
	float diff = mix(wrap_sclera, iris_diff, iris_mask);
	vec3 diff_contrib = vec3(diff) * diff_att * lcol / PI;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(diff_contrib, 5.0), 8.0);

	// Lively wet corneal catchlights (crisp primary pinpoint + softer 2.5-4.0 m readable glint)
	if (ndl > 0.0 && spec_att > 1e-4) {
		float r = clamp(mix(sclera_roughness, cornea_roughness, iris_mask), 0.028, 0.5);
		float a = max(r * r, 0.0008);
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = min(a2 / max(PI * d_den * d_den, 1e-5), 44.0);
		float gv = ndl * sqrt(max(0.0, ndv * ndv * (1.0 - a2) + a2));
		float gl = ndv * sqrt(max(0.0, ndl * ndl * (1.0 - a2) + a2));
		float V_smith = min(0.5 / max(gv + gl, 1e-3), 10.0);

		float f0 = mix(0.032, 0.068, iris_mask);
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float F = f0 + (1.0 - f0) * (omv2 * omv2 * omv);

		float r_sec = mix(0.20, 0.105, iris_mask);
		float a_sec = r_sec * r_sec;
		float a2_sec = a_sec * a_sec;
		float d_sec = (ndh * ndh) * (a2_sec - 1.0) + 1.0;
		float D_sec = min(a2_sec / max(PI * d_sec * d_sec, 1e-5), 20.0);

		vec3 spec_contrib = vec3((D * V_smith * 1.55 + D_sec * 0.16) * F * ndl * spec_att) * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 2.6), 4.0);
	}
}
