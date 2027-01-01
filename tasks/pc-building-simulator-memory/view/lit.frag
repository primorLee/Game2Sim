#version 330
uniform mat4 light_matrix;
uniform vec3 eye, sun, bulb, tint;
uniform float gain, span;
uniform sampler2D shadow_map, labels;
uniform sampler2DArray scans;
in vec3 position, n, base;
in vec4 params;
in vec2 uv;
out vec4 pixel;

float noise(vec3 p) {
    p = fract(p*vec3(.1031,.1030,.0973));
    p += dot(p, p.yxz+33.33);
    return fract((p.x+p.y)*p.z);
}

float visibility(vec3 N) {
    vec4 lp = light_matrix*vec4(position+N*(span*.00056),1.);
    vec3 t = lp.xyz*.5+.5;
    if (max(abs(t.x-.5),abs(t.y-.5))>.498) return 1.;
    float radius = 1.8;
    float block = texture(shadow_map,t.xy).r;
    radius += clamp((t.z-block)*80.,0.,3.);
    float light = 0.;
    for (int i=0;i<16;i++) {
        float a = float(i)*2.39996;
        vec2 off = vec2(cos(a),sin(a))*sqrt(float(i)/16.)*radius;
        float depth = texture(shadow_map,t.xy+off/vec2(textureSize(shadow_map,0))).r;
        light += smoothstep(-.00010,.00010,depth-t.z+.00012);
    }
    return light/16.;
}
vec3 brdf(vec3 N, vec3 V, vec3 L, float rough, float metal, vec3 pigment) {
    vec3 H = normalize(V+L);
    float nv=max(dot(N,V),.001), nl=max(dot(N,L),0.);
    float nh=clamp(dot(N,H),.0,1.), vh=clamp(dot(V,H),.0,1.);
    float a=rough*rough;
    float f=(nh*nh*(a*a-1.)+1.);
    float D=a*a/max(.0002,f*f);
    float k=(rough+1.)*(rough+1.)*.125;
    float g=1./((nv*(1.-k)+k)*(nl*(1.-k)+k));
    vec3 F0=mix(vec3(.042),pigment,metal);
    vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
    return nl*((1.-metal)*pigment*(1.-F)+F*min(D*g*.25,12.));
}
void main() {
    vec3 N=normalize(n);
    vec3 srgb=base;
    float rough=params.x, metal=params.y, layer=params.z;
    if(layer<-.5) srgb=texture(labels,uv).rgb;
    if(layer>.5) {
        float k=(layer-1.)*3.;
        srgb *= texture(scans,vec3(uv,k)).rgb;
        rough=clamp(texture(scans,vec3(uv,k+1.)).r*.86+.1,.2,.99);
        vec3 Nx=texture(scans,vec3(uv,k+2.)).xyz*2.-1.;
        vec3 a=dFdx(position), b=dFdy(position);
        vec2 x=dFdx(uv), y=dFdy(uv);
        float s=sign(x.x*y.y-y.x*x.y);
        vec3 T=normalize(a*y.y-b*x.y)*s;
        vec3 B=normalize(b*x.x-a*y.x)*s;
        N=normalize(N+T*Nx.x*.72+B*Nx.y*.72);
    }
    float grain=noise(floor(position*1350.))-.5;
    vec3 pigment=pow(max(vec3(.001),srgb),vec3(2.2))*(1.+grain*.074);
    vec3 V=normalize(eye-position);
    float vis=visibility(normalize(n));
    // Sun through a side window, diffuse window bounce and a practical work light.
    vec3 diffuse=mix(vec3(.19,.16,.14),vec3(.36,.43,.51),N.z*.5+.5);
    vec3 reflectDir=reflect(-V,N);
    float softbox=smoothstep(.55,.985,dot(reflectDir,normalize(vec3(-.2,.5,1.))));
    vec3 bounce=(diffuse*(1.-.53*metal)+vec3(.57,.66,.76)*metal*softbox)*pigment;
    bounce+=vec3(.060)*softbox*(1.-rough);
    vec3 delta=bulb-position;
    float falloff=1./(1.+dot(delta,delta)*5./(span*span));
    vec3 bounce_lamp=brdf(N,V,normalize(delta),rough,metal,pigment)*tint*falloff;
    vec3 lit=brdf(N,V,sun,rough,metal,pigment)*vec3(1.06,.96,.80)*gain*vis;
    pixel=vec4(bounce+lit+bounce_lamp+pigment*params.w,1.);
}
