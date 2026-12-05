shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec3 base_color : source_color = vec3(0.58, 0.41, 0.31);
uniform vec3 dust_color : source_color = vec3(0.45, 0.30, 0.22);
uniform vec3 groove_color : source_color = vec3(0.32, 0.21, 0.16);
uniform float layer_height : hint_range(0.02, 0.12) = 0.045;
uniform float bead_depth : hint_range(0.0, 1.2) = 0.58;
uniform float grain_strength : hint_range(0.0, 0.5) = 0.14;
uniform float roughness_base : hint_range(0.4, 1.0) = 0.88;
// 0 = vertical walls (horizontal Y courses); 1 = N-S printed roof spans (courses along X/panel width)
uniform int roof_mode = 0;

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

	// Distance fade prevents high-frequency moire when viewing the hab from far away
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float detail_fade = 1.0 - smoothstep(14.0, 32.0, cam_dist);

	float bead_mask;
	float layer_coord;
	vec3 bead_axis;

	if (roof_mode == 1) {
		// CHAPEA roof panels were 3D-printed upright on their sides then lifted onto the walls,
		// so print courses run longitudinally along each narrow N-S arched span (stepped across X)
		bead_mask = 1.0 - smoothstep(0.60, 0.88, abs(wn.x));
		float wobble = (vnoise2(vec2(v_world_pos.z * 0.85, v_world_pos.x * 2.1)) - 0.5) * 0.12;
		layer_coord = v_world_pos.x / layer_height + wobble;
		vec3 ax_proj = vec3(1.0, 0.0, 0.0) - wn * wn.x;
		float ax_len = length(ax_proj);
		bead_axis = ax_len > 0.001 ? (ax_proj / ax_len) : vec3(1.0, 0.0, 0.0);
	} else {
		bead_mask = 1.0 - smoothstep(0.60, 0.90, abs(wn.y));
		float along = v_world_pos.x + v_world_pos.z * 1.13;
		float wobble = (vnoise2(vec2(along * 0.75, v_world_pos.y * 2.2)) - 0.5) * 0.14;
		layer_coord = v_world_pos.y / layer_height + wobble;
		vec3 up_proj = vec3(0.0, 1.0, 0.0) - wn * wn.y;
		float up_len = length(up_proj);
		bead_axis = up_len > 0.001 ? (up_proj / up_len) : vec3(0.0, 1.0, 0.0);
	}

	float phase = fract(layer_coord);
	float layer_id = floor(layer_coord);

	// Rounded contour-crafted bead cross-section (0 at crease, 1 at crest)
	float bead = sin(phase * PI);
	float bead_slope = cos(phase * PI) * bead_depth * detail_fade;
	float groove = smoothstep(0.0, 0.18, phase) * smoothstep(1.0, 0.82, phase);

	// Subtle per-course mineral mix variation (masked by bead_mask so E/W faces never stretch constant-X bands)
	float course_var = (hash21(vec2(layer_id, 17.3)) - 0.5) * 0.07 * bead_mask;
	float macro = vnoise3(v_world_pos * 0.45);

	// True smooth triplanar sampling across X/Y/Z projections so curved bullnoses,
	// East/West outer roof edges, and stepped risers stay razor-sharp with zero UV seams
	vec3 tw = pow(abs(wn), vec3(4.0));
	tw /= max(tw.x + tw.y + tw.z, 0.0001);
	vec2 uv_x = vec2(v_world_pos.z, v_world_pos.y);
	vec2 uv_y = vec2(v_world_pos.x, v_world_pos.z);
	vec2 uv_z = vec2(v_world_pos.x, v_world_pos.y);

	float fine =
		vnoise2(uv_x * 14.0) * tw.x +
		vnoise2(uv_y * 14.0) * tw.y +
		vnoise2(uv_z * 14.0) * tw.z;
	float micro =
		vnoise2(uv_x * 42.0) * tw.x +
		vnoise2(uv_y * 42.0) * tw.y +
		vnoise2(uv_z * 42.0) * tw.z;

	// Subtle floor-base contact darkening near both living (0.19) and basement (-2.68) decks
	float floor_band = 0.0;
	if (roof_mode == 0) {
		float d_living = abs(v_world_pos.y - 0.19);
		float d_base = abs(v_world_pos.y + 2.68);
		floor_band = 1.0 - smoothstep(0.0, 0.32, min(d_living, d_base));
	}

	vec3 col = mix(dust_color, base_color, 0.45 + macro * 0.55);
	col += vec3(course_var * 0.85, course_var * 0.65, course_var * 0.5);
	col *= 1.0 + (fine - 0.5) * 0.14 + (micro - 0.5) * 0.10 * detail_fade;
	col = mix(groove_color, col * (0.97 + 0.06 * bead), mix(1.0, groove, bead_mask * detail_fade));
	col *= mix(1.0, 0.84, floor_band * bead_mask);

	// Smooth triplanar mineral grain normal perturbation (razor-sharp on every axis & rounded bullnose)
	float gn1 =
		vnoise2(uv_x * 18.0 + vec2(5.2, 3.1)) * tw.x +
		vnoise2(uv_y * 18.0 + vec2(5.2, 3.1)) * tw.y +
		vnoise2(uv_z * 18.0 + vec2(5.2, 3.1)) * tw.z - 0.5;
	float gn2 =
		vnoise2(uv_x * 18.0 + vec2(-4.7, 8.9)) * tw.x +
		vnoise2(uv_y * 18.0 + vec2(-4.7, 8.9)) * tw.y +
		vnoise2(uv_z * 18.0 + vec2(-4.7, 8.9)) * tw.z - 0.5;
	vec3 g_off = vec3(gn1, gn2, (gn1 - gn2) * 0.7) * grain_strength * detail_fade;

	vec3 perturbed_wn = normalize(wn - bead_axis * bead_slope * bead_mask + g_off);
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	ALBEDO = col;
	ROUGHNESS = clamp(roughness_base + (1.0 - groove) * 0.09 * bead_mask + (fine - 0.5) * 0.08, 0.55, 0.98);
	METALLIC = 0.0;
	SPECULAR = 0.22;
}
