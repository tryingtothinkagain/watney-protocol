shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// World-space procedural PBR Martian regolith (aeolian wind ripples, iron-oxide dust basins,
// dark basalt grit/pebbles, macro terrain tone shifts, zero visible UV tiling, high FPS).
uniform vec3 dust_light : source_color = vec3(0.68, 0.40, 0.24);
uniform vec3 regolith_mid : source_color = vec3(0.52, 0.28, 0.16);
uniform vec3 basalt_dark : source_color = vec3(0.27, 0.16, 0.11);
uniform vec3 pebble_color : source_color = vec3(0.22, 0.15, 0.12);
uniform float ripple_strength : hint_range(0.0, 1.0) = 0.34;
uniform float micro_normal_strength : hint_range(0.0, 0.5) = 0.16;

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

// Rotated octave FBM eliminates axial grid artifacts at all distances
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

// Height function for Martian aeolian ripples + medium undulations + gritty micro-relief
float regolith_height(vec2 xz, float close_fade, float mid_fade) {
	// Broad gentle wind-blown dune drift
	float broad = fbm3(xz * 0.055) * 0.32;
	// Anisotropic Martian sand ripples oriented ~NE-SW with organic domain warp
	vec2 warp = vec2(vnoise(xz * 0.18 + vec2(4.2, 9.1)), vnoise(xz * 0.18 + vec2(19.3, 2.7))) - 0.5;
	vec2 rp = xz + warp * 2.1;
	float wave_coord = rp.x * 1.45 + rp.y * 0.85;
	float ripple_mask = smoothstep(0.32, 0.72, vnoise(xz * 0.09 + vec2(7.3, 1.9)));
	float ripples = sin(wave_coord * 2.15 + vnoise(rp * 0.65) * 2.6) * 0.5 + 0.5;
	ripples = pow(ripples, 1.35) * ripple_mask * ripple_strength * mid_fade;
	// Mid-scale crusty soil clods & compacted regolith
	float clods = vnoise(xz * 1.95) * 0.22 * mid_fade;
	// Fine grit & basalt pebble bumps up close
	float grit = vnoise(xz * 9.5) * 0.12 * close_fade;
	float micro = vnoise(xz * 24.0) * 0.06 * close_fade;
	return broad + ripples + clods + grit + micro;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 xz = v_world_pos.xz;
	float cam_dist = length((VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz);
	float close_fade = 1.0 - smoothstep(10.0, 32.0, cam_dist);
	float mid_fade = 1.0 - smoothstep(40.0, 125.0, cam_dist);

	// Multi-scale domain-warped macro color patches (dust basins vs darker basaltic flats)
	vec2 macro_warp = vec2(vnoise(xz * 0.022), vnoise(xz * 0.022 + vec2(17.3, 5.1))) * 9.5;
	float macro_dust = fbm3((xz + macro_warp) * 0.028);
	float mid_patch = fbm3(xz * 0.16 + vec2(3.7, 11.4));
	float fine_grain = vnoise(xz * 3.8);
	float micro_grain = vnoise(xz * 16.0);

	// Scattered dark basalt grit & small pebbles (two scales, distance-faded to prevent shimmer)
	float pebble_a = smoothstep(0.76, 0.92, vnoise(xz * 5.2 + vec2(21.4, 8.9))) * mid_fade;
	float pebble_b = smoothstep(0.80, 0.95, hash21(floor(xz * 22.0))) * close_fade;
	float rock_patch = smoothstep(0.60, 0.82, 1.0 - macro_dust) * smoothstep(0.45, 0.78, mid_patch);

	// Blend Martian palette: deep oxidized basalt -> mid rust regolith -> bright ochre wind dust
	vec3 col = mix(basalt_dark, regolith_mid, smoothstep(0.24, 0.62, macro_dust));
	col = mix(col, dust_light, smoothstep(0.54, 0.84, macro_dust * 0.65 + mid_patch * 0.45));

	// Subtle lighter dust collecting inside ripple troughs & darker crests
	vec2 r_warp = vec2(vnoise(xz * 0.18 + vec2(4.2, 9.1)), vnoise(xz * 0.18 + vec2(19.3, 2.7))) - 0.5;
	float r_wave = sin(((xz.x + r_warp.x * 2.1) * 1.45 + (xz.y + r_warp.y * 2.1) * 0.85) * 2.15 + vnoise((xz + r_warp * 2.1) * 0.65) * 2.6) * 0.5 + 0.5;
	float r_mask = smoothstep(0.32, 0.72, vnoise(xz * 0.09 + vec2(7.3, 1.9))) * mid_fade;
	col = mix(col, dust_light * 1.04, (1.0 - r_wave) * 0.16 * r_mask);

	// Darker rocky gravel flats & fine basaltic grit
	col = mix(col, basalt_dark * 1.08, rock_patch * 0.42);
	col *= 0.93 + fine_grain * 0.14;
	col *= 1.0 + (micro_grain - 0.5) * 0.09 * close_fade;
	col = mix(col, pebble_color, clamp(pebble_a * 0.42 + pebble_b * 0.28, 0.0, 0.55));

	// Subtle compacted dark pad-edge weathering very close to hab perimeters
	float h0 = regolith_height(xz, close_fade, mid_fade);
	float eps = mix(0.06, 0.28, smoothstep(10.0, 65.0, cam_dist));
	float hx = regolith_height(xz + vec2(eps, 0.0), close_fade, mid_fade);
	float hz = regolith_height(xz + vec2(0.0, eps), close_fade, mid_fade);
	vec2 grad = vec2(hx - h0, hz - h0) / eps;

	vec3 wn = normalize(v_world_normal);
	float up_mask = smoothstep(0.65, 0.92, wn.y);
	vec3 perturbed_wn = normalize(wn + vec3(-grad.x, 0.0, -grad.y) * (0.28 + micro_normal_strength) * up_mask);
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// Dry dusty Martian fines are matte (0.94); rocky basalt grit slightly tighter specular (~0.82)
	float rough = mix(0.95, 0.83, clamp(rock_patch * 0.7 + pebble_a * 0.5, 0.0, 1.0));
	rough += (fine_grain - 0.5) * 0.06 + (micro_grain - 0.5) * 0.04 * close_fade;

	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.78, 0.98);
	METALLIC = 0.0;
	SPECULAR = 0.22;
}
