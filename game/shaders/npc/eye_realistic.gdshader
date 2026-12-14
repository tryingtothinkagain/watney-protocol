shader_type spatial;
render_mode cull_back, depth_draw_opaque;

// Pure Gemini Neon Ultra v2 — Photorealistic Human Eye Shader (Godot 4.8 Forward+)
// Features:
//   1. Corneal Snell Parallax Refraction over concave iris bowl (true 3D anterior chamber depth)
//   2. Opposite-side corneal caustic iris brightening
//   3. Indoor blue-sky IBL suppression (keeps hazel-green iris rich indoors!)
//   4. Razor-sharp dual-lobe wet corneal catchlights

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D sclera_normal_tex : hint_normal, filter_linear_mipmap_anisotropic;

uniform vec2 iris_center_a = vec2(0.7063, 0.2957);
uniform vec2 iris_center_b = vec2(0.2933, 0.7015);
uniform float iris_radius_uv = 0.114;
uniform float parallax_depth : hint_range(0.0, 0.06) = 0.024;
uniform float caustic_strength : hint_range(0.0, 1.2) = 0.55;
uniform float cornea_roughness : hint_range(0.01, 0.12) = 0.020;
uniform float sclera_roughness : hint_range(0.04, 0.28) = 0.095;
uniform float iris_brightness : hint_range(0.5, 1.8) = 1.24;

varying vec3 v_tan_v;
varying vec3 v_bin_v;

void vertex() {
	v_tan_v = normalize(MODELVIEW_NORMAL_MATRIX * TANGENT);
	v_bin_v = normalize(MODELVIEW_NORMAL_MATRIX * BINORMAL);
}

void fragment() {
	vec2 d_a = UV - iris_center_a;
	vec2 d_b = UV - iris_center_b;
	float r_iris = min(length(d_a), length(d_b));
	float r_norm = r_iris / max(iris_radius_uv, 1e-4);
	float iris_mask = 1.0 - smoothstep(0.92, 1.06, r_norm);

	vec3 view_ts = normalize(vec3(dot(VIEW, TANGENT), dot(VIEW, BINORMAL), max(dot(VIEW, NORMAL), 0.18)));
	vec2 refract_xy = -view_ts.xy * (0.727 / max(view_ts.z, 0.35));
	float bowl_depth = max(0.0, 1.0 - r_norm * r_norm);
	vec2 sample_uv = UV + refract_xy * parallax_depth * bowl_depth * iris_mask;

	vec3 alb = texture(albedo_tex, sample_uv).rgb;
	alb = mix(alb, alb * iris_brightness, iris_mask);

	vec3 n_sclera = texture(sclera_normal_tex, UV).xyz * 2.0 - 1.0;
	n_sclera.xy *= (1.0 - iris_mask) * 0.22;
	NORMAL_MAP = normalize(n_sclera) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;

	ALBEDO = alb;
	METALLIC = 0.0;
	// Suppress blue outdoor-sky IBL wash indoors; crisp wet catchlights come from light()!
	ROUGHNESS = mix(0.34, 0.24, iris_mask);
	SPECULAR = mix(0.12, 0.16, iris_mask);
	CLEARCOAT = 0.0;
}

void light() {
	vec2 d_a = UV - iris_center_a;
	vec2 d_b = UV - iris_center_b;
	float r_a = length(d_a);
	float r_b = length(d_b);
	vec2 d_iris = (r_a < r_b) ? d_a : d_b;
	float r_iris = min(r_a, r_b);
	float r_norm = r_iris / max(iris_radius_uv, 1e-4);
	float iris_mask = 1.0 - smoothstep(0.92, 1.06, r_norm);
	vec2 iris_dir = (r_iris > 1e-4) ? (d_iris / r_iris) : vec2(0.0);

	vec3 N = normalize(NORMAL);
	vec3 V = normalize(VIEW);
	vec3 L = normalize(LIGHT);
	vec3 H = normalize(V + L);

	float raw_ndl = dot(N, L);
	float ndl = clamp(raw_ndl, 0.0, 1.0);
	float ndv = max(dot(N, V), 1e-4);
	float ndh = max(dot(N, H), 0.0);
	float vdh = max(dot(V, H), 0.0);

	float wrap_sclera = clamp((raw_ndl + 0.22) / 1.22, 0.0, 1.0);

	vec3 Tv = normalize(v_tan_v);
	vec3 Bv = normalize(v_bin_v);
	vec2 light_ts = normalize(vec2(dot(L, Tv), -dot(L, Bv)) + vec2(1e-5));
	float caustic = clamp(dot(iris_dir, -light_ts) * 0.5 + 0.5, 0.0, 1.0);
	caustic = pow(caustic, 1.8) * iris_mask * clamp(raw_ndl + 0.35, 0.0, 1.0);

	float diff = mix(wrap_sclera, clamp(ndl * 0.85 + 0.15, 0.0, 1.0) + caustic * caustic_strength, iris_mask);
	DIFFUSE_LIGHT += vec3(diff) * ATTENUATION * LIGHT_COLOR / PI;

	if (ndl > 0.0) {
		float r = mix(sclera_roughness, cornea_roughness, iris_mask);
		float a = r * r;
		float a2 = a * a;
		float d_den = (ndh * ndh) * (a2 - 1.0) + 1.0;
		float D = a2 / (PI * d_den * d_den + 1e-6);
		float gv = ndl * sqrt(ndv * ndv * (1.0 - a2) + a2);
		float gl = ndv * sqrt(ndl * ndl * (1.0 - a2) + a2);
		float V_smith = 0.5 / max(gv + gl, 1e-5);
		float f0 = mix(0.025, 0.055, iris_mask);
		float F = f0 + (1.0 - f0) * pow(1.0 - vdh, 5.0);

		float r_sec = mix(0.18, 0.070, iris_mask);
		float a_sec = r_sec * r_sec;
		float a2_sec = a_sec * a_sec;
		float d_sec = (ndh * ndh) * (a2_sec - 1.0) + 1.0;
		float D_sec = a2_sec / (PI * d_sec * d_sec + 1e-6);
		SPECULAR_LIGHT += (D * V_smith * 1.75 + D_sec * 0.09) * F * ndl * ATTENUATION * LIGHT_COLOR;
	}
}
