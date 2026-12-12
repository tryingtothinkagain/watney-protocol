shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Hyper-realistic multi-scale world-space procedural PBR Martian regolith
// (Arcadia Planitia / Perseverance / Curiosity palette: iron-oxide ferric dust,
// pale wind-scoured hardpan & sulfate crust, dark weathered volcanic basalt gravel/lag,
// aeolian wind ripples, graded/compacted outpost pad with subtle rover tracks,
// slope-aware stratified basaltic escarpments, and seamless horizon atmospheric dust haze).

// Backward-compatible Martian surface palette uniforms
uniform vec3 dust_light : source_color = vec3(0.67, 0.41, 0.25);
uniform vec3 regolith_mid : source_color = vec3(0.50, 0.29, 0.17);
uniform vec3 basalt_dark : source_color = vec3(0.25, 0.17, 0.13);
uniform vec3 pebble_color : source_color = vec3(0.20, 0.15, 0.12);
uniform vec3 hardpan_pale : source_color = vec3(0.73, 0.55, 0.40);
uniform vec3 bedrock_dark : source_color = vec3(0.19, 0.14, 0.12);
uniform vec3 pad_compacted : source_color = vec3(0.43, 0.27, 0.18);

uniform float ripple_strength : hint_range(0.0, 1.0) = 0.36;
uniform float micro_normal_strength : hint_range(0.0, 0.6) = 0.20;

// Graded outpost pad zone (matching H1/H2/H3 footprint & EVA north apron)
uniform float pad_x_half = 48.0;
uniform float pad_z_min = -18.0;
uniform float pad_z_max = 22.0;

// Real NASA MRO HiRISE Arcadia Planitia co-registered 4K orbital albedo (2 m/px over 8,192 m)
uniform sampler2D hirise_albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform bool has_hirise_albedo = false;
uniform float hirise_world_size = 8192.0;
uniform float hirise_blend_strength : hint_range(0.0, 1.0) = 0.92;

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

// 2-octave rotated FBM for fast mid/far features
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
	// Dual wheel ruts ~1.85 m track gauge
	float rut_n1 = exp(-pow((z_n - 0.92) / 0.28, 2.0));
	float rut_n2 = exp(-pow((z_n + 0.92) / 0.28, 2.0));
	float lane_n = (rut_n1 + rut_n2) * smoothstep(46.0, 34.0, abs(xz.x));

	// Second subtle curved service track along the south side of the habs
	float drift_s = (vnoise(vec2(xz.x * 0.038 + 9.4, 7.2)) - 0.5) * 1.9;
	float z_s = xz.y - (-11.8 + drift_s);
	float rut_s1 = exp(-pow((z_s - 0.90) / 0.30, 2.0));
	float rut_s2 = exp(-pow((z_s + 0.90) / 0.30, 2.0));
	float lane_s = (rut_s1 + rut_s2) * smoothstep(44.0, 32.0, abs(xz.x)) * 0.65;

	// Subtle tire chevron/tread modulation visible up close
	float tread = 0.78 + 0.22 * sin(xz.x * 18.0 + vnoise(xz * 1.8) * 1.4);
	float wear_break = smoothstep(0.20, 0.72, vnoise(xz * 0.14 + vec2(4.1, 8.7)));
	return clamp((lane_n + lane_s) * wear_break * tread * pad_mask * mid_fade, 0.0, 1.0);
}

