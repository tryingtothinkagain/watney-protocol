shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// AAA Photographic Martian Regolith Shader — Arcadia Planitia:
//  1. Genuine NASA MRO HiRISE 4K de-shaded intrinsic albedo (arcadia_hirise_albedo.jpg)
//     + Frankot-Chellappa 2D Fourier Photoclinometry 4K SfS normal map (arcadia_hirise_sfs_normal.png)
//  2. Stochastic Heitz/Deliot 3-tap simplex-triangle hex tiling (zero visible repeat or grid lines
//     at ANY altitude from 0.3 m boots to 300 m Cam 01 orbit!) over 3 photographed CC0 PBR ground sets:
//       - sand_ripples    (ambientCG Ground097 — wind-rippled ochre sand)
//       - gravel_regolith (ambientCG Gravel040 — angular dark volcanic pebbles & lag grit)
//       - silt_crust      (Poly Haven dry_ground_01 — sun-baked cracked desert playa silt)
//  3. Height-based material blending (using scanned B=Height channels), 2-tap close-range
//     micro-parallax (< 18 m), slope-aware crater-wall strata, and subtle exposed water-ice frost
//     glints deep inside the shadowed terraced benches of the -50 m Arcadia Bullseye Ice Crater!
//  4. Seamless 10 km Martian atmospheric dust haze matching mars_sky.gdshader 1:1.

// Backward-compatible Martian surface palette uniforms
uniform vec3 dust_light : source_color = vec3(0.66, 0.44, 0.29);
uniform vec3 regolith_mid : source_color = vec3(0.52, 0.33, 0.21);
uniform vec3 basalt_dark : source_color = vec3(0.26, 0.19, 0.15);
uniform vec3 pebble_color : source_color = vec3(0.21, 0.17, 0.15);
uniform vec3 hardpan_pale : source_color = vec3(0.71, 0.56, 0.43);
uniform vec3 bedrock_dark : source_color = vec3(0.20, 0.15, 0.13);
uniform vec3 pad_compacted : source_color = vec3(0.45, 0.30, 0.20);

uniform float ripple_strength : hint_range(0.0, 1.0) = 0.34;
uniform float micro_normal_strength : hint_range(0.0, 1.5) = 0.88;
uniform float parallax_depth : hint_range(0.0, 0.08) = 0.024;

// Graded outpost pad zone (Block 1 H1-H3 + Block 2 H4-H6 & West Roof Casting Apron: x in [-64,+54], z in [-24,+44])
uniform float pad_x_center = -5.0;
uniform float pad_x_half = 59.0;
uniform float pad_z_min = -24.0;
uniform float pad_z_max = 44.0;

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
uniform float sfs_normal_strength : hint_range(0.0, 3.0) = 1.92;

// 3 Photographed CC0 Ground PBR Sets (R=Roughness, G=AO, B=Height in *_rah)
uniform sampler2D sand_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D gravel_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D silt_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D silt_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D silt_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform bool has_pbr_detail = false;

// Promoted NASA Mars Comfy-Tatami PBR Sets (1024x1024, BC1 basecolor/RAH + BC5/RGTC normal):
//  - mars_arcadia_regolith_dust (NASA PIA19677 — fine ochre Martian regolith/dust micro-grain)
//  - mars_layered_bedrock       (NASA PIA25659 — finely stratified Mars bedrock for crater walls & gullies)
uniform sampler2D tatami_dust_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tatami_dust_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tatami_dust_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_tatami_dust = false;

uniform sampler2D tatami_bedrock_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tatami_bedrock_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tatami_bedrock_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_tatami_bedrock = false;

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

float fbm2(vec2 p) {
	const mat2 rot = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	float sum = 0.62 * vnoise(p);
	p = rot * p * 2.09 + vec2(11.3, 5.7);
	sum += 0.38 * vnoise(p);
	return sum;
}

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

// ---------------------------------------------------------------------------
// Heitz / Deliot Simplex-Triangle Stochastic Hex Tiling (zero repetition!)
// Precomputes 3 triangle lattice vertices, smooth sharpened weights, and
// per-vertex random UV rotations + offsets once per fragment.
// ---------------------------------------------------------------------------
struct HexTileInfo {
	vec3 w;
	vec2 off1;
	vec2 off2;
	vec2 off3;
	mat2 rot1;
	mat2 rot2;
	mat2 rot3;
};

mat2 rot2d(float a) {
	float c = cos(a);
	float s = sin(a);
	return mat2(vec2(c, s), vec2(-s, c));
}

HexTileInfo compute_hex_tile(vec2 p) {
	// Equilateral triangle lattice transform
	const mat2 to_grid = mat2(vec2(1.0, 0.0), vec2(-0.57735027, 1.15470054));
	vec2 s = to_grid * p;
	vec2 i = floor(s);
	vec2 f = fract(s);

	vec2 v1;
	vec2 v2 = i + vec2(1.0, 0.0);
	vec2 v3 = i + vec2(0.0, 1.0);
	vec3 w;
	if (f.x + f.y < 1.0) {
		v1 = i;
		w = vec3(1.0 - f.x - f.y, f.x, f.y);
	} else {
		v1 = i + vec2(1.0, 1.0);
		w = vec3(f.x + f.y - 1.0, 1.0 - f.y, 1.0 - f.x);
	}

	// Sharpen barycentric weights gently to avoid double-vision ghosting while keeping zero seams
	w = w * w;
	w /= max(w.x + w.y + w.z, 1e-5);

	HexTileInfo h;
	h.w = w;
	h.off1 = hash22(v1);
	h.off2 = hash22(v2);
	h.off3 = hash22(v3);
	h.rot1 = rot2d(hash21(v1 + vec2(13.7, 41.3)) * 6.2831853);
	h.rot2 = rot2d(hash21(v2 + vec2(13.7, 41.3)) * 6.2831853);
	h.rot3 = rot2d(hash21(v3 + vec2(13.7, 41.3)) * 6.2831853);
	return h;
}

