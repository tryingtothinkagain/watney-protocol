shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Deep-relief 3D-printed Martian Lavacrete shader (CHAPEA walls & vaulted roof spans).
// Preserves the exact warm Martian terracotta-basalt palette & 4.5 cm course pitch while adding:
//   - World-space Parallax Occlusion Mapping (POM) for real grazing-angle self-occluding bead depth
//   - Plump, gravity-settled convex bead cross-section with steep recessed V-grooves & underside overhang
//   - Multi-scale organic gantry extrusion wobble, mortar slumping irregularity & basalt aggregate micro-pitting
//   - Crisp dark inter-course crevice AO (AO + AO_LIGHT_AFFECT = 0.65)
//   - Strictly matte sintered mineral finish (METALLIC = 0.0, SPECULAR = 0.08, ROUGHNESS = 0.88..0.96)

uniform vec3 base_color : source_color = vec3(0.58, 0.41, 0.31);
uniform vec3 dust_color : source_color = vec3(0.45, 0.30, 0.22);
uniform vec3 groove_color : source_color = vec3(0.28, 0.18, 0.13);
uniform float layer_height : hint_range(0.02, 0.12) = 0.045;
uniform float pom_depth : hint_range(0.0, 0.045) = 0.022;
uniform float bead_depth : hint_range(0.0, 1.5) = 0.92;
uniform float grain_strength : hint_range(0.0, 0.6) = 0.22;
uniform float ao_strength : hint_range(0.0, 1.0) = 0.72;
uniform float roughness_base : hint_range(0.80, 0.98) = 0.91;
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

float sample_layer_coord(vec3 wp) {
	if (roof_mode == 1) {
		// CHAPEA roof spans printed upright on their sides then lifted -> courses run along X
		float w_lo = (vnoise2(vec2(wp.z * 0.72, wp.x * 1.9)) - 0.5) * 0.12;
		float w_hi = (vnoise2(vec2(wp.z * 3.1 + 7.3, wp.x * 5.4)) - 0.5) * 0.045;
		return wp.x / layer_height + w_lo + w_hi;
	}
	// Vertical hab walls -> horizontal stacked Y courses with subtle gantry nozzle wobble & slump
	float along = wp.x + wp.z * 1.13;
	float w_lo = (vnoise2(vec2(along * 0.68, wp.y * 2.0)) - 0.5) * 0.14;
	float w_hi = (vnoise2(vec2(along * 3.4 + 4.1, wp.y * 6.2)) - 0.5) * 0.05;
	return wp.y / layer_height + w_lo + w_hi;
}

