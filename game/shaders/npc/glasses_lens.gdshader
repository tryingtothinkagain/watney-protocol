shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

// Pure Gemini Neon Ultra v2 — Polished Semi-Rimless Optical Lens Shader
// Crystal-clear straight-on (zero milky haze over hazel eyes!), realistic Fresnel + subtle
// emerald-teal anti-reflective (AR) sheen + whisper-subtle bare-glass lower bevel edge catchlight
// driven cleanly by vertex COLOR.r along the frameless lower perimeter!

uniform vec3 ar_tint : source_color = vec3(0.16, 0.72, 0.54);
uniform vec3 bevel_tint : source_color = vec3(0.84, 0.90, 0.92);
uniform float base_alpha : hint_range(0.0, 0.12) = 0.014;
uniform float fresnel_alpha : hint_range(0.0, 0.45) = 0.20;
uniform float ar_strength : hint_range(0.0, 1.0) = 0.36;
uniform float bottom_bevel_alpha : hint_range(0.0, 0.45) = 0.125;

varying float v_edge_bevel;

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
	v_edge_bevel = clamp(COLOR.r, 0.0, 1.0);
}

void fragment() {
	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
	float fres = safe_pow(clamp(1.0 - ndv, 0.0, 1.0), 3.8);

	// Whisper-subtle polished glass bevel along frameless bottom & lower-side lens rim
	float bevel = smoothstep(0.35, 1.0, v_edge_bevel);
	vec3 base_col = mix(vec3(0.06, 0.10, 0.10), ar_tint, fres * ar_strength);
	ALBEDO = sanitize_hdr(mix(base_col, bevel_tint, bevel * 0.72), 4.0);

	ROUGHNESS = mix(0.16, 0.08, bevel);
	METALLIC = 0.02;
	SPECULAR = mix(0.18, 0.48, bevel);
	CLEARCOAT = 0.0;
	ALPHA = clamp(base_alpha + fres * fresnel_alpha + bevel * bottom_bevel_alpha, 0.0, 0.36);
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
	float bevel = smoothstep(0.35, 1.0, v_edge_bevel);

	if (ndl > 0.0) {
		float a = 0.032 * 0.032;
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = min(a2 / max(PI * d_den * d_den, 1e-5), 40.0);
		float omv = clamp(1.0 - vdh, 0.0, 1.0);
		float omv2 = omv * omv;
		float F = 0.035 + 0.965 * (omv2 * omv2 * omv);
		vec3 tint = mix(vec3(1.0), ar_tint * 1.45, ar_strength * 0.65);
		vec3 spec_contrib = tint * D * F * 0.22 * ndl * att * lcol;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(spec_contrib, 3.0), 4.5);
	}

	// Whisper-subtle optical edge glint catching overhead/key lights along bare bottom glass rim
	if (bevel > 0.01) {
		float rc_base = clamp(dot(N, L) * 0.5 + 0.5, 0.0, 1.0);
		float rim_catch = (rc_base * rc_base) * bevel * 0.15;
		vec3 rim_contrib = bevel_tint * rim_catch * att * lcol / PI;
		SPECULAR_LIGHT = sanitize_hdr(SPECULAR_LIGHT + sanitize_hdr(rim_contrib, 2.0), 4.5);
	}
}
