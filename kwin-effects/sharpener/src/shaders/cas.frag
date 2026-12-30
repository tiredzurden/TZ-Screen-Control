#version 140
// AMD Contrast Adaptive Sharpening (CAS) shader
// Adapted from AMD FidelityFX CAS

uniform sampler2D sampler;
uniform float sharpStrength;
uniform float sharpRadius;

in vec2 texcoord0;
out vec4 fragColor;

void main()
{
    vec2 texelSize = 1.0 / vec2(textureSize(sampler, 0));
    vec2 offset = texelSize * sharpRadius;

    // 5-tap cross pattern sampling
    vec3 center = texture(sampler, texcoord0).rgb;
    vec3 top    = texture(sampler, texcoord0 + vec2(0.0, -offset.y)).rgb;
    vec3 bottom = texture(sampler, texcoord0 + vec2(0.0,  offset.y)).rgb;
    vec3 left   = texture(sampler, texcoord0 + vec2(-offset.x, 0.0)).rgb;
    vec3 right  = texture(sampler, texcoord0 + vec2( offset.x, 0.0)).rgb;

    // Local min/max per channel
    vec3 mn = min(center, min(min(top, bottom), min(left, right)));
    vec3 mx = max(center, max(max(top, bottom), max(left, right)));

    // CAS adaptive weight: sqrt(min(1-max, min)/max)
    // This creates stronger sharpening in low-contrast areas
    vec3 d = max(vec3(0.0), vec3(1.0) - mx);
    vec3 w = sqrt(min(mn, d) / max(mx, vec3(1e-5)));

    // Scale weight by user strength (0 = no sharpening, 2 = strong)
    w *= sharpStrength;

    // Weighted sharpening
    vec3 neighbors_avg = (top + bottom + left + right) * 0.25;
    vec3 sharp = center + w * (center - neighbors_avg);

    fragColor = vec4(clamp(sharp, 0.0, 1.0), texture(sampler, texcoord0).a);
}
