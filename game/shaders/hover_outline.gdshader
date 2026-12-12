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

void fragment() {
	float ndotv = clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0);
	float fresnel = 1.0 - ndotv;
	float rim = smoothstep(rim_start, rim_end, fresnel);
	rim = pow(rim, rim_power);
	ALBEDO = rim_color;
	ALPHA = rim * rim_strength;
}
