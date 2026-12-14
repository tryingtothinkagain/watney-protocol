shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Hyper-realistic multi-scale world-space PBR Martian regolith driven by genuine
// NASA MRO HiRISE Frankot-Chellappa 2D Fourier Photoclinometry (Shape-from-Shading):
//  - Co-registered 4K de-shaded intrinsic ferric albedo (arcadia_hirise_albedo.jpg)
//  - Co-registered 4K SfS tangent-space normal map (arcadia_hirise_sfs_normal.png:
//    +R = East (+X), +G = North (-Z), +B = Up (+Y)) capturing real sub-meter Martian
//    TARs, aeolian ripples, polygonal permafrost troughs, and secondary crater rims
//  - Millimeter-sharp rotated procedural close/mid regolith upscaling (zero axial grids,
//    circular Voronoi basalt pebbles, fine wind ripples, compacted outpost pad, crater strata)
//  - Seamless 10 km Martian atmospheric dust haze matching mars_sky.gdshader 1:1.

// Backward-compatible Martian surface palette uniforms
uniform vec3 dust_light : source_color = vec3(0.66, 0.44, 0.29);
uniform vec3 regolith_mid : source_color = vec3(0.52, 0.33, 0.21);
uniform vec3 basalt_dark : source_color = vec3(0.28, 0.20, 0.16);
uniform vec3 pebble_color : source_color = vec3(0.23, 0.18, 0.15);
uniform vec3 hardpan_pale : source_color = vec3(0.71, 0.56, 0.43);
uniform vec3 bedrock_dark : source_color = vec3(0.21, 0.16, 0.14);
uniform vec3 pad_compacted : source_color = vec3(0.45, 0.30, 0.20);

uniform float ripple_strength : hint_range(0.0, 1.0) = 0.32;
uniform float micro_normal_strength : hint_range(0.0, 0.6) = 0.22;

// Graded outpost pad zone (matching H1/H2/H3 footprint & EVA north apron)
uniform float pad_x_half = 48.0;
uniform float pad_z_min = -18.0;
uniform float pad_z_max = 22.0;

// Starship Landing Pad + ICON Project Olympus flat circular pad
uniform vec2 starship_pad_xz = vec2(180.0, 300.0);
uniform float starship_pad_radius = 36.0;

// Real NASA MRO HiRISE co-registered 4K de-shaded albedo & SfS normal map (2 m/px over 8,192 m)
uniform sampler2D hirise_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_albedo = false;
uniform sampler2D hirise_sfs_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_sfs_normal = false;
uniform float hirise_world_size = 8192.0;
uniform float hirise_blend_strength : hint_range(0.0, 1.0) = 0.96;
uniform float sfs_normal_strength : hint_range(0.0, 3.0) = 1.65;

// Seamless Martian atmospheric dust haze (compatible with site_builder.gd & MarsClock)
uniform float day_t : hint_range(0.0, 1.0) = 1.0;
uniform float twilight_t : hint_range(0.0, 1.0) = 0.0;
uniform vec3 haze_color : source_color = vec3(0.84, 0.57, 0.38);
uniform vec3 haze_twilight_color : source_color = vec3(0.64, 0.35, 0.24);
uniform vec3 haze_night_color : source_color = vec3(0.022, 0.024, 0.038);
uniform float haze_start : hint_range(50.0, 2000.0) = 380.0;
uniform float haze_end : hint_range(800.0, 14000.0) = 9600.0;
uniform float haze_strength : hint_range(0.0, 1.0) = 0.96;
uniform vec3 sun_direction = vec3(0.4, 0.6, -0.5);

varying vec3 v_world_pos;
varying vec3 v_world_normal;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.53);
	return fract(p.x * p.y);
}

vec2 hash22(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.xx + p3.yz) * p3.zy);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// 2-octave rotated FBM for fast mid/far features (zero axial grid lines)
float fbm2(vec2 p) {
	const mat2 rot = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	float sum = 0.62 * vnoise(p);
	p = rot * p * 2.09 + vec2(11.3, 5.7);
	sum += 0.38 * vnoise(p);
	return sum;
}

