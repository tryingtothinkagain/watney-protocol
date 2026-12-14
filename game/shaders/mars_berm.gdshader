shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Ultra-Quality Seamless Martian Regolith Berm Shader (1:1 Match with mars_regolith.gdshader!):
//  - World-space stochastic hex-tiled photographed CC0 PBR ground sets (sand_ripples + gravel_regolith)
//    + triplanar basalt_rock micro-detail on steep 32-35 deg bulldozed flanks
//  - Co-registered 4K NASA MRO HiRISE albedo & SfS normal map so berm toes melt seamlessly
//    into the exact surrounding Arcadia Planitia regolith with ZERO hard crease or seam!
//  - Vertex COLOR channels (encoded by MarsBermBuilder):
//      COLOR.r = normalized height above local ground (0.0 at flared scree toe -> 1.0 at crest)
//      COLOR.g = Starship pad-facing inner blast face mask (0.0 -> 1.0 for heat-sintered Raptor scour)
//      COLOR.b = downslope gully / scree cavity AO factor (0.0 deep gully -> 1.0 crest/ridge)
//  - Exact same 10 km Martian atmospheric dust haze as mars_regolith.gdshader & mars_sky.gdshader.

// Martian surface palette (1:1 match with mars_regolith.gdshader)
uniform vec3 dust_light : source_color = vec3(0.66, 0.44, 0.29);
uniform vec3 regolith_mid : source_color = vec3(0.52, 0.33, 0.21);
uniform vec3 basalt_dark : source_color = vec3(0.26, 0.19, 0.15);
uniform vec3 bedrock_dark : source_color = vec3(0.20, 0.15, 0.13);
uniform vec3 scorch_crust : source_color = vec3(0.15, 0.11, 0.095);

uniform float micro_normal_strength : hint_range(0.0, 1.5) = 0.62;
uniform vec2 blast_center_xz = vec2(180.0, 300.0);

// Co-registered 4K NASA MRO HiRISE albedo & SfS normal map
uniform sampler2D hirise_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_albedo = false;
uniform sampler2D hirise_sfs_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_sfs_normal = false;
uniform float hirise_world_size = 8192.0;
uniform float hirise_blend_strength : hint_range(0.0, 1.0) = 0.96;

// Photographed CC0 Ground & Volcanic Basalt PBR Sets (R=Roughness, G=AO, B=Height in *_rah)
uniform sampler2D sand_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D gravel_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D basalt_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D basalt_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D basalt_rah_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform bool has_pbr_detail = false;
uniform bool has_basalt_detail = false;

// Seamless Martian atmospheric dust haze (synced with mars_regolith.gdshader & MarsClock)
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
varying vec3 v_berm_meta; // r=height_t, g=blast_mask, b=gully_ao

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
	const float base_wind = 0.28;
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

	out_alb = textureGrad(alb_tex, uv1, dx1, dy1).rgb * h.w.x
		+ textureGrad(alb_tex, uv2, dx2, dy2).rgb * h.w.y
		+ textureGrad(alb_tex, uv3, dx3, dy3).rgb * h.w.z;

	out_rah = textureGrad(rah_tex, uv1, dx1, dy1).rgb * h.w.x
		+ textureGrad(rah_tex, uv2, dx2, dy2).rgb * h.w.y
		+ textureGrad(rah_tex, uv3, dx3, dy3).rgb * h.w.z;

	vec3 tn1 = textureGrad(norm_tex, uv1, dx1, dy1).rgb * 2.0 - 1.0;
	vec3 tn2 = textureGrad(norm_tex, uv2, dx2, dy2).rgb * 2.0 - 1.0;
	vec3 tn3 = textureGrad(norm_tex, uv3, dx3, dy3).rgb * 2.0 - 1.0;
	vec2 s1 = transpose(h.rot1) * (vec2(tn1.x, -tn1.y) / max(tn1.z, 0.30));
	vec2 s2 = transpose(h.rot2) * (vec2(tn2.x, -tn2.y) / max(tn2.z, 0.30));
	vec2 s3 = transpose(h.rot3) * (vec2(tn3.x, -tn3.y) / max(tn3.z, 0.30));
	out_nxy = s1 * h.w.x + s2 * h.w.y + s3 * h.w.z;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_berm_meta = COLOR.rgb;
}

