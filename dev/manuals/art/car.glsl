// Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
// SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
// OVERSTEER: a coupe that never existed. SET 0 studio cut out, 1 coast road, chase camera with VIEW 1
#ifndef SET
#define SET 0
#endif
#ifndef PHASE
#define PHASE .6
#endif
#ifndef INLAND
#define INLAND 1.
#endif
#ifndef BLUR
#define BLUR .25
#endif
#ifndef TAIL
#define TAIL .5
#endif
#ifndef PAINT
#define PAINT vec3(.75,.02,.015)
#endif
#ifndef STRIPE
#define STRIPE vec3(.95)
#endif
#ifndef STEER
#define STEER .38
#endif
#ifndef AA
#define AA 2
#endif
#define SOFT 9.
#define AOS 1.4
#define STEP .75
#define FAR 160.
#define CUT (SET==0?0.:1.)
#define GROUND 1.
#ifndef DUSK
#define DUSK 1
#endif
#if DUSK==1
const vec3 SUN=vec3(-.62,.34,.55),SUNC=vec3(2.3,1.55,.95),AMBT=vec3(.38,.42,.72),AMBB=vec3(.32,.2,.16),RIM=vec3(.5,.4,.5);
#else
const vec3 SUN=vec3(-.5,.8,.45),SUNC=vec3(1.9,1.8,1.6),AMBT=vec3(.42,.52,.75),AMBB=vec3(.25,.23,.2),RIM=vec3(.3,.36,.45);
#endif
#ifndef CAM
#define CAM vec3(-3.7,1.05,5.6)
#endif
#ifndef AIM
#define AIM vec3(0.,.62,.25)
#endif
#ifndef ZOOM
#define ZOOM 2.7
#endif
#ifndef TILT
#define TILT 0.
#endif
void camera(vec2 uv,out vec3 ro,out vec3 rd){uv*=rot(TILT);ro=CAM;vec3 f=normalize(AIM-ro),r=normalize(cross(f,vec3(0,1,0))),u=cross(r,f);rd=normalize(uv.x*r+uv.y*u+ZOOM*f);}
float seg(vec2 p,vec2 a,vec2 b){vec2 v=b-a,w=p-a;return length(w-v*clamp(dot(w,v)/dot(v,v),0.,1.));}
float poly(vec2 p,vec2 v[14],int n){float d=dot(p-v[0],p-v[0]);float s=1.;for(int i=0,j=n-1;i<n;j=i,i++){vec2 e=v[j]-v[i],w=p-v[i];vec2 b=w-e*clamp(dot(w,e)/dot(e,e),0.,1.);d=min(d,dot(b,b));bvec3 c=bvec3(p.y>=v[i].y,p.y<v[j].y,e.x*w.y>e.y*w.x);if(all(c)||all(not(c)))s*=-1.;}return s*sqrt(d);}
// side view: x is along the car (front positive), y is up. 4.3 long, 1.3 high
const vec2 BODY[14]=vec2[14](vec2(2.12,.3),vec2(2.16,.52),vec2(2.02,.66),vec2(1.1,.84),vec2(.95,.86),vec2(-1.45,.93),vec2(-2.02,.9),vec2(-2.12,.72),vec2(-2.1,.36),vec2(-1.8,.24),vec2(1.9,.2),vec2(0.),vec2(0.),vec2(0.));
const vec2 CAB[14]=vec2[14](vec2(.98,.8),vec2(.12,1.27),vec2(-.1,1.31),vec2(-.75,1.29),vec2(-1.62,.88),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.));
const vec2 GLS[14]=vec2[14](vec2(.72,.89),vec2(.1,1.215),vec2(-.1,1.245),vec2(-.66,1.225),vec2(-1.22,.95),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.),vec2(0.));
vec2 car(vec3 p){
  float a=abs(p.x);vec2 s=p.zy;
  float w=.86-.05*smoothstep(1.3,2.2,abs(p.z))-.12*smoothstep(1.75,2.3,p.z)+.045*smoothstep(.55,.0,abs(abs(p.z-.0)-1.3))*smoothstep(.95,.5,p.y);
  float d=smax(poly(s,BODY,11)-.0,a-w,.16);
  d=smax(d,-(length(vec2(p.z-1.32,p.y-.33))-.405),.03);d=smax(d,-(length(vec2(p.z+1.28,p.y-.33))-.405),.03);
  float cab=smax(poly(s,CAB,5),a-(.76-.42*(p.y-.82)),.12);d=smin(d,cab,.05);
  d=smax(d,-box(p-vec3(0.,.38,2.16),vec3(.5,.075,.14),.03),.02);                       // the mouth
  d=smax(d,-box(vec3(a,p.yz)-vec3(.64,.33,2.1),vec3(.1,.055,.14),.03),.02);
  d=smin(d,box(p-vec3(0.,.205,2.02),vec3(.74,.03,.16),.03),.03);                       // splitter
  d=min(d,max(abs(poly(s,BODY,11))-.0,1.));
  vec3 sk=vec3(a,p.yz)-vec3(.86,.21,0.);d=smin(d,box(sk,vec3(.045,.045,.95),.03),.04);
  vec3 sc=p-vec3(0.,.985,.55);
  vec2 r=vec2(d,2.);
  float wing=box(p-vec3(0.,1.17,-1.96),vec3(.8,.022,.17),.02);wing=min(wing,box(vec3(a,p.yz)-vec3(.79,1.14,-1.96),vec3(.018,.1,.2),.01));
  wing=min(wing,caps(vec3(a,p.yz),vec3(.5,.88,-1.86),vec3(.5,1.16,-1.96),.03,.03));r=U(r,vec2(wing,2.));
  vec3 mi=vec3(a,p.yz)-vec3(.88,.98,.52);r=U(r,vec2(ell(mi,vec3(.13,.08,.07)),2.));
  for(int i=0;i<2;i++){float z=i==0?1.32:-1.28;vec3 q=vec3(p.x,p.y-.33,p.z-z);float sd=sign(q.x);q.x=abs(q.x)-.76;
    if(i==0){q.xz*=rot(STEER*sd);}
    float t=cylx(q,.115,.335,.045);t=max(t,-cylx(q-vec3(.1,0.,0.),.06,.235,.01));r=U(r,vec2(t,4.));
    float an=atan(q.y,q.z),k=PI*2./5.;float m=mod(an+k*.5,k)-k*.5;vec2 e=length(q.yz)*vec2(cos(m),sin(m));
    float rim=max(abs(length(q.yz)-.215)-.022,abs(q.x-.06)-.06);rim=min(rim,box(vec3(q.x-.075,e.x-.11,e.y),vec3(.018,.115,.033),.012));rim=min(rim,cylx(q-vec3(.08,0.,0.),.03,.05,.01));r=U(r,vec2(rim,5.));
    r=U(r,vec2(cylx(q-vec3(.0,0.,0.),.02,.17,.0),7.));}
  float ex=cylz(vec3(a-.36,p.y-.27,p.z+2.1),.07,.05,.01);r=U(r,vec2(ex,5.));
  return r;}
