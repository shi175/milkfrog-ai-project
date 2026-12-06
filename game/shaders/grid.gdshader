shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.020, 0.030, 0.048, 1.0);
uniform vec4 line_color : source_color = vec4(0.16, 0.66, 0.98, 1.0);
uniform float cell_size = 3.0;
uniform float line_width = 0.030;
uniform float fade_start = 30.0;
uniform float fade_end = 78.0;
uniform float grid_offset = 1.0;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz + vec2(grid_offset);

	vec2 uv = p / cell_size;
	vec2 g = abs(fract(uv) - 0.5);
	float minor = smoothstep(0.5 - line_width, 0.5, max(g.x, g.y));

	vec2 uv2 = p / (cell_size * 5.0);
	vec2 g2 = abs(fract(uv2) - 0.5);
	float major = smoothstep(0.5 - line_width * 2.0, 0.5, max(g2.x, g2.y));

	// 远处淡出，避免地平线处糊成一条亮带
	float fade = 1.0 - smoothstep(fade_start, fade_end, length(world_pos.xz));

	ALBEDO = mix(base_color.rgb, line_color.rgb, (minor * 0.30 + major * 0.70) * fade);
	EMISSION = line_color.rgb * (minor * 0.045 + major * 0.20) * fade;
	ROUGHNESS = 0.95;
	METALLIC = 0.0;
	SPECULAR = 0.0;
}