void fragment() {
	vec2 xz = v_world_pos.xz;
	vec3 view_pos = (VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz;
	float cam_dist = length(view_pos);
	vec3 cam_world_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 view_dir_w = normalize(v_world_pos - cam_world_pos);

	float detail_fade = 1.0 - smoothstep(115.0, 460.0, cam_dist);
	float flank_fade = 1.0 - smoothstep(45.0, 180.0, cam_dist);

	// Unpack berm geological metadata from vertex COLOR
	float height_t = clamp(v_berm_meta.r, 0.0, 1.0);
	float blast_mask = clamp(v_berm_meta.g, 0.0, 1.0);
	float gully_ao = clamp(v_berm_meta.b, 0.0, 1.0);

	// Seamless skirt-toe blend mask: 1.0 right at the parabolic foot apron -> 0.0 up the berm flank
	float toe_blend = 1.0 - smoothstep(0.0, 0.42, height_t);

	// Match mars_regolith.gdshader's Starship pad mask so the Starship berm outer skirt matches the
	// warm dusty pad apron 1:1 with ZERO cool-gray color step!
	float sp_mask = 1.0 - smoothstep(34.0, 52.0, length(xz - blast_center_xz));

	// Gently blend geometric normal toward world-up terrain normal right at the skirt toe
	// so specular & diffuse lighting melts 100% seamlessly into mars_regolith.gdshader!
	vec3 wn_geo = normalize(v_world_normal);
	vec3 wn = normalize(mix(wn_geo, vec3(0.0, 1.0, 0.0), toe_blend * 0.72));
	float slope = clamp(1.0 - wn.y, 0.0, 1.0);
	float flank_mask = smoothstep(0.08, 0.30, slope) * (1.0 - toe_blend);
	float crest_dust_mask = smoothstep(0.68, 0.94, wn.y) * smoothstep(0.45, 0.88, height_t);

	const mat2 rot_a = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	const mat2 rot_b = mat2(vec2(0.36, -0.93), vec2(0.93, 0.36));

	// --- 1. EXACT ARCADIA PLANITIA BASE + 4K NASA HiRISE ALBEDO (1:1 WITH GROUND!) ---
	vec2 wind_uv = vec2(xz.x * 0.0020 + xz.y * 0.0012, -xz.x * 0.0008 + xz.y * 0.0032);
	float basin_tone = fbm3(wind_uv + vec2(3.1, 8.4));
	float regional_var = fbm2(rot_a * xz * 0.0065 + vec2(14.7, 2.3));
	float dust_index = clamp(basin_tone * 0.58 + regional_var * 0.42, 0.0, 1.0);
	vec3 col = mix(regolith_mid * 0.94, dust_light * 0.96, smoothstep(0.22, 0.78, dust_index));
	col *= mix(vec3(0.96, 0.94, 0.93), vec3(1.04, 1.02, 0.99), basin_tone);

	float hirise_edge = max(abs(xz.x), abs(xz.y));
	float hirise_domain = 1.0 - smoothstep(hirise_world_size * 0.463, hirise_world_size * 0.498, hirise_edge);
	vec2 hirise_uv = clamp(xz / hirise_world_size + vec2(0.5), vec2(0.00025), vec2(0.99975));
	if (has_hirise_albedo && hirise_domain > 0.001) {
		vec3 nasa_alb = texture(hirise_albedo_tex, hirise_uv).rgb;
		float alb_lum = dot(nasa_alb, vec3(0.299, 0.587, 0.114));
		nasa_alb = mix(vec3(alb_lum), nasa_alb, 0.80) * vec3(0.98, 1.04, 1.11);
		col = mix(col, nasa_alb, hirise_domain * hirise_blend_strength);
	}

	// Exact same subtle macro wind streaks as mars_regolith.gdshader (attenuated by sp_mask identically!)
	float streak_macro = fbm3(vec2(xz.x * 0.0068 + xz.y * 0.0038, -xz.x * 0.0022 + xz.y * 0.0115) + vec2(7.3, 2.9));
	float lag_macro = smoothstep(0.32, 0.72, fbm2(rot_b * xz * 0.016 + vec2(19.4, 8.1)));
	col = mix(col * vec3(0.91, 0.89, 0.88), col * vec3(1.06, 1.04, 0.99), smoothstep(0.24, 0.78, streak_macro));
	col = mix(col, mix(col, basalt_dark * 1.45, 0.24), lag_macro * (1.0 - sp_mask) * 0.55);
	vec3 macro_mars_col = col;

	// --- 2. WORLD-SPACE STOCHASTIC CC0 PBR SAND + VOLCANIC SCREE GRAVEL (MATCHES GROUND 1:1!) ---
	vec2 pbr_nxy = vec2(0.0);
	float pbr_rough = 0.93;
	float pbr_ao = 1.0;

	if (has_pbr_detail && detail_fade > 0.002) {
		vec2 dx_w = dFdx(xz);
		vec2 dy_w = dFdy(xz);

		float biome_n1 = fbm2(rot_a * xz * 0.042 + vec2(5.1, 14.3));
		float gravel_micro = fbm2(rot_a * xz * 0.16 + vec2(11.2, 3.4));
		float pad_grit_var = fbm2(rot_b * xz * 0.085 + vec2(14.7, 6.2));

		// At the skirt toe, match surrounding ground's exact sand/gravel weights (including sp_mask!);
		// up the ~33 deg bulldozed flanks, coarse crushed basaltic scree emerges organically!
		float w_gravel_nat = clamp(
			smoothstep(0.24, 0.66, biome_n1 * 0.72 + gravel_micro * 0.28) * 0.92 + lag_macro * 0.22,
			0.0,
			1.0
		);
		float w_gravel_ground = mix(w_gravel_nat, 0.58 + pad_grit_var * 0.26, sp_mask);
		float w_gravel = mix(clamp(w_gravel_ground + flank_mask * 0.55 + (1.0 - gully_ao) * 0.32, 0.0, 1.0), w_gravel_ground, toe_blend);
		float w_sand_nat = clamp(smoothstep(0.20, 0.72, 1.0 - biome_n1 * 0.82) * 0.94, 0.0, 1.0);
		float w_sand_ground = mix(w_sand_nat, 0.54 - pad_grit_var * 0.22, sp_mask);
		float w_sand = mix(clamp(w_sand_ground * (1.0 - flank_mask * 0.45) + crest_dust_mask * 0.52, 0.12, 1.0), w_sand_ground, toe_blend);

		vec2 sand_warp = vec2(
			fbm2(xz * 0.14 + vec2(3.1, 7.4)) - 0.5,
			fbm2(xz * 0.14 + vec2(17.9, 2.3)) - 0.5
		) * 0.55;

		const float sc_s = 0.28;
		vec2 p_s = (xz + sand_warp) * sc_s;
		HexTileInfo hs = compute_hex_tile_wind(p_s * 0.42);
		vec3 alb_s; vec2 nxy_s; vec3 rah_s;
		sample_hex_pbr(sand_albedo_tex, sand_normal_tex, sand_rah_tex, p_s, dx_w * sc_s, dy_w * sc_s, hs, alb_s, nxy_s, rah_s);

		const float sc_g = 0.58;
		HexTileInfo hg = compute_hex_tile(xz * sc_g * 0.52);
		vec3 alb_g; vec2 nxy_g; vec3 rah_g;
		sample_hex_pbr(gravel_albedo_tex, gravel_normal_tex, gravel_rah_tex, xz * sc_g, dx_w * sc_g, dy_w * sc_g, hg, alb_g, nxy_g, rah_g);

		float h_blend_w = mix(0.14, 0.58, smoothstep(26.0, 130.0, cam_dist));
		float e_s = rah_s.b * 0.52 + w_sand * 0.96;
		float e_g = rah_g.b * 0.72 + w_gravel * 1.04;
		float max_e = max(e_s, e_g) - h_blend_w;
		float bs = max(e_s - max_e, 0.0);
		float bg = max(e_g - max_e, 0.0);
		float bsum = max(bs + bg, 1e-5);
		bs /= bsum;
		bg /= bsum;

		float far_harmonize = smoothstep(42.0, 145.0, cam_dist);
		float lum_s = dot(alb_s, vec3(0.299, 0.587, 0.114));
		vec3 mars_sand = macro_mars_col * clamp(0.82 + lum_s * 0.62, 0.74, 1.20) * vec3(1.02, 1.01, 0.97);

		float lum_g = dot(alb_g, vec3(0.299, 0.587, 0.114));
		float pebble_hi = smoothstep(0.24, 0.56, lum_g);
		vec3 basalt_stone = mix(vec3(0.16, 0.14, 0.13), vec3(0.46, 0.35, 0.27), pebble_hi);
		vec3 dust_matrix = macro_mars_col * clamp(0.62 + lum_g * 0.95, 0.54, 1.15);
		vec3 mars_gravel_near = mix(basalt_stone, dust_matrix, 0.44 + (1.0 - rah_g.b) * 0.30 + sp_mask * 0.22);
		vec3 mars_gravel_far = macro_mars_col * clamp(0.76 + lum_g * 0.68, 0.72, 1.18) * vec3(0.97, 0.96, 0.95);
		vec3 mars_gravel = mix(mars_gravel_near, mars_gravel_far, far_harmonize);

		vec3 blended_alb = mars_sand * bs + mars_gravel * bg;
		vec3 blended_rah = rah_s * bs + rah_g * bg;
		float pad_ripple_atten = 1.0 - sp_mask * 0.72 * toe_blend;
		vec2 blended_nxy = nxy_s * (bs * 0.78 * pad_ripple_atten) + nxy_g * (bg * 1.05);

		col = mix(col, blended_alb, detail_fade * 0.94);
		pbr_nxy = blended_nxy * detail_fade * micro_normal_strength;
		float dry_rough = clamp(0.86 + blended_rah.r * 0.11 - bg * 0.03, 0.85, 0.97);
		pbr_rough = mix(0.94, dry_rough, detail_fade);
		pbr_ao = mix(1.0, clamp(0.54 + blended_rah.g * 0.46, 0.54, 1.0), detail_fade);
	}

	// --- 3. TRIPLANAR BASALT SCREE ON STEEP FLANKS + DOWNSLOPE TALUS STREAKS ---
	vec3 tri_n_world = vec3(0.0);
	if (has_basalt_detail && flank_fade > 0.002 && flank_mask > 0.01) {
		vec3 tri_w = pow(abs(wn_geo), vec3(4.0));
		tri_w /= max(tri_w.x + tri_w.y + tri_w.z, 1e-5);
		float b_sc = 0.52;
		vec2 uv_x = v_world_pos.zy * b_sc;
		vec2 uv_y = v_world_pos.xz * b_sc;
		vec2 uv_z = v_world_pos.xy * b_sc;

		vec3 ba = texture(basalt_albedo_tex, uv_x).rgb * tri_w.x
			+ texture(basalt_albedo_tex, uv_y).rgb * tri_w.y
			+ texture(basalt_albedo_tex, uv_z).rgb * tri_w.z;
		float ba_lum = dot(ba, vec3(0.299, 0.587, 0.114));
		vec3 flank_scree = mix(basalt_dark * 1.15, macro_mars_col * 0.94, smoothstep(0.14, 0.54, ba_lum));
		col = mix(col, flank_scree, flank_mask * flank_fade * 0.28);

		vec2 nx = texture(basalt_normal_tex, uv_x).rg * 2.0 - 1.0;
		vec2 ny = texture(basalt_normal_tex, uv_y).rg * 2.0 - 1.0;
		vec2 nz = texture(basalt_normal_tex, uv_z).rg * 2.0 - 1.0;
		tri_n_world = (vec3(0.0, nx.y, nx.x) * tri_w.x
			+ vec3(ny.x, 0.0, -ny.y) * tri_w.y
			+ vec3(nz.x, nz.y, 0.0) * tri_w.z) * 0.36 * flank_mask * flank_fade;
	}

	// Downslope scree rills & subtle excavator-pushed horizontal lift compaction bands
	vec2 horiz_dir = normalize(vec2(wn_geo.x, wn_geo.z) + vec2(1e-5, 0.0));
	float rill_u = dot(xz, vec2(-horiz_dir.y, horiz_dir.x)) * 0.85;
	float rill_n = fbm2(vec2(rill_u, v_world_pos.y * 0.42));
	float lift_band = sin(v_world_pos.y * 4.2 + fbm2(xz * 0.25) * 2.2) * 0.5 + 0.5;
	float gully_dark = (1.0 - gully_ao) * (1.0 - toe_blend);
	// Subtle dark basaltic scree gathers in downslope rills; brighter wind-blown dust settles on the flat crest!
	col = mix(col, basalt_dark * 1.18, clamp(gully_dark * 0.36 + flank_mask * (1.0 - rill_n) * 0.18, 0.0, 0.46));
	col *= mix(0.96, 1.03, lift_band * flank_mask);
	col = mix(col, dust_light * 0.98, crest_dust_mask * 0.24);

	// --- 4. STARSHIP RAPTOR HEAT-SINTERED / BLAST-SCOURED INNER CRUST (COLOR.g) ---
	float scorch_f = 0.0;
	if (blast_mask > 0.01) {
		vec2 from_pad = xz - blast_center_xz;
		float pad_ang = atan(from_pad.y, from_pad.x);
		float radial_scour = fbm2(vec2(pad_ang * 14.0, length(from_pad) * 0.22 + v_world_pos.y * 0.65));
		float vitrify_patch = smoothstep(0.28, 0.78, fbm2(rot_a * xz * 0.35 + vec2(4.1, 8.7)));
		scorch_f = clamp(blast_mask * (0.48 + 0.52 * radial_scour) * (1.0 - toe_blend * 0.85), 0.0, 0.88);
		vec3 sintered_col = mix(scorch_crust, basalt_dark * 0.82, vitrify_patch * 0.55);
		col = mix(col, sintered_col, scorch_f * 0.76);
	}

	// --- 5. SEAMLESS NORMAL COMPOSITION (MATCHES GROUND SfS AT TOE!) ---
	vec3 perturbed_wn = wn;
	if (has_hirise_sfs_normal && hirise_domain > 0.001 && toe_blend > 0.01) {
		vec3 sfs_tn = texture(hirise_sfs_normal_tex, hirise_uv).rgb * 2.0 - 1.0;
		vec3 sfs_delta = vec3(sfs_tn.x, 0.0, -sfs_tn.y) / max(sfs_tn.z, 0.30);
		perturbed_wn = normalize(perturbed_wn + sfs_delta * (hirise_domain * toe_blend * 1.45));
	}
	if (detail_fade > 0.002) {
		perturbed_wn = normalize(perturbed_wn + vec3(pbr_nxy.x, 0.0, pbr_nxy.y) * smoothstep(0.22, 0.80, wn.y));
	}
	perturbed_wn = normalize(perturbed_wn + tri_n_world);
	NORMAL = normalize((VIEW_MATRIX * vec4(perturbed_wn, 0.0)).xyz);

	// --- 6. REALISTIC PBR ROUGHNESS, CAVITY AO & 10 KM MARTIAN HAZE ---
	float rough = mix(pbr_rough, 0.88, flank_mask * 0.45);
	rough = mix(rough, 0.76, scorch_f * 0.55); // slight sintered glassiness on Raptor-baked inner crust
	float cavity_ao = mix(1.0, clamp(0.68 + gully_ao * 0.32, 0.68, 1.0), 1.0 - toe_blend);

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
	ROUGHNESS = clamp(mix(rough, 0.98, haze_f), 0.68, 0.98);
	AO = mix(pbr_ao * cavity_ao, 1.0, haze_f);
	AO_LIGHT_AFFECT = 0.36;
	METALLIC = 0.0;
	SPECULAR = mix(mix(0.13, 0.22, scorch_f), 0.0, haze_f);
	EMISSION = final_haze * haze_f;
}