// Physical extruded Lavacrete heightfield in [0.0 .. 1.0]:
//   1.0 = plump outer extruded mortar crest; 0.0 = deep recessed V-groove fuse seam.
float sample_lavacrete_height(vec3 wp, vec3 tw, float bead_mask) {
	float lc = sample_layer_coord(wp);
	float phase = fract(lc);
	float lid = floor(lc);

	// Slight gravity-settled belly on vertical walls (sharper underside overhang, plump outer crown)
	float p_skew = (roof_mode == 0) ? pow(clamp(phase, 0.0001, 0.9999), 0.87) : phase;
	float s = max(sin(p_skew * PI), 0.0);
	// Plump convex mortar bead cross-section: steep V-groove pinch at fuse seam, rounded outer face
	float bead = pow(s, 0.50);

	// Subtle per-course slump & fullness variation along print run
	float along_c = (roof_mode == 1) ? wp.z : (wp.x + wp.z * 1.13);
	float slump = (vnoise2(vec2(along_c * 2.4, lid * 1.37 + 11.2)) - 0.5) * 0.11;
	float course_full = 1.0 + (hash21(vec2(lid, 31.7)) - 0.5) * 0.08 + slump;

	// Basalt aggregate micro-undulation & occasional coarse regolith pitting
	vec2 uv_x = vec2(wp.z, wp.y);
	vec2 uv_y = vec2(wp.x, wp.z);
	vec2 uv_z = vec2(wp.x, wp.y);
	float grit =
		vnoise2(uv_x * 22.0) * tw.x +
		vnoise2(uv_y * 22.0) * tw.y +
		vnoise2(uv_z * 22.0) * tw.z;
	float pit_n =
		vnoise2(uv_x * 64.0 + vec2(13.7, 29.1)) * tw.x +
		vnoise2(uv_y * 64.0 + vec2(13.7, 29.1)) * tw.y +
		vnoise2(uv_z * 64.0 + vec2(13.7, 29.1)) * tw.z;
	// Sharp micro-pores strictly where pit_n dips below threshold
	float pits = smoothstep(0.24, 0.06, pit_n) * 0.14;

	float h_bead = clamp(bead * course_full, 0.0, 1.0);
	float h_surf = mix(0.72, h_bead, bead_mask);
	h_surf += (grit - 0.5) * 0.09 - pits;
	return clamp(h_surf, 0.0, 1.0);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_world_normal);
	vec3 cam_world = INV_VIEW_MATRIX[3].xyz;
	vec3 to_cam = cam_world - v_world_pos;
	float cam_dist = length(to_cam);
	vec3 view_dir_w = to_cam / max(cam_dist, 0.0001);

	// Smooth distance LOD fades prevent distant moire & skip POM entirely past 24 m (144 Hz safe!)
	float detail_fade = 1.0 - smoothstep(14.0, 34.0, cam_dist);
	float pom_dist_fade = 1.0 - smoothstep(10.0, 24.0, cam_dist);

	// Smooth triplanar weights (seam-free across CSG walls, interior coves & rounded roof bullnoses)
	vec3 tw = pow(abs(wn), vec3(4.0));
	tw /= max(tw.x + tw.y + tw.z, 0.0001);

	float bead_mask;
	vec3 bead_axis;
	if (roof_mode == 1) {
		bead_mask = 1.0 - smoothstep(0.60, 0.88, abs(wn.x));
		vec3 ax_proj = vec3(1.0, 0.0, 0.0) - wn * wn.x;
		float ax_len = length(ax_proj);
		bead_axis = ax_len > 0.001 ? (ax_proj / ax_len) : vec3(1.0, 0.0, 0.0);
	} else {
		bead_mask = 1.0 - smoothstep(0.60, 0.90, abs(wn.y));
		vec3 up_proj = vec3(0.0, 1.0, 0.0) - wn * wn.y;
		float up_len = length(up_proj);
		bead_axis = up_len > 0.001 ? (up_proj / up_len) : vec3(0.0, 1.0, 0.0);
	}
	vec3 run_axis = cross(wn, bead_axis);
	float run_len = length(run_axis);
	run_axis = run_len > 0.001 ? (run_axis / run_len) : vec3(1.0, 0.0, 0.0);

	// --- WORLD-SPACE PARALLAX OCCLUSION MAPPING (POM) ---
	float ndotv = dot(wn, view_dir_w);
	float grazing_guard = smoothstep(0.08, 0.28, ndotv);
	float eff_pom_depth = pom_depth * bead_mask * pom_dist_fade * grazing_guard;
	vec3 wp = v_world_pos;

	if (eff_pom_depth > 0.0005) {
		vec3 v_tang = view_dir_w - wn * ndotv;
		float denom = max(ndotv, 0.28);
		vec3 max_shift = -v_tang * (eff_pom_depth / denom);
		int num_steps = int(mix(14.0, 8.0, clamp(ndotv, 0.0, 1.0)));
		float step_t = 1.0 / float(num_steps);

		float cur_t = 0.0;
		float cur_layer = 1.0;
		float cur_h = sample_lavacrete_height(v_world_pos, tw, bead_mask);
		float prev_t = 0.0;
		float prev_diff = cur_layer - cur_h;

		for (int si = 0; si < 14; si++) {
			if (si >= num_steps || cur_h >= cur_layer) {
				break;
			}
			prev_t = cur_t;
			prev_diff = cur_layer - cur_h;
			cur_t += step_t;
			cur_layer = 1.0 - cur_t;
			cur_h = sample_lavacrete_height(v_world_pos + max_shift * cur_t, tw, bead_mask);
		}
		// Exact linear secant refinement between straddling layers (zero POM stepping artifacts)
		float after_diff = cur_h - cur_layer;
		float weight = clamp(prev_diff / max(prev_diff + after_diff, 0.0001), 0.0, 1.0);
		float final_t = mix(prev_t, cur_t, weight);
		wp = v_world_pos + max_shift * final_t;
	}

	// Evaluate exact course phase, height & deep crevice profile at the POM-displaced world coordinate
	float lc = sample_layer_coord(wp);
	float phase = fract(lc);
	float layer_id = floor(lc);
	float p_skew = (roof_mode == 0) ? pow(clamp(phase, 0.0001, 0.9999), 0.87) : phase;
	float bead = pow(max(sin(p_skew * PI), 0.0), 0.50);
	// Deep recessed V-groove mask (0 right in the fuse seam, 1 across the convex bead body)
	float groove = smoothstep(0.0, 0.21, phase) * smoothstep(1.0, 0.79, phase);
	// Extra crisp inner fuse-line pinch right at the deepest valley
	float deep_seam = smoothstep(0.0, 0.09, phase) * smoothstep(1.0, 0.91, phase);
	// Subtle gravity underside overhang shadow right below each bead's lower belly
	float underside_shadow = (roof_mode == 0) ? (1.0 - smoothstep(0.0, 0.30, phase)) : 0.0;

	// Exact centered finite-difference normal from the sculpted heightfield (1:1 locked to POM!)
	float eps_b = 0.0022;
	float eps_r = 0.0045;
	float h_bp = sample_lavacrete_height(wp + bead_axis * eps_b, tw, bead_mask);
	float h_bm = sample_lavacrete_height(wp - bead_axis * eps_b, tw, bead_mask);
	float h_rp = sample_lavacrete_height(wp + run_axis * eps_r, tw, bead_mask);
	float h_rm = sample_lavacrete_height(wp - run_axis * eps_r, tw, bead_mask);

	float relief_m = max(pom_depth, 0.014);
	float dh_db = clamp((h_bp - h_bm) * (relief_m / (2.0 * eps_b)), -1.75, 1.75) * bead_depth * detail_fade;
	float dh_dr = clamp((h_rp - h_rm) * (relief_m / (2.0 * eps_r)), -0.95, 0.95) * (0.55 + 0.45 * bead_depth) * detail_fade;

	// Triplanar basalt-aggregate fine/micro texture at POM-displaced point
	vec2 uv_x = vec2(wp.z, wp.y);
	vec2 uv_y = vec2(wp.x, wp.z);
	vec2 uv_z = vec2(wp.x, wp.y);
	float fine =
		vnoise2(uv_x * 15.0) * tw.x +
		vnoise2(uv_y * 15.0) * tw.y +
		vnoise2(uv_z * 15.0) * tw.z;
	float micro =
		vnoise2(uv_x * 48.0) * tw.x +
		vnoise2(uv_y * 48.0) * tw.y +
		vnoise2(uv_z * 48.0) * tw.z;
	float pit_n =
		vnoise2(uv_x * 64.0 + vec2(13.7, 29.1)) * tw.x +
		vnoise2(uv_y * 64.0 + vec2(13.7, 29.1)) * tw.y +
		vnoise2(uv_z * 64.0 + vec2(13.7, 29.1)) * tw.z;
	float micro_pit = smoothstep(0.24, 0.06, pit_n) * detail_fade;

	// Subtle per-course mineral mix variation + macro regolith batch tone (exact preserved palette!)
	float course_var = (hash21(vec2(layer_id, 17.3)) - 0.5) * 0.075 * bead_mask;
	float macro = vnoise3(wp * 0.45);

	// Subtle floor-base contact darkening near both living (0.19) and basement (-2.68) decks
	float floor_band = 0.0;
	if (roof_mode == 0) {
		float d_living = abs(v_world_pos.y - 0.19);
		float d_base = abs(v_world_pos.y + 2.68);
		floor_band = 1.0 - smoothstep(0.0, 0.32, min(d_living, d_base));
	}

	// Preserve exact warm Martian terracotta-basalt Lavacrete palette & sunlit crest brightness
	vec3 col = mix(dust_color, base_color, 0.45 + macro * 0.55);
	col += vec3(course_var * 0.85, course_var * 0.65, course_var * 0.50);
	col *= 1.0 + (fine - 0.5) * 0.15 + (micro - 0.5) * 0.12 * detail_fade;
	// Subtle dark basalt aggregate specks & micro-pits
	col *= 1.0 - micro_pit * 0.24;
	// Deep recessed crevice mineral shading (bright plump bead crown, rich dark recessed seam)
	vec3 crest_col = col * (0.96 + 0.08 * bead);
	col = mix(groove_color, crest_col, mix(1.0, groove, bead_mask * detail_fade));
	col *= mix(1.0, 0.80, (1.0 - deep_seam) * bead_mask * detail_fade);
	col *= mix(1.0, 0.90, underside_shadow * bead_mask * detail_fade);
	col *= mix(1.0, 0.84, floor_band * bead_mask);

	// High-frequency mineral grit normal detail blended onto exact POM bead normal
	float gn1 =
		vnoise2(uv_x * 26.0 + vec2(5.2, 3.1)) * tw.x +
		vnoise2(uv_y * 26.0 + vec2(5.2, 3.1)) * tw.y +
		vnoise2(uv_z * 26.0 + vec2(5.2, 3.1)) * tw.z - 0.5;
	float gn2 =
		vnoise2(uv_x * 26.0 + vec2(-4.7, 8.9)) * tw.x +
		vnoise2(uv_y * 26.0 + vec2(-4.7, 8.9)) * tw.y +
		vnoise2(uv_z * 26.0 + vec2(-4.7, 8.9)) * tw.z - 0.5;
	vec3 g_off = (run_axis * gn1 + bead_axis * gn2) * (grain_strength * detail_fade);

	vec3 perturbed_wn = normalize(wn - bead_axis * (dh_db * bead_mask) - run_axis * (dh_dr * bead_mask) + g_off);
	// Keep perturbed normal safely facing viewer hemisphere at grazing angles on curved coves/bullnoses
	if (dot(perturbed_wn, view_dir_w) < 0.04) {
		perturbed_wn = normalize(mix(perturbed_wn, wn, 0.55));
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// Crisp dark inter-course crevice AO + micro-pit AO (leaves sunlit bead crests bright at 1.0!)
	float groove_ao = mix(1.0 - ao_strength, 1.0, smoothstep(0.0, 0.34, bead));
	float seam_ao = mix(0.55, 1.0, deep_seam);
	float pit_ao = 1.0 - micro_pit * 0.38;
	float final_ao = clamp(mix(1.0, groove_ao * seam_ao, bead_mask * detail_fade) * pit_ao, 0.22, 1.0);

	ALBEDO = col;
	AO = final_ao;
	AO_LIGHT_AFFECT = 0.65;
	// Strictly matte sintered Martian regolith-basalt mineral finish (ZERO wet/plastic sheen!)
	ROUGHNESS = clamp(roughness_base + (1.0 - groove) * 0.05 * bead_mask + (fine - 0.5) * 0.06 + micro_pit * 0.04, 0.88, 0.96);
	METALLIC = 0.0;
	SPECULAR = 0.08;
}
