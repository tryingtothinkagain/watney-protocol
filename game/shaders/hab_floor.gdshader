shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// World-space procedural Mars habitat deck flooring (zero textures, 100% opaque PBR)
// style 1 = Wet-room ceramic/slate matte tiles (0.30 m + crisp grout lines)
// style 2 = Sealed industrial basalt-concrete / cleanroom epoxy deck (basement slab)
// style 3 = Precast basalt-fiber-reinforced concrete floor planks + sealed mineral screed
//           (inter-floor living deck on top; ribbed precast basalt plank soffit on underside)
// style 4 = Pressed plant-fiber / cork-composite acoustic berth floor mats (ISRU agronomy byproduct)
uniform int floor_style = 2;
uniform vec3 base_color : source_color = vec3(0.54, 0.50, 0.45);
uniform vec3 grout_color : source_color = vec3(0.24, 0.23, 0.22);
uniform float tile_size : hint_range(0.15, 2.5) = 0.60;
uniform float seam_width : hint_range(0.004, 0.05) = 0.010;
uniform float roughness_base : hint_range(0.3, 0.98) = 0.62;
uniform float tile_variation : hint_range(0.0, 0.25) = 0.06;
uniform float bevel_strength : hint_range(0.0, 0.6) = 0.20;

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
	float up_mask = smoothstep(0.65, 0.92, wn.y);
	float down_mask = smoothstep(0.65, 0.92, -wn.y);
	float side_mask = clamp(1.0 - up_mask - down_mask, 0.0, 1.0);
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float detail_fade = 1.0 - smoothstep(14.0, 30.0, cam_dist);

	if (down_mask > 0.5 && (floor_style == 3 || floor_style == 4 || floor_style == 1)) {
		// Underside of inter-floor slab = precast basalt-fiber concrete floor planks spanning N-S
		// (0.60 m wide narrow precast planks with mortar joints, matching the roof's ISRU philosophy)
		float plank_w = 0.60;
		float px = v_world_pos.x / plank_w;
		float pid = floor(px);
		float pf = fract(px);
		float edge_x = min(pf, 1.0 - pf) * plank_w;
		float joint_w = 0.016;
		float joint_m = smoothstep(joint_w * 0.35, joint_w, edge_x);
		float prand = hash21(vec2(pid, 7.3));
		float grain = vnoise2(v_world_pos.xz * 18.0);
		float micro = vnoise2(v_world_pos.xz * 48.0);
		vec3 plank_col = vec3(0.55, 0.52, 0.48) * (0.96 + (prand - 0.5) * 0.07);
		plank_col *= 1.0 + (grain - 0.5) * 0.07 + (micro - 0.5) * 0.04 * detail_fade;
		vec3 mortar_col = vec3(0.32, 0.30, 0.28);
		vec3 c_down = mix(mortar_col, plank_col, mix(1.0, joint_m, detail_fade));

		float bn_x = 0.0;
		if (edge_x < joint_w * 2.5) {
			float b = 1.0 - edge_x / (joint_w * 2.5);
			bn_x = (pf < 0.5 ? -1.0 : 1.0) * b * 0.22;
		}
		vec3 pwn = normalize(wn + vec3(bn_x * detail_fade, 0.0, 0.0));
		NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);
		ALBEDO = c_down;
		ROUGHNESS = clamp(0.84 + (grain - 0.5) * 0.08, 0.68, 0.96);
		METALLIC = 0.0;
		SPECULAR = 0.32;
	} else if ((floor_style == 3 || floor_style == 4) && side_mask > 0.5) {
		// Exposed cast basalt-concrete plank slab edge
		float grain = vnoise2(v_world_pos.xy * 20.0 + v_world_pos.zy * 20.0);
		ALBEDO = vec3(0.42, 0.40, 0.38) * (0.94 + grain * 0.12);
		ROUGHNESS = 0.86;
		METALLIC = 0.0;
		SPECULAR = 0.32;
	} else if (floor_style == 3) {
		// Top walking surface: precast basalt-fiber concrete planks topped with a smooth
		// sealed mineral screed (1.20 x 0.60 m running-bond plank joints, zero fancy metal!)
		vec2 plank_sz = vec2(1.20, 0.60);
		float row_id = floor(v_world_pos.z / plank_sz.y);
		float stagger = mod(row_id, 2.0) * 0.5;
		vec2 puv = vec2(v_world_pos.x / plank_sz.x + stagger, v_world_pos.z / plank_sz.y);
		vec2 pid = floor(puv);
		vec2 pf = fract(puv);
		vec2 pedge = min(pf, 1.0 - pf) * plank_sz;
		float min_pe = min(pedge.x, pedge.y);

		float sw = seam_width;
		float seam_m = smoothstep(sw * 0.35, sw, min_pe);
		float bw = sw * 2.2;
		vec2 bevel_n = vec2(0.0);
		if (pedge.x < bw) {
			float b = 1.0 - pedge.x / bw;
			bevel_n.x = (pf.x < 0.5 ? -1.0 : 1.0) * b;
		}
		if (pedge.y < bw) {
			float b = 1.0 - pedge.y / bw;
			bevel_n.y = (pf.y < 0.5 ? -1.0 : 1.0) * b;
		}

		float prand = hash21(pid + vec2(17.3, 41.9));
		float prand2 = hash21(pid + vec2(63.1, 11.7));
		float macro = vnoise2(v_world_pos.xz * 0.55);
		float grain = vnoise2(v_world_pos.xz * 18.0);
		float micro = vnoise2(v_world_pos.xz * 56.0);
		float speckle = smoothstep(0.74, 0.96, hash21(floor(v_world_pos.xz * 72.0)));

		vec3 col = base_color;
		col *= 1.0 + (prand - 0.5) * tile_variation * 2.0;
		col *= 0.95 + macro * 0.10;
		col *= 1.0 + (grain - 0.5) * 0.08 + (micro - 0.5) * 0.05 * detail_fade;
		col *= 1.0 - speckle * 0.065 * detail_fade;
		col = mix(grout_color, col, mix(1.0, seam_m, detail_fade));

		vec2 mn = vec2(
			vnoise2(v_world_pos.xz * 30.0 + vec2(3.7, 0.0)) - 0.5,
			vnoise2(v_world_pos.xz * 30.0 + vec2(0.0, 7.9)) - 0.5
		) * 0.055 * detail_fade;
		vec3 pwn = normalize(wn + vec3(
			(bevel_n.x * bevel_strength + mn.x) * detail_fade,
			0.0,
			(bevel_n.y * bevel_strength + mn.y) * detail_fade
		));
		NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);

		float rough = roughness_base + (prand2 - 0.5) * 0.08 + (macro - 0.5) * 0.11 + (grain - 0.5) * 0.06;
		rough = mix(0.92, rough, mix(1.0, seam_m, detail_fade));

		ALBEDO = col;
		ROUGHNESS = clamp(rough, 0.42, 0.96);
		METALLIC = 0.0;
		SPECULAR = 0.36;
	} else if (floor_style == 4) {
		// Crew berths: pressed plant-fiber / cork-composite matte floor tiles (cheap ISRU agronomy byproduct)
		vec2 uv_t = v_world_pos.xz / tile_size;
		vec2 tid = floor(uv_t);
		vec2 f = fract(uv_t);
		vec2 edge_d = min(f, 1.0 - f) * tile_size;
		float min_e = min(edge_d.x, edge_d.y);
		float seam_m = smoothstep(seam_width * 0.35, seam_width, min_e);

		float prand = hash21(tid + vec2(9.1, 33.7));
		float fiber1 = vnoise2(v_world_pos.xz * vec2(42.0, 14.0));
		float fiber2 = vnoise2(v_world_pos.xz * vec2(14.0, 42.0));
		float grain = mix(fiber1, fiber2, mod(tid.x + tid.y, 2.0));
		float macro = vnoise2(v_world_pos.xz * 0.9);

		vec3 col = base_color;
		col *= 1.0 + (prand - 0.5) * tile_variation * 2.0;
		col *= 0.96 + macro * 0.08;
		col *= 1.0 + (grain - 0.5) * 0.10 * detail_fade;
		col = mix(grout_color, col, mix(1.0, seam_m, detail_fade));

		vec2 mn = vec2(fiber1 - 0.5, fiber2 - 0.5) * 0.07 * detail_fade;
		vec3 pwn = normalize(wn + vec3(mn.x, 0.0, mn.y));
		NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);

		ALBEDO = col;
		ROUGHNESS = clamp(roughness_base + (grain - 0.5) * 0.08, 0.72, 0.97);
		METALLIC = 0.0;
		SPECULAR = 0.24;
	} else {
		// Styles 0, 1, 2: wet-room ceramic & sealed industrial basalt-concrete basement deck
		float top_mask = smoothstep(0.65, 0.92, abs(wn.y));
		vec2 uv_tile = v_world_pos.xz / tile_size;
		vec2 tile_id = floor(uv_tile);
		vec2 f = fract(uv_tile);

		vec2 edge_d = min(f, 1.0 - f) * tile_size;
		float min_edge = min(edge_d.x, edge_d.y);

		float seam_mask = smoothstep(seam_width * 0.35, seam_width, min_edge);
		float bevel_w = seam_width * 2.4;

		vec2 bevel_n = vec2(0.0);
		if (edge_d.x < bevel_w) {
			float b = 1.0 - edge_d.x / bevel_w;
			bevel_n.x = (f.x < 0.5 ? -1.0 : 1.0) * b;
		}
		if (edge_d.y < bevel_w) {
			float b = 1.0 - edge_d.y / bevel_w;
			bevel_n.y = (f.y < 0.5 ? -1.0 : 1.0) * b;
		}

		float tid_rand = hash21(tile_id + vec2(13.7, 29.1));
		float tid_r2 = hash21(tile_id + vec2(71.3, 5.9));

		float macro_wear = vnoise2(v_world_pos.xz * 0.55);
		float grain = vnoise2(v_world_pos.xz * 18.0);
		float micro = vnoise2(v_world_pos.xz * 58.0);
		float speckle = smoothstep(0.72, 0.95, hash21(floor(v_world_pos.xz * 75.0)));

		vec3 col = base_color;
		col *= 1.0 + (tid_rand - 0.5) * tile_variation * 2.0;
		col *= 0.95 + macro_wear * 0.10;

		if (floor_style == 1) {
			col *= 1.0 + (grain - 0.5) * 0.05 + (micro - 0.5) * 0.03 * detail_fade;
		} else {
			col *= 1.0 + (grain - 0.5) * 0.09 + (micro - 0.5) * 0.05 * detail_fade;
			col *= 1.0 - speckle * 0.07 * detail_fade;
		}

		col = mix(grout_color, col, mix(1.0, seam_mask, top_mask * detail_fade));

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

		float rough = roughness_base + (tid_r2 - 0.5) * 0.08 + (macro_wear - 0.5) * 0.12 + (grain - 0.5) * 0.06;
		rough = mix(0.95, rough, mix(1.0, seam_mask, top_mask));

		ALBEDO = col;
		ROUGHNESS = clamp(rough, 0.35, 0.97);
		METALLIC = 0.0;
		SPECULAR = 0.38;
	}
}
