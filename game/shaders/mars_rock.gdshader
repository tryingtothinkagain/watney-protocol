shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Photographic Martian Basalt Rock Shader for Cycles-baked sculpted meshes (mars_basalt_rocks.glb):
//  - Preserves each rock's embedded hi-to-lo baked albedo, tangent normal, and glTF ORM (R=AO, G=Rough)
//  - Layers crisp triplanar CC0 volcanic basalt micro-detail up close (zero blurry boulders)
//  - Computes world-space upward wind-blown Martian dust deposition (world_normal.y > 0.42)
//  - Computes base regolith-skirt dust blend (local_y < 0.14) matching the exact surrounding
//    NASA HiRISE Arcadia Planitia regolith color for seamless physical grounding
//  - Seamless 10 km Martian atmospheric dust haze matching mars_regolith.gdshader.

// Per-rock Cycles-baked maps from mars_basalt_rocks.glb
uniform sampler2D baked_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_baked_albedo = false;
uniform sampler2D baked_normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_baked_normal = false;
uniform sampler2D baked_orm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_baked_orm = false;

// Shared NASA PIA24728 pitted Martian vesicular basalt micro-detail (Comfy-Tatami BC1/BC5 PBR)
uniform sampler2D micro_basalt_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D micro_basalt_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D micro_basalt_rah : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_micro_basalt = false;
uniform float micro_scale = 1.45;

// Co-registered NASA HiRISE albedo so settled rock dust matches exact local Martian dirt
uniform sampler2D hirise_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_albedo = false;
uniform float hirise_world_size = 8192.0;

uniform vec3 basalt_base_tint : source_color = vec3(0.38, 0.32, 0.29);
uniform vec3 dust_fallback_color : source_color = vec3(0.56, 0.36, 0.23);
uniform float top_dust_strength : hint_range(0.0, 1.0) = 0.48;
uniform float skirt_dust_strength : hint_range(0.0, 1.0) = 0.78;

// Atmospheric dust haze (synced with mars_regolith.gdshader)
uniform float day_t : hint_range(0.0, 1.0) = 1.0;
uniform float twilight_t : hint_range(0.0, 1.0) = 0.0;
uniform vec3 haze_color : source_color = vec3(0.84, 0.57, 0.38);
uniform vec3 haze_twilight_color : source_color = vec3(0.64, 0.35, 0.24);
uniform vec3 haze_night_color : source_color = vec3(0.022, 0.024, 0.038);
uniform float haze_start = 380.0;
uniform float haze_end = 9600.0;
uniform float haze_strength = 0.96;
uniform vec3 sun_direction = vec3(0.4, 0.6, -0.5);

varying vec3 v_world_pos;
varying vec3 v_world_normal;
varying float v_local_y;
varying vec3 v_inst_color;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.53);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_local_y = VERTEX.y;
	v_inst_color = COLOR.rgb;
}

