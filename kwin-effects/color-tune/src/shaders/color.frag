#version 140
// Ajuste de saturación y tono (rueda de color) para todas las ventanas
uniform sampler2D sampler;
uniform float colorSaturation;
uniform float colorHue;

in vec2 texcoord0;
out vec4 fragColor;

void main()
{
    vec4 texel = texture(sampler, texcoord0);
    vec3 c = texel.rgb;

    // Rotación de tono en espacio YIQ
    float angle = radians(colorHue);
    float cs = cos(angle);
    float sn = sin(angle);
    float y = dot(c, vec3(0.299, 0.587, 0.114));
    float i = dot(c, vec3(0.596, -0.274, -0.322));
    float q = dot(c, vec3(0.211, -0.523, 0.312));
    float i2 = i * cs - q * sn;
    float q2 = i * sn + q * cs;
    vec3 rotated;
    rotated.r = y + 0.956 * i2 + 0.621 * q2;
    rotated.g = y - 0.272 * i2 - 0.647 * q2;
    rotated.b = y - 1.106 * i2 + 1.703 * q2;

    // Saturación: 1.0 neutro, 0.0 escala de grises, >1 más vívido
    float luma = dot(rotated, vec3(0.2126, 0.7152, 0.0722));
    vec3 result = mix(vec3(luma), rotated, colorSaturation);

    fragColor = vec4(clamp(result, 0.0, 1.0), texel.a);
}
