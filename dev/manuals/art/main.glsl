// Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
// SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
// Finds what each ray hits, lights it, and dithers the pretend games down to 15-bit colour.
#ifndef EXPO
#define EXPO .82
#endif
vec3 normal(vec3 p,float t){vec2 e=vec2(.0006+.0004*t,0.);return normalize(vec3(map(p+e.xyy).x-map(p-e.xyy).x,map(p+e.yxy).x-map(p-e.yxy).x,map(p+e.yyx).x-map(p-e.yyx).x));}
float shadow(vec3 p,vec3 l){float s=1.,t=.03;for(int i=0;i<50;i++){float d=map(p+l*t).x;s=min(s,SOFT*d/t);t+=clamp(d,.02,.5);if(s<.005||t>14.)break;}return clamp(s,0.,1.);}
float ao(vec3 p,vec3 n){float s=0.,k=1.;for(int i=1;i<6;i++){float h=.05*float(i)*AOS;s+=k*(h-map(p+n*h).x);k*=.7;}return clamp(1.-1.6*s/AOS,0.,1.);}
vec2 march(vec3 ro,vec3 rd,float far,int n){float t=.02;vec2 h=vec2(0.);for(int i=0;i<n;i++){h=map(ro+rd*t);if(abs(h.x)<.0006*t+.0002||t>far)break;t+=h.x*STEP;}return vec2(t>far?-1.:t,h.y);}
vec3 shade(vec3 p,vec3 rd,float t,float id,int depth,out vec3 n,out float refl){
  n=normal(p,t);Mat m=material(id,p,n);vec3 l=normalize(SUN);
  float sh=shadow(p+n*.01,l),a=ao(p,n),df=max(dot(n,l),0.)*sh;
  vec3 h=normalize(l-rd);float sp=pow(max(dot(n,h),0.),m.gloss)*m.spec*sh;
  vec3 c=m.col*(SUNC*df+AMBT*(.5+.5*n.y)*a+AMBB*(.5-.5*n.y)*a+RIM*pow(1.-max(dot(n,-rd),0.),3.)*a);
  c+=SUNC*sp+m.glow+lights(p,n,rd,m);refl=m.refl*(.35+.65*pow(1.-max(dot(n,-rd),0.),4.));return c;}
vec4 shot(vec2 uv){vec3 ro,rd;camera(uv,ro,rd);vec2 h=march(ro,rd,FAR,220);
#ifdef POST
  if(h.x<0.)return vec4(post(sky(rd,ro),ro,rd,FAR),CUT);
#else
  if(h.x<0.)return vec4(sky(rd,ro),CUT);
#endif
  vec3 p=ro+rd*h.x,n;float rf;vec3 c=shade(p,rd,h.x,h.y,0,n,rf);
  if(rf>.01){vec3 r=reflect(rd,n);vec2 g=march(p+n*.02,r,30.,70);vec3 q=sky(r,p);if(g.x>0.){vec3 k;float z;q=shade(p+n*.02+r*g.x,r,g.x,g.y,1,k,z);}c=mix(c,q,rf);}
  c=mix(c,sky(rd,ro),fog(h.x));
#ifdef POST
  c=post(c,ro,rd,h.x);
#endif
return vec4(c,(CUT==0.&&h.y==GROUND)?0.:1.);}
void main(){vec4 s=vec4(0.);for(int i=0;i<AA;i++)for(int j=0;j<AA;j++){vec2 f=gl_FragCoord.xy+(vec2(i,j)+.5)/float(AA)-.5;
  vec4 c=shot((2.*f-res)/res.y);c.rgb=max(c.rgb,0.);c.rgb*=EXPO;c.rgb=c.rgb/(1.+max(max(c.r,c.g),c.b)*.28)*1.2;c.rgb=pow(clamp(c.rgb,0.,1.),vec3(1./2.2));s+=vec4(c.rgb*c.a,c.a);}
  s/=float(AA*AA);
#ifdef RETRO
  vec2 q=mod(gl_FragCoord.xy,4.);int ix=int(q.x)+4*int(q.y);int B[16]=int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);
  s.rgb=floor(s.rgb*31.+float(B[ix])/16.)/31.;
#endif
  frag=s;}
