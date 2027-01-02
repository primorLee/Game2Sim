"""OpenGL 3.3 shaders for the bench camera. Texture and shadow inputs use real scene geometry."""

VERT = """
#version 330
in vec3 vertex;
in vec3 norm;
in vec2 texcoord;
in vec3 tint;
in vec4 surface;
in float switch_id;
uniform mat4 model[32];
uniform mat4 vp;
uniform vec4 states;
uniform int cooked[32];
out vec3 wp;
out vec3 wn;
out vec2 uv;
out vec3 base;
out vec3 props;
out vec3 localpos;
void main() {
    localpos=vertex;
    mat4 m=model[int(surface.w+.5)];
    wp=(m*vec4(vertex,1)).xyz;
    wn=mat3(m)*norm;
    uv=texcoord;
    base=tint;
    props=surface.xyz;
    gl_Position=vp*vec4(wp,1);
    int k=int(abs(switch_id)+.1);
    if(k>=9){
        if(cooked[int(surface.w+.5)]!=k-9) gl_Position=vec4(2.,2.,2.,1.);
    } else if(k>0) {
        int idx=k<=2 ? k-1 : 2+(k-3)%2;
        int value=k<=2 ? 1 : 1+(k-3)/2;
        bool hide=switch_id<0 ? states[idx]>.5 : int(states[idx]+.5)!=value;
        if(hide) gl_Position=vec4(2.,2.,2.,1.);
    }
}
"""

DEPTH = """
#version 330
void main() {}
"""

LIGHT = """
#version 330
in vec3 wp;
in vec3 wn;
in vec2 uv;
in vec3 base;
in vec3 props;
in vec3 localpos;
uniform sampler2DArray difftex;
uniform sampler2DArray armtex;
uniform sampler2DArray normaltex;
uniform sampler2D labels;
uniform sampler2DShadow sunmap;
uniform mat4 sunvp;
uniform vec3 light;
uniform vec3 eye;
uniform float warmth;
layout(location=0) out vec4 light_rgb;
layout(location=1) out vec4 position;
layout(location=2) out vec4 surface_normal;
const float pi=3.14159265;

float sunlight(vec3 n){
    vec4 s=sunvp*vec4(wp+n*.00035,1.);
    vec3 p=s.xyz*.5+.5;
    if (min(p.x,p.y)<.002 || max(p.x,p.y)>.998) return 1.;
    float w=0.;
    float bias=.00007+.00022*(1.-max(0.,dot(light,n)));
    for(int i=0;i<16;i++){
        float angle=2.39996*float(i);
        vec2 dx=vec2(cos(angle),sin(angle)) * sqrt((float(i)+.5)/16.)*.00112;
        w+=texture(sunmap,vec3(p.xy+dx,p.z-bias));
    }
    return w/16.;
}

vec3 paint(vec3 albedo, vec3 n, vec3 v, vec3 l, float rough, float metal){
    vec3 h=normalize(l+v);
    float nv=max(.03,dot(n,v)), nl=max(.0,dot(n,l)), nh=max(.0,dot(n,h));
    float a2=pow(max(.14,rough),4.);
    float dn=nh*nh*(a2-1.)+1.;
    float d=a2/(pi*dn*dn);
    float k=(rough+1.)*(rough+1.)*.125;
    float g=1./(4.*(nv*(1.-k)+k)*(nl*(1.-k)+k));
    vec3 f0=mix(vec3(.038),albedo,metal);
    vec3 fresnel=f0+(1.-f0)*pow(1.-max(0.,dot(v,h)),5.);
    return ((1.-fresnel)*albedo*(1.-metal)/pi + fresnel*d*g)*nl;
}

void main(){
    vec3 N=normalize(wn);
    vec3 V=normalize(eye-wp);
    vec3 albedo=base;
    float rough=props.x, metal=props.y, occlusion=1.;
    int tex=int(props.z+.1);
    if(tex==7 || tex==8){
        vec2 pr=(localpos.xy+localpos.z*vec2(.61,.84)) * (tex==7?7.:3.);
        vec3 grain=texture(difftex,vec3(pr,3.)).rgb;
        vec3 nm=texture(normaltex,vec3(pr*2.,3.)).rgb-.5;
        vec3 pores=texture(difftex,vec3(pr*2.4,2.)).rgb;
        float vein=sin(490.*localpos.z + 6.*grain.r + 2.*pores.g);
        albedo*=.5+grain*.58+pores*.16;
        rough=clamp(rough-.09+.14*grain.r+.04*vein,.11,.85);
        N=normalize(N+(tex==7?.61:.14)*vec3(nm.xy,nm.y));
    } else if(tex==5){
        albedo*=texture(labels,uv).rgb;
    } else if(tex>=1 && tex<=4){
        vec3 tt=vec3(uv,float(tex-1));
        vec3 image=texture(difftex,tt).rgb;
        if(tex==1){
            float grain=clamp(.59+(image.r-.228)*.93,.19,.86);
            image=vec3(grain,grain*.78,grain*.57);
        }
        albedo*=image;
        vec3 arm=texture(armtex,tt).rgb;
        rough=mix(rough,arm.g,.72);
        occlusion=arm.r;
        vec3 u=dFdx(wp), w=dFdy(wp);
        vec2 du=dFdx(uv), dw=dFdy(uv);
        vec3 T=normalize(u*dw.y-w*du.y);
        vec3 B=normalize(w*du.x-u*dw.x);
        vec3 n=texture(normaltex,tt).rgb*2.-1.;
        N=normalize(N*n.z+.61*(n.x*T+n.y*B));
    }
    vec3 C=pow(max(albedo,vec3(.005)),vec3(2.2));
    float up=clamp(.5+.5*N.z,0.,1.);
    vec3 hemi=mix(vec3(.25,.185,.135),vec3(.44,.49,.54),up);
    vec3 R=reflect(-V,N);
    vec3 reflection=mix(vec3(.27,.18,.11),vec3(.69,.79,.91),smoothstep(-.25,.84,R.z));
    float strip=pow(max(0.,dot(R,normalize(vec3(-.4,.45,1.)))),10.+58.*(1.-rough));
    float window=pow(max(0.,dot(R,normalize(vec3(.5,-1.,.18)))),3.+40.*(1.-rough));
    reflection+=vec3(3.6,3.4,3.2)*strip+vec3(1.8,2.1,2.4)*window;
    vec3 F=mix(vec3(.034),C,metal);
    F+=(max(vec3(1.-rough),F)-F)*pow(1.-clamp(dot(V,N),.0,1.),5.);
    vec3 indirect=C*(1.-metal)*hemi*occlusion+F*reflection*mix(1.,.46,rough);
    vec3 sun=mix(vec3(3.65,3.38,3.06),vec3(4.4,3.61,2.83),warmth);
    float vis=sunlight(N);
    vec3 direct=sun*vis*paint(C,N,V,light,rough,metal);
    vec3 fill=normalize(vec3(-.35,.95,.74));
    direct+=vec3(.64,.74,.86)*paint(C,N,V,fill,max(.36,rough),metal);
    vec3 outc=indirect+direct;
    if (tex==6) outc=C*2.5;
    light_rgb=vec4(outc,1.);
    position=vec4(wp,1.);
    surface_normal=vec4(N,1.);
}
"""