// Prevailing-wind-aligned stochastic hex tiling for anisotropic aeolian sand ripples:
// Keeps ripples coherent with the WSW Martian wind (+/-11 deg natural drift, NEVER 90 deg waffle crossing!)
HexTileInfo compute_hex_tile_wind(vec2 p) {
	const mat2 to_grid = mat2(vec2(1.0, 0.0), vec2(-0.57735027, 1.15470054));
	vec2 s = to_grid * p;
	vec2 i = floor(s);
	vec2 f = fract(s);

	vec2 v1;
	vec2 v2 = i + vec2(1.0, 0.0);
	vec2 v3 = i + vec2(0.0, 1.0);
	vec3 w;
	if (f.x + f.y < 1.0) {
		v1 = i;
		w = vec3(1.0 - f.x - f.y, f.x, f.y);
	} else {
		v1 = i + vec2(1.0, 1.0);
		w = vec3(f.x + f.y - 1.0, 1.0 - f.y, 1.0 - f.x);
	}

	w = w * w * w;
	w /= max(w.x + w.y + w.z, 1e-5);

	const float base_wind = 0.28; // prevailing Arcadia Planitia WSW aeolian wind azimuth
	HexTileInfo h;
	h.w = w;
	h.off1 = hash22(v1 + vec2(3.7, 9.1));
	h.off2 = hash22(v2 + vec2(3.7, 9.1));
	h.off3 = hash22(v3 + vec2(3.7, 9.1));
	h.rot1 = rot2d(base_wind + (hash21(v1 + vec2(19.3, 53.7)) - 0.5) * 0.36);
	h.rot2 = rot2d(base_wind + (hash21(v2 + vec2(19.3, 53.7)) - 0.5) * 0.36);
	h.rot3 = rot2d(base_wind + (hash21(v3 + vec2(19.3, 53.7)) - 0.5) * 0.36);
	return h;
}

// Sample a full scanned PBR layer (albedo, world-space normal XY slope, RAH) with seamless analytical mip grads
void sample_hex_pbr(
	sampler2D alb_tex,
	sampler2D norm_tex,
	sampler2D rah_tex,
	vec2 p,
	vec2 dpdx,
	vec2 dpdy,
	HexTileInfo h,
	out vec3 out_alb,
	out vec2 out_nxy,
	out vec3 out_rah
) {
	vec2 uv1 = h.rot1 * p + h.off1;
	vec2 uv2 = h.rot2 * p + h.off2;
	vec2 uv3 = h.rot3 * p + h.off3;

	vec2 dx1 = h.rot1 * dpdx;
	vec2 dy1 = h.rot1 * dpdy;
	vec2 dx2 = h.rot2 * dpdx;
	vec2 dy2 = h.rot2 * dpdy;
	vec2 dx3 = h.rot3 * dpdx;
	vec2 dy3 = h.rot3 * dpdy;

	vec3 a1 = textureGrad(alb_tex, uv1, dx1, dy1).rgb;
	vec3 a2 = textureGrad(alb_tex, uv2, dx2, dy2).rgb;
	vec3 a3 = textureGrad(alb_tex, uv3, dx3, dy3).rgb;
	out_alb = a1 * h.w.x + a2 * h.w.y + a3 * h.w.z;

	vec3 r1 = textureGrad(rah_tex, uv1, dx1, dy1).rgb;
	vec3 r2 = textureGrad(rah_tex, uv2, dx2, dy2).rgb;
	vec3 r3 = textureGrad(rah_tex, uv3, dx3, dy3).rgb;
	out_rah = r1 * h.w.x + r2 * h.w.y + r3 * h.w.z;

	// Inverse-rotate tangent-space normal XY back into consistent world XZ orientation!
	// Reconstruct Z from XY so both 2-channel BC5/RGTC and 3-channel RGB normal maps unpack identically.
	vec2 tn1_xy = textureGrad(norm_tex, uv1, dx1, dy1).rg * 2.0 - 1.0;
	vec2 tn2_xy = textureGrad(norm_tex, uv2, dx2, dy2).rg * 2.0 - 1.0;
	vec2 tn3_xy = textureGrad(norm_tex, uv3, dx3, dy3).rg * 2.0 - 1.0;
	float tn1_z = sqrt(max(0.04, 1.0 - dot(tn1_xy, tn1_xy)));
	float tn2_z = sqrt(max(0.04, 1.0 - dot(tn2_xy, tn2_xy)));
	float tn3_z = sqrt(max(0.04, 1.0 - dot(tn3_xy, tn3_xy)));
	// OpenGL tangent normal (+X right, +Y up/-Z in texture V): convert to slope in UV space before inverse-rot
	vec2 s1 = transpose(h.rot1) * (vec2(tn1_xy.x, -tn1_xy.y) / max(tn1_z, 0.30));
	vec2 s2 = transpose(h.rot2) * (vec2(tn2_xy.x, -tn2_xy.y) / max(tn2_z, 0.30));
	vec2 s3 = transpose(h.rot3) * (vec2(tn3_xy.x, -tn3_xy.y) / max(tn3_z, 0.30));
	out_nxy = s1 * h.w.x + s2 * h.w.y + s3 * h.w.z;
}

