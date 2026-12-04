shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// World-space procedural Mars habitat deck flooring (zero textures, 100% opaque PBR)
// style 0 = CHAPEA raised-access UFAD modular concrete tiles (0.60 m + corner lift-pin dimples)
// style 1 = Wet-room ceramic/slate matte tiles (0.30 m + crisp grout lines)
// style 2 = Sealed industrial basalt-concrete / cleanroom epoxy deck (1.20 m saw-cut joints)
uniform int floor_style = 0;
uniform vec3 base_color : source_color = vec3(0.49, 0.46, 0.42);
uniform vec3 grout_color : source_color = vec3(0.22, 0.21, 0.20);
uniform float tile_size : hint_range(0.15, 2.5) = 0.60;
uniform float seam_width : hint_range(0.004, 0.05) = 0.012;
uniform float roughness_base : hint_range(0.3, 0.98) = 0.68;
uniform float tile_variation : hint_range(0.0, 0.25) = 0.075;
uniform float bevel_strength : hint_range(0.0, 0.6) = 0.22;

varying vec3 v_world_pos;
varying vec3 v_world_normal;

float hash21(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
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

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_world_normal);
	float top_mask = smoothstep(0.65, 0.92, abs(wn.y));
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float detail_fade = 1.0 - smoothstep(14.0, 30.0, cam_dist);

	vec2 uv_tile = v_world_pos.xz / tile_size;
	vec2 tile_id = floor(uv_tile);
	vec2 f = fract(uv_tile);

	// Distance to nearest tile edge in meters
	vec2 edge_d = min(f, 1.0 - f) * tile_size;
	float min_edge = min(edge_d.x, edge_d.y);

	float seam_mask = smoothstep(seam_width * 0.35, seam_width, min_edge);
	float bevel_w = seam_width * 2.4;

	// Edge bevel normal slope (catches localized overhead lights along every tile seam!)
	vec2 bevel_n = vec2(0.0);
	if (edge_d.x < bevel_w) {
		float b = 1.0 - edge_d.x / bevel_w;
		bevel_n.x = (f.x < 0.5 ? -1.0 : 1.0) * b;
	}
	if (edge_d.y < bevel_w) {
		float b = 1.0 - edge_d.y / bevel_w;
		bevel_n.y = (f.y < 0.5 ? -1.0 : 1.0) * b;
	}

	// Per-tile shade & subtle roughness variation
	float tid_rand = hash21(tile_id + vec2(13.7, 29.1));
	float tid_r2 = hash21(tile_id + vec2(71.3, 5.9));

	// Multi-scale mineral concrete / ceramic surface grain + subtle foot-traffic wear
	float macro_wear = vnoise2(v_world_pos.xz * 0.55);
	float grain = vnoise2(v_world_pos.xz * 18.0);
	float micro = vnoise2(v_world_pos.xz * 58.0);
	float speckle = smoothstep(0.72, 0.95, hash21(floor(v_world_pos.xz * 75.0)));

	vec3 col = base_color;
	col *= 1.0 + (tid_rand - 0.5) * tile_variation * 2.0;
	col *= 0.95 + macro_wear * 0.10;

	if (floor_style == 0) {
		// CHAPEA raised-access cast regolith-concrete UFAD tiles + subtle corner lift-pin dimples
		col *= 1.0 + (grain - 0.5) * 0.08 + (micro - 0.5) * 0.06 * detail_fade;
		col *= 1.0 - speckle * 0.06 * detail_fade;
		// Subtle recessed corner lift-pin dimples (inset 5.5 cm from each corner)
		vec2 pin_d = abs(edge_d - vec2(0.055));
		float pin_r = length(pin_d);
		float pin_mask = smoothstep(0.008, 0.015, pin_r);
		col = mix(grout_color * 0.95, col, mix(1.0, pin_mask, top_mask * detail_fade));
	} else if (floor_style == 1) {
		// Matte wet-room ceramic/basalt tiles (hygiene pods)
		col *= 1.0 + (grain - 0.5) * 0.05 + (micro - 0.5) * 0.03 * detail_fade;
	} else {
		// Industrial sealed basalt-concrete / cleanroom epoxy deck (basement)
		col *= 1.0 + (grain - 0.5) * 0.09 + (micro - 0.5) * 0.05 * detail_fade;
		col *= 1.0 - speckle * 0.07 * detail_fade;
	}

	// Darken recessed tile seams
	col = mix(grout_color, col, mix(1.0, seam_mask, top_mask * detail_fade));

	// Surface micro-normal + tile bevel normal
	vec2 micro_n = vec2(
		vnoise2(v_world_pos.xz * 32.0 + vec2(4.1, 0.0)) - 0.5,
		vnoise2(v_world_pos.xz * 32.0 + vec2(0.0, 8.3)) - 0.5
	) * 0.06 * detail_fade;

	vec3 world_pert = vec3(
		(bevel_n.x * bevel_strength + micro_n.x) * top_mask * detail_fade,
		0.0,
		(bevel_n.y * bevel_strength + micro_n.y) * top_mask * detail_fade
	);
	vec3 perturbed_wn = normalize(wn + world_pert);
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// Realistic satin-matte specular variation across tiles and wear paths
	float rough = roughness_base + (tid_r2 - 0.5) * 0.08 + (macro_wear - 0.5) * 0.12 + (grain - 0.5) * 0.06;
	rough = mix(0.95, rough, mix(1.0, seam_mask, top_mask));

	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.35, 0.97);
	METALLIC = 0.0;
	SPECULAR = 0.38;
}
