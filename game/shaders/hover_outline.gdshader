shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, blend_mix;
// Subtle grazing-angle Fresnel rim-only hover indicator for clickable objects & NPCs.
// Front-facing surfaces remain 100% untouched (ALPHA = 0.0); only the silhouette rim
// receives a dim pale-cyan glow so interactive targets stay crisp in both bright Earth
// training bays and moody Mars hab interiors without washing out the figure.

uniform vec3 rim_color : source_color = vec3(0.68, 0.89, 1.0);
uniform float rim_start : hint_range(0.0, 0.95) = 0.54;
uniform float rim_end : hint_range(0.05, 1.0) = 0.94;
uniform float rim_power : hint_range(0.5, 5.0) = 1.9;
uniform float rim_strength : hint_range(0.0, 1.0) = 0.34;

vec3 safe_normalize(vec3 v, vec3 fallback) {
	float len2 = dot(v, v);
	return (len2 > 1e-12) ? (v * inversesqrt(len2)) : fallback;
}

void fragment() {
	vec3 N = safe_normalize(NORMAL, vec3(0.0, 0.0, 1.0));
	vec3 V = safe_normalize(VIEW, vec3(0.0, 0.0, 1.0));
	float ndotv = clamp(abs(dot(N, V)), 0.0, 1.0);
	float fresnel = clamp(1.0 - ndotv, 0.0, 1.0);
	float rim = smoothstep(rim_start, max(rim_end, rim_start + 1e-4), fresnel);
	rim = (rim > 1e-6) ? pow(rim, max(rim_power, 0.1)) : 0.0;
	ALBEDO = clamp(rim_color, vec3(0.0), vec3(2.0));
	ALPHA = clamp(rim * rim_strength, 0.0, 1.0);
}
