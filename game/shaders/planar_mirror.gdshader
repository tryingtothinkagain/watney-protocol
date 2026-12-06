shader_type spatial;
render_mode unshaded, cull_back;

// Real-time planar bathroom mirror shader using an off-axis frustum SubViewport reflection.
// Samples the mirror SubViewport 1:1 with horizontal mirror flip, subtle cool-silver glass tint,
// delicate Fresnel grazing sheen, and soft edge bevel vignetting.
uniform sampler2D reflection_tex : source_color, filter_linear;
uniform vec3 glass_tint : source_color = vec3(0.91, 0.95, 0.96);
uniform vec3 fresnel_color : source_color = vec3(0.76, 0.84, 0.88);
uniform float reflectivity : hint_range(0.5, 1.0) = 0.94;
uniform float bevel_width : hint_range(0.0, 0.08) = 0.018;

void fragment() {
	// Horizontal flip matches physical mirror parity from off-axis reflected camera
	vec2 mir_uv = vec2(1.0 - UV.x, UV.y);
	vec3 refl = texture(reflection_tex, mir_uv).rgb;

	// Subtle cool-silver architectural glass tint
	vec3 col = refl * glass_tint * reflectivity;

	// Delicate physical glass Fresnel sheen at oblique angles
	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fres = pow(1.0 - ndotv, 4.0) * 0.14;
	col = mix(col, fresnel_color, fres);

	// Subtle polished glass edge bevel darkening along outer perimeter
	float edge_x = min(UV.x, 1.0 - UV.x);
	float edge_y = min(UV.y, 1.0 - UV.y);
	float edge = min(edge_x, edge_y);
	float bevel = smoothstep(0.0, bevel_width, edge);
	col *= mix(0.76, 1.0, bevel);

	ALBEDO = col;
}
