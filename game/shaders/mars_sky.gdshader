shader_type sky;

// Physically inspired Martian sky over the full 24h 37m sol:
// dusty butterscotch midday -> pale blue-glow Martian twilight/sunset -> crisp starry night.
uniform vec3 sky_top_color : source_color = vec3(0.56, 0.36, 0.25);
uniform vec3 sky_horizon_color : source_color = vec3(0.84, 0.57, 0.38);
uniform vec3 ground_bottom_color : source_color = vec3(0.45, 0.26, 0.16);
uniform vec3 ground_horizon_color : source_color = vec3(0.76, 0.50, 0.33);
uniform vec3 sun_direction = vec3(0.4, 0.6, -0.5);
uniform vec3 sun_disc_color : source_color = vec3(1.0, 0.94, 0.84);
uniform vec3 sunset_glow_color : source_color = vec3(0.42, 0.62, 0.82); // authentic Martian Mie forward-scatter blue sunset halo
uniform float sun_visibility : hint_range(0.0, 1.0) = 1.0;
uniform float sunset_factor : hint_range(0.0, 1.0) = 0.0;
uniform float star_visibility : hint_range(0.0, 1.0) = 0.0;

float hash31(vec3 p) {
	p = fract(p * vec3(443.8975, 397.2973, 491.1871));
	p += dot(p, p.yxz + 19.19);
	return fract((p.x + p.y) * p.z);
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	vec3 sdir = normalize(sun_direction);

	vec3 col;
	if (dir.y >= 0.0) {
		float h_t = pow(clamp(dir.y, 0.0, 1.0), 0.42);
		col = mix(sky_horizon_color, sky_top_color, h_t);

		// Martian atmospheric dust forward-scattering around the sun (subtle butterscotch by day,
		// authentic pale dusty blue-steel halo near sunset/sunrise!)
		float sdot = max(dot(dir, sdir), 0.0);
		float halo_wide = pow(sdot, 6.0) * 0.22;
		float halo_tight = pow(sdot, 48.0) * 0.42;
		vec3 halo_col = mix(sun_disc_color * 0.95, sunset_glow_color, sunset_factor * 0.82);
		col += halo_col * (halo_wide + halo_tight) * sun_visibility;

		// Crisp solar disc (Mars sun is ~0.35 deg angular radius — slightly smaller than Earth's)
		float disc = smoothstep(0.99982, 0.99995, sdot) * sun_visibility;
		col += sun_disc_color * disc * 3.8;

		// Procedural starry Martian night sky (thin CO2 atmosphere -> sharp stars right down near horizon)
		if (star_visibility > 0.001) {
			float horizon_fade = smoothstep(0.015, 0.18, dir.y);
			// Fine dense star layer
			vec3 cell1 = floor(dir * 260.0);
			vec3 f1 = fract(dir * 260.0) - 0.5;
			float r1 = hash31(cell1);
			float star1 = step(0.9945, r1) * smoothstep(0.36, 0.06, length(f1));
			// Brighter hero stars with subtle warm/cool spectral tint
			vec3 cell2 = floor(dir * 115.0);
			vec3 f2 = fract(dir * 115.0) - 0.5;
			float r2 = hash31(cell2 + vec3(31.7, 17.3, 53.1));
			float star2 = step(0.9968, r2) * smoothstep(0.34, 0.04, length(f2)) * 1.85;
			vec3 tint = mix(vec3(0.80, 0.88, 1.0), vec3(1.0, 0.90, 0.76), fract(r1 * 17.3 + r2 * 9.7));
			// Faint Milky Way dust band arching across the Martian night sky
			float mw_band = exp(-pow(dot(dir, normalize(vec3(0.42, 0.34, 0.84))) * 4.2, 2.0));
			vec3 mw_col = vec3(0.020, 0.024, 0.036) * mw_band;
			col += (tint * (star1 * 0.85 + star2) + mw_col) * star_visibility * horizon_fade;
		}
	} else {
		float g_t = pow(clamp(-dir.y, 0.0, 1.0), 0.35);
		col = mix(ground_horizon_color, ground_bottom_color, g_t);
	}

	COLOR = col;
}
