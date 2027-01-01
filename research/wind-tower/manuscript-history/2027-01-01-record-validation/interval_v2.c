/* 90 retained modes, six Cartesian Cauchy stress components (MPa).
   Intervals are skipped only when the norm/convex-eigenvalue bound is
   below the incumbent. All grids contain both endpoints. */
#include <math.h>
#include <stdint.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#define M 90
static inline double vmax(double x, double y) {return x>y?x:y;}
static inline double eval6(int kind,const double *x){
 double a=x[0],b=x[1],c=x[2],h=x[3],k=x[4],l=x[5];
 if(kind==0)return sqrt(.5*((a-b)*(a-b)+(a-c)*(a-c)+(b-c)*(b-c))+3*(h*h+k*k+l*l));
 if(kind==3)return b;
 double m=(a+b+c)/3.;a-=m;b-=m;c-=m;
 double p=sqrt((a*a+b*b+c*c+2*(h*h+k*k+l*l))/6.);
 if(p<1.e-15)return kind==1?m:-m;
 double r=(a*b*c+2*h*k*l-a*l*l-b*k*k-c*h*h)/(2*p*p*p);
 if(kind==2){m=-m;r=-r;}
 if(r>1.)r=1.;if(r< -1.)r=-1.;
 return m+2*p*cos(acos(r)/3.);
}
static inline double dot90(const double *x, const double *y){
 double s=0.;
 for(int j=0;j<M;j++)s+=x[j]*y[j];
 return s;
}
static inline double value(int kind,const double *g,const double *A,const double *q){
 if(kind==3)return g[1]+dot90(A+M,q);
 double x[6];
 for(int r=0;r<6;r++)x[r]=g[r]+dot90(A+r*M,q);
 return eval6(kind,x);
}
static inline void update(double *b,double v,int t,int p){
 if(v>b[0] || (v==b[0] && (t<b[1] || (t==b[1] && p<b[2])))){
  b[0]=v;b[1]=t;b[2]=p;
 }
}
/* q is time by mode. Error of linear interpolation on each interval.
   mode-by-mode maximum absolute residual, computed on all 0.005s ticks. */
EXPORT void envelope(int n,int step,const double *q,double *rad){
 for(int i=0;i<n-1;i+=step){
  int e=i+step;if(e>=n)e=n-1;
  double v[M];for(int j=0;j<M;j++){v[j]=(q[e*M+j]-q[i*M+j])/(e-i);rad[j]=0.;}
  for(int t=i+1;t<e;t++)for(int j=0;j<M;j++){
   double r=fabs((q[t*M+j]-q[i*M+j])-(t-i)*v[j]);rad[j]=vmax(rad[j],r);
  }
  rad+=M;
 }
}
/* Input H[point,time,6], coarse grid, with initial stress. C point-by-mode
   consists of Mises semi-norms, symmetric spectral radii or |S22|. */
EXPORT void refine(int n,int k,int nt,int kind,const int32_t *id,
 const double *q,const double *G,const double *A,const double *C,
 const double *r10,const double *r50,const double *H,const double *cap,
 double *best,int64_t *stats,double *ub,double guard){
 for(int i=0;i<k;i++){
  const double *g=G+i*6,*a=A+i*6*M,*c=C+i*M;
  int p=id[i];
  double pre=eval6(kind,H+i*nt*6);
  update(best,pre,0,p);update(best+3,pre,0,p);update(best+6,pre,0,p);
  for(int u=0;u<nt-1;u++){
   int t=50*u,e=t+50;if(e>=n)e=n-1;
   double end=eval6(kind,H+(i*nt+u+1)*6);
   update(best,end,e,p);update(best+3,end,e,p);update(best+6,end,e,p);
   double ub50=vmax(pre,end)+cap[i*(nt-1)+u];
   ub[0]=vmax(ub[0],ub50);
   if(ub50+guard>=best[3]){
    stats[0]++;
    double y=pre;
    for(int v=t;v<e;v+=10){
     int l=v+10;if(l>e)l=e;
     double z=l==e?end:value(kind,g,a,q+l*M);
     update(best+3,z,l,p);update(best+6,z,l,p);
     double ub10=vmax(y,z)+dot90(c,r10+(v/10)*M);
     if(ub10>ub50)ub10=ub50;
     ub[1]=vmax(ub[1],ub10);
     if(ub10+guard>=best[6]){
      stats[1]++;
      for(int w=v+1;w<l;w++){
       update(best+6,value(kind,g,a,q+w*M),w,p);
       stats[2]++;
      }
     }
     y=z;
    }
   }
   pre=end;
  }
 }
}