QUAD = """
#version 330
out vec2 uv;
void main() {
   uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
   gl_Position=vec4(uv*2.-1.,0.,1.);
}
"""

FINISH = """
#version 330
in vec2 uv;
out vec4 final;
uniform sampler2D colors;
uniform sampler2D positions;
uniform sampler2D normals;
uniform vec3 eye;
uniform vec2 pixel;
uniform float scale;
uniform float exposure;
uniform float focus;
uniform float lens;
uniform int samples;
vec3 film(vec3 v){
    return clamp((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.,1.);
}
void main(){
    vec4 pp=texture(positions,uv);
    if (pp.w<.5) {final=vec4(.69,.78,.8,1);return;}
    vec3 n=texture(normals,uv).xyz;
    vec3 c=texture(colors,uv).rgb;
    float depth=length(eye-pp.xyz);
    float ao=0.;
    float amount=clamp(.040*scale/depth,3.,110.);
    float jitter=fract(52.982*.0001 + 52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
    float soft=min(8.,max(0.,abs(depth-focus)-.11)*lens);
    vec3 blurred=vec3(0.);
    for(int i=0;i<samples;i++){
        float fi=float(i)+.5;
        float a=fi*2.39996+jitter*5.9;
        vec2 ray=vec2(cos(a),sin(a))*pixel;
        float f=fi/float(samples);
        vec3 delta=texture(positions,uv+ray*(1.+amount*f*f)).xyz-pp.xyz;
        float d=length(delta);
        float h=max(0.,dot(delta,n)-.00021)/max(d,.0005);
        ao+=max(0.,h-.05)*max(0.,1.-d/.062);
        if(soft>.5) blurred+=texture(colors,uv+ray*soft*sqrt(f)).rgb;
    }
    c*=exp(-3.1*ao/float(samples));
    if(soft>.5) c=mix(c,blurred/float(samples),min(.94,soft*.54));
    float vignette=1.-.21*dot(uv-.5,uv-.5);
    c=pow(film(exposure*c*vignette),vec3(1./2.2));
    final=vec4(c+(jitter-.5)*.003,1.);
}
"""
