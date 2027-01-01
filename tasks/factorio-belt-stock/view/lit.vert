#version 330
uniform mat4 projection, object;
in vec3 pos, normal, albedo;
in vec4 attr;
in vec2 coord;
out vec3 position, n, base;
out vec4 params;
out vec2 uv;
void main() {
    position = (object*vec4(pos, 1)).xyz;
    gl_Position = projection*vec4(position, 1);
    n = mat3(object)*normal;
    base = albedo;
    params = attr;
    uv = coord;
}
