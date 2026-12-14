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

// Shared CC0 photographed volcanic basalt micro-detail (Poly Haven dark_rock_02)
uniform sampler2D micro_basalt_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D micro_basalt_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D micro_basalt_rah : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_micro_basalt = false;
uniform float micro_scale = 1.65;

// Co-registered NASA HiRISE albedo so settled rock dust matches exact local Martian dirt
uniform sampler2D hirise_albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_hirise_albedo = false;
uniform float hirise_world_size = 8192.0;

uniform vec3 basalt_base_tint : source_color = vec3(0.40, 0.34, 0.31);
uniform vec3 dust_fallback_color : source_color = vec3(0.56, 0.36, 0.23);
uniform float top_dust_strength : hint_range(0.0, 1.0) = 0.76;
uniform float skirt_dust_strength : hint_range(0.0, 1.0) = 0.86;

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
	float micro_fade = 1.0 - smoothstep(14.0, 52.0, cam_dist);

	// 1. Sample Cycles-baked hi-to-lo rock maps (per-rock sculpted facets, pits & crevice AO)
	vec3 rock_col = basalt_base_tint;
	float baked_ao = 1.0;
	float baked_rough = 0.78;
	if (has_baked_albedo) {
		vec3 balb = texture(baked_albedo_tex, UV).rgb;
		// Keep rich weathered volcanic iron-gray basalt with subtle Martian oxide patina (never crushed black!)
		rock_col = mix(basalt_base_tint, max(balb * 1.28, basalt_base_tint * 0.65), 0.72);
	}
	if (has_baked_orm) {
		vec3 orm = texture(baked_orm_tex, UV).rgb;
		baked_ao = clamp(0.42 + orm.r * 0.58, 0.42, 1.0);
		baked_rough = clamp(0.68 + orm.g * 0.28, 0.68, 0.96);
	}

	// Apply subtle per-instance geological mineral variation (weathered charcoal basalt -> oxidized rusty brown)
	rock_col *= mix(vec3(0.84, 0.80, 0.78), vec3(1.18, 1.06, 0.96), clamp(v_inst_color, vec3(0.0), vec3(1.0)));

	// 2. Layer triplanar CC0 volcanic basalt micro-detail up close (crisp at 30 cm!)
	vec3 wn = normalize(v_world_normal);
	vec3 tri_w = pow(abs(wn), vec3(4.0));
	tri_w /= max(tri_w.x + tri_w.y + tri_w.z, 1e-5);
	vec2 uv_x = v_world_pos.zy * micro_scale;
	vec2 uv_y = v_world_pos.xz * micro_scale;
	vec2 uv_z = v_world_pos.xy * micro_scale;

	vec3 micro_n_world = vec3(0.0);
	if (has_micro_basalt && micro_fade > 0.002) {
		vec3 ma = texture(micro_basalt_albedo, uv_x).rgb * tri_w.x
			+ texture(micro_basalt_albedo, uv_y).rgb * tri_w.y
			+ texture(micro_basalt_albedo, uv_z).rgb * tri_w.z;
		float ma_lum = dot(ma, vec3(0.299, 0.587, 0.114));
		rock_col *= mix(1.0, clamp(0.68 + ma_lum * 1.45, 0.62, 1.32), 0.65 * micro_fade);

		vec3 mrah = texture(micro_basalt_rah, uv_x).rgb * tri_w.x
			+ texture(micro_basalt_rah, uv_y).rgb * tri_w.y
			+ texture(micro_basalt_rah, uv_z).rgb * tri_w.z;
		baked_rough = mix(baked_rough, clamp(mrah.r * 0.92, 0.62, 0.94), 0.45 * micro_fade);
		baked_ao *= mix(1.0, clamp(0.65 + mrah.g * 0.35, 0.65, 1.0), 0.55 * micro_fade);

		vec2 nx = texture(micro_basalt_normal, uv_x).rg * 2.0 - 1.0;
		vec2 ny = texture(micro_basalt_normal, uv_y).rg * 2.0 - 1.0;
		vec2 nz = texture(micro_basalt_normal, uv_z).rg * 2.0 - 1.0;
		micro_n_world = (vec3(0.0, nx.y, nx.x) * tri_w.x
			+ vec3(ny.x, 0.0, -ny.y) * tri_w.y
			+ vec3(nz.x, nz.y, 0.0) * tri_w.z) * 0.42 * micro_fade;
	}

	// Combine baked tangent normal map + triplanar micro-basalt perturbation (UDN blend!)
	vec3 world_n_final = wn;
	if (has_baked_normal) {
		vec3 bn = texture(baked_normal_tex, UV).rgb * 2.0 - 1.0;
		// Project world-space micro-basalt normal into fragment tangent space for razor-sharp close-up relief!
		vec3 wt = normalize((INV_VIEW_MATRIX * vec4(TANGENT, 0.0)).xyz);
		vec3 wb = normalize((INV_VIEW_MATRIX * vec4(BINORMAL, 0.0)).xyz);
		vec2 micro_ts = vec2(dot(micro_n_world, wt), dot(micro_n_world, wb));
		vec3 combined_ts = normalize(vec3(bn.xy + micro_ts * 1.15, max(bn.z, 0.25)));
		NORMAL_MAP = combined_ts * 0.5 + 0.5;
		NORMAL_MAP_DEPTH = 1.0;
		world_n_final = normalize(wn + micro_n_world + wt * bn.x * 0.45 + wb * bn.y * 0.45);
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

	// 4. World-space upward Martian dust deposition + crevice dust trapping + base regolith skirt!
	float dust_break = vnoise(v_world_pos.xz * 2.8 + vec2(v_world_pos.y * 3.1, 4.7));
	float up_dust = smoothstep(0.42, 0.84, world_n_final.y) * (0.58 + 0.42 * dust_break) * top_dust_strength;
	// Dusty iron-oxide settles inside dark vesicular pits & crevices (low baked_ao)
	float pit_dust = (1.0 - baked_ao) * 0.38 * smoothstep(-0.15, 0.55, world_n_final.y);
	// Base regolith-skirt dust blend smoothly anchors rock bottom into surrounding sand
	float skirt_h = 0.14 + (dust_break - 0.5) * 0.07;
	float skirt_dust = (1.0 - smoothstep(-0.04, skirt_h, v_local_y)) * skirt_dust_strength;
	// Subtle ambient wind-blown iron-oxide dust film clinging even to vertical basalt faces (prevents pitch-black shadow crush)
	float patina_dust = 0.14 + dust_break * 0.08;

	float total_dust = clamp(max(max(up_dust + pit_dust, skirt_dust), patina_dust), 0.0, 0.90);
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
