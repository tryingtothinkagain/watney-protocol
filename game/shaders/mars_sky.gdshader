shader_type sky;

// Physically inspired Martian sky over the 24h 37m sol and full 668.6-sol Martian year:
// dusty butterscotch midday -> Martian Mie blue-glow twilight -> pole-pinch-free 4K ESO Milky Way
// (ESO / S. Brunier, CC BY 4.0) oriented via MarsClock's orthonormal sky_to_galactic matrix,
// plus astronomically accurate Earth, Phobos (with crater shading, phase & Mars shadow eclipse), and Deimos.

uniform sampler2D starfield_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool has_starfield_tex = false;

// Preserved backward-compatible uniforms
uniform float hour_angle = 0.0;
uniform float site_latitude_rad = 0.694641; // 39.8 deg N (Arcadia Planitia)
uniform float mars_obliquity_rad = 0.439682; // 25.1919 deg Mars axial obliquity

// Exact orthonormal transform: Mars Local Horizontal (E=+X, U=+Y, N=+Z) -> Galactic shader frame
uniform mat3 sky_to_galactic = mat3(1.0);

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

// Solar-system celestial bodies driven by MarsClock ephemeris
uniform vec3 earth_dir = vec3(0.0, -1.0, 0.0);
uniform float earth_phase : hint_range(0.0, 1.0) = 0.5;
uniform float earth_brightness : hint_range(0.0, 2.0) = 0.0;

uniform vec3 phobos_dir = vec3(0.0, -1.0, 0.0);
uniform float phobos_ang_rad = 0.0022;
uniform float phobos_eclipse : hint_range(0.0, 1.0) = 0.0;

uniform vec3 deimos_dir = vec3(0.0, -1.0, 0.0);
uniform float deimos_ang_rad = 0.00038;
uniform float deimos_eclipse : hint_range(0.0, 1.0) = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

vec2 hash22(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.xx + p3.yz) * p3.zy);
}

// Isotropic, pole-free procedural deep-space starfield on the Galactic North/South polar caps
// (eliminates equirectangular texture stretch & radial star-pinch vortex near |b| -> 90 deg)
vec3 sample_galactic_pole_cap(vec3 gdir) {
	float hemi_seed = gdir.y >= 0.0 ? 17.3 : 91.7;
	// Gnomonic tangent-plane coordinates centered on Galactic Pole: strictly isotropic at |gdir.y| -> 1
	vec2 p = gdir.xz / max(abs(gdir.y), 0.5);
	vec3 bg = vec3(0.011, 0.012, 0.016);
	vec3 stars = vec3(0.0);

	// Layer 1: sparse brighter field stars
	{
		float scale = 58.0;
		vec2 gp = p * scale;
		vec2 cell = floor(gp);
		vec2 f = fract(gp);
		float h = hash21(cell + hemi_seed);
		if (h > 0.895) {
			vec2 jitter = 0.18 + 0.64 * hash22(cell + hemi_seed * 1.7);
			float d = length(f - jitter);
			float mag = pow((h - 0.895) / 0.105, 2.4);
			float core = exp(-d * d * 46.0) * (0.20 + 0.95 * mag);
			float tint_h = hash21(cell * 1.9 + hemi_seed);
			vec3 scol = mix(vec3(0.76, 0.85, 1.0), vec3(1.0, 0.88, 0.72), tint_h);
			stars += scol * core;
		}
	}

	// Layer 2: fine faint background stars
	{
		float scale = 148.0;
		vec2 gp = p * scale;
		vec2 cell = floor(gp);
		vec2 f = fract(gp);
		float h = hash21(cell + hemi_seed + 41.2);
		if (h > 0.84) {
			vec2 jitter = 0.16 + 0.68 * hash22(cell + hemi_seed * 2.3 + 9.1);
			float d = length(f - jitter);
			float mag = pow((h - 0.84) / 0.16, 2.1);
			float core = exp(-d * d * 52.0) * (0.08 + 0.42 * mag);
			float tint_h = hash21(cell * 2.7 + hemi_seed);
			vec3 scol = mix(vec3(0.80, 0.86, 0.98), vec3(0.98, 0.90, 0.80), tint_h);
			stars += scol * core;
		}
	}

	return bg + stars;
}