#ifdef RIVALS
#define NR 3
#endif
#ifndef SLOPE
#define SLOPE 0.
#endif
float road(float z){return SLOPE*z+9.*sin(z*.018+PHASE)-9.*sin(PHASE)-z*.162*cos(PHASE);}
vec2 map(vec3 p){
  vec3 c=p;float bank=0.;
  vec2 r=vec2(1e3,0.);float bb=box(c-vec3(0.,.7,0.),vec3(1.1,.75,2.4),.1);r=bb>.6?vec2(bb,2.):car(c);
#if SET==1
#ifdef RIVALS
  for(int i=0;i<NR;i++){float k=float(i);vec3 at=i==0?R0:i==1?R1:R2;vec3 q=p-at;float b=box(q-vec3(0.,.7,0.),vec3(1.1,.75,2.4),.1);if(b<.6){vec2 h=car(q);h.y=h.y==2.?20.+k:h.y;r=U(r,h);}else r=U(r,vec2(b,2.));}
#endif
  float x=p.x-road(p.z);
  float g=p.y;g=min(g,1e3);
  float hill=p.y-(smoothstep(8.5,30.,-x*INLAND)*13.*(.4+fbm(p.xz*.05))+1.4*smoothstep(8.,10.,-x*INLAND)*fbm(p.xz*.6));
  float drop=p.y+smoothstep(7.4,11.,x*INLAND)*9.;
  r=U(r,vec2(x*INLAND>7.4?drop*.35:min(hill,1e3)*.55,abs(x)>7.6?8.:1.));
  
  float post=length(vec2(x-6.9*INLAND,mod(p.z,3.)-1.5))-.07;post=max(post,p.y-.75);r=U(r,vec2(post,9.));
  r=U(r,vec2(box(vec3(x-6.8*INLAND,p.y-.62,0.),vec3(.03,.15,1.),.02),9.));
#else
  r=U(r,vec2(p.y,1.));
#endif
  return r;}
