// Offline renderer for the atlas. Inputs are RGB and RGBA equirectangular maps.
#include <bits/stdc++.h>
using namespace std;
using u8 = unsigned char;
constexpr double pi = 3.141592653589793;
double sat(double x) {return clamp(x,0.,1.);}
double mix(double a,double b,double t){return a+(b-a)*t;}
double smooth(double a,double b,double x){double t=sat((x-a)/(b-a));return t*t*(3-2*t);}
struct V {
 double x=0,y=0,z=0;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(double k)const{return {x*k,y*k,z*k};}
 double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V unit()const{return *this*(1./sqrt(dot(*this)));}
};
V mix(V a,V b,double t){return a+(b-a)*t;}
V col(unsigned c){return{(double)(c>>16),(double)(c>>8&255),(double)(c&255)};}
unsigned hash3(int x,int y,int z) {
 unsigned v=unsigned(x)*73856093u^unsigned(y)*19349663u^unsigned(z)*83492791u;
 v=(v^(v>>16))*0x7feb352d; v=(v^(v>>15))*0x846ca68b;return v^(v>>16);
}
double n3(V v){
 int x=floor(v.x),y=floor(v.y),z=floor(v.z);
 double dx=smooth(0,1,v.x-x),dy=smooth(0,1,v.y-y),dz=smooth(0,1,v.z-z);
 auto nz=[&](int k){auto ny=[&](int j){return mix(hash3(x,j,k),hash3(x+1,j,k),dx);};return mix(ny(y),ny(y+1),dy);};
 return mix(nz(z),nz(z+1),dz)/2147483648.-1.;
}
double fbm(V p,int oct=7,double d=.52){
 double ret=0,g=.65;
 for(int i=0;i<oct;i++) {
  ret+=n3(p)*g;g*=d;
  p=V{.80*p.y+.60*p.z, -.60*p.x-.48*p.y+.64*p.z,.80*p.x-.36*p.y+.48*p.z}*2.04+V{22,13,3};
 }
 return ret;
}
u8 day[2048*1024*3],clouds[1024*512*4];
V earth(V p, double shine){
 double lon=atan2(p.x,p.z)+.002,lat=asin(clamp(p.y,-1.,1.));
 double u=(.5+lon/(2*pi))*2048,v=(.5+lat/pi)*1024;
 int i=(int(v)%1024*2048+(int(u)+2048)%2048)*3;
 V c{double(day[i]),double(day[i+1]),double(day[i+2])};
 bool sea=c.z>c.x*1.55&&c.z>c.y*1.14;
 if(sea)c=V{8,42,117}+c*V{.4,.75,.6}+col(0x85eaff)*shine*.72;
 else c=c*V{1.11,1.21,1.13}+col(0x052020);
 int j=(int(v/2)%512*1024+(int(u/2)+1024)%1024)*4;
 double t=pow(clouds[j+3]/255.,.73);
 return mix(c,col(0xfcfeff),sat(t*1.33));
}
struct Palette{unsigned low,mid,high,glow;double tilt;bool rings;int surface;};
Palette maps[]={
 {0,0,0,0x249fff,-.23,false,0},
 {0x744022,0xeda967,0xfff6d9,0xffb576,-.38,true,1},
 {0x231056,0x9e68ee,0xffdafa,0xb39bff,.45,false,1},
 {0x641115,0xf16238,0xffc89b,0xfa6e36,-.24,false,2},
 {0x002e6b,0x19c2e3,0xcdfff7,0x2ee7ff,-.56,false,1},
 {0x180e27,0x633031,0xff581e,0xff5025,.5,false,3},
 {0x072a3d,0x1db68a,0xe1ffd1,0x2feec2,.35,false,2},
 {0x5e1953,0xe25491,0xffdbb2,0xff76b1,.36,true,1},
 {0x211e2b,0xa1a5b5,0xfffaed,0xa8b8dc,.5,false,2},
 {0x190b48,0x495be8,0x9efaff,0x729cff,-.2,false,2},
 {0x6e2521,0xf6903f,0xffed9f,0xff9c32,.44,false,1},
 {0x142250,0x7684ff,0xffd7ff,0xa799ff,-.45,true,1},
 {0x001c33,0x1065a5,0x62fff7,0x58e4ff,.2,false,3},
 {0x531355,0xd94fad,0xffbdfe,0xf773f9,-.62,false,2},
 {0x104f68,0x80cddd,0xf5ffff,0x92eaff,.16,true,1},
 {0x8f2b19,0xff7623,0xffefb0,0xff8236,-.12,false,4}
};
V terrain(V p,int i, double spec, double &emission) {
 auto m=maps[i];V l=col(m.low),c=col(m.mid),h=col(m.high);
 if(i==0)return earth(p,spec);
 V q=p+V{1.2,2.91,.35}*i;
 double a=fbm(q*3.6),b=fbm(q*6+V{a,a*.42,a*.8},6,.56);
 double t=0;
 if(m.surface==1){
  double w=p.y+.06*a+.047*b+.006*fbm(q*48,4);
  if(i==1||i==14) w=mix(w,p.y,.84);
  double bands=fbm({w*21,double(i),1.6},7,.63);
  t=.55+bands*.46+b*.073+.09*sin(w*16)+.037*sin(w*80)+.025*sin(w*440);
 }else if(m.surface==2){
  t=.46+.38*a+.54*b+.09*fbm(q*63,5,.67);
  if(i==3)t+=smooth(.93,1.,abs(p.y)+b*.09)*.47;
 } else if(m.surface==3) {
  double d=abs(.35*a+.7*b+.032*fbm(q*120,3));
  emission=.94*pow(sat(1.-d*14),1.5)+.23*exp(-13*d);
  t=.06+emission*.85+.17*a+.16*b;
 } else {
  t=.54+a*.38+b*.35+fbm(q*35,6,.62)*.32;emission=.7;
 }
 return t<.5?mix(l,c,sat(t*2)):mix(c,h,sat(t*2-1));
}
struct Pixel { V c; double alpha; };
Pixel surface(double x,double y,int i){
 Palette m=maps[i];V glow=col(m.glow);
 double r=hypot(x,y),z=sqrt(max(0.,1.-r*r));
 double u=cos(m.tilt)*x+sin(m.tilt)*y,v=-sin(m.tilt)*x+cos(m.tilt)*y;
 double bend=.265;
 V cam{u,v*sqrt(1-bend*bend)+z*bend,z*sqrt(1-bend*bend)-v*bend};
 double side=(i==0||i==3||i==5||i==11)?1:-1;
 V light=V{side*.82,-.72,.35}.unit();
 double d=light.dot({x,y,z});
 double lum=pow(sat((d+.16)/1.16),.64);
 double rim=pow(1.-z,2.35);
 double shine=pow(sat(V{x,y,z}.dot((light+V{0,0,1}).unit())),26.);
 V c{0,0,0};double alpha=0;
 if(r<=1.) {
  double emiss=0;
  V base=terrain(cam,i,shine,emiss);
  double shade=.08+1.22*lum+.07*z;
  if(m.surface==4)shade=.96+z*.33;
  if(i==0)shade=.10+1.12*lum+.095*z;
  if(m.rings && v>.19 && v<.42 && x*side>-.62)shade*=1.-.27*smooth(.19,.24,v)*smooth(.42,.32,v);
  c=base*shade+V{2,3,13}+glow*(.035+.72*emiss);
  if(m.surface==3)c=c+mix(glow,col(0xfff1cd),sat(emiss*1.2))*emiss*1.12;
  c=mix(c,glow,sat((.19+lum*.6)*rim));
  c=c+glow*(rim*(.32+1.6*lum))+V{168,205,255}*(pow(1-z,3.4)*lum);
  alpha=1;
 }else{
  double height=r-1;
  double lit=.1+.88*sat(.43+d*.77);
  double glowval=(.86*exp(-height*48)+.28*exp(-height*9))*lit;
  if(m.surface==4)glowval=exp(-height*23)*.93+exp(-height*9)*.4;
  alpha=glowval*smooth(.284,.17,height);
  c=glow*(1.07+.9*exp(-height*42));
 }
 if(m.rings){
  double k=hypot(u,v/bend);
  if(k>1.21&&k<2.17&&(r>1||v>0)){
   double dust=.25*fbm({k*166.+i,1,0},5,.55)+.19*fbm({k*35,1,3},4)+.12*cos(k*700);
   double band=smooth(1.22,1.57,k)*smooth(2.14,2.05,k)*(.81+dust);
   band*=1-.89*smooth(1.77,1.80,k)*smooth(1.84,1.81,k);
   band*=1-.55*smooth(1.90,1.91,k)*smooth(1.94,1.912,k);
   if(k>2.14)band=.31*smooth(2.14,2.15,k)*smooth(2.17,2.16,k);
   if(k>1.263&&k<1.28)band+=.21;
   double shadow=(v<0 && ((x*side<0.1)&&(x*side>-.98)))?.49:1.;
   V ring=mix(col(m.mid),col(m.high),sat(.55+dust))*(shadow*(.91+dust*.4));
   double next=alpha+(1-alpha)*sat(band);
   if(next>1.e-5)c=(c*(alpha*(1-sat(band)))+ring*sat(band))*(1./next);
   alpha=next;
  }
 }
 return {c,sat(alpha)};
}
int main(){
 ifstream("earth.rgb",ios::binary).read((char*)day,sizeof(day));
 ifstream("clouds.rgba",ios::binary).read((char*)clouds,sizeof(clouds));
 #pragma omp parallel for schedule(dynamic)
 for(int i=0;i<int(size(maps));i++){
  int side=maps[i].rings?912:512;
  vector<u8> pixels(side*side*4);
  for(int y=0;y<side;y++)for(int x=0;x<side;x++){
   V total{};double a=0;
   for(int yy=0;yy<2;yy++)for(int xx=0;xx<2;xx++){
    auto p=surface((x+.25+xx*.5-side*.5)/200.,(y+.25+yy*.5-side*.5)/200.,i);
    total=total+p.c*p.alpha;a+=p.alpha;
   }
   V color=total*(1./max(a,1.e-6));int h=(y*side+x)*4;
   pixels[h]=clamp(round(color.x),0.,255.);pixels[h+1]=clamp(round(color.y),0.,255.);
   pixels[h+2]=clamp(round(color.z),0.,255.);pixels[h+3]=round(255*a/4);
  }
  ofstream("planet"+to_string(i)+".rgba",ios::binary).write((char*)pixels.data(),pixels.size());
 }
}