float crater_relief(vec2 uv, vec2 center, float radius, vec2 light_2d) {
	vec2 d = (uv - center) / max(radius, 0.01);
	float r = length(d);
	if (r > 1.28) {
		return 0.0;
	}
	// Smooth crater bowl depression + raised ejecta rim
	float bowl = -0.34 * smoothstep(1.0, 0.15, r);
	float rim_d = (r - 0.98) / 0.16;
	float rim = 0.18 * exp(-(rim_d * rim_d));
	float slope_lit = dot(d / max(r, 0.001), light_2d) * smoothstep(1.15, 0.55, r) * smoothstep(0.05, 0.45, r);
	return bowl + rim + slope_lit * 0.26;
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	vec3 sdir = normalize(sun_direction);
	float px_ang = max(length(fwidth(dir)), 0.00025);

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

		// Crisp solar disc (~0.175 deg angular radius from Mars; subtly softened by pixel footprint)
		float sun_ang = length(dir - sdir);
		float sun_disc = (1.0 - smoothstep(0.0030, 0.0030 + px_ang * 1.4, sun_ang)) * step(0.0, dot(dir, sdir)) * sun_visibility;
		col += sun_disc_color * sun_disc * 4.0;

		// 1. Real 4K Galactic Milky Way night skybox via exact orthonormal sky_to_galactic matrix
		//    with analytic seam-free derivatives & pole-cap crossfade (zero vertical seam, zero pole pinch!)
		if (star_visibility > 0.001) {
			float horizon_fade = smoothstep(0.005, 0.14, dir.y);
			vec3 gdir = normalize(sky_to_galactic * dir);

			vec3 star_rgb;
			float pole_blend = smoothstep(0.86, 0.965, abs(gdir.y));
			if (has_starfield_tex && pole_blend < 0.999) {
				// ESO Milky Way panorama: Galactic Center (l=0) at u=0.5, l=+90 (Cygnus) at u=0.25, b=+90 at v=0
				float gx_safe = (abs(gdir.x) < 1e-6 && abs(gdir.z) < 1e-6) ? 1e-6 : gdir.x;
				float u = fract(0.5 - atan(gdir.z, gx_safe) / TAU);
				float v = clamp(0.5 - asin(clamp(gdir.y, -1.0, 1.0)) / PI, 0.002, 0.998);
				vec2 uv = vec2(u, v);

				// Analytic derivatives from continuous 3D gdir -> zero seam at u=0/1 & bounded near poles
				vec3 dg_dx = dFdx(gdir);
				vec3 dg_dy = dFdy(gdir);
				float r2 = max(gdir.x * gdir.x + gdir.z * gdir.z, 0.008);
				float r = sqrt(r2);
				vec2 duv_dx = vec2(
					(gdir.z * dg_dx.x - gdir.x * dg_dx.z) / (TAU * r2),
					-dg_dx.y / (PI * r)
				);
				vec2 duv_dy = vec2(
					(gdir.z * dg_dy.x - gdir.x * dg_dy.z) / (TAU * r2),
					-dg_dy.y / (PI * r)
				);
				duv_dx = clamp(duv_dx, vec2(-0.06), vec2(0.06));
				duv_dy = clamp(duv_dy, vec2(-0.06), vec2(0.06));

				vec3 pano_rgb = textureGrad(starfield_tex, uv, duv_dx, duv_dy).rgb;
				// Smoothly replace the stretched/pinched polar edges (|b| > 60..75 deg) with crisp isotropic 3D cap
				if (pole_blend > 0.001) {
					vec3 cap_rgb = sample_galactic_pole_cap(gdir);
					star_rgb = mix(pano_rgb, cap_rgb, pole_blend);
				} else {
					star_rgb = pano_rgb;
				}
			} else {
				star_rgb = sample_galactic_pole_cap(gdir);
			}

			// Lift crisp astronomical dynamic range for thin Martian CO2 atmosphere
			vec3 boosted = pow(max(star_rgb, vec3(0.0)), vec3(1.08)) * 2.15;
			col += boosted * star_visibility * horizon_fade;
		}

		// 2. Earth ("Pale Blue Dot" morning/evening star, visible in twilight & dark night)
		if (earth_brightness > 0.005 && earth_dir.y > -0.02) {
			vec3 edir = normalize(earth_dir);
			if (dot(dir, edir) > 0.98) {
				float e_ang = length(dir - edir);
				float e_hor = smoothstep(-0.005, 0.075, edir.y);
				float e_sky = clamp(star_visibility + sunset_factor * 0.85, 0.0, 1.0);
				float e_vis = e_hor * e_sky * earth_brightness;
				if (e_vis > 0.002) {
					float core_r = max(0.00085, px_ang * 0.95);
					float ec = e_ang / core_r;
					float e_core = exp(-(ec * ec));
					float e_halo = exp(-e_ang / max(0.0034, px_ang * 3.2)) * 0.42;
					float e_wide = exp(-e_ang / max(0.0095, px_ang * 7.5)) * 0.11;

					// Subtle crisp pale-blue ocular diffraction glint
					vec3 up_ref = abs(edir.y) < 0.98 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
					vec3 e_right = normalize(cross(up_ref, edir));
					vec3 e_up = cross(edir, e_right);
					vec2 ed = vec2(dot(dir - edir, e_right), dot(dir - edir, e_up));
					float spike = (exp(-abs(ed.x) / (core_r * 0.55) - abs(ed.y) / (core_r * 5.2))
						+ exp(-abs(ed.y) / (core_r * 0.55) - abs(ed.x) / (core_r * 5.2))) * 0.24;

					vec3 earth_col = mix(vec3(0.62, 0.82, 1.0), vec3(0.84, 0.94, 1.0), 0.35 + 0.4 * earth_phase);
					col += earth_col * (e_core * 2.8 + e_halo + e_wide + spike) * e_vis;
				}
			}
		}

		// 3. Deimos (distant tiny sunlit moon rising slowly East -> setting West, with Mars shadow eclipse)
		if (deimos_dir.y > -0.02) {
			vec3 ddir = normalize(deimos_dir);
			if (dot(dir, ddir) > 0.99) {
				float d_ang = length(dir - ddir);
				float d_hor = smoothstep(-0.005, 0.06, ddir.y);
				float d_sky = clamp(star_visibility + sunset_factor * 0.65, 0.0, 1.0);
				// Solar phase illumination & Mars umbra eclipse dimming
				float d_phase = 0.20 + 0.80 * clamp(0.5 * (1.0 + dot(-ddir, sdir)), 0.0, 1.0);
				float d_lit = mix(1.0, 0.04, deimos_eclipse);
				float d_vis = d_hor * d_sky * d_phase * d_lit;
				if (d_vis > 0.002) {
					float d_rad = max(deimos_ang_rad, px_ang * 0.75);
					float d_disc = 1.0 - smoothstep(d_rad * 0.72, d_rad * 1.25 + px_ang * 0.5, d_ang);
					float d_glow = exp(-d_ang / max(0.0019, px_ang * 2.1)) * 0.32;
					vec3 d_col = mix(vec3(0.88, 0.82, 0.74), vec3(0.55, 0.22, 0.14), deimos_eclipse * 0.7);
					col += d_col * (d_disc * 1.9 + d_glow) * d_vis;
				}
			}
		}

		// 4. Phobos (close fast moon rising WEST -> setting EAST, irregular potato silhouette,
		//    Stickney crater relief, accurate solar phase illumination, star occultation & Mars shadow eclipse)
		if (phobos_dir.y > -0.03) {
			vec3 pdir = normalize(phobos_dir);
			float p_rad = max(phobos_ang_rad, 0.0005);
			float p_ang = length(dir - pdir);
			if (dot(dir, pdir) > 0.95 && p_ang < p_rad * 2.2) {
				// Stable Mars-pole-aligned tangent frame so Phobos stays tidally oriented across its arc
				vec3 mars_pole = vec3(0.0, sin(site_latitude_rad), cos(site_latitude_rad));
				vec3 p_right = normalize(cross(mars_pole, pdir));
				vec3 p_up = normalize(cross(pdir, p_right));

				vec2 dp = vec2(dot(dir - pdir, p_right), dot(dir - pdir, p_up)) / p_rad;
				// Irregular triaxial potato silhouette (13.0 x 11.4 x 9.1 km profile)
				vec2 dp_ell = vec2(dp.x * 0.91, dp.y * 1.08);
				float r_ell = length(dp_ell);
				float theta = atan(dp_ell.y, (abs(dp_ell.x) < 1e-5 && abs(dp_ell.y) < 1e-5) ? 1e-5 : dp_ell.x);
				float shape_edge = 1.0 + 0.075 * cos(2.0 * theta - 0.45) + 0.045 * cos(3.0 * theta + 1.15) - 0.032 * cos(theta + 0.30);
				float r_norm = r_ell / shape_edge;

				float aa_p = max(px_ang / p_rad, 0.035);
				float p_mask = 1.0 - smoothstep(1.0 - aa_p, 1.0 + aa_p, r_norm);
				float p_hor = smoothstep(-0.008, 0.055, pdir.y);

				if (p_mask > 0.001 && p_hor > 0.001) {
					// Occult background stars cleanly behind Phobos's body (including its unlit dark limb)
					col *= (1.0 - p_mask * p_hor * mix(0.35, 0.97, star_visibility));

					float nz = sqrt(max(0.0, 1.0 - clamp(r_norm * r_norm, 0.0, 1.0)));
					vec3 n_surf = normalize(p_right * (dp_ell.x / shape_edge) + p_up * (dp_ell.y / shape_edge) - pdir * nz);
					vec2 light_2d = normalize(vec2(dot(sdir, p_right), dot(sdir, p_up)) + vec2(1e-5));

					// Stickney crater + smaller secondary impact craters & dusty carbonaceous regolith
					float c_relief = 0.0;
					c_relief += crater_relief(dp_ell, vec2(0.30, 0.14), 0.36, light_2d); // Stickney crater
					c_relief += crater_relief(dp_ell, vec2(-0.34, -0.22), 0.22, light_2d);
					c_relief += crater_relief(dp_ell, vec2(-0.18, 0.36), 0.16, light_2d);
					c_relief += crater_relief(dp_ell, vec2(0.06, -0.44), 0.14, light_2d);
					c_relief += crater_relief(dp_ell, vec2(-0.48, 0.08), 0.13, light_2d);

					float ndl = dot(n_surf, sdir);
					// Low-albedo carbonaceous regolith Lommel-Seeliger-like phase curve (sharp terminator, flat limb)
					float lit = smoothstep(-0.08, 0.18, ndl) * (0.42 + 0.58 * max(ndl, 0.0));
					float regolith_var = clamp(1.0 + c_relief, 0.52, 1.38);

					// Mars shadow umbra eclipse: dims by 96% and shifts faintly coppery-red from Martian atmospheric refraction
					float sunlit_frac = 1.0 - phobos_eclipse * 0.96;
					vec3 base_albedo = vec3(0.62, 0.54, 0.47) * regolith_var;
					vec3 sunlit_col = base_albedo * sun_disc_color * lit * sunlit_frac * mix(0.65, 1.35, clamp(star_visibility + sunset_factor * 0.7, 0.0, 1.0));
					// Subtle Mars-shine on unlit side + coppery glow during umbra eclipse
					vec3 eclipse_col = vec3(0.36, 0.11, 0.06) * regolith_var * phobos_eclipse * 0.12 * star_visibility;
					vec3 marsshine = vec3(0.05, 0.03, 0.025) * star_visibility * (1.0 - phobos_eclipse * 0.7);

					col += (sunlit_col + eclipse_col + marsshine) * p_mask * p_hor;
				}
			}
		}
	} else {
		float g_t = pow(clamp(-dir.y, 0.0, 1.0), 0.35);
		col = mix(ground_horizon_color, ground_bottom_color, g_t);
	}

	COLOR = col;
}
