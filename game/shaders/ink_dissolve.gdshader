shader_type canvas_item;

// Chinese ink-wash dissolve transition shader (progress 0.0 -> 1.0)
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform vec4 ink_color : source_color = vec4(0.06, 0.12, 0.10, 1.0);
uniform vec4 gold_edge : source_color = vec4(0.85, 0.69, 0.38, 1.0);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash(i);
	float b = hash(i + vec2(1.0, 0.0));
	float c = hash(i + vec2(0.0, 1.0));
	float d = hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p *= 2.05;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	if (progress <= 0.001) {
		COLOR = vec4(0.0);
	} else {
		float n = fbm(UV * vec2(7.0, 4.5));
		float radial = length((UV - vec2(0.5)) * vec2(1.25, 1.0)) * 0.55;
		float field = mix(n, radial, 0.42);
		float thresh = progress * 1.18 - 0.08;
		float mask = smoothstep(thresh - 0.06, thresh + 0.03, field);
		float alpha = 1.0 - mask;
		float rim = smoothstep(0.08, 0.0, abs(field - thresh)) * step(0.02, progress) * step(progress, 0.98);
		vec3 col = mix(ink_color.rgb, gold_edge.rgb, rim * 0.55);
		COLOR = vec4(col, alpha * ink_color.a);
	}
}
