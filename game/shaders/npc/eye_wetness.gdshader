shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

// Pure Gemini Neon Ultra v2 — Lacrimal Tear Meniscus & Pink Inner Caruncle Shader
// UV.x < 0.5: glossy clear lower-lid tear meniscus strip
// UV.x >= 0.5: moist pink medial inner caruncle
// NaN/Inf/firefly-hardened custom light() keeps tear glints crisp without HDR bloom blowups.

uniform vec3 caruncle_color : source_color = vec3(0.58, 0.25, 0.23);
uniform float meniscus_alpha : hint_range(0.0, 0.5) = 0.16;

varying float v_is_caruncle;

vec3 safe_normalize(vec3 v, vec3 fallback) {
	float len2 = dot(v, v);
	return (len2 > 1e-12) ? (v * inversesqrt(len2)) : fallback;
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
	v_is_caruncle = is_caruncle;

	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
	float omv = clamp(1.0 - ndv, 0.0, 1.0);
	float fres = omv * omv * omv;
	float edge_fade = sin(clamp(UV.y, 0.0, 1.0) * PI);

	ALBEDO = sanitize_hdr(mix(vec3(0.95, 0.92, 0.90), caruncle_color, is_caruncle), 2.0);
	ROUGHNESS = mix(0.08, 0.18, is_caruncle);
	METALLIC = 0.0;
	SPECULAR = 0.25;
	ALPHA = clamp(mix((meniscus_alpha + fres * 0.36) * edge_fade, 0.92, is_caruncle), 0.0, 0.96);
}

void light() {
	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	if (dot(N, V) < 0.0) {
		N = -N;
	}
	vec3 L = safe_normalize(LIGHT, N);
	vec3 H = safe_normalize(V + L, N);

	float ndl = clamp(dot(N, L), 0.0, 1.0);
	float ndh = clamp(dot(N, H), 0.0, 1.0);
	float vdh = clamp(dot(V, H), 0.0, 1.0);
	float att = clamp(ATTENUATION, 0.0, 1.0);
	vec3 lcol = sanitize_hdr(LIGHT_COLOR, 16.0);

	float diff_term = mix(0.20, 1.0, v_is_caruncle) * ndl;
	DIFFUSE_LIGHT = sanitize_hdr(DIFFUSE_LIGHT + sanitize_hdr(vec3(diff_term) * att * lcol / PI, 4.0), 6.0);

	if (ndl > 0.0) {
		float r = mix(0.065, 0.16, v_is_caruncle);
		float a = r * r;
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = min(a2 / max(PI * d_den * d_den, 1e-5), 28.0);
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float F = 0.025 + 0.975 * (omv2 * omv2 * omv);
		vec3 spec_contrib = vec3(D * F * 0.35 * ndl * att) * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 2.5), 4.0);
	}
}
