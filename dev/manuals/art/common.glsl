#version 300 es
// Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
// SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
// Shapes, noise and rounding that every scene uses. ell and smin are formulas that Inigo Quilez worked out and shared:
// https://iquilezles.org/articles/distfunctions/ and https://iquilezles.org/articles/smin/
precision highp float;
uniform vec2 res; uniform vec2 off; out vec4 frag;
#define PI 3.14159265
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float hash3(vec3 p){return hash(p.xy+p.z*17.13);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*noise(p);p=p*2.03+7.1;a*=.5;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/b;}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float caps(vec3 p,vec3 a,vec3 b,float ra,float rb){vec3 u=p-a,v=b-a;float h=clamp(dot(u,v)/dot(v,v),0.,1.);return length(u-v*h)-mix(ra,rb,h);}
float cylx(vec3 p,float h,float r,float e){vec2 d=abs(vec2(length(p.yz),p.x))-vec2(r,h)+e;return min(max(d.x,d.y),0.)+length(max(d,0.))-e;}
float cylz(vec3 p,float h,float r,float e){return cylx(p.zyx,h,r,e);}
float cyly(vec3 p,float h,float r,float e){return cylx(p.yxz,h,r,e);}
float torus(vec3 p,float R,float r){return length(vec2(length(p.xz)-R,p.y))-r;}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
vec2 U(vec2 a,vec2 b){return a.x<b.x?a:b;}
struct Mat{vec3 col;float spec;float gloss;float refl;vec3 glow;};