// Height function for Martian aeolian wind ripples + soil clods + fine gritty micro-relief
float regolith_height(vec2 xz, float close_fade, float mid_fade, float ripple_damp) {
	// Broad gentle wind-blown dune drift
	float broad = fbm2(xz * 0.052) * 0.28;

	// Anisotropic aeolian sand ripples oriented perpendicular to prevailing ENE-WSW winds
	vec2 warp = vec2(vnoise(xz * 0.17 + vec2(4.2, 9.1)), vnoise(xz * 0.17 + vec2(19.3, 2.7))) - 0.5;
	vec2 rp = xz + warp * 2.25;
	float wave_coord = rp.x * 1.42 + rp.y * 0.88;
	float ripple_patch = smoothstep(0.30, 0.72, vnoise(xz * 0.085 + vec2(7.3, 1.9)));
	float raw_wave = sin(wave_coord * 2.20 + vnoise(rp * 0.62) * 2.5) * 0.5 + 0.5;
	// Asymmetric windward/leeward Martian ripple profile
	float ripples = pow(raw_wave, 1.42) * ripple_patch * ripple_strength * ripple_damp * mid_fade;

	// Mid-scale crusty regolith clods & gravelly lag
	float clods = vnoise(xz * 1.95) * 0.20 * mid_fade;

	// Fine grit & basalt pebble bumps up close
	float grit = 0.0;
	if (close_fade > 0.002) {
		grit = (vnoise(xz * 9.2) * 0.12 + vnoise(xz * 23.5) * 0.06) * close_fade;
	}
	return broad + ripples + clods + grit;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 xz = v_world_pos.xz;
	vec3 view_pos = (VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz;
	float cam_dist = length(view_pos);

	// Distance-based LOD fades to eliminate shimmer and save ALU at horizon distances
	float close_fade = 1.0 - smoothstep(10.0, 34.0, cam_dist);
	float mid_fade = 1.0 - smoothstep(45.0, 155.0, cam_dist);
	float far_detail = 1.0 - smoothstep(280.0, 1250.0, cam_dist);

	vec3 wn = normalize(v_world_normal);
	float slope = clamp(1.0 - wn.y, 0.0, 1.0);
	float steep_mask = smoothstep(0.08, 0.34, slope);
	float cliff_mask = smoothstep(0.22, 0.52, slope);

	// --- 1. MULTI-SCALE GEOLOGICAL BASINS (zero tiling from 1m to 2.6km) ---
	// Continental / basin scale (~150-450m geological provinces & wind streaks)
	vec2 wind_uv = vec2(xz.x * 0.0024 + xz.y * 0.0014, -xz.x * 0.0009 + xz.y * 0.0038);
	float basin_tone = fbm3(wind_uv + vec2(3.1, 8.4));
	float regional_var = fbm2(xz * 0.0095 + vec2(14.7, 2.3));

	// Meso-scale domain-warped dust sheets vs dark basaltic lag flats (~15-60m)
	vec2 macro_warp = vec2(vnoise(xz * 0.021), vnoise(xz * 0.021 + vec2(17.3, 5.1))) * 10.5;
	float macro_dust = fbm3((xz + macro_warp) * 0.026);
	float mid_patch = fbm2(xz * 0.14 + vec2(3.7, 11.4));

	// Pale wind-scoured hardpan / sulfate caliche exposures in flat low-dust pockets
	float hardpan_noise = fbm2((xz + macro_warp * 0.45) * 0.045 + vec2(29.2, 13.8));
	float hardpan_mask = smoothstep(0.64, 0.84, hardpan_noise) * (1.0 - steep_mask) * smoothstep(0.32, 0.70, regional_var);

	// Fine & micro regolith grain
	float fine_grain = mix(0.5, vnoise(xz * 3.8), mid_fade);
	float micro_grain = mix(0.5, vnoise(xz * 16.5), close_fade);

	// Scattered dark volcanic basalt gravel & pebbles (two scales, strictly anti-aliased)
	float pebble_a = 0.0;
	float pebble_b = 0.0;
	if (mid_fade > 0.002) {
		pebble_a = smoothstep(0.74, 0.91, vnoise(xz * 5.4 + vec2(21.4, 8.9))) * mid_fade;
	}
	if (close_fade > 0.002) {
		pebble_b = smoothstep(0.79, 0.95, hash21(floor(xz * 22.0))) * close_fade;
	}
	float rock_lag = smoothstep(0.54, 0.80, 1.0 - macro_dust) * smoothstep(0.40, 0.76, mid_patch);

	// --- 2. MARTIAN BASE PALETTE ---
	// Combine continental basin variation with meso dust & gravel flats
	float dust_index = clamp(macro_dust * 0.62 + basin_tone * 0.26 + regional_var * 0.12, 0.0, 1.0);
	vec3 col = mix(basalt_dark, regolith_mid, smoothstep(0.22, 0.58, dust_index));
	col = mix(col, dust_light, smoothstep(0.52, 0.84, dust_index * 0.68 + mid_patch * 0.38));

	// Pale sulfate / wind-scoured hardpan patches (authentic Perseverance / Arcadia Planitia geology)
	col = mix(col, hardpan_pale, hardpan_mask * 0.48);

	// Broad subtle color drift over kilometer scales so distant plains read with rich photographic depth
	vec3 basin_tint = mix(vec3(0.90, 0.86, 0.84), vec3(1.10, 1.03, 0.96), basin_tone);
	col *= basin_tint;

	// --- 2b. REAL NASA MRO HiRISE ORBITAL ALBEDO + MILLIMETER PBR UPSCALING ---
	// Exact (x, z) -> (u, v) co-registration matching MarsLandscapeBuilder.sample_terrain_height(x, z):
	// u = x / hirise_world_size + 0.5, v = z / hirise_world_size + 0.5 over [-4096..+4096] m.
	float pad_edge_wobble = (fbm2(xz * 0.095 + vec2(5.2, 12.6)) - 0.5) * 4.2;
	float pad_sd = pad_signed_dist(xz) + pad_edge_wobble;
	float pad_mask = 1.0 - smoothstep(-2.5, 6.5, pad_sd);

	if (has_hirise_albedo) {
		float hirise_edge = max(abs(xz.x), abs(xz.y));
		float hirise_domain = 1.0 - smoothstep(hirise_world_size * 0.463, hirise_world_size * 0.498, hirise_edge);
		if (hirise_domain > 0.001) {
			vec2 hirise_uv = clamp(xz / hirise_world_size + vec2(0.5), vec2(0.00025), vec2(0.99975));
			vec3 nasa_alb = texture(hirise_albedo_tex, hirise_uv).rgb;
			// Break up 2 m/px orbital texels at boot range with subtle high-frequency procedural contrast
			float local_detail = mix(1.0, 0.88 + mid_patch * 0.24, mid_fade * 0.72);
			vec3 nasa_upscaled = nasa_alb * local_detail;
			// Gently attenuate ~50% over the graded hab pad so rover wheel tracks & compacted regolith stay crisp
			float nasa_w = hirise_domain * hirise_blend_strength * (1.0 - pad_mask * 0.50);
			col = mix(col, nasa_upscaled, nasa_w);
		}
	}

	// --- 3. GRADED / COMPACTED OUTPOST PAD ZONE ---
	// Slightly darker wheel-compacted & graded iron-oxide earth inside the outpost apron
	float grade_drag = vnoise(vec2(xz.x * 0.12, xz.y * 1.45)) * 0.5 + vnoise(vec2(xz.x * 0.55, xz.y * 0.18)) * 0.5;
	vec3 pad_col = mix(pad_compacted, regolith_mid * 0.94, grade_drag * 0.55 + macro_dust * 0.35);
	pad_col = mix(pad_col, dust_light * 0.88, smoothstep(0.58, 0.86, mid_patch) * 0.25);
	col = mix(col, pad_col, pad_mask * 0.72);

	// Subtle rover & loader wheel ruts along the north EVA apron and south service lane
	float tracks = rover_track_mask(xz, pad_mask, mid_fade);
	col = mix(col, basalt_dark * 1.06, tracks * 0.34);

	// --- 4. AEOLIAN WIND RIPPLES (suppressed on compacted outpost pad & steep cliffs) ---
	float ripple_damp = (1.0 - pad_mask * 0.82) * (1.0 - steep_mask * 0.85);
	if (mid_fade > 0.002 && ripple_damp > 0.01) {
		vec2 r_warp = vec2(vnoise(xz * 0.17 + vec2(4.2, 9.1)), vnoise(xz * 0.17 + vec2(19.3, 2.7))) - 0.5;
		vec2 rp = xz + r_warp * 2.25;
		float r_wave = sin((rp.x * 1.42 + rp.y * 0.88) * 2.20 + vnoise(rp * 0.62) * 2.5) * 0.5 + 0.5;
		float r_mask = smoothstep(0.30, 0.72, vnoise(xz * 0.085 + vec2(7.3, 1.9))) * mid_fade * ripple_damp;
		// Brighter fine ochre dust gathers in ripple troughs; coarser dark basalt sand caps crests
		col = mix(col, dust_light * 1.06, (1.0 - r_wave) * 0.18 * r_mask);
		col = mix(col, basalt_dark * 1.15, pow(r_wave, 2.2) * 0.14 * r_mask);
	}

	// --- 5. SLOPE-AWARE STRATIFIED BASALTIC ESCARPMENTS & SCREE TALUS ---
	float strata_warp = fbm2(xz * 0.0075 + vec2(2.1, 6.8)) * 4.5 + fbm2(xz * 0.032) * 1.1;
	float strata_y = v_world_pos.y + strata_warp;
	float band_a = sin(strata_y * 0.85) * 0.5 + 0.5;
	float band_b = sin(strata_y * 2.35 + 1.4) * 0.5 + 0.5;
	float band_c = vnoise(vec2(strata_y * 0.65, xz.x * 0.015 + xz.y * 0.015));
	float strata_mix = clamp(band_a * 0.45 + band_b * 0.30 + band_c * 0.25, 0.0, 1.0);

	// Scree talus streaks running down moderate mesa/crater flanks
	float talus_streak = fbm2(vec2((xz.x + xz.y) * 0.055, v_world_pos.y * 0.085));
	vec3 talus_col = mix(basalt_dark * 0.96, regolith_mid * 0.86, talus_streak * 0.65);

	// Dark stratified volcanic bedrock bands on steep escarpments (alternating basalt, rust tuff, pale sulfate)
	vec3 cliff_col = mix(bedrock_dark, basalt_dark * 1.15, smoothstep(0.22, 0.58, strata_mix));
	cliff_col = mix(cliff_col, hardpan_pale * 0.78, smoothstep(0.76, 0.94, strata_mix) * 0.42);
	cliff_col = mix(cliff_col, regolith_mid * 0.88, smoothstep(0.42, 0.68, band_a) * 0.28);

	col = mix(col, talus_col, steep_mask * 0.58);
	col = mix(col, cliff_col, cliff_mask * 0.84);

	// --- 6. DARK BASALT GRAVEL LAG & MICRO GRIT ---
	col = mix(col, basalt_dark * 1.06, rock_lag * (1.0 - pad_mask * 0.65) * 0.40 * (0.45 + 0.55 * far_detail));
	col *= 0.94 + fine_grain * 0.12;
	col *= 1.0 + (micro_grain - 0.5) * 0.09 * close_fade;
	col = mix(col, pebble_color, clamp((pebble_a * 0.40 + pebble_b * 0.28) * (1.0 - pad_mask * 0.55), 0.0, 0.54));

	// --- 7. ANALYTICAL MULTI-OCTAVE NORMAL PERTURBATION ---
	vec3 perturbed_wn = wn;
	float up_mask = smoothstep(0.48, 0.90, wn.y);

	if (mid_fade > 0.002 && up_mask > 0.01) {
		float eps = mix(0.055, 0.30, smoothstep(10.0, 80.0, cam_dist));
		float h0 = regolith_height(xz, close_fade, mid_fade, ripple_damp);
		float hx = regolith_height(xz + vec2(eps, 0.0), close_fade, mid_fade, ripple_damp);
		float hz = regolith_height(xz + vec2(0.0, eps), close_fade, mid_fade, ripple_damp);
		vec2 grad = vec2(hx - h0, hz - h0) / eps;
		// Track rut groove depression normal contribution
		float track_bump = tracks * 0.22;
		perturbed_wn = normalize(perturbed_wn + vec3(-grad.x, 0.0, -grad.y) * (0.28 + micro_normal_strength) * up_mask + vec3(0.0, 0.0, (vnoise(xz * 4.5) - 0.5) * track_bump));
	} else if (far_detail > 0.002 && up_mask > 0.01) {
		// Cheap single-octave broad macro undulation normal for mid-far rolling plains
		float eps_f = 1.8;
		float hf0 = vnoise(xz * 0.048);
		float hfx = vnoise((xz + vec2(eps_f, 0.0)) * 0.048);
		float hfz = vnoise((xz + vec2(0.0, eps_f)) * 0.048);
		vec2 fgrad = vec2(hfx - hf0, hfz - hf0) / eps_f;
		perturbed_wn = normalize(perturbed_wn + vec3(-fgrad.x, 0.0, -fgrad.y) * 0.65 * up_mask * far_detail);
	}

	// Sedimentary cliff ledge normal perturbation on steep mesa/crater escarpments
	if (steep_mask > 0.01) {
		float ledge_deriv = cos(strata_y * 0.85) * 0.24 + cos(strata_y * 2.35 + 1.4) * 0.18;
		vec3 ledge_n = vec3(0.0, ledge_deriv * steep_mask * (0.45 + 0.55 * far_detail), 0.0);
		perturbed_wn = normalize(perturbed_wn + ledge_n);
	}

	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// --- 8. REALISTIC PBR ROUGHNESS ---
	// Matte powdery ferric dust (0.94-0.96), compacted pad (~0.90), pale hardpan (~0.87),
	// slightly wind-polished basalt cobbles & cliff rock (0.72-0.80).
	float basalt_gloss = clamp(rock_lag * 0.55 + pebble_a * 0.55 + cliff_mask * 0.68, 0.0, 1.0);
	float rough = mix(0.95, 0.74, basalt_gloss);
	rough = mix(rough, 0.88, hardpan_mask * 0.55);
	rough = mix(rough, 0.90, pad_mask * 0.45);
	rough += (fine_grain - 0.5) * 0.055 + (micro_grain - 0.5) * 0.04 * close_fade;

	// --- 9. SEAMLESS MARTIAN ATMOSPHERIC DUST HAZE (AERIAL PERSPECTIVE OUT TO 10 KM) ---
	// Exponential optical depth modulated by elevation (dust settles denser in low basins),
	// smoothly reaching full horizon sky fusion by haze_end (~9.6 km) so terrain meets sky invisibly.
	float dist_t = clamp((cam_dist - haze_start) / max(1.0, haze_end - haze_start), 0.0, 1.0);
	float height_thin = clamp(1.0 - max(v_world_pos.y, 0.0) * 0.0022, 0.74, 1.0);
	float exp_haze = 1.0 - exp(-(dist_t * sqrt(dist_t)) * 2.75 * height_thin);
	// Smoothly seal the very outer rim (7.8..9.6 km) directly into horizon sky color
	float rim_seal = smoothstep(0.78, 1.0, dist_t);
	float haze_f = clamp(max(exp_haze * haze_strength, rim_seal), 0.0, 1.0);

	// Compute live atmospheric horizon dust color (night -> amber twilight -> butterscotch midday)
	vec3 active_haze = mix(haze_night_color, haze_twilight_color, clamp(twilight_t * 1.15, 0.0, 1.0));
	active_haze = mix(active_haze, haze_color, day_t);

	// Subtle Mie forward-scattering dust warmth when looking toward the Martian sun
	vec3 cam_world_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 view_dir_w = normalize(v_world_pos - cam_world_pos);
	float sun_align = max(dot(view_dir_w, normalize(sun_direction)), 0.0);
	float sun_scatter = pow(sun_align, 5.0) * 0.14 * day_t;
	vec3 final_haze = active_haze * (1.0 + sun_scatter);

	// Physically accurate extinction (attenuate surface reflectance) + atmospheric in-scattering (EMISSION)
	// so distant sunlit AND shadowed mesas dissolve seamlessly into mars_sky.gdshader at any sol hour!
	float transmit = 1.0 - haze_f;
	ALBEDO = col * transmit;
	ROUGHNESS = clamp(mix(rough, 0.98, haze_f), 0.72, 0.98);
	METALLIC = 0.0;
	SPECULAR = mix(0.24, 0.0, haze_f);
	EMISSION = final_haze * haze_f;
}
