shader_type spatial;
render_mode cull_back, depth_draw_never, blend_mix;

// Pure Gemini Neon — Soft Vertex-Alpha Feathered Scalp Shadow Under-Cap
// Sits 0.8 mm above cranial skin strictly inside the hairline boundary, fading smoothly to 0.0
// alpha well before the perimeter so bright skin NEVER peeks between crown hair cards while
// remaining 100% invisible at the forehead hairline!

uniform vec3 scalp_dark_color : source_color = vec3(0.045, 0.034, 0.026);
uniform vec3 scalp_silver_tint : source_color = vec3(0.115, 0.106, 0.098);
uniform float max_opacity : hint_range(0.0, 1.0) = 0.86;
uniform float micro_grain_strength : hint_range(0.0, 0.4) = 0.14;

varying vec4 v_vcol;
varying vec3 v_local_pos;

void vertex() {
	v_vcol = clamp(COLOR, vec4(0.0), vec4(1.0));
	v_local_pos = VERTEX;
}

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void fragment() {
	// Subtle high-frequency scalp root follicle micro-variation (prevents flat smooth CG shell!)
	vec2 safe_uv = clamp(UV, vec2(-16.0), vec2(16.0));
	float g = hash21(floor(safe_uv * 380.0));
	float silver_w = clamp(v_vcol.r, 0.0, 0.85);
	vec3 col = mix(scalp_dark_color, scalp_silver_tint, silver_w * 0.55);
	col *= (1.0 + (g - 0.5) * micro_grain_strength);
	// Slight crown depth darkening
	col *= mix(0.75, 1.0, v_vcol.g);

	ALBEDO = clamp(col, vec3(0.0), vec3(2.0));
	ALPHA = clamp(v_vcol.a * max_opacity, 0.0, 0.995);
	ROUGHNESS = 0.98;
	METALLIC = 0.0;
	SPECULAR = 0.0;
}
