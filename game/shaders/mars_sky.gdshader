shader_type sky;

// Physically inspired Martian sky over the full 24h 37m sol:
// dusty butterscotch midday -> pale blue-glow Martian twilight/sunset -> real 4K ESO Milky Way skybox
// (ESO / S. Brunier, CC BY 4.0) rotating continuously East-to-West at 360 deg/sol in exact lockstep
// with the Martian sun's diurnal axis and angular rate, tilted by Mars's 25.19 deg axial obliquity.
uniform sampler2D starfield_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool has_starfield_tex = false;
uniform float hour_angle = 0.0; // advances +TAU per 24h 37m sol, matching MarsClock sun_dir
uniform float site_latitude_rad = 0.488692; // 28 deg N Martian mid-latitude
uniform float mars_obliquity_rad = 0.439648; // 25.19 deg Mars axial obliquity

uniform vec3 sky_top_color : source_color = vec3(0.56, 0.36, 0.25);
uniform vec3 sky_horizon_color : source_color = vec3(0.84, 0.57, 0.38);
uniform vec3 ground_bottom_color : source_color = vec3(0.45, 0.26, 0.16);
uniform vec3 ground_horizon_color : source_color = vec3(0.76, 0.50, 0.33);
uniform vec3 sun_direction = vec3(0.4, 0.6, -0.5);
uniform vec3 sun_disc_color : source_color = vec3(1.0, 0.94, 0.84);
uniform vec3 sunset_glow_color : source_color = vec3(0.42, 0.62, 0.82); // Martian Mie blue sunset halo
uniform float sun_visibility : hint_range(0.0, 1.0) = 1.0;
uniform float sunset_factor : hint_range(0.0, 1.0) = 0.0;
uniform float star_visibility : hint_range(0.0, 1.0) = 0.0;

vec3 rot_x(vec3 v, float a) {
	float c = cos(a);
	float s = sin(a);
	return vec3(v.x, v.y * c - v.z * s, v.y * s + v.z * c);
}

vec3 rot_y(vec3 v, float a) {
	float c = cos(a);
	float s = sin(a);
	return vec3(v.x * c + v.z * s, v.y, -v.x * s + v.z * c);
}

vec3 rot_z(vec3 v, float a) {
	float c = cos(a);
	float s = sin(a);
	return vec3(v.x * c - v.y * s, v.x * s + v.y * c, v.z);
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	vec3 sdir = normalize(sun_direction);

	vec3 col;
	if (dir.y >= 0.0) {
		float h_t = pow(clamp(dir.y, 0.0, 1.0), 0.42);
		col = mix(sky_horizon_color, sky_top_color, h_t);

		// Martian atmospheric dust forward-scattering around the sun
		float sdot = max(dot(dir, sdir), 0.0);
		float halo_wide = pow(sdot, 6.0) * 0.22;
		float halo_tight = pow(sdot, 48.0) * 0.42;
		vec3 halo_col = mix(sun_disc_color * 0.95, sunset_glow_color, sunset_factor * 0.82);
		col += halo_col * (halo_wide + halo_tight) * sun_visibility;

		// Crisp solar disc (~0.35 deg angular radius from Mars)
		float disc = smoothstep(0.99982, 0.99995, sdot) * sun_visibility;
		col += sun_disc_color * disc * 3.8;

		// Real 4K equirectangular night skybox rotating East-to-West at exact solar diurnal rate (360 deg/sol)
		if (star_visibility > 0.001 && has_starfield_tex) {
			float horizon_fade = smoothstep(0.005, 0.14, dir.y);

			// Exact orthonormal Mars horizon -> diurnal celestial frame matching MarsClock.sun_dir:
			// u_east (+X), u_merid (celestial equator at South meridian), u_pole (North Celestial Pole at lat)
			float cl = cos(site_latitude_rad);
			float sl = sin(site_latitude_rad);
			vec3 u_east = vec3(1.0, 0.0, 0.0);
			vec3 u_merid = vec3(0.0, cl, -sl);
			vec3 u_pole = vec3(0.0, sl, cl);

			float ex = dot(dir, u_east);
			float em = dot(dir, u_merid);
			float ep = dot(dir, u_pole);

			// Rotate around Mars's celestial pole by +hour_angle so stars rise East (+X), arc South (-Z),
			// and set West (-X) in exact 360 deg/sol lockstep with sun_dir
			float ch = cos(hour_angle);
			float sh = sin(hour_angle);
			vec3 cel = vec3(
				ex * ch + em * sh,
				-ex * sh + em * ch,
				ep
			);

			// Orient galactic plane relative to Mars's celestial equator (25.19 deg obliquity + galactic inclination)
			// so the Milky Way galactic core arches dramatically across the Martian night sky
			vec3 gal = rot_y(rot_x(rot_z(cel, 0.52), mars_obliquity_rad + 0.38), 1.35);

			// Sample equirectangular panorama (seam-free wrapped derivatives so no mipmap line at u=0/1)
			float u = fract(atan(gal.x, gal.z) / TAU + 0.5);
			float v = clamp(0.5 - asin(clamp(gal.y, -1.0, 1.0)) / PI, 0.001, 0.999);
			vec2 uv = vec2(u, v);
			vec2 duv_dx = dFdx(uv);
			vec2 duv_dy = dFdy(uv);
			duv_dx.x = fract(duv_dx.x + 0.5) - 0.5;
			duv_dy.x = fract(duv_dy.x + 0.5) - 0.5;
			vec3 star_rgb = textureGrad(starfield_tex, uv, duv_dx, duv_dy).rgb;

			// Lift crisp astronomical dynamic range for thin Martian CO2 atmosphere
			vec3 boosted = pow(max(star_rgb, vec3(0.0)), vec3(1.08)) * 2.15;
			col += boosted * star_visibility * horizon_fade;
		}
	} else {
		float g_t = pow(clamp(-dir.y, 0.0, 1.0), 0.35);
		col = mix(ground_horizon_color, ground_bottom_color, g_t);
	}

	COLOR = col;
}
