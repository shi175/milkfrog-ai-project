shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// Stylized soft-vinyl character shader for MilkFrog V3:
// Half-Lambert wrap + warm orange SSS terminator band (#FF9B3D) + Fresnel rim light (0.35)
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roughness_tex : hint_roughness_r, filter_linear_mipmap, repeat_enable;
uniform bool use_roughness_tex = true;
uniform float base_roughness : hint_range(0.0, 1.0) = 0.69;
uniform float specular_level : hint_range(0.0, 1.0) = 0.20;
uniform vec3 sss_tint : source_color = vec3(1.0, 0.608, 0.239); // #FF9B3D
uniform float sss_strength : hint_range(0.0, 0.5) = 0.10;
uniform vec3 rim_color : source_color = vec3(1.0, 0.94, 0.72);
uniform float rim_strength : hint_range(0.0, 1.0) = 0.12;
uniform float night_boost : hint_range(0.0, 0.4) = 0.04;

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	ALBEDO = tex.rgb;
	METALLIC = 0.0;
	SPECULAR = specular_level;
	ROUGHNESS = use_roughness_tex ? texture(roughness_tex, UV).r : base_roughness;
	// Subtle Fresnel rim so MilkFrog silhouette stays luminous in sunset & night
	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, 3.0);
	EMISSION = tex.rgb * night_boost + rim_color * fresnel * rim_strength * 0.45;
}

void light() {
	float ndotl = dot(NORMAL, LIGHT);
	// Half-Lambert wrap for plush soft-vinyl falloff
	float half_l = clamp(ndotl * 0.5 + 0.5, 0.0, 1.0);
	float wrap_diff = mix(max(ndotl, 0.0), half_l * half_l, 0.55);
	// Warm subsurface scattering band right along the terminator
	float term_band = exp(-pow((ndotl - 0.05) * 3.4, 2.0)) * sss_strength;
	vec3 sss = sss_tint * term_band * ALBEDO;
	DIFFUSE_LIGHT += (ALBEDO * wrap_diff + sss) * LIGHT_COLOR * ATTENUATION * (1.0 / PI);

	// Soft plush specular highlight
	vec3 h = normalize(LIGHT + VIEW);
	float ndoth = max(dot(NORMAL, h), 0.0);
	float spec_pow = mix(8.0, 64.0, 1.0 - ROUGHNESS);
	float spec = pow(ndoth, spec_pow) * specular_level * 0.35 * max(ndotl, 0.0);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * spec;
}