Mat material(float id,vec3 p,vec3 n){Mat m=Mat(vec3(.5),.1,20.,0.,vec3(0.));float a=abs(p.x);
  bool rival=id>=20.;vec3 paint=PAINT,st=STRIPE;vec3 q=p;
#ifdef RIVALS
  if(rival){int i=int(id-20.);q=p-(i==0?R0:i==1?R1:R2);paint=i==0?vec3(.02,.12,.6):i==1?vec3(.85,.55,.02):vec3(.04,.35,.12);id=2.;a=abs(q.x);}
#endif
  if(id==2.){m.col=paint;m.spec=1.1;m.gloss=110.;m.refl=.42;
    if(a<.27&&a>.05&&q.y>.55&&n.y>.12&&abs(q.z)<2.1)m.col=st;
    float g=poly(q.zy,GLS,5);float side=smoothstep(.3,.6,abs(n.x));bool fr=n.z>.25&&q.y>.9&&q.y<1.235&&q.z>.05&&q.z<1.&&a<.62-.35*(q.y-.85),bk=n.z<-.2&&q.y>.95&&q.y<1.24&&q.z<-.7&&a<.58-.35*(q.y-.85);
    bool sg=g<0.&&abs(n.x)>.5&&abs(q.z+.38)>.035;
    if(sg||fr||bk){m.col=vec3(.012,.016,.022);m.spec=1.5;m.gloss=200.;m.refl=.75;}
    float line=min(abs(q.z-.62),abs(q.z+.62));if(abs(n.x)>.6&&line<.008&&q.y<.9&&q.y>.28)m.col*=.12;
    if(abs(q.z-1.02)<.008&&n.y>.6&&q.y<.95)m.col*=.15;
    vec2 h=vec2(a-.6,q.y-.565);if(q.z>1.75&&abs(h.x)<.17&&abs(h.y+.12*h.x)<.055&&n.z>.1){m.col=vec3(.9);m.glow=vec3(1.5,1.4,1.1)*(1.-smoothstep(.02,.16,abs(h.x-.02)))*1.1+.25;m.refl=.3;}
    vec2 t=vec2(a-.55,q.y-.74);if(q.z<-1.9&&abs(t.x)<.24&&abs(t.y)<.055){m.col=vec3(.35,.005,.005);m.glow=vec3(1.3,.05,.02)*TAIL*(1.-smoothstep(.0,.05,abs(abs(t.x)-.12)-.03));}if(q.z<-2.&&a<.24&&abs(q.y-.52)<.06)m.col=vec3(.85,.8,.55);if(q.z<-1.9&&q.y<.4)m.col=vec3(.02);
    vec2 c=vec2(q.z+.02,q.y-.56);if(abs(n.x)>.7&&length(c)<.215){m.col=length(c)<.2?vec3(.95):vec3(.02);m.refl=.12;c.x*=-sign(q.x);c/=.2;
      float o=1.;vec2 u=c;                       // number 7
      if((abs(u.y-.5)<.13&&abs(u.x)<.42)||(seg(u,vec2(.33,.45),vec2(-.1,-.62))<.14))o=0.;if(o<.5)m.col=vec3(.02);}
    if(q.z>1.9&&q.y<.46&&q.y>.3&&a<.5&&(q.z<2.135||abs(n.y)>.5)){m.col=abs(fract(q.y*22.)-.5)<.2?vec3(.16):vec3(.006);m.refl=.02;m.spec=.1;}if(q.z>1.8&&length(vec2(a-.64,q.y-.33))<.05){m.col=vec3(.9,.8,.4);m.glow=vec3(.5,.4,.1);}
    if(q.y<.245)m.col=vec3(.03),m.refl=.1;}
  else if(id==4.){m.col=vec3(.018);m.spec=.12;m.gloss=12.;}
  else if(id==5.){m.col=vec3(.62,.63,.66);m.spec=1.4;m.gloss=60.;m.refl=.35;}
  else if(id==7.){m.col=vec3(.05);}
  else if(id==9.){m.col=vec3(.72,.74,.76);m.spec=.5;m.refl=.12;}
  else if(id==8.){float f=fbm(p.xz*.9);m.col=mix(vec3(.2,.17,.05),vec3(.36,.27,.12),f);m.col=mix(m.col,vec3(.07,.15,.03),smoothstep(.42,.6,fbm(p.xz*.35+3.)));m.col=mix(m.col,vec3(.36,.28,.2),smoothstep(.75,.5,n.y));}
  else if(id==1.){
#if SET==1
    float x=p.x-road(p.z);float bl=BLUR;float f=fbm(vec2(x*7.,p.z*bl))*.6+.4*noise(vec2(x*40.,p.z*bl*4.));m.col=mix(vec3(.052,.052,.058),vec3(.12,.115,.115),f);m.spec=.2;m.gloss=10.;
    float d=abs(x)<.09&&fract(p.z/6.)<.5?1.:0.;if(abs(abs(x)-5.6)<.09)d=1.;m.col=mix(m.col,vec3(.8),d*.85);
    if(abs(x)>6.1){float k=step(.5,fract(p.z/2.4));m.col=abs(x)<6.7?mix(vec3(.75,.05,.04),vec3(.85),k):mix(vec3(.3,.25,.14),vec3(.22,.2,.08),fbm(p.xz*2.));}
    float sk=min(abs(p.x-.78),abs(p.x+.78));if(p.z<-1.4&&sk<.13)m.col*=.35+.4*noise(vec2(p.x*30.,p.z));
#else
    m.col=vec3(.2);
#endif
  }
  return m;}
