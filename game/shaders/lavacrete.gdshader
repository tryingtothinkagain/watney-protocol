shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec3 base_color : source_color = vec3(0.58, 0.41, 0.31);
uniform vec3 dust_color : source_color = vec3(0.45, 0.30, 0.22);
uniform vec3 groove_color : source_color = vec3(0.32, 0.21, 0.16);
uniform float layer_height : hint_range(0.02, 0.12) = 0.045;
uniform float bead_depth : hint_range(0.0, 1.2) = 0.58;
uniform float grain_strength : hint_range(0.0, 0.5) = 0.14;
uniform float roughness_base : hint_range(0.4, 1.0) = 0.88;

varying vec3 v_world_pos;
varying vec3 v_world_normal;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float vnoise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
	float nx00 = mix(n000, n100, f.x);
	float nx10 = mix(n010, n110, f.x);
	float nx01 = mix(n001, n101, f.x);
	float nx11 = mix(n011, n111, f.x);
	return mix(mix(nx00, nx10, f.y), mix(nx01, nx11, f.y), f.z);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_world_normal);
	float wall_mask = 1.0 - smoothstep(0.60, 0.90, abs(wn.y));

	// Distance fade prevents high-frequency moire when viewing the hab from far away
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float detail_fade = 1.0 - smoothstep(14.0, 32.0, cam_dist);

	// Subtle organic gantry-nozzle wobble along horizontal print path
	float along = v_world_pos.x + v_world_pos.z * 1.13;
	float wobble = (vnoise2(vec2(along * 0.75, v_world_pos.y * 2.2)) - 0.5) * 0.14;
	float layer_coord = v_world_pos.y / layer_height + wobble;
	float phase = fract(layer_coord);
	float layer_id = floor(layer_coord);

	// Rounded contour-crafted bead cross-section (0 at crease, 1 at crest)
	float bead = sin(phase * PI);
	float bead_slope = cos(phase * PI) * bead_depth * detail_fade;
	float groove = smoothstep(0.0, 0.18, phase) * smoothstep(1.0, 0.82, phase);

	// Subtle per-course mineral mix variation + broad Martian dust mottling
	float course_var = (hash21(vec2(layer_id, 17.3)) - 0.5) * 0.07;
	float macro = vnoise3(v_world_pos * 0.45);
	float fine = vnoise3(v_world_pos * 14.0);
	float micro = vnoise3(v_world_pos * 42.0);

	// Subtle floor-base contact darkening near both living (0.19) and basement (-2.68) decks
	float d_living = abs(v_world_pos.y - 0.19);
	float d_base = abs(v_world_pos.y + 2.68);
	float floor_band = 1.0 - smoothstep(0.0, 0.32, min(d_living, d_base));

	vec3 col = mix(dust_color, base_color, 0.45 + macro * 0.55);
	col += vec3(course_var * 0.85, course_var * 0.65, course_var * 0.5);
	// Mineral aggregate speckle
	col *= 1.0 + (fine - 0.5) * 0.12 + (micro - 0.5) * 0.09 * detail_fade;
	// Crease darkening between printed courses + subtle crest highlight
	col = mix(groove_color, col * (0.97 + 0.06 * bead), mix(1.0, groove, wall_mask * detail_fade));
	// Base dust/AO band near decks
	col *= mix(1.0, 0.84, floor_band * wall_mask);

	// World-space normal perturbation (UV-free, seamless across CSG boxes, coves, and bullnoses)
	vec3 up_proj = vec3(0.0, 1.0, 0.0) - wn * wn.y;
	float up_len = length(up_proj);
	vec3 up_tan = up_len > 0.001 ? (up_proj / up_len) : vec3(0.0, 1.0, 0.0);

	// Cheap horizontal + vertical grain perturbation
	vec3 g_off = vec3(
		vnoise3(v_world_pos * 18.0 + vec3(5.2, 0.0, 0.0)) - 0.5,
		vnoise3(v_world_pos * 18.0 + vec3(0.0, 7.1, 0.0)) - 0.5,
		vnoise3(v_world_pos * 18.0 + vec3(0.0, 0.0, 9.4)) - 0.5
	) * grain_strength * detail_fade;

	vec3 perturbed_wn = normalize(wn - up_tan * bead_slope * wall_mask + g_off);
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	ALBEDO = col;
	ROUGHNESS = clamp(roughness_base + (1.0 - groove) * 0.09 * wall_mask + (fine - 0.5) * 0.08, 0.55, 0.98);
	METALLIC = 0.0;
	SPECULAR = 0.22;
}