// 3-octave rotated FBM eliminates axial grid artifacts at all distances
float fbm3(vec2 p) {
	const mat2 rot = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	float sum = 0.0;
	float amp = 0.54;
	for (int i = 0; i < 3; i++) {
		sum += amp * vnoise(p);
		p = rot * p * 2.07 + vec2(13.1, 7.7);
		amp *= 0.48;
	}
	return sum;
}

// Organic domain-warped round basalt pebble mask (zero square pixels or lattice rows!)
float pebble_scatter(vec2 p) {
	const mat2 rot = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	vec2 rp = rot * p;
	// Organic domain warp breaks any periodic grid alignment at grazing ground angles
	rp += vec2(vnoise(rp * 0.37 + vec2(3.1, 8.7)), vnoise(rp * 0.37 + vec2(17.4, 2.9))) * 1.15;
	vec2 cell = floor(rp);
	vec2 f = fract(rp);
	vec2 rnd = hash22(cell);
	float has_rock = step(0.68, hash21(cell + vec2(19.7, 43.1)));
	vec2 center = vec2(0.22) + rnd * 0.56;
	float rad = mix(0.10, 0.22, hash21(cell + vec2(5.3, 11.9)));
	float d = length(f - center);
	return (1.0 - smoothstep(rad * 0.50, rad, d)) * has_rock;
}

// Smooth signed distance to the graded outpost pad box (negative inside, positive outside)
float pad_signed_dist(vec2 xz) {
	vec2 center = vec2(0.0, (pad_z_min + pad_z_max) * 0.5);
	vec2 half_ext = vec2(pad_x_half, (pad_z_max - pad_z_min) * 0.5);
	vec2 q = abs(xz - center) - half_ext;
	return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0);
}

// Subtle realistic twin-wheel rover track mask along the north EVA apron and south service lane
float rover_track_mask(vec2 xz, float pad_mask, float mid_fade) {
	if (pad_mask < 0.01 || mid_fade < 0.01) {
		return 0.0;
	}
	float drift_n = (vnoise(vec2(xz.x * 0.045, 3.1)) - 0.5) * 1.65;
	float z_n = xz.y - (14.2 + drift_n);
	float rut_n1 = exp(-pow((z_n - 0.92) / 0.28, 2.0));
	float rut_n2 = exp(-pow((z_n + 0.92) / 0.28, 2.0));
	float lane_n = (rut_n1 + rut_n2) * smoothstep(46.0, 34.0, abs(xz.x));

	float drift_s = (vnoise(vec2(xz.x * 0.038 + 9.4, 7.2)) - 0.5) * 1.9;
	float z_s = xz.y - (-11.8 + drift_s);
	float rut_s1 = exp(-pow((z_s - 0.90) / 0.30, 2.0));
	float rut_s2 = exp(-pow((z_s + 0.90) / 0.30, 2.0));
	float lane_s = (rut_s1 + rut_s2) * smoothstep(44.0, 32.0, abs(xz.x)) * 0.65;

	float tread = 0.78 + 0.22 * sin(xz.x * 18.0 + vnoise(xz * 1.8) * 1.4);
	float wear_break = smoothstep(0.20, 0.72, vnoise(xz * 0.14 + vec2(4.1, 8.7)));
	return clamp((lane_n + lane_s) * wear_break * tread * pad_mask * mid_fade, 0.0, 1.0);
}

