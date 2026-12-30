#version 140
// 3x3 Convolution sharpening kernel shader

uniform sampler2D sampler;
uniform float sharpStrength;
uniform float sharpRadius;

in vec2 texcoord0;
out vec4 fragColor;

void main()
{
    vec2 texelSize = 1.0 / vec2(textureSize(sampler, 0));
    vec2 offset = texelSize * sharpRadius;

    vec4 center = texture(sampler, texcoord0);

    vec4 top    = texture(sampler, texcoord0 + vec2( 0.0,     -offset.y));
    vec4 bottom = texture(sampler, texcoord0 + vec2( 0.0,      offset.y));
    vec4 left   = texture(sampler, texcoord0 + vec2(-offset.x, 0.0));
    vec4 right  = texture(sampler, texcoord0 + vec2( offset.x, 0.0));

    // Sharpened = center * 5 - (top + bottom + left + right)
    vec4 sharpened = center * 5.0 - (top + bottom + left + right);

    // Blend between original and sharpened by strength
    vec4 result = mix(center, sharpened, sharpStrength);

    fragColor = clamp(result, 0.0, 1.0);
    fragColor.a = center.a; // Preserve original alpha
}
