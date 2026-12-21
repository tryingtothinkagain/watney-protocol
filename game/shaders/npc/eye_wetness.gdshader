shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

// Pure Gemini Neon Ultra v2 — Lacrimal Tear Meniscus & Pink Inner Caruncle Shader
// UV.x < 0.5: glossy clear lower-lid tear meniscus strip
// UV.x >= 0.5: moist pink medial inner caruncle
// NaN/Inf/firefly-hardened with zero-bleed orbital shadow penumbra lift.

uniform vec3 caruncle_color : source_color = vec3(0.58, 0.25, 0.23);
uniform float meniscus_alpha : hint_range(0.0, 0.5) = 0.16;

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

void fragment() {
	float is_caruncle = step(0.5, UV.x);

	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
	float omv = clamp(1.0 - ndv, 0.0, 1.0);
	float fres = omv * omv * omv;
	float edge_fade = sin(clamp(UV.y, 0.0, 1.0) * PI);

	ALBEDO = sanitize_hdr(mix(vec3(0.96, 0.94, 0.92), caruncle_color, is_caruncle), 2.0);
	ROUGHNESS = mix(0.08, 0.18, is_caruncle);
	METALLIC = 0.0;
	SPECULAR = 0.25;
	ALPHA = clamp(mix((meniscus_alpha + fres * 0.28) * edge_fade, 0.88, is_caruncle), 0.0, 0.90);
}

void light() {
	float is_caruncle = step(0.5, UV.x);
	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	if (dot(N, V) < 0.0) {
		N = -N;
	}
	vec3 L = safe_normalize(LIGHT, N);
	vec3 H = safe_normalize(V + L, N);

	float raw_ndl = clamp(dot(N, L), -1.0, 1.0);
	float ndl = clamp(raw_ndl, 0.0, 1.0);
	float ndh = clamp(dot(N, H), 0.0, 1.0);
	float vdh = clamp(dot(V, H), 0.0, 1.0);
	float att = clamp(ATTENUATION, 0.0, 1.0);
	vec3 lcol = sanitize_hdr(LIGHT_COLOR, 16.0);

	// Zero-bleed penumbra lift matching eye_realistic.gdshader (strictly 0.0 when att == 0.0)
	float diff_att = (att > 1e-4) ? mix(att, safe_pow(att, 0.60), 0.55) : 0.0;
	float wrap_ndl = clamp((raw_ndl + 0.42) / 1.42, 0.0, 1.0);
	float diff_term = mix(0.30, 1.0, is_caruncle) * wrap_ndl;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(vec3(diff_term) * diff_att * lcol / PI, 4.0), 6.0);

	if (ndl > 0.0 && att > 1e-4) {
		float spec_att = mix(att, safe_pow(att, 0.72), 0.35);
		float r = mix(0.075, 0.16, is_caruncle);
		float a = r * r;
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = min(a2 / max(PI * d_den * d_den, 1e-5), 26.0);
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float F = 0.025 + 0.975 * (omv2 * omv2 * omv);
		vec3 spec_contrib = vec3(D * F * 0.28 * ndl * spec_att) * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 2.2), 3.5);
	}
}
