shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// Stylized soft-vinyl character shader for MilkFrog V4:
// Half-Lambert wrap + warm orange SSS terminator (#FF9B3D) + crisp Fresnel rim (0.30) + 0.50 vinyl roughness
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roughness_tex : hint_roughness_r, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_roughness_tex = true;
uniform bool use_normal_tex = false;
uniform float normal_depth : hint_range(0.0, 1.0) = 0.22;
uniform float base_roughness : hint_range(0.0, 1.0) = 0.50;
uniform float specular_level : hint_range(0.0, 1.0) = 0.30;
uniform vec3 sss_tint : source_color = vec3(1.0, 0.608, 0.239); // #FF9B3D
uniform float sss_strength : hint_range(0.0, 0.5) = 0.16;
uniform vec3 rim_color : source_color = vec3(1.0, 0.94, 0.72);
uniform float rim_strength : hint_range(0.0, 1.0) = 0.30;
uniform float night_boost : hint_range(0.0, 0.4) = 0.04;

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	ALBEDO = tex.rgb;
	METALLIC = 0.0;
	SPECULAR = specular_level;
	ROUGHNESS = use_roughness_tex ? texture(roughness_tex, UV).r : base_roughness;
	if (use_normal_tex) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
	// Clamp base emission so creamy belly never blows out to pure white
	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, 3.0);
	EMISSION = min(tex.rgb, vec3(0.82)) * night_boost + rim_color * fresnel * rim_strength * 0.42;
}

void light() {
	float ndotl = dot(NORMAL, LIGHT);
	float half_l = clamp(ndotl * 0.5 + 0.5, 0.0, 1.0);
	float wrap_diff = mix(max(ndotl, 0.0), half_l * half_l, 0.50);
	float term_band = exp(-pow((ndotl - 0.05) * 3.4, 2.0)) * sss_strength;
	vec3 sss = sss_tint * term_band * ALBEDO;
	DIFFUSE_LIGHT += (ALBEDO * wrap_diff + sss) * LIGHT_COLOR * ATTENUATION * (1.0 / PI);

	vec3 h = normalize(LIGHT + VIEW);
	float ndoth = max(dot(NORMAL, h), 0.0);
	float spec_pow = mix(10.0, 64.0, 1.0 - ROUGHNESS);
	float spec = pow(ndoth, spec_pow) * specular_level * 0.35 * max(ndotl, 0.0);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * spec;
}