vec3 lights(vec3 p,vec3 n,vec3 rd,Mat m){return vec3(0.);}
float fog(float t){return SET==0?0.:1.-exp(-t*t*.00009);}
vec3 sky(vec3 rd,vec3 ro){float y=max(rd.y,0.);vec3 s=normalize(SUN);float d=max(dot(rd,s),0.);
#if DUSK==1
  vec3 c=mix(vec3(1.15,.55,.22),vec3(.14,.2,.5),pow(clamp(y*1.9,0.,1.),.55));c+=vec3(1.3,.6,.2)*pow(d,8.)*.5+vec3(3.,2.,1.)*smoothstep(.9985,.9992,d);
  float cl=fbm(vec2(atan(rd.x,rd.z)*4.,y*16.)+2.);c=mix(c,vec3(1.2,.42,.3),.6*smoothstep(.5,.75,cl)*smoothstep(.0,.08,y)*smoothstep(.5,.1,y));
  if(rd.y<0.)c=SET==0?mix(vec3(.5,.35,.28),vec3(.08,.08,.1),clamp(-rd.y*3.,0.,1.)):mix(vec3(.75,.42,.28),vec3(.05,.12,.2),clamp(-rd.y*7.,0.,1.));
#else
  vec3 c=mix(vec3(.75,.87,1.),vec3(.08,.28,.75),pow(clamp(y*1.7,0.,1.),.6));float cl=fbm(rd.xz/(y+.12)*.9);c=mix(c,vec3(1.1),smoothstep(.5,.75,cl)*smoothstep(0.,.15,y));
  if(rd.y<0.)c=mix(vec3(.5,.68,.8),vec3(.04,.2,.36),clamp(-rd.y*6.,0.,1.));
#endif
  return c;}

#ifdef POST
vec3 post(vec3 c,vec3 ro,vec3 rd,float t){
  float a=0.;for(int i=0;i<9;i++){float k=float(i);vec3 at=vec3((mod(k,2.)<.5?.75:-.75)-k*.18*SMOKE,.35+.16*k,-1.6-.72*k);float u=dot(at-ro,rd);if(u>t+.6)continue;float d=length(ro+rd*u-at)/(.5+.17*k);
    a+=.5*exp(-d*d*1.6)*(.35+1.1*fbm((ro+rd*u).xy*1.9+vec2(k*1.7,-k)));}
  a=clamp(a,0.,.94);return mix(c,vec3(1.02,.84,.76)*(.62+.5*fbm(rd.xy*7.)),a);}
#endif
