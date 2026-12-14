#include <metal_stdlib>
using namespace metal;
typedef texture2d_array<float,access::sample> Atlas;
constexpr sampler sm(coord::normalized,address::clamp_to_edge,filter::linear);
struct Body {
 float4 pos,dim,X,Y,Z,base,opt,extra;
};
struct Data {
 float4 screen,key,lightA,lightB,lightC,fx,glow,unused;
 Body obj[24];
};
float sat(float x){return saturate(x);}
float hash(float2 p){float3 a=fract(p.xyx*float3(.1031,.103,.0973)); a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float g(float v){return exp(-v*v);}
float g2(float2 v){return exp(-dot(v,v));}
float3 backdrop(float2 pt,constant Data& d){
 float t=d.screen.z*0.19634954;
 float2 p=(pt-d.key.xy)/540.;
 float3 a=d.lightA.rgb,b=d.lightB.rgb,c=d.lightC.rgb;
 float3 col=float3(.019,.021,.035);
 float sway=sin(t*6.+p.x*1.6)*.21;
 float2 po=float2(p.x,p.y+sway);
 float s=d.key.z;
 float r=length(po*float2(.66,1.16));
 col+=a*(.46*g2(po*float2(.7,.8))+.14*g2((po-float2(-.6,.36))*float2(.6,3.7)));
 col+=b*.64*g2((po-float2(s*.44,.56))*float2(.72,1.9));
 col+=c*.29*g2((po+float2(s*.4,.58))*float2(1.,2.6));
 // Several caustic filaments, woven continuously across the loop.
 float x=pt.x/530.;
 float y=pt.y/530.;
 float h=d.key.w;
 for(int i=0;i<3;i++){
   float k=float(i),f=t*4.+k*1.81;
   float path=.20*sin(x*2.33+f)+.15*cos(x*3.65-f*.5)+.16*sin(f+x*.82)+h*(.28+.21*k);
   float wid=.031+.145*(1.+sin(2.38*x-f+1.6*k))+.12*h;
   float v=(y-path)/wid;
   float z=abs(v);
   float dens=wid*530.*(d.screen.x/1920.);
   float phase=(v*(10.+k*2.)+.6*cos(t*8.+x));
   float ridges=pow(sat(.5+.5*cos(6.2831853*phase)),8.)*smoothstep(25.,99.,dens);
   float3 tint=mix(i==0?a:b,i==2?a:c,.5+.5*sin(x*2.+k+f));
   float level=(.10+.90*g(x*.90-s*.46))*(.48+.52*g(1.8*x+cos(f)*2.));
   level=mix(level,.64+.36*sin(x*3.+f),1.-h);
   float edge=g((v-.87)*dens*.80);
   float silk=g(z*1.25)*(.165+ridges*.61)+edge*.79+g((v-.87)*9.)*.21+g((v-.87)*2.2)*.10;
   col+=tint*silk*level*(.86-.55*h);
 }
 // Small drifting flecks, in three planes of focus.
 for(int j=0;j<3;j++){
  float2 sp=(pt+float2(67.*sin(t*3.+j),115.*cos(t*2.+j)))/(70.+j*38.);
  float2 grid=floor(sp); float id=hash(grid+13.*j);
  float2 star=fract(sp)-.1-.80*float2(id,hash(grid-83.));
  float lum=(.55+.45*sin(t*9.+id*36.))*smoothstep(.24,.92,id);
  col+=mix(c,float3(.9),.52)*lum*(g2(star*float(82-j*14))+.1*g2(star*17.))* (.32+.45*g(r));
 }
 return col*(1.-.26*dot(pt/float2(1250.,740.),pt/float2(1250.,740.)))*d.fx.x;
}
float3 localize(float3 p,constant Body& o){return float3(dot(p,o.X.xyz),dot(p,o.Y.xyz),dot(p,o.Z.xyz));}
float3 globalize(float3 p,constant Body& o){return p.x*o.X.xyz+p.y*o.Y.xyz+p.z*o.Z.xyz;}
float sd2(float2 p,float2 b,float r){float2 a=abs(p)-b+r; return length(max(a,0.))+min(max(a.x,a.y),0.)-r;}
float df(float3 p,constant Body& o,Atlas tex){
 float bevel=o.base.w;
 float sd=sd2(p.xy,o.dim.xy,o.dim.w);
 if(o.opt.x==1.){
  float2 uv=p.xy/(2.*o.dim.xy)+.5;
  sd=(tex.sample(sm,uv,uint(o.pos.w)).x-.5)*o.dim.x*.92;
 }
 float2 a=float2(sd,abs(p.z)-o.dim.z)+bevel;
 return length(max(a,0.))+min(max(a.x,a.y),0.)-bevel;
}
float3 normalAt(float3 p,constant Body& o,Atlas tex){
 float e=o.opt.x==1.?max(.8,o.dim.x*.011):.24;
 float3 E=float3(e,0,0);
 return normalize(float3(df(p+E,o,tex)-df(p-E,o,tex),df(p+E.yxz,o,tex)-df(p-E.yxz,o,tex),df(p+E.zyx,o,tex)-df(p-E.zyx,o,tex))+float3(.000001));
}
float3 studio(float3 r,float3 a,float3 b){
 float x=r.x,y=r.y,z=r.z;
 float3 v=float3(.035,.043,.07)+float3(.20,.21,.25)*sat(.45-y);
 float f=y+.42*x+.23*z;
 v+=float3(1.2,1.19,1.2)*smoothstep(.16,.19,-f)*smoothstep(.71,.40,-f);
 v+=float3(.50,.49,.53)*g((f+.17)*56.);
 v+=a*.89*g((f-.64)*5.);
 v+=float3(.97,.96,.99)*g((f-.67)*60.);
 v+=b*.98*g((x+.24*z+.32*y-.63)*8.);
 v+=float3(1.,1.,1.)*g((x+.24*z+.32*y-.64)*65.);
 v+=float3(.7,.74,.81)*g((x-.26*z+.28*y+.78)*22.);
 return v;
}
float visibility(float3 pt,constant Data& d,int hit,Atlas tex){
 float shade=1.;
 for(int j=0;j<int(d.screen.w);j++){
  if(j==hit)continue;
  constant Body& o=d.obj[j];
  float3 p=localize(pt-o.pos.xyz,o);
  float3 l=localize(float3(-.32,-.54,1.),o);
  float depth=-p.z*l.z/(l.z*l.z+.001);
  if(depth<.01||depth>850.)continue;
  float3 q=p+depth*l;
  float m=sd2(q.xy,o.dim.xy,o.dim.w);
  float h=3.+depth*.27;
  float mask=smoothstep(h,-h,m);
  if(o.opt.x==1.)mask*=.45;
  shade*=1.-.56*mask*exp(-depth*.006);
 }
 return shade;
}
float3 scene(float2 pt,constant Data& d,Atlas tex){
 float3 origin=float3(0,0,2200.);
 float3 dir=normalize(float3(pt,-2200.));
 float nearest=1.e7;
 int hit=-1; float3 place=0;
 for(int i=0;i<int(d.screen.w);i++){
  constant Body& o=d.obj[i];
  float3 p=localize(origin-o.pos.xyz,o);
  float3 v=localize(dir,o);
  float3 m=1./(v+float3(.0000001));
  float3 k=abs(m)*(o.dim.xyz+.15),t=-p*m;
  float3 lo=t-k,hi=t+k;
  float entry=max(lo.x,max(lo.y,lo.z)),end=min(min(hi.x,min(hi.y,hi.z)),nearest);
  if(entry>=end||end<=0.)continue;
  float depth=max(entry,0.);
  for(int n=0;n<46;n++){
   float3 loc=p+v*depth;
   float sd=df(loc,o,tex);
   if(sd<.095){nearest=depth;place=loc;hit=i;break;}
   depth+=sd;
   if(depth>=end)break;
  }
 }
 if(hit<0)return backdrop(pt,d);
 constant Body& o=d.obj[hit];
 float3 nl=normalAt(place,o,tex);
 float2 uv=place.xy/(2.*o.dim.xy)+.5;
 float3 N=normalize(globalize(nl+float3((uv-.5)*o.opt.z,0.),o));
 float3 world=origin+dir*nearest;
 float3 R=reflect(dir,N);
 float3 a=d.lightA.rgb,b=d.lightB.rgb,c=d.lightC.rgb;
 float ao=visibility(world,d,hit,tex);
 float fr=pow(1.-sat(dot(-dir,N)),3.);
 float3 env=studio(R,b,c);
 float lum=sat(dot(N,normalize(float3(-.45,-.74,.92))));
 float3 pigment=o.base.xyz;
 float front=smoothstep(.16,.96,nl.z);
 if(o.pos.w>=0.&&o.opt.x!=1.){
  float4 img=tex.sample(sm,uv,uint(o.pos.w));
  pigment=mix(pigment,img.rgb,front*img.a);
 }
 float3 lit=pigment*(.56+.56*lum)+(.14*a+.22*b)*sat(N.y)+.12*c*sat(N.x);
 float3 metal=env*float3(.94,.98,1.)+.04+.22*pigment;
 float3 col=mix(lit,metal,o.opt.y*(1.-front));
 if(o.opt.x==1.){
  float3 skin=pigment*(.40+.66*lum)+env*.154+fr*.25;
  col=mix(skin,metal,o.opt.y*(1.-front*.86));
 }
 col+=env*(.31*fr+o.opt.w*(.1+.9*(1.-front)));
 col+=o.extra.x*pigment*front;
 return col*ao;
}
kernel void mainScene(constant Data& d [[buffer(0)]],Atlas tex [[texture(0)]],texture2d<half,access::write> dest [[texture(1)]],uint2 id [[thread_position_in_grid]]){
 float2 pt=float2(id)+.5-d.screen.xy*.5;
 float scale=1920./d.screen.x;
 float3 col=scene((pt+(d.fx.w>1.?float2(-.09,-.37):float2(0)))*scale,d,tex);
 if(d.fx.w>1.){
  float3 s=scene((pt+float2(.38,.07))*scale,d,tex)+scene((pt+float2(-.29,.30))*scale,d,tex);
  col=(col+s)*.33333333;
 }
 dest.write(half4(half3(col),1.),id);
}
kernel void finishScene(constant Data& d [[buffer(0)]],texture2d<half,access::read> src [[texture(0)]],texture2d<half,access::read> small [[texture(1)]],texture2d<half,access::read> large [[texture(2)]],texture2d<half,access::read> art [[texture(3)]],texture2d<float,access::write> dest [[texture(4)]],uint2 id [[thread_position_in_grid]]){
 float3 v=float3(src.read(id).rgb);
 float3 h=float3(small.read(id).rgb),l=float3(large.read(id).rgb);
 float4 ink=float4(art.read(id));
 v+=.125*max(0.,h-.45)+.079*max(0.,l-.16);
 if(d.glow.y>.015){
  float2 uv=float2(id)/d.screen.xy;
  float2 vel=(uv-.5)*float2(.21,.16)*d.glow.y;
  float3 streak=0;
  for(int i=0;i<18;i++){
    float f=(float(i)-8.5)/17.;
    uint2 px=uint2(clamp((uv+vel*f)*d.screen.xy,0.,d.screen.xy-1.));
    streak+=float3(src.read(px).rgb);
  }
  v=mix(v,streak/18.,min(.93,d.glow.y*2.5));
  float lean=uv.x+uv.y*.37;
  float force=pow(d.glow.y,1.5);
  float run=1.35-d.glow.y*.68;
  v+=mix(d.lightC.rgb,float3(.94,.95,1.),.55)*force*(.17*g((lean-run)*4.)+.07*g((lean-run)*38.)+.045);
 }
 v=mix(v,h,d.fx.y);
 v=mix(v,l,d.fx.z);
 v=min(v,.86)+.14*(1.-exp(-max(v-.86,0.)/.14));
 v=mix(v,ink.rgb,ink.a);
 float grain=hash(float2(id)+fract(d.screen.z)*100.)-.5;
 v+=grain*d.glow.x;
 dest.write(float4(v,1.),id);
}
