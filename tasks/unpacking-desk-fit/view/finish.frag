#version 330
uniform sampler2D picture, zbuf;
uniform mat4 inverse_camera;
uniform float size_m;
in vec2 screen;
out vec4 color;
vec3 position(vec2 p) {
    vec4 point=inverse_camera*vec4(p*2.-1.,texture(zbuf,p).r*2.-1.,1.);
    return point.xyz/point.w;
}
void main() {
    vec3 p=position(screen);
    vec2 step_uv=1./vec2(textureSize(zbuf,0));
    vec3 x=position(screen+vec2(step_uv.x,0))-p;
    vec3 x0=p-position(screen-vec2(step_uv.x,0));
    vec3 y=position(screen+vec2(0,step_uv.y))-p;
    vec3 y0=p-position(screen-vec2(0,step_uv.y));
    if(dot(x0,x0)<dot(x,x)) x=x0;
    if(dot(y0,y0)<dot(y,y)) y=y0;
    vec3 N=normalize(cross(x,y));
    float total=0.;
    float radius=clamp(size_m*.046/max(length(x),1e-6),4.,72.);
    for(int i=0;i<24;i++) {
        float a=float(i)*2.39996;
        vec2 offset=round(vec2(cos(a),sin(a))*(1.75+radius*pow(float(i)/24.,1.75)));
        vec3 d=position(screen+offset*step_uv)-p;
        float s=length(d);
        total+=max(0.,dot(N,d)/max(s,1e-7)-.065)*(1.-smoothstep(0.,.092*size_m,s));
    }
    vec3 light=texture(picture,screen).rgb*exp(-.151*total);
    float edge=dot(screen-.5,screen-.5);
    light*=1.07-.36*edge;
    // Gentle shoulder for sunlit paper and polished steel.
    vec3 c=(light*(1.6*light+.40))/(light*(1.63*light+1.03)+.21);
    color=vec4(pow(max(vec3(0),c),vec3(1./2.2)),1.);
}
