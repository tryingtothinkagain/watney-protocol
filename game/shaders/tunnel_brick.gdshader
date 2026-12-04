shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Prefabbed sintered Martian regolith-concrete tunnel brick lining (cylindrical running-bond courses)
uniform vec3 base_color : source_color = vec3(0.48, 0.37, 0.30);
uniform vec3 alt_color : source_color = vec3(0.40, 0.32, 0.27);
uniform vec3 mortar_color : source_color = vec3(0.22, 0.19, 0.17);
uniform float y_center = -1.72;
uniform float z_center = 0.0;
uniform float tunnel_radius = 1.24;
uniform float brick_x = 0.28;
uniform float brick_arc = 0.42;
uniform float mortar_w = 0.011;
uniform float bevel_strength = 0.30;

varying vec3 v_world_pos;
varying vec3 v_world_normal;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.53);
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
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float detail_fade = 1.0 - smoothstep(12.0, 28.0, cam_dist);

	vec2 uv_m;
	vec2 tile_sz;
	vec3 t_u;
	vec3 t_v;

	if (abs(wn.x) < 0.70) {
		// Circular barrel lining: rings along X, staggered precast voussoir bricks around the arch
		float dy = v_world_pos.y - y_center;
		float dz = v_world_pos.z - z_center;
		float theta = atan(dy, dz);
		float arc_s = theta * tunnel_radius;
		uv_m = vec2(v_world_pos.x, arc_s);
		tile_sz = vec2(brick_x, brick_arc);
		t_u = vec3(1.0, 0.0, 0.0);
		vec3 raw_tv = vec3(0.0, dz, -dy);
		float tv_len = length(raw_tv);
		t_v = tv_len > 0.001 ? (raw_tv / tv_len) : vec3(0.0, 1.0, 0.0);
	} else {
		// End portal bulkhead walls: horizontal running-bond Martian concrete bricks
		uv_m = vec2(v_world_pos.y, v_world_pos.z);
		tile_sz = vec2(0.20, 0.40);
		t_u = vec3(0.0, 1.0, 0.0);
		t_v = vec3(0.0, 0.0, 1.0);
	}

	float row_id = floor(uv_m.x / tile_sz.x);
	float stagger = mod(row_id, 2.0) * 0.5;
	vec2 b_uv = vec2(uv_m.x / tile_sz.x, uv_m.y / tile_sz.y + stagger);
	vec2 bid = floor(b_uv);
	vec2 bf = fract(b_uv);

	vec2 edge_d = min(bf, 1.0 - bf) * tile_sz;
	float min_e = min(edge_d.x, edge_d.y);
	float mortar_mask = smoothstep(mortar_w * 0.35, mortar_w, min_e);

	// Crisp beveled chamfer along mortar joints
	float bw = mortar_w * 2.4;
	float bx = 0.0;
	float by = 0.0;
	if (edge_d.x < bw) {
		bx = (bf.x < 0.5 ? -1.0 : 1.0) * (1.0 - edge_d.x / bw);
	}
	if (edge_d.y < bw) {
		by = (bf.y < 0.5 ? -1.0 : 1.0) * (1.0 - edge_d.y / bw);
	}

	// Per-brick precast batch tint + concrete surface grain
	float r1 = hash21(bid + vec2(11.3, 47.9));
	float r2 = hash21(bid + vec2(83.1, 19.7));
	float macro = vnoise2(uv_m * 0.65);
	float grain = vnoise2(uv_m * 22.0);
	float floor_dark = 1.0 - smoothstep(0.0, 0.38, abs(v_world_pos.y + 2.68));

	vec3 col = mix(alt_color, base_color, 0.30 + r1 * 0.70);
	col *= 0.92 + macro * 0.16;
	col *= 1.0 + (r2 - 0.5) * 0.08 + (grain - 0.5) * 0.11 * detail_fade;
	col = mix(mortar_color, col, mix(1.0, mortar_mask, detail_fade));
	col *= mix(1.0, 0.80, floor_dark);

	vec3 grain_n = (t_u * (grain - 0.5) + t_v * (macro - 0.5)) * 0.10 * detail_fade;
	vec3 bevel_n = (t_u * bx + t_v * by) * bevel_strength * detail_fade;
	vec3 pwn = normalize(wn + bevel_n + grain_n);
	NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);

	float rough = 0.80 + (r2 - 0.5) * 0.12 + (grain - 0.5) * 0.08;
	rough = mix(0.95, rough, mix(1.0, mortar_mask, detail_fade));
	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.62, 0.97);
	METALLIC = 0.0;
	SPECULAR = 0.24;
}