// Rotated close-to-mid height function for sub-meter Martian aeolian ripples, clods, and fine gravel
float regolith_height(vec2 xz, float close_fade, float mid_fade, float ripple_damp) {
	const mat2 r1 = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	const mat2 r2 = mat2(vec2(0.36, -0.93), vec2(0.93, 0.36));

	// Anisotropic fine Martian sand ripples (2-6 m wavelength, organic domain warp)
	vec2 warp = vec2(vnoise(r1 * xz * 0.17 + vec2(4.2, 9.1)), vnoise(r2 * xz * 0.17 + vec2(19.3, 2.7))) - 0.5;
	vec2 rp = xz + warp * 2.15;
	float wave_coord = rp.x * 1.42 + rp.y * 0.88;
	float ripple_patch = smoothstep(0.28, 0.70, vnoise(r1 * xz * 0.085 + vec2(7.3, 1.9)));
	float raw_wave = sin(wave_coord * 2.25 + vnoise(r2 * rp * 0.62) * 2.4) * 0.5 + 0.5;
	float ripples = pow(raw_wave, 1.42) * ripple_patch * ripple_strength * ripple_damp * mid_fade;

	// Domain-warped crusty regolith clods & gravelly lag (zero grazing-angle lattice rows)
	float clods = fbm2(r1 * xz * 1.65 + warp * 1.6) * 0.17 * mid_fade;

	// Domain-warped millimeter grit & basalt pebble micro-relief at boot range
	float grit = 0.0;
	if (close_fade > 0.002) {
		vec2 gp = r2 * xz * 7.8 + warp * 1.8;
		grit = (vnoise(gp) * 0.11 + vnoise(r1 * gp * 2.45) * 0.055) * close_fade;
	}
	return ripples + clods + grit;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 xz = v_world_pos.xz;
	vec3 view_pos = (VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz;
	float cam_dist = length(view_pos);

	// Clean anti-aliased distance LOD fades (zero shimmer or muddiness at 300 m Cam 01 orbit)
	float close_fade = 1.0 - smoothstep(8.0, 28.0, cam_dist);
	float mid_fade = 1.0 - smoothstep(26.0, 95.0, cam_dist);
	float far_detail = 1.0 - smoothstep(320.0, 1600.0, cam_dist);

	vec3 wn = normalize(v_world_normal);
	float slope = clamp(1.0 - wn.y, 0.0, 1.0);
	float steep_mask = smoothstep(0.10, 0.34, slope);
	float cliff_mask = smoothstep(0.22, 0.50, slope);

	const mat2 rot_a = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	const mat2 rot_b = mat2(vec2(0.36, -0.93), vec2(0.93, 0.36));

	// --- 1. COHESIVE ARCADIA PLANITIA BASE PALETTE (ZERO BLOTCHES) ---
	vec2 wind_uv = vec2(xz.x * 0.0020 + xz.y * 0.0012, -xz.x * 0.0008 + xz.y * 0.0032);
	float basin_tone = fbm3(wind_uv + vec2(3.1, 8.4));
	float regional_var = fbm2(rot_a * xz * 0.0065 + vec2(14.7, 2.3));

	// Rotated local micro-variation (zero axial grid lines!)
	float fine_patch = fbm2(rot_a * xz * 0.18 + vec2(3.7, 11.4));
	float fine_grain = mix(0.5, vnoise(rot_a * xz * 3.9), mid_fade);
	float micro_grain = mix(0.5, vnoise(rot_b * xz * 15.5), close_fade);

	// Organic circular dark basalt pebbles up close only (zero square pixel dots!)
	float pebble_a = 0.0;
	float pebble_b = 0.0;
	if (mid_fade > 0.002) {
		pebble_a = pebble_scatter(xz * 2.1 + vec2(7.4, 3.2)) * mid_fade;
	}
	if (close_fade > 0.002) {
		pebble_b = pebble_scatter(rot_b * xz * 6.8 + vec2(13.1, 29.4)) * close_fade;
	}

	// Cohesive dusty butterscotch-ochre Arcadia Planitia base (authentic Curiosity/Perseverance tone)
	float dust_index = clamp(basin_tone * 0.58 + regional_var * 0.42, 0.0, 1.0);
	vec3 col = mix(regolith_mid * 0.94, dust_light * 0.96, smoothstep(0.22, 0.78, dust_index));
	col *= mix(vec3(0.96, 0.94, 0.93), vec3(1.04, 1.02, 0.99), basin_tone);

	// Graded Outpost Pad & Starship Olympus Pad masks
	float pad_edge_wobble = (fbm2(rot_a * xz * 0.085 + vec2(5.2, 12.6)) - 0.5) * 3.6;
	float pad_sd = pad_signed_dist(xz) + pad_edge_wobble;
	float pad_mask = 1.0 - smoothstep(-2.0, 7.0, pad_sd);

	float sp_dist = length(xz - starship_pad_xz);
	float starship_mask = 1.0 - smoothstep(starship_pad_radius - 2.0, starship_pad_radius + 16.0, sp_dist);
	float any_pad_mask = max(pad_mask, starship_mask);

	// --- 2. REAL NASA MRO HiRISE CO-REGISTERED 4K DE-SHADED ALBEDO ---
	// Exact (x, z) -> (u, v) co-registration matching MarsLandscapeBuilder.sample_terrain_height(x, z)
	float hirise_edge = max(abs(xz.x), abs(xz.y));
	float hirise_domain = 1.0 - smoothstep(hirise_world_size * 0.463, hirise_world_size * 0.498, hirise_edge);
	vec2 hirise_uv = clamp(xz / hirise_world_size + vec2(0.5), vec2(0.00025), vec2(0.99975));

	if (has_hirise_albedo && hirise_domain > 0.001) {
		vec3 nasa_alb = texture(hirise_albedo_tex, hirise_uv).rgb;
		// Calibrate subtly toward dusty butterscotch-terracotta under ACES tonemapping
		// (prevents over-saturated orange cast while preserving real HiRISE reflectance detail)
		float alb_lum = dot(nasa_alb, vec3(0.299, 0.587, 0.114));
		nasa_alb = mix(vec3(alb_lum), nasa_alb, 0.82) * vec3(0.99, 1.05, 1.12);
		// Subtle close-range texture enrichment so 2 m/px orbital texels stay crisp at boot range
		float local_detail = mix(1.0, 0.94 + fine_patch * 0.12, mid_fade * 0.72);
		vec3 nasa_upscaled = nasa_alb * local_detail;
		float nasa_w = hirise_domain * hirise_blend_strength;
		col = mix(col, nasa_upscaled, nasa_w);
	}

	// --- 3. GRADED / COMPACTED OUTPOST PAD & ROVER TRACKS ---
	// Smooth, natural compacted earth (rotated FBM, zero directional striping!)
	float grade_var = fbm2(rot_b * xz * 0.22 + vec2(9.1, 4.3));
	vec3 compacted_col = mix(col * 0.89, pad_compacted, 0.24 + grade_var * 0.12);
	col = mix(col, compacted_col, pad_mask * 0.62);

	// Subtle wheel ruts along the north EVA apron and south service lane
	float tracks = rover_track_mask(xz, pad_mask, mid_fade);
	col = mix(col, basalt_dark * 1.06, tracks * 0.28);

	// --- 4. CLOSE/MID AEOLIAN WIND RIPPLES (suppressed on compacted pads & steep cliffs) ---
	float ripple_damp = (1.0 - any_pad_mask * 0.88) * (1.0 - steep_mask * 0.85);
	if (mid_fade > 0.002 && ripple_damp > 0.01) {
		vec2 r_warp = vec2(vnoise(rot_a * xz * 0.17 + vec2(4.2, 9.1)), vnoise(rot_b * xz * 0.17 + vec2(19.3, 2.7))) - 0.5;
		vec2 rp = xz + r_warp * 2.15;
		float r_wave = sin((rp.x * 1.42 + rp.y * 0.88) * 2.25 + vnoise(rot_b * rp * 0.62) * 2.4) * 0.5 + 0.5;
		float r_mask = smoothstep(0.28, 0.70, vnoise(rot_a * xz * 0.085 + vec2(7.3, 1.9))) * mid_fade * ripple_damp;
		col = mix(col, dust_light * 1.04, (1.0 - r_wave) * 0.10 * r_mask);
		col = mix(col, basalt_dark * 1.15, pow(r_wave, 2.2) * 0.08 * r_mask);
	}

	// --- 5. SLOPE-AWARE STRATIFIED CRATER ESCARPMENTS & SCREE TALUS ---
	float strata_warp = fbm2(rot_a * xz * 0.0075 + vec2(2.1, 6.8)) * 4.5 + fbm2(rot_b * xz * 0.032) * 1.1;
	float strata_y = v_world_pos.y + strata_warp;
	float band_a = sin(strata_y * 0.85) * 0.5 + 0.5;
	float band_b = sin(strata_y * 2.35 + 1.4) * 0.5 + 0.5;
	float band_c = vnoise(vec2(strata_y * 0.65, (xz.x + xz.y) * 0.015));
	float strata_mix = clamp(band_a * 0.45 + band_b * 0.30 + band_c * 0.25, 0.0, 1.0);

	float talus_streak = fbm2(vec2((xz.x + xz.y) * 0.055, v_world_pos.y * 0.085));
	vec3 talus_col = mix(basalt_dark * 0.98, regolith_mid * 0.88, talus_streak * 0.65);

	vec3 cliff_col = mix(bedrock_dark, basalt_dark * 1.15, smoothstep(0.22, 0.58, strata_mix));
	cliff_col = mix(cliff_col, hardpan_pale * 0.88, smoothstep(0.74, 0.93, strata_mix) * 0.48);
	cliff_col = mix(cliff_col, regolith_mid * 0.90, smoothstep(0.42, 0.68, band_a) * 0.26);

	col = mix(col, talus_col, steep_mask * 0.54);
	col = mix(col, cliff_col, cliff_mask * 0.84);

	// --- 6. CLOSE-RANGE MICRO REGOLITH GRAIN & ROUND BASALT PEBBLES ---
	col *= 0.96 + fine_grain * 0.08;
	col *= 1.0 + (micro_grain - 0.5) * 0.07 * close_fade;
	col = mix(col, pebble_color, clamp((pebble_a * 0.22 + pebble_b * 0.24) * (1.0 - any_pad_mask * 0.55), 0.0, 0.38));

	// --- 7. REAL NASA HiRISE PHOTOCLINOMETRY (SfS) 4K NORMALS + MICRO-RELIEF NORMALS ---
	vec3 perturbed_wn = wn;
	float up_mask = smoothstep(0.45, 0.88, wn.y);

	// 7a. Real NASA HiRISE Frankot-Chellappa SfS 4K normal map:
	// OpenGL tangent convention: +R = East (+X), +G = North (-Z), +B = Up (+Y), neutral [128,128,255] outside swath.
	// Unpacks cleanly to world-space slope perturbation: vec3(tn.x, 0.0, -tn.y) / max(tn.z, 0.30).
	float sfs_slope_mag = 0.0;
	if (has_hirise_sfs_normal && hirise_domain > 0.001) {
		vec3 sfs_tn = texture(hirise_sfs_normal_tex, hirise_uv).rgb * 2.0 - 1.0;
		vec3 sfs_delta = vec3(sfs_tn.x, 0.0, -sfs_tn.y) / max(sfs_tn.z, 0.30);
		float sfs_dist_fade = 1.0 - smoothstep(1400.0, 3800.0, cam_dist);
		float sfs_w = hirise_domain * (1.0 - any_pad_mask) * sfs_normal_strength * sfs_dist_fade;
		perturbed_wn = normalize(perturbed_wn + sfs_delta * sfs_w);
		sfs_slope_mag = length(sfs_tn.xy) * hirise_domain * (1.0 - any_pad_mask);
	}

	// 7b. Close-to-mid analytical micro-normals (aeolian sand ripples, clods, boot-range grit)
	if (mid_fade > 0.002 && up_mask > 0.01) {
		float eps = mix(0.055, 0.28, smoothstep(8.0, 75.0, cam_dist));
		float h0 = regolith_height(xz, close_fade, mid_fade, ripple_damp);
		float hx = regolith_height(xz + vec2(eps, 0.0), close_fade, mid_fade, ripple_damp);
		float hz = regolith_height(xz + vec2(0.0, eps), close_fade, mid_fade, ripple_damp);
		vec2 grad = vec2(hx - h0, hz - h0) / eps;
		float track_bump = tracks * 0.22;
		perturbed_wn = normalize(
			perturbed_wn
			+ vec3(-grad.x, 0.0, -grad.y) * (0.26 + micro_normal_strength) * up_mask
			+ vec3(0.0, 0.0, (vnoise(rot_a * xz * 4.5) - 0.5) * track_bump)
		);
	}

	// 7c. Sedimentary cliff ledge normal perturbation on steep crater/scarp escarpments
	if (steep_mask > 0.01) {
		float ledge_deriv = cos(strata_y * 0.85) * 0.26 + cos(strata_y * 2.35 + 1.4) * 0.20;
		vec3 ledge_n = vec3(0.0, ledge_deriv * steep_mask * (0.45 + 0.55 * far_detail), 0.0);
		perturbed_wn = normalize(perturbed_wn + ledge_n);
	}

	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// --- 8. REALISTIC PBR ROUGHNESS ---
	float basalt_gloss = clamp(pebble_a * 0.55 + pebble_b * 0.45 + cliff_mask * 0.68 + sfs_slope_mag * 0.24, 0.0, 1.0);
	float rough = mix(0.95, 0.76, basalt_gloss);
	rough = mix(rough, 0.90, pad_mask * 0.45);
	rough += (fine_grain - 0.5) * 0.05 + (micro_grain - 0.5) * 0.04 * close_fade;

	// --- 9. SEAMLESS MARTIAN ATMOSPHERIC DUST HAZE (MATCHES mars_sky.gdshader 1:1 AT HORIZON) ---
	float dist_t = clamp((cam_dist - haze_start) / max(1.0, haze_end - haze_start), 0.0, 1.0);
	float height_thin = clamp(1.0 - max(v_world_pos.y, 0.0) * 0.0022, 0.74, 1.0);
	float exp_haze = 1.0 - exp(-(dist_t * sqrt(dist_t)) * 2.75 * height_thin);
	float rim_seal = smoothstep(0.76, 0.98, dist_t);
	float haze_f = clamp(max(exp_haze * haze_strength, rim_seal), 0.0, 1.0);

	// Live atmospheric horizon dust color (night -> amber twilight -> butterscotch midday)
	vec3 active_haze = mix(haze_night_color, haze_twilight_color, clamp(twilight_t * 1.15, 0.0, 1.0));
	active_haze = mix(active_haze, haze_color, day_t);

	// Match mars_sky.gdshader's exact Mie forward-scattering solar halo at the horizon (zero horizon hairline!)
	vec3 cam_world_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 view_dir_w = normalize(v_world_pos - cam_world_pos);
	float sun_align = max(dot(view_dir_w, normalize(sun_direction)), 0.0);
	float halo_wide = pow(sun_align, 6.0) * 0.22;
	float halo_tight = pow(sun_align, 48.0) * 0.42;
	vec3 sun_halo_col = mix(vec3(0.95, 0.89, 0.80), vec3(0.42, 0.62, 0.82), twilight_t * 0.82);
	vec3 final_haze = active_haze + sun_halo_col * (halo_wide + halo_tight) * day_t;

	float transmit = 1.0 - haze_f;
	ALBEDO = col * transmit;
	ROUGHNESS = clamp(mix(rough, 0.98, haze_f), 0.74, 0.98);
	METALLIC = 0.0;
	SPECULAR = mix(0.24, 0.0, haze_f);
	EMISSION = final_haze * haze_f;
}
