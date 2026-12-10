shader_type sky;
uniform float darkness = 0.0;
uniform float sunset = 0.0;
uniform float twilight = 0.0;

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

void sky() {
    vec3 d = normalize(EYEDIR);
    float h = max(d.y, 0.0);

    // Morning palette
    vec3 m_hor = vec3(0.62, 0.72, 0.70);
    vec3 m_zen = vec3(0.14, 0.36, 0.56);

    // Golden sunset palette
    vec3 s_hor = vec3(0.95, 0.48, 0.28);
    vec3 s_zen = vec3(0.18, 0.16, 0.36);

    // Twilight lantern-festival palette
    vec3 t_hor = vec3(0.28, 0.24, 0.42);
    vec3 t_zen = vec3(0.04, 0.06, 0.16);

    // Starlit night palette
    vec3 n_hor = vec3(0.05, 0.08, 0.14);
    vec3 n_zen = vec3(0.005, 0.014, 0.042);

    vec3 horizon = mix(m_hor, s_hor, sunset);
    horizon = mix(horizon, t_hor, twilight);
    horizon = mix(horizon, n_hor, darkness);

    vec3 zenith = mix(m_zen, s_zen, sunset);
    zenith = mix(zenith, t_zen, twilight);
    zenith = mix(zenith, n_zen, darkness);

    vec3 c = mix(horizon, zenith, smoothstep(0.0, 0.74, h));

    // Layered silk clouds
    float cloud = sin(d.x * 11.0 + d.z * 3.5 + TIME * 0.012) * 0.44
                + sin(d.z * 18.0 - d.x * 6.5 + h * 28.0 - TIME * 0.008) * 0.30
                + sin(d.x * 38.0 + h * 19.0) * 0.14;
    float cloud_mask = smoothstep(0.08, 0.62, cloud) * (1.0 - smoothstep(0.08, 0.68, h));
    vec3 cloud_col = mix(vec3(0.22, 0.19, 0.14), vec3(0.58, 0.28, 0.16), sunset);
    cloud_col = mix(cloud_col, vec3(0.14, 0.12, 0.20), twilight);
    cloud_col = mix(cloud_col, vec3(0.04, 0.06, 0.10), darkness);
    c += cloud_col * cloud_mask;

    // Sun (morning / sunset)
    vec3 sun_dir = normalize(mix(vec3(0.57, 0.34, 0.75), vec3(0.68, 0.14, 0.72), sunset));
    float sun = clamp(dot(d, sun_dir), 0.0, 1.0);
    float day_vis = clamp(1.0 - darkness - twilight * 0.75, 0.0, 1.0);
    vec3 halo_col = mix(vec3(0.56, 0.34, 0.14), vec3(0.95, 0.36, 0.12), sunset);
    c += halo_col * pow(sun, mix(24.0, 10.0, sunset)) * day_vis;
    c += vec3(1.0, mix(0.78, 0.56, sunset), mix(0.42, 0.24, sunset)) * smoothstep(0.9988, 0.9997, sun) * day_vis;

    // Full Moon + atmospheric halo + twinkling stars (night / twilight)
    float night_vis = clamp(darkness + twilight * 0.65, 0.0, 1.0);
    if (night_vis > 0.01) {
        vec3 moon_dir = normalize(vec3(-0.48, 0.42, 0.77));
        float m = clamp(dot(d, moon_dir), 0.0, 1.0);
        c += vec3(0.14, 0.22, 0.34) * pow(m, 18.0) * night_vis;
        c += vec3(0.96, 0.93, 0.80) * smoothstep(0.9986, 0.9994, m) * night_vis;

        if (h > 0.06) {
            vec2 star_uv = vec2(atan(d.x, d.z) * 42.0, asin(clamp(d.y, -1.0, 1.0)) * 42.0);
            vec2 cell = floor(star_uv);
            vec2 f = fract(star_uv) - 0.5;
            float rnd = hash21(cell);
            if (rnd > 0.962) {
                float dist = length(f);
                float twinkle = 0.65 + 0.35 * sin(TIME * (2.0 + rnd * 5.0) + rnd * 40.0);
                float star = smoothstep(0.22, 0.02, dist) * twinkle * smoothstep(0.06, 0.26, h);
                c += vec3(0.85, 0.91, 1.0) * star * night_vis * 0.95;
            }
        }
    }

    COLOR = c;
}
