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

void vertex() {
	v_edge_bevel = COLOR.r;
}

void fragment() {
	vec3 N = normalize(NORMAL);
	vec3 V = normalize(VIEW);
	float ndv = abs(dot(N, V));
	float fres = pow(1.0 - ndv, 3.8);

	// Whisper-subtle polished glass bevel along frameless bottom & lower-side lens rim
	float bevel = smoothstep(0.35, 1.0, v_edge_bevel);
	vec3 base_col = mix(vec3(0.06, 0.10, 0.10), ar_tint, fres * ar_strength);
	ALBEDO = mix(base_col, bevel_tint, bevel * 0.72);

	ROUGHNESS = mix(0.16, 0.08, bevel);
	METALLIC = 0.02;
	SPECULAR = mix(0.18, 0.48, bevel);
	CLEARCOAT = 0.0;
	ALPHA = clamp(base_alpha + fres * fresnel_alpha + bevel * bottom_bevel_alpha, 0.0, 0.36);
}

void light() {
	vec3 N = normalize(NORMAL);
	if (dot(N, VIEW) < 0.0) {
		N = -N;
	}
	vec3 V = normalize(VIEW);
	vec3 L = normalize(LIGHT);
	vec3 H = normalize(V + L);

	float ndl = max(dot(N, L), 0.0);
	float ndh = max(dot(N, H), 0.0);
	float vdh = max(dot(V, H), 0.0);
	float bevel = smoothstep(0.35, 1.0, v_edge_bevel);

	if (ndl > 0.0) {
		float a = 0.024 * 0.024;
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = a2 / (PI * d_den * d_den + 1e-6);
		float F = 0.035 + 0.965 * pow(1.0 - vdh, 5.0);
		vec3 tint = mix(vec3(1.0), ar_tint * 1.45, ar_strength * 0.65);
		SPECULAR_LIGHT += tint * D * F * 0.22 * ndl * ATTENUATION * LIGHT_COLOR;
	}

	// Whisper-subtle optical edge glint catching overhead/key lights along bare bottom glass rim
	if (bevel > 0.01) {
		float rim_catch = pow(max(dot(N, L) * 0.5 + 0.5, 0.0), 2.0) * bevel * 0.15;
		SPECULAR_LIGHT += bevel_tint * rim_catch * ATTENUATION * LIGHT_COLOR / PI;
	}
}
