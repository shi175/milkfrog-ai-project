shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

// Resolution-independent procedural eye shader for MilkFrog V4 (surface 1: MilkFrog_Eye):
// Crisp pale-cream sclera ring + vibrant mint-green iris + limbal ring + pure black pupil + dual catchlights.
// Never blurs or shows jagged atlas rings at any zoom distance!
// glTF/Godot V is flipped relative to Blender: 1.0 - 0.8066406.
uniform vec2 eye_uv_center = vec2(0.8388672, 0.1933594);
uniform float eye_uv_radius = 0.0542;
uniform vec3 sclera_color : source_color = vec3(0.95, 0.96, 0.91);
uniform vec3 iris_inner : source_color = vec3(0.62, 0.84, 0.38);
uniform vec3 iris_outer : source_color = vec3(0.28, 0.48, 0.19);
uniform vec3 pupil_color : source_color = vec3(0.05, 0.05, 0.05);
uniform vec3 skin_fallback : source_color = vec3(0.96, 0.76, 0.11);

void fragment() {
	// Aspect-corrected radial distance in 2:1 atlas UV space (u is 2x wider than v)
	vec2 d = (UV - eye_uv_center);
	d.x *= 2.0;
	float r = length(d) / (eye_uv_radius * 2.0);

	// Crisp anti-aliased concentric smoothstep rings
	float in_eye = 1.0 - smoothstep(0.96, 1.02, r);
	float in_iris = 1.0 - smoothstep(0.78, 0.85, r);
	float in_pupil = 1.0 - smoothstep(0.49, 0.54, r);
	float limbal = smoothstep(0.68, 0.80, r) * in_iris;

	vec3 iris_col = mix(iris_inner, iris_outer, smoothstep(0.50, 0.82, r));
	iris_col = mix(iris_col, iris_outer * 0.55, limbal * 0.65);

	vec3 col = mix(skin_fallback, sclera_color, in_eye);
	col = mix(col, iris_col, in_iris);
	col = mix(col, pupil_color, in_pupil);

	// Crisp dual glossy catchlights (upper-left primary + lower-right tiny bounce)
	vec2 d_norm = d / (eye_uv_radius * 2.0);
	float hl1 = 1.0 - smoothstep(0.10, 0.16, length(d_norm - vec2(-0.21, -0.22)));
	float hl2 = (1.0 - smoothstep(0.05, 0.09, length(d_norm - vec2(0.24, 0.22)))) * 0.55;
	col = mix(col, vec3(1.0, 1.0, 0.98), clamp(hl1 + hl2, 0.0, 1.0));

	ALBEDO = col;
	METALLIC = 0.0;
	ROUGHNESS = mix(0.50, 0.06, in_eye);
	SPECULAR = mix(0.25, 0.90, in_eye);
	CLEARCOAT = in_eye;
	CLEARCOAT_ROUGHNESS = 0.03;
	EMISSION = vec3(1.0, 1.0, 0.98) * hl1 * 0.18;
}