void fragment() {
	vec3 view_pos = (VIEW_MATRIX * vec4(v_world_pos, 1.0)).xyz;
	float cam_dist = length(view_pos);
	float micro_fade = 1.0 - smoothstep(10.0, 42.0, cam_dist);

	// 1. Sample 2048^2 Cycles-baked hi-to-lo rock maps (per-rock sculpted facets, flutes, pits & cavity AO)
	vec3 rock_col = basalt_base_tint;
	float baked_ao = 1.0;
	float baked_rough = 0.78;
	if (has_baked_albedo) {
		vec3 balb = texture(baked_albedo_tex, UV).rgb;
		// Preserve full 2048^2 Cycles volcanic mineral contrast & warm iron-oxide weathering without crushing shadows
		rock_col = mix(basalt_base_tint, max(balb * 1.32, basalt_base_tint * 0.58), 0.84);
	}
	if (has_baked_orm) {
		vec3 orm = texture(baked_orm_tex, UV).rgb;
		baked_ao = clamp(0.36 + orm.r * 0.64, 0.36, 1.0);
		baked_rough = clamp(0.66 + orm.g * 0.30, 0.66, 0.96);
	}

	// Subtle per-instance geological mineral variation (dark fractured basalt -> oxidized rusty brown)
	rock_col *= mix(vec3(0.84, 0.80, 0.78), vec3(1.16, 1.05, 0.96), clamp(v_inst_color, vec3(0.0), vec3(1.0)));

	// 2. Layer triplanar NASA PIA24728 pitted Martian vesicular basalt micro-detail up close
	//    (BC5/RGTC Z-reconstructed normals + vesicular pit AO + authentic Mars volcanic mineral patina!)
	vec3 wn = normalize(v_world_normal);
	vec3 tri_w = pow(abs(wn), vec3(4.0));
	tri_w /= max(tri_w.x + tri_w.y + tri_w.z, 1e-5);
	vec2 uv_x = v_world_pos.zy * micro_scale;
	vec2 uv_y = v_world_pos.xz * micro_scale;
	vec2 uv_z = v_world_pos.xy * micro_scale;

	vec3 micro_n_world = vec3(0.0);
	float vesicular_pit = 0.0;
	if (has_micro_basalt && micro_fade > 0.002) {
		vec3 ma = texture(micro_basalt_albedo, uv_x).rgb * tri_w.x
			+ texture(micro_basalt_albedo, uv_y).rgb * tri_w.y
			+ texture(micro_basalt_albedo, uv_z).rgb * tri_w.z;
		float ma_lum = dot(ma, vec3(0.299, 0.587, 0.114));
		// Blend genuine NASA vesicular basalt chromaticity (dark gray-brown volcanic stone + ochre pit flecks)
		// alongside micro-luminance relief so rocks read as authentic Martian vesicular basalt, not generic gray Earth stone!
		vec3 ves_col = mix(rock_col * clamp(0.64 + ma_lum * 1.15, 0.58, 1.32), ma * 0.78, 0.42);
		rock_col = mix(rock_col, ves_col, 0.76 * micro_fade);

		vec3 mrah = texture(micro_basalt_rah, uv_x).rgb * tri_w.x
			+ texture(micro_basalt_rah, uv_y).rgb * tri_w.y
			+ texture(micro_basalt_rah, uv_z).rgb * tri_w.z;
		baked_rough = mix(baked_rough, clamp(0.74 + mrah.r * 0.22, 0.74, 0.96), 0.52 * micro_fade);
		baked_ao *= mix(1.0, clamp(0.56 + mrah.g * 0.44, 0.56, 1.0), 0.62 * micro_fade);
		vesicular_pit = (1.0 - clamp(mrah.g, 0.0, 1.0)) * micro_fade;

		// Reconstruct tangent-space Z cleanly from XY so 2-channel BC5/RGTC and 3-channel RGB normals match identically
		vec2 nx_xy = texture(micro_basalt_normal, uv_x).rg * 2.0 - 1.0;
		float nx_z = sqrt(max(0.04, 1.0 - dot(nx_xy, nx_xy)));
		vec2 nx = nx_xy / max(nx_z, 0.35);

		vec2 ny_xy = texture(micro_basalt_normal, uv_y).rg * 2.0 - 1.0;
		float ny_z = sqrt(max(0.04, 1.0 - dot(ny_xy, ny_xy)));
		vec2 ny = ny_xy / max(ny_z, 0.35);

		vec2 nz_xy = texture(micro_basalt_normal, uv_z).rg * 2.0 - 1.0;
		float nz_z = sqrt(max(0.04, 1.0 - dot(nz_xy, nz_xy)));
		vec2 nz = nz_xy / max(nz_z, 0.35);

		micro_n_world = (vec3(0.0, nx.y, nx.x) * tri_w.x
			+ vec3(ny.x, 0.0, -ny.y) * tri_w.y
			+ vec3(nz.x, nz.y, 0.0) * tri_w.z) * 0.52 * micro_fade;
	}

	// Combine 2048^2 Cycles-baked tangent normal map + triplanar NASA vesicular basalt relief (UDN blend!)
	vec3 world_n_final = wn;
	if (has_baked_normal) {
		vec2 bn_xy = texture(baked_normal_tex, UV).rg * 2.0 - 1.0;
		// Reconstruct tangent-space Z cleanly from XY so both 2-channel BC5/RGTC and 3-channel RGB normals match identically
		float bn_z = sqrt(max(0.04, 1.0 - dot(bn_xy, bn_xy)));
		vec3 wt = normalize((INV_VIEW_MATRIX * vec4(TANGENT, 0.0)).xyz);
		vec3 wb = normalize((INV_VIEW_MATRIX * vec4(BINORMAL, 0.0)).xyz);
		vec2 micro_ts = vec2(dot(micro_n_world, wt), dot(micro_n_world, wb));
		vec3 combined_ts = normalize(vec3(bn_xy * 1.10 + micro_ts * 0.72, max(bn_z, 0.22)));
		NORMAL_MAP = combined_ts * 0.5 + 0.5;
		NORMAL_MAP_DEPTH = 1.12;
		world_n_final = normalize(wn + micro_n_world * 0.72 + wt * bn_xy.x * 0.55 + wb * bn_xy.y * 0.55);
	} else {
		world_n_final = normalize(wn + micro_n_world);
		NORMAL = normalize((VIEW_MATRIX * vec4(world_n_final, 0.0)).xyz);
	}

	// 3. Exact local Arcadia Planitia dust color (matched to mars_regolith.gdshader!)
	vec3 local_dust = dust_fallback_color;
	if (has_hirise_albedo) {
		float edge = max(abs(v_world_pos.x), abs(v_world_pos.z));
		float dom = 1.0 - smoothstep(hirise_world_size * 0.463, hirise_world_size * 0.498, edge);
		if (dom > 0.001) {
			vec2 huv = clamp(v_world_pos.xz / hirise_world_size + vec2(0.5), vec2(0.00025), vec2(0.99975));
			vec3 nalb = texture(hirise_albedo_tex, huv).rgb;
			float nlum = dot(nalb, vec3(0.299, 0.587, 0.114));
			nalb = mix(vec3(nlum), nalb, 0.82) * vec3(0.99, 1.05, 1.12);
			local_dust = mix(local_dust, nalb, dom * 0.92);
		}
	}

	// 4. Crisp Martian dust deposition: settles on upward ledges, inside vesicular pits/crevices, and base skirt
	//    while preserving sharp dark volcanic basalt facets & micro-chipped edges!
	float dust_break = vnoise(v_world_pos.xz * 3.6 + vec2(v_world_pos.y * 4.2, 4.7));
	float up_dust = smoothstep(0.54, 0.88, world_n_final.y) * (0.48 + 0.52 * dust_break) * top_dust_strength;
	// Dusty ferric ochre collects naturally inside deep cavities & vesicular basalt pits
	float pit_dust = ((1.0 - baked_ao) * 0.48 + vesicular_pit * 0.34) * smoothstep(-0.20, 0.52, world_n_final.y);
	// Low base regolith-skirt dust blend anchors rock into surrounding sand without coating thin <10 cm cobbles
	float skirt_h = 0.08 + (dust_break - 0.5) * 0.04;
	float skirt_dust = (1.0 - smoothstep(-0.025, skirt_h, v_local_y)) * skirt_dust_strength;
	float patina_dust = 0.07 + dust_break * 0.05;

	float total_dust = clamp(max(max(up_dust + pit_dust, skirt_dust), patina_dust), 0.0, 0.84);
	vec3 col = mix(rock_col, local_dust * (0.94 + dust_break * 0.12), total_dust);
	float rough = mix(baked_rough, 0.95, total_dust);

	// 5. Seamless atmospheric dust haze for distant crater boulders
	float dist_t = clamp((cam_dist - haze_start) / max(1.0, haze_end - haze_start), 0.0, 1.0);
	float exp_haze = 1.0 - exp(-(dist_t * sqrt(dist_t)) * 2.75);
	float haze_f = clamp(exp_haze * haze_strength, 0.0, 1.0);
	vec3 active_haze = mix(haze_night_color, haze_twilight_color, clamp(twilight_t * 1.15, 0.0, 1.0));
	active_haze = mix(active_haze, haze_color, day_t);

	float transmit = 1.0 - haze_f;
	ALBEDO = col * transmit;
	ROUGHNESS = clamp(mix(rough, 0.98, haze_f), 0.68, 0.98);
	AO = mix(baked_ao, 1.0, total_dust * 0.45);
	AO_LIGHT_AFFECT = 0.24;
	METALLIC = 0.0;
	SPECULAR = mix(0.22, 0.0, haze_f);
	EMISSION = active_haze * haze_f;
}
