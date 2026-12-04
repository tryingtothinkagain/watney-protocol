shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// World-space procedural Mars habitat deck flooring (zero textures, 100% opaque PBR)
// style 0 = Modular square concrete access tiles (0.60 m)
// style 1 = Wet-room ceramic/slate matte tiles (0.30 m + crisp grout lines)
// style 2 = Sealed industrial basalt-concrete / cleanroom epoxy deck (basement slab)
// style 3 = Martian inter-floor structural deck (1.20 x 0.60 m running-bond basalt-fiber
//           composite sandwich panels on top, layered alloy-core edge on sides, and
//           coffered aerospace joist soffit on the underside facing the basement!)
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

	if (down_mask > 0.5 && (floor_style == 3 || floor_style == 1)) {
		// Underside of inter-floor slab = engineered basement ceiling soffit:
		// coffered composite structural deck bays framed by anodized alloy joist ribs
		vec2 bay_sz = vec2(1.20, 0.95);
		vec2 buv = v_world_pos.xz / bay_sz;
		vec2 bf = fract(buv);
		vec2 bedge = min(bf, 1.0 - bf) * bay_sz;
		float rib_w = 0.055;
		float rib_mask = 1.0 - smoothstep(rib_w * 0.75, rib_w, min(bedge.x, bedge.y));
		float fine_grain = vnoise2(v_world_pos.xz * 24.0);
		vec3 panel_col = vec3(0.56, 0.54, 0.51) * (0.97 + fine_grain * 0.06);
		vec3 rib_col = vec3(0.38, 0.39, 0.41);
		vec3 c_down = mix(panel_col, rib_col, rib_mask * detail_fade);
		vec2 bn = vec2(0.0);
		if (bedge.x < rib_w * 1.4 && bedge.x > rib_w * 0.5) {
			bn.x = (bf.x < 0.5 ? 1.0 : -1.0) * 0.25;
		}
		if (bedge.y < rib_w * 1.4 && bedge.y > rib_w * 0.5) {
			bn.y = (bf.y < 0.5 ? 1.0 : -1.0) * 0.25;
		}
		vec3 pwn = normalize(wn + vec3(bn.x, 0.0, bn.y) * detail_fade);
		NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);
		ALBEDO = c_down;
		ROUGHNESS = mix(0.76, 0.50, rib_mask);
		METALLIC = mix(0.05, 0.35, rib_mask);
		SPECULAR = 0.42;
	} else if (floor_style == 3 && side_mask > 0.5) {
		// Exposed slab edge cross-section: top basalt-composite deck + metallic sandwich core
		float rel_y = fract((v_world_pos.y + 0.12) * 4.1667);
		float core_band = smoothstep(0.18, 0.25, rel_y) * (1.0 - smoothstep(0.75, 0.82, rel_y));
		vec3 flange_col = vec3(0.32, 0.33, 0.36);
		vec3 core_col = vec3(0.42, 0.40, 0.38);
		ALBEDO = mix(flange_col, core_col, core_band);
		ROUGHNESS = mix(0.45, 0.65, core_band);
		METALLIC = mix(0.45, 0.18, core_band);
		SPECULAR = 0.45;
	} else if (floor_style == 3) {
		// Top walking surface: interlocking 1.20 m x 0.60 m running-bond basalt-fiber
		// composite structural sandwich deck panels with machined alloy lock-seams
		vec2 panel_sz = vec2(1.20, 0.60);
		float row_id = floor(v_world_pos.z / panel_sz.y);
		float stagger = mod(row_id, 2.0) * 0.5;
		vec2 puv = vec2(v_world_pos.x / panel_sz.x + stagger, v_world_pos.z / panel_sz.y);
		vec2 pid = floor(puv);
		vec2 pf = fract(puv);
		vec2 pedge = min(pf, 1.0 - pf) * panel_sz;
		float min_pe = min(pedge.x, pedge.y);

		float sw = seam_width;
		float seam_m = smoothstep(sw * 0.35, sw, min_pe);
		float bw = sw * 2.6;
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
		float macro = vnoise2(v_world_pos.xz * 0.65);
		float weave_x = sin(v_world_pos.x * 165.0) * 0.5 + 0.5;
		float weave_z = sin(v_world_pos.z * 165.0) * 0.5 + 0.5;
		float weave = mix(weave_x, weave_z, 0.5) - 0.5;
		float grain = vnoise2(v_world_pos.xz * 22.0);
		float micro = vnoise2(v_world_pos.xz * 64.0);

		vec3 col = base_color;
		col *= 1.0 + (prand - 0.5) * tile_variation * 2.0;
		col *= 0.96 + macro * 0.08;
		col *= 1.0 + (grain - 0.5) * 0.055 + (micro - 0.5) * 0.04 * detail_fade;
		col *= 1.0 + weave * 0.025 * detail_fade;

		// Subtle flush structural deck fasteners inset near panel corners
		vec2 fpos = abs(pedge - vec2(0.065, 0.045));
		float fdist = length(fpos);
		float fmask = smoothstep(0.0055, 0.0095, fdist);
		vec3 alloy_col = mix(grout_color, vec3(0.36, 0.37, 0.39), 0.45);
		col = mix(alloy_col, col, mix(1.0, fmask, detail_fade));

		// Fine machined interlock seam
		col = mix(alloy_col * 0.78, col, mix(1.0, seam_m, detail_fade));

		vec2 mn = vec2(
			vnoise2(v_world_pos.xz * 36.0 + vec2(3.7, 0.0)) - 0.5,
			vnoise2(v_world_pos.xz * 36.0 + vec2(0.0, 7.9)) - 0.5
		) * 0.045 * detail_fade;

		vec3 pwn = normalize(wn + vec3(
			(bevel_n.x * bevel_strength + mn.x) * detail_fade,
			0.0,
			(bevel_n.y * bevel_strength + mn.y) * detail_fade
		));
		NORMAL = normalize((VIEW_MATRIX * vec4(pwn, 0.0)).xyz);

		float rough = roughness_base + (prand2 - 0.5) * 0.07 + (macro - 0.5) * 0.10 + (grain - 0.5) * 0.05;
		rough = mix(0.48, rough, mix(1.0, seam_m * fmask, detail_fade));
		float metal = mix(0.38, 0.03, mix(1.0, seam_m * fmask, detail_fade));

		ALBEDO = col;
		ROUGHNESS = clamp(rough, 0.35, 0.95);
		METALLIC = metal;
		SPECULAR = 0.44;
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