// Smooth signed distance to the graded outpost pad box (negative inside, positive outside)
float pad_signed_dist(vec2 xz) {
	vec2 center = vec2(pad_x_center, (pad_z_min + pad_z_max) * 0.5);
	vec2 half_ext = vec2(pad_x_half, (pad_z_max - pad_z_min) * 0.5);
	vec2 q = abs(xz - center) - half_ext;
	return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0);
}

// Soft, organic dual-wheel compacted rover ruts along north EVA apron & south lane (ZERO artificial chevron stipple!)
float rover_track_mask(vec2 xz, float pad_mask, float mid_fade) {
	if (pad_mask < 0.01 || mid_fade < 0.01) {
		return 0.0;
	}
	float drift_n = (vnoise(vec2(xz.x * 0.045, 3.1)) - 0.5) * 1.65;
	float z_n = xz.y - (14.2 + drift_n);
	float rut_n1 = exp(-pow((z_n - 0.92) / 0.32, 2.0));
	float rut_n2 = exp(-pow((z_n + 0.92) / 0.32, 2.0));
	float lane_n = (rut_n1 + rut_n2) * smoothstep(46.0, 34.0, abs(xz.x));

	float drift_s = (vnoise(vec2(xz.x * 0.038 + 9.4, 7.2)) - 0.5) * 1.9;
	float z_s = xz.y - (-11.8 + drift_s);
	float rut_s1 = exp(-pow((z_s - 0.90) / 0.34, 2.0));
	float rut_s2 = exp(-pow((z_s + 0.90) / 0.34, 2.0));
	float lane_s = (rut_s1 + rut_s2) * smoothstep(44.0, 32.0, abs(xz.x)) * 0.60;

	float wear_break = smoothstep(0.18, 0.74, fbm2(xz * 0.14 + vec2(4.1, 8.7)));
	return clamp((lane_n + lane_s) * wear_break * pad_mask * mid_fade, 0.0, 1.0);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 xz = v_world_pos.xz;
	vec3 view_pos = (VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz;
	float cam_dist = length(view_pos);
	vec3 cam_world_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 view_dir_w = normalize(v_world_pos - cam_world_pos);

	// Extended distance LOD fades: crisp boots -> 460 m scanned PBR + 45..1,750 m macro rocky scree/strata!
	float parallax_fade = 1.0 - smoothstep(8.0, 16.0, cam_dist);
	float detail_fade = 1.0 - smoothstep(115.0, 460.0, cam_dist);
	float macro_pbr_fade = smoothstep(22.0, 95.0, cam_dist) * (1.0 - smoothstep(420.0, 1750.0, cam_dist));
	float far_detail = 1.0 - smoothstep(650.0, 2400.0, cam_dist);

	vec3 wn = normalize(v_world_normal);
	float slope = clamp(1.0 - wn.y, 0.0, 1.0);
	float crater_slope = smoothstep(0.055, 0.24, slope);
	float steep_mask = smoothstep(0.11, 0.34, slope);
	float cliff_mask = smoothstep(0.22, 0.48, slope);

	const mat2 rot_a = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	const mat2 rot_b = mat2(vec2(0.36, -0.93), vec2(0.93, 0.36));

	// --- 1. COHESIVE ARCADIA PLANITIA BASE + REAL NASA HiRISE 4K DE-SHADED ALBEDO ---
	vec2 wind_uv = vec2(xz.x * 0.0020 + xz.y * 0.0012, -xz.x * 0.0008 + xz.y * 0.0032);
	float basin_tone = fbm3(wind_uv + vec2(3.1, 8.4));
	float regional_var = fbm2(rot_a * xz * 0.0065 + vec2(14.7, 2.3));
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

	// Exact (x, z) -> (u, v) co-registration matching MarsLandscapeBuilder.sample_terrain_height(x, z)
	float hirise_edge = max(abs(xz.x), abs(xz.y));
	float hirise_domain = 1.0 - smoothstep(hirise_world_size * 0.463, hirise_world_size * 0.498, hirise_edge);
	vec2 hirise_uv = clamp(xz / hirise_world_size + vec2(0.5), vec2(0.00025), vec2(0.99975));

	if (has_hirise_albedo && hirise_domain > 0.001) {
		vec3 nasa_alb = texture(hirise_albedo_tex, hirise_uv).rgb;
		// Calibrate subtly toward dusty butterscotch-terracotta under ACES tonemapping
		float alb_lum = dot(nasa_alb, vec3(0.299, 0.587, 0.114));
		nasa_alb = mix(vec3(alb_lum), nasa_alb, 0.80) * vec3(0.98, 1.04, 1.11);
		col = mix(col, nasa_alb, hirise_domain * hirise_blend_strength);
	}

	// Subtle organic wind-streaked ferric dust vs darker volcanic gravel lag macro variation (zero blotches!)
	float streak_macro = fbm3(vec2(xz.x * 0.0068 + xz.y * 0.0038, -xz.x * 0.0022 + xz.y * 0.0115) + vec2(7.3, 2.9));
	float lag_macro = smoothstep(0.32, 0.72, fbm2(rot_b * xz * 0.016 + vec2(19.4, 8.1)));
	col = mix(col * vec3(0.91, 0.89, 0.88), col * vec3(1.06, 1.04, 0.99), smoothstep(0.24, 0.78, streak_macro));
	col = mix(col, mix(col, basalt_dark * 1.45, 0.24), lag_macro * (1.0 - any_pad_mask) * 0.55);

	// Preserve clean base orbital albedo for distant views & color-grading scanned PBR micro-detail
	vec3 macro_mars_col = col;

	// --- 2. STOCHASTIC HEX-TILED SCANNED CC0 PBR + MICRO-PARALLAX + HEIGHT BLENDING ---
	vec2 pbr_nxy = vec2(0.0);
	float pbr_rough = 0.94;
	float pbr_ao = 1.0;

	if (has_pbr_detail && detail_fade > 0.002) {
		// Authentic Arcadia Planitia regolith balance (ZERO Earth 15 cm dried wet-mud cracks!):
		//  - Angular volcanic basalt gravel & fine lag grit (scoured flats, ridges, crater rims & graded pads)
		//  - Prevailing-wind-rippled fine butterscotch ferric sand (aeolian lee drifts, swales & plains;
		//    smoothed/compacted on graded Outpost & Starship pads)
		float biome_n1 = fbm2(rot_a * xz * 0.042 + vec2(5.1, 14.3));
		float gravel_micro_patch = fbm2(rot_a * xz * 0.16 + vec2(11.2, 3.4));
		float pad_grit_var = fbm2(rot_b * xz * 0.085 + vec2(14.7, 6.2));

		float w_gravel_nat = clamp(
			smoothstep(0.24, 0.66, biome_n1 * 0.72 + gravel_micro_patch * 0.28) * 0.92 + steep_mask * 0.95 + lag_macro * 0.22,
			0.0,
			1.0
		);
		// Graded pads are finely crushed compacted basaltic grit + rolled ferric dust (no mud cracks, no big dunes!)
		float w_gravel = mix(w_gravel_nat, 0.58 + pad_grit_var * 0.26, any_pad_mask);
		float w_sand_nat = clamp(
			smoothstep(0.20, 0.72, 1.0 - biome_n1 * 0.82) * 0.94,
			0.0,
			1.0
		) * (1.0 - steep_mask * 0.55);
		float w_sand = mix(w_sand_nat, 0.54 - pad_grit_var * 0.22, any_pad_mask);

		// Close-range 2-tap tangent micro-parallax offset (< 16 m around boots!)
		vec2 xz_p = xz;
		float p_strength = parallax_depth * parallax_fade * (1.0 - any_pad_mask * 0.68);
		if (p_strength > 0.0002) {
			vec2 view_xz = view_dir_w.xz / max(abs(view_dir_w.y), 0.58);
			float ws_n = max(w_sand + w_gravel, 0.001);
			float fs = w_sand / ws_n;
			float fg = w_gravel / ws_n;
			vec2 wind_xz = rot2d(0.28) * xz;
			float h_tap1 = texture(sand_rah_tex, wind_xz * 0.28).b * fs
				+ texture(gravel_rah_tex, xz * 0.58).b * fg;
			vec2 xz_mid = xz - view_xz * ((h_tap1 - 0.5) * p_strength * 0.55);
			vec2 wind_mid = rot2d(0.28) * xz_mid;
			float h_tap2 = texture(sand_rah_tex, wind_mid * 0.28).b * fs
				+ texture(gravel_rah_tex, xz_mid * 0.58).b * fg;
			xz_p = xz - view_xz * (((h_tap1 + h_tap2) * 0.5 - 0.5) * p_strength);
		}

		// Analytical derivatives computed from UN-WARPED xz for artifact-free mipmaps across parallax
		vec2 dx_w = dFdx(xz);
		vec2 dy_w = dFdy(xz);

		// Gentle organic wind-wave warp so aeolian sand ripples meander naturally without grid lines
		vec2 sand_warp = vec2(
			fbm2(xz * 0.14 + vec2(3.1, 7.4)) - 0.5,
			fbm2(xz * 0.14 + vec2(17.9, 2.3)) - 0.5
		) * 0.55;

		vec3 alb_s = macro_mars_col;
		vec2 nxy_s = vec2(0.0);
		vec3 rah_s = vec3(0.95, 1.0, 0.42);
		if (w_sand > 0.02) {
			const float sc_s = 0.28; // ~3.57 m wind-aligned Martian aeolian sand ripples
			vec2 p_s = (xz_p + sand_warp) * sc_s;
			HexTileInfo hs = compute_hex_tile_wind(p_s * 0.42);
			sample_hex_pbr(sand_albedo_tex, sand_normal_tex, sand_rah_tex, p_s, dx_w * sc_s, dy_w * sc_s, hs, alb_s, nxy_s, rah_s);
		}

		vec3 alb_g = macro_mars_col;
		vec2 nxy_g = vec2(0.0);
		vec3 rah_g = vec3(0.90, 1.0, 0.54);
		if (w_gravel > 0.02) {
			const float sc_g = 0.58; // ~1.72 m razor-sharp angular dark basalt pebbles & volcanic grit!
			HexTileInfo hg = compute_hex_tile(xz_p * sc_g * 0.52);
			sample_hex_pbr(gravel_albedo_tex, gravel_normal_tex, gravel_rah_tex, xz_p * sc_g, dx_w * sc_g, dy_w * sc_g, hg, alb_g, nxy_g, rah_g);
		}

		// Promoted NASA PIA19677 fine ochre regolith dust micro-grain blended cleanly into close-range sand & pads
		// (harmonized to Arcadia HiRISE macro albedo -> rich micro-normals/AO/height, zero macro washout, zero shine!)
		float dust_micro_fade = 1.0 - smoothstep(28.0, 125.0, cam_dist);
		if (has_tatami_dust && dust_micro_fade > 0.002 && w_sand > 0.02) {
			const float sc_d = 0.82; // ~1.22 m Curiosity MAHLI millimeter-grain fine Martian regolith dust
			HexTileInfo hd = compute_hex_tile(xz_p * sc_d * 0.52);
			vec3 alb_d;
			vec2 nxy_d;
			vec3 rah_d;
			sample_hex_pbr(tatami_dust_albedo_tex, tatami_dust_normal_tex, tatami_dust_rah_tex, xz_p * sc_d, dx_w * sc_d, dy_w * sc_d, hd, alb_d, nxy_d, rah_d);
			float dust_w = (0.46 + any_pad_mask * 0.24) * dust_micro_fade;
			// Preserve wind-ripple macro height & orientation while layering authentic NASA regolith grain relief
			alb_s = mix(alb_s, alb_d, dust_w);
			nxy_s = nxy_s * mix(1.0, 0.78, dust_w * 0.5) + nxy_d * (0.62 * dust_micro_fade * (0.72 + any_pad_mask * 0.28));
			rah_s.r = max(rah_s.r, mix(rah_s.r, clamp(0.88 + rah_d.r * 0.10, 0.88, 0.97), dust_w));
			rah_s.g = mix(rah_s.g, clamp(0.62 + rah_d.g * 0.38, 0.62, 1.0), dust_w);
			rah_s.b = mix(rah_s.b, rah_d.b, dust_w * 0.38);
		}

		// Distance-adaptive height-blend transition:
		//  - Razor-sharp (0.14) at 0..30 m so dark basalt pebbles poke crisply through sand around your boots!
		//  - Silky seamless (0.58) at 120..460 m so 300 m Cam 01 orbit NEVER shows sharp camo-patch edges!
		float h_blend_w = mix(0.14, 0.58, smoothstep(26.0, 130.0, cam_dist));
		float e_s = (w_sand > 0.02) ? (rah_s.b * 0.52 + w_sand * 0.96) : -1.0;
		float e_g = (w_gravel > 0.02) ? (rah_g.b * 0.72 + w_gravel * 1.04) : -1.0;
		float max_e = max(e_s, e_g) - h_blend_w;
		float bs = max(e_s - max_e, 0.0);
		float bg = max(e_g - max_e, 0.0);
		float bsum = max(bs + bg, 1e-5);
		bs /= bsum;
		bg /= bsum;

		// Color-grade photographed CC0 albedos onto real NASA Perseverance / Arcadia Planitia palette:
		//  - Sand: warm dusty butterscotch ferric oxide
		//  - Gravel: bold charcoal-slate volcanic pebbles up close (< 50 m), harmonizing cleanly into
		//    cohesive Arcadia Planitia chromaticity at orbital distances (150..460 m -> ZERO camo blotches!)
		//  - Graded pads: dusty compacted ferric sand + fine crushed basaltic grit (zero mud cracks!)
		float far_harmonize = smoothstep(42.0, 145.0, cam_dist);
		float lum_s = dot(alb_s, vec3(0.299, 0.587, 0.114));
		vec3 mars_sand = macro_mars_col * clamp(0.82 + lum_s * 0.62, 0.74, 1.20) * vec3(1.02, 1.01, 0.97);

		float lum_g = dot(alb_g, vec3(0.299, 0.587, 0.114));
		float pebble_hi = smoothstep(0.24, 0.56, lum_g);
		vec3 basalt_stone = mix(vec3(0.16, 0.14, 0.13), vec3(0.46, 0.35, 0.27), pebble_hi);
		vec3 dust_matrix = macro_mars_col * clamp(0.62 + lum_g * 0.95, 0.54, 1.15);
		vec3 mars_gravel_near = mix(basalt_stone, dust_matrix, 0.44 + (1.0 - rah_g.b) * 0.30 + any_pad_mask * 0.22);
		vec3 mars_gravel_far = macro_mars_col * clamp(0.76 + lum_g * 0.68, 0.72, 1.18) * vec3(0.97, 0.96, 0.95);
		vec3 mars_gravel = mix(mars_gravel_near, mars_gravel_far, far_harmonize);

		vec3 blended_alb = mars_sand * bs + mars_gravel * bg;
		vec3 blended_rah = rah_s * bs + rah_g * bg;
		// Flatten sand ripple relief smoothly on artificially graded/compacted outpost & Starship pads
		float pad_ripple_atten = 1.0 - any_pad_mask * 0.80;
		float pad_grit_atten = 1.0 - any_pad_mask * 0.38;
		vec2 blended_nxy = nxy_s * (bs * 0.85 * pad_ripple_atten) + nxy_g * (bg * 1.25 * pad_grit_atten);

		col = mix(col, blended_alb, detail_fade * 0.94);
		pbr_nxy = blended_nxy * detail_fade * micro_normal_strength;
		// Bone-dry dusty Martian regolith is strictly ultra-matte (0.89..0.96 — ZERO plastic specular glare!)
		float dry_rough = clamp(0.89 + blended_rah.r * 0.08 - bg * 0.02, 0.88, 0.97);
		pbr_rough = mix(0.94, dry_rough, detail_fade);
		pbr_ao = mix(1.0, clamp(0.54 + blended_rah.g * 0.46, 0.54, 1.0), detail_fade);
	}

	// --- 2b. MID-TO-FAR 2-SCALE ROCKY SCREE & BASALTIC LAG DETAIL (35 m -> 1,750 m!) ---
	// Dual-scale crisp mipmapped rocky gravel/scree (7 m & 28 m wavelengths) keeps crater walls &
	// distant ridges visibly gritty and rocky — NEVER airbrushed clay, ZERO mud cracks, ZERO camo blotches!
	vec2 macro_nxy = vec2(0.0);
	if (has_pbr_detail && macro_pbr_fade > 0.002) {
		vec2 dx_m = dFdx(xz) * 0.68; // gentle sharpening keeps 100..600 m crater walls razor-crisp!
		vec2 dy_m = dFdy(xz) * 0.68;
		vec2 m_warp = vec2(
			fbm2(xz * 0.011 + vec2(4.2, 11.7)) - 0.5,
			fbm2(xz * 0.011 + vec2(19.1, 3.3)) - 0.5
		) * 5.5;

		// Scale 1 (~7.1 m rocky boulder/scree grit, crisp across 40..450 m)
		const float sc_m1 = 0.14;
		float m1_fade = smoothstep(22.0, 75.0, cam_dist) * (1.0 - smoothstep(280.0, 820.0, cam_dist));
		vec3 alb_m1 = vec3(0.5);
		vec2 nxy_m1 = vec2(0.0);
		vec3 rah_m1 = vec3(0.9, 1.0, 0.5);
		if (m1_fade > 0.002) {
			vec2 p_m1 = (xz + m_warp * 0.35) * sc_m1;
			HexTileInfo hm1 = compute_hex_tile(p_m1 * 0.48);
			sample_hex_pbr(gravel_albedo_tex, gravel_normal_tex, gravel_rah_tex, p_m1, dx_m * sc_m1, dy_m * sc_m1, hm1, alb_m1, nxy_m1, rah_m1);
		}

		// Scale 2 (~28.5 m broad rocky ejecta & volcanic lag grain, crisp across 140..1,750 m)
		const float sc_m2 = 0.036;
		float m2_fade = smoothstep(90.0, 260.0, cam_dist) * (1.0 - smoothstep(550.0, 1750.0, cam_dist));
		vec3 alb_m2 = vec3(0.5);
		vec2 nxy_m2 = vec2(0.0);
		vec3 rah_m2 = vec3(0.9, 1.0, 0.5);
		if (m2_fade > 0.002) {
			vec2 p_m2 = (xz + m_warp) * sc_m2;
			HexTileInfo hm2 = compute_hex_tile(p_m2 * 0.42);
			sample_hex_pbr(gravel_albedo_tex, gravel_normal_tex, gravel_rah_tex, p_m2, dx_m * sc_m2, dy_m * sc_m2, hm2, alb_m2, nxy_m2, rah_m2);
		}

		float lum_m1 = dot(alb_m1, vec3(0.299, 0.587, 0.114));
		float lum_m2 = dot(alb_m2, vec3(0.299, 0.587, 0.114));
		float pad_atten = 1.0 - any_pad_mask * 0.88;
		float rocky_w1 = (0.42 + crater_slope * 0.58) * m1_fade * pad_atten;
		float rocky_w2 = (0.34 + crater_slope * 0.56) * m2_fade * pad_atten;
		col *= mix(1.0, clamp(0.68 + lum_m1 * 0.96, 0.64, 1.28), rocky_w1 * 0.72);
		col *= mix(1.0, clamp(0.74 + lum_m2 * 0.80, 0.70, 1.24), rocky_w2 * 0.62);
		macro_nxy = (nxy_m1 * (0.68 + crater_slope * 0.62) * m1_fade + nxy_m2 * (0.52 + crater_slope * 0.65) * m2_fade) * pad_atten;
		pbr_ao *= mix(1.0, clamp(0.66 + rah_m1.g * 0.34, 0.66, 1.0), rocky_w1 * 0.58);
	}

	// --- 3. GRADED / COMPACTED OUTPOST PAD & SOFT ROVER TRACKS ---
	float grade_var = fbm2(rot_b * xz * 0.22 + vec2(9.1, 4.3));
	vec3 compacted_col = mix(col * 0.90, pad_compacted, 0.20 + grade_var * 0.10);
	col = mix(col, compacted_col, pad_mask * 0.56);

	float tracks = rover_track_mask(xz, pad_mask, detail_fade);
	col = mix(col, basalt_dark * 1.08, tracks * 0.26);

	// --- 4. AUTHENTIC MARTIAN CRATER GEOLOGY, DARK BASALT WALLS, SCREE CHUTES & STRATA ---
	// Strictly elevation-and-slope driven so flat y~0 Outpost / Main Menu Cam 01 stays 100% blotch-free
	// while real NASA impact craters (especially the -50 m Arcadia Bullseye Ice Crater!) exhibit
	// rich dark volcanic ejecta, wind-scoured floors, downslope scree chutes & concentric mineral strata!
	float crater_excav = smoothstep(-1.8, -13.0, v_world_pos.y) * (1.0 - any_pad_mask);
	float crater_deep = smoothstep(-16.0, -44.0, v_world_pos.y);
	float rim_crest = smoothstep(1.6, 7.5, v_world_pos.y) * smoothstep(0.03, 0.15, slope) * (1.0 - any_pad_mask);

	float strata_warp = fbm2(rot_a * xz * 0.0075 + vec2(2.1, 6.8)) * 3.8 + fbm2(rot_b * xz * 0.028) * 0.9;
	float strata_y = v_world_pos.y + strata_warp;
	float band_a = sin(strata_y * 0.85) * 0.5 + 0.5;
	float band_b = sin(strata_y * 2.25 + 1.4) * 0.5 + 0.5;
	float band_c = vnoise(vec2(strata_y * 0.65, (xz.x + xz.y) * 0.015));
	float strata_mix = clamp(band_a * 0.45 + band_b * 0.30 + band_c * 0.25, 0.0, 1.0);

	// Downslope volcanic scree & dark talus streaks running down crater walls
	vec2 slope_dir = normalize(vec2(wn.x, wn.z) + vec2(1e-5, 0.0));
	float chute_coord = dot(xz, vec2(-slope_dir.y, slope_dir.x)) * 0.065;
	float talus_streak = fbm2(vec2(chute_coord, v_world_pos.y * 0.075));
	vec3 dark_scree_col = mix(vec3(0.19, 0.13, 0.11), vec3(0.36, 0.23, 0.17), talus_streak * 0.75);

	vec3 cliff_col = mix(bedrock_dark * 0.92, basalt_dark * 1.08, smoothstep(0.22, 0.58, strata_mix));
	cliff_col = mix(cliff_col, hardpan_pale * 0.90, smoothstep(0.72, 0.92, strata_mix) * 0.55);
	cliff_col = mix(cliff_col, regolith_mid * 0.88, smoothstep(0.42, 0.68, band_a) * 0.25);

	// 4a-bis. Promoted NASA PIA25659 finely stratified Mars bedrock on steep crater walls, rims & gullies!
	// Sampled in horizontal-bedding slope coordinates so sedimentary/volcanic layers wrap crater walls cleanly.
	vec3 bedrock_n_world = vec3(0.0);
	float bedrock_fade = 1.0 - smoothstep(260.0, 980.0, cam_dist);
	if (has_tatami_bedrock && crater_slope > 0.01 && bedrock_fade > 0.002) {
		float br_u = dot(xz, vec2(-slope_dir.y, slope_dir.x)) * 0.17 + fbm2(rot_b * xz * 0.035) * 0.45;
		float br_v = strata_y * 0.24;
		vec2 br_uv = vec2(br_u, br_v);
		vec3 br_alb = texture(tatami_bedrock_albedo_tex, br_uv).rgb;
		vec3 br_rah = texture(tatami_bedrock_rah_tex, br_uv).rgb;
		vec2 br_nxy = texture(tatami_bedrock_normal_tex, br_uv).rg * 2.0 - 1.0;
		float br_nz = sqrt(max(0.04, 1.0 - dot(br_nxy, br_nxy)));
		vec2 br_slope = br_nxy / max(br_nz, 0.35);

		// Color-harmonize NASA Bettys Rock bedrock cleanly to Arcadia Planitia ochre/dark-basalt crater strata
		float br_lum = dot(br_alb, vec3(0.299, 0.587, 0.114));
		vec3 arcadia_bedrock = mix(bedrock_dark * 0.88, mix(macro_mars_col * 0.94, hardpan_pale * 0.92, 0.42), smoothstep(0.16, 0.78, br_lum));
		arcadia_bedrock = mix(arcadia_bedrock, br_alb * vec3(0.72, 0.66, 0.62), 0.30);

		float br_w = clamp(crater_slope * 0.72 + cliff_mask * 0.45, 0.0, 0.90) * bedrock_fade;
		cliff_col = mix(cliff_col, arcadia_bedrock, br_w);
		pbr_ao *= mix(1.0, clamp(0.60 + br_rah.g * 0.40, 0.60, 1.0), br_w * 0.68);
		pbr_rough = mix(pbr_rough, clamp(0.86 + br_rah.r * 0.10, 0.86, 0.96), br_w * 0.55);

		vec3 wall_tangent = normalize(vec3(-slope_dir.y, 0.0, slope_dir.x));
		bedrock_n_world = (wall_tangent * br_slope.x + vec3(0.0, -br_slope.y, 0.0)) * (0.48 * br_w);
	}

	// 4a. Dark volcanic basalt scree, ejecta wall dark rings & exposed bedrock on crater walls & escarpments
	float wall_dark_w = clamp(crater_slope * (0.48 + 0.52 * crater_excav) + steep_mask * 0.36, 0.0, 0.92);
	col = mix(col, dark_scree_col * 0.86, wall_dark_w * 0.74);
	col = mix(col, cliff_col, clamp(cliff_mask * 0.86 + crater_slope * crater_excav * 0.52, 0.0, 0.90));

	// 4b. Dark wind-scoured volcanic basalt sand pooling across crater basins + pale dusty sunlit rim crests
	vec3 crater_floor_basalt = mix(vec3(0.20, 0.13, 0.11), regolith_mid * 0.72, fbm2(rot_a * xz * 0.022 + vec2(3.1, 7.2)));
	col = mix(col, crater_floor_basalt, crater_excav * (1.0 - crater_slope * 0.40) * 0.56);
	col = mix(col, dust_light * vec3(1.06, 1.03, 0.98), rim_crest * 0.28);

	// --- 5. REAL NASA HiRISE SfS 4K NORMALS + SCANNED CC0 PBR NORMALS ---
	vec3 perturbed_wn = wn;
	float up_mask = smoothstep(0.32, 0.82, wn.y);

	// 5a. Real NASA HiRISE Frankot-Chellappa SfS 4K normal map:
	// OpenGL tangent convention: +R = East (+X), +G = North (-Z), +B = Up (+Y), neutral [128,128,255] outside swath.
	float sfs_slope_mag = 0.0;
	if (has_hirise_sfs_normal && hirise_domain > 0.001) {
		vec2 sfs_xy = texture(hirise_sfs_normal_tex, hirise_uv).rg * 2.0 - 1.0;
		float sfs_z = sqrt(max(0.04, 1.0 - dot(sfs_xy, sfs_xy)));
		vec3 sfs_delta = vec3(sfs_xy.x, 0.0, -sfs_xy.y) / max(sfs_z, 0.30);
		float sfs_dist_fade = 1.0 - smoothstep(1800.0, 4400.0, cam_dist);
		float sfs_w = hirise_domain * (1.0 - any_pad_mask) * sfs_normal_strength * sfs_dist_fade;
		perturbed_wn = normalize(perturbed_wn + sfs_delta * sfs_w);
		sfs_slope_mag = length(sfs_xy) * hirise_domain * (1.0 - any_pad_mask);
		// Subtle slope-reactive albedo darkening on steep SfS gully/ripple faces -> razor-sharp mid-ground relief!
		col *= mix(1.0, 0.88, clamp(sfs_slope_mag * 1.4, 0.0, 0.65) * sfs_dist_fade);
	}

	// 5b. Photographed CC0 + NASA Tatami regolith PBR micro-relief + mid-to-far macro scree normals
	if ((detail_fade > 0.002 || macro_pbr_fade > 0.002) && up_mask > 0.01) {
		perturbed_wn = normalize(perturbed_wn + vec3(pbr_nxy.x + macro_nxy.x, 0.0, pbr_nxy.y + macro_nxy.y) * up_mask);
	}

	// 5c. Sedimentary & NASA PIA25659 layered bedrock cliff normal perturbation on crater/scarp escarpments
	if (crater_slope > 0.01) {
		float ledge_deriv = cos(strata_y * 0.85) * 0.30 + cos(strata_y * 2.25 + 1.4) * 0.22;
		vec3 ledge_n = vec3(0.0, ledge_deriv * crater_slope * (0.45 + 0.55 * far_detail), 0.0);
		perturbed_wn = normalize(perturbed_wn + ledge_n + bedrock_n_world);
	}

	// --- 6. REAL ARCADIA PLANITIA TERRACED WATER-ICE / SULFATE FROST INSIDE BULLSEYE CRATER ---
	// Strictly inside the deep -50 m terraced Bullseye Ice Crater bowl (y < -23 m), expose pale dusty
	// glacier-ice / sulfate-cemented concentric terrace bands & shaded frost benches!
	float ice_frost = 0.0;
	if (v_world_pos.y < -22.5) {
		float depth_t = smoothstep(-23.0, -40.0, v_world_pos.y);
		float terrace_shelf = smoothstep(0.06, 0.26, slope) * (0.55 + 0.45 * sin(strata_y * 0.78));
		float shade_t = smoothstep(0.48, -0.22, dot(perturbed_wn, normalize(sun_direction)));
		float ice_vein = smoothstep(0.26, 0.76, fbm2(rot_a * xz * 0.042 + vec2(3.4, 9.2)));
		ice_frost = clamp(depth_t * (0.35 + 0.65 * terrace_shelf) * (0.45 + 0.55 * shade_t) * ice_vein * 0.82, 0.0, 0.76);
		vec3 dusty_ice_col = mix(vec3(0.68, 0.63, 0.58), vec3(0.79, 0.76, 0.72), crater_deep);
		col = mix(col, dusty_ice_col, ice_frost * 0.72);
	}

	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// --- 7. REALISTIC PBR ROUGHNESS & MICRO-AO ---
	float basalt_gloss = clamp(cliff_mask * 0.55 + sfs_slope_mag * 0.15, 0.0, 1.0);
	float rough = mix(pbr_rough, 0.82, basalt_gloss);
	rough = mix(rough, 0.93, pad_mask * 0.50);
	// Exposed icy permafrost benches catch a subtle cold mineral sheen (~0.48 roughness)
	rough = mix(rough, 0.48, ice_frost);

	// --- 8. SEAMLESS MARTIAN ATMOSPHERIC DUST HAZE (MATCHES mars_sky.gdshader 1:1 AT HORIZON) ---
	float dist_t = clamp((cam_dist - haze_start) / max(1.0, haze_end - haze_start), 0.0, 1.0);
	float height_thin = clamp(1.0 - max(v_world_pos.y, 0.0) * 0.0022, 0.74, 1.0);
	float exp_haze = 1.0 - exp(-(dist_t * sqrt(dist_t)) * 2.75 * height_thin);
	float rim_seal = smoothstep(0.76, 0.98, dist_t);
	float haze_f = clamp(max(exp_haze * haze_strength, rim_seal), 0.0, 1.0);

	vec3 active_haze = mix(haze_night_color, haze_twilight_color, clamp(twilight_t * 1.15, 0.0, 1.0));
	active_haze = mix(active_haze, haze_color, day_t);

	float sun_align = max(dot(view_dir_w, normalize(sun_direction)), 0.0);
	float halo_wide = pow(sun_align, 6.0) * 0.22;
	float halo_tight = pow(sun_align, 48.0) * 0.42;
	vec3 sun_halo_col = mix(vec3(0.95, 0.89, 0.80), vec3(0.42, 0.62, 0.82), twilight_t * 0.82);
	vec3 final_haze = active_haze + sun_halo_col * (halo_wide + halo_tight) * day_t;

	float transmit = 1.0 - haze_f;
	ALBEDO = col * transmit;
	ROUGHNESS = clamp(mix(rough, 0.98, haze_f), 0.46, 0.98);
	AO = mix(pbr_ao, 1.0, haze_f);
	AO_LIGHT_AFFECT = 0.36;
	METALLIC = 0.0;
	SPECULAR = mix(mix(0.13, 0.38, ice_frost), 0.0, haze_f);
	EMISSION = final_haze * haze_f;
}
