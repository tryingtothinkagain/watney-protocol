shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

// Pure Gemini Neon Ultra v2 — Lacrimal Tear Meniscus & Pink Inner Caruncle Shader
// UV.x < 0.5: glossy clear lower-lid tear meniscus strip
// UV.x >= 0.5: moist pink medial inner caruncle

uniform vec3 caruncle_color : source_color = vec3(0.58, 0.25, 0.23);
uniform float meniscus_alpha : hint_range(0.0, 0.5) = 0.16;

void fragment() {
	float is_caruncle = step(0.5, UV.x);
	float ndv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 3.0);
	float edge_fade = sin(clamp(UV.y, 0.0, 1.0) * PI);

	ALBEDO = mix(vec3(0.95, 0.92, 0.90), caruncle_color, is_caruncle);
	ROUGHNESS = mix(0.025, 0.14, is_caruncle);
	METALLIC = 0.0;
	SPECULAR = 0.35;
	ALPHA = mix((meniscus_alpha + fres * 0.36) * edge_fade, 0.92, is_caruncle);
}
