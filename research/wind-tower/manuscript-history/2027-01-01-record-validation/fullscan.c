/* Independent exhaustive von Mises scan, order [time,point,component].
Oracle values are computed from Abaqus native GU, not the impulse reconstruction. */
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
EXPORT void fullscan(int t0,int t1,int n,int k,int first,const double *g,const double *h,
 const int *groups,double *best){
 for(int t=t0;t<t1;t++){
   int last=t==n-1;
   int grid=(last||t%50==0)?0:((t%10==0)?1:2);
   for(int i=0;i<k;i++,h+=6){
    const double *a=g+i*6;
    double x=a[0]+h[0], y=a[1]+h[1],z=a[2]+h[2];
    double u=a[3]+h[3], v=a[4]+h[4],w=a[5]+h[5],m=(x+y+z)/3.;
    double s2=1.5*((x-m)*(x-m)+(y-m)*(y-m)+(z-m)*(z-m)+2*(u*u+v*v+w*w));
    double *b=best+groups[i]*9;
    if(s2>b[3*grid] || (s2==b[3*grid]&&t<b[3*grid+1])){
     for(int j=grid;j<3&&s2>=b[3*j];j++){
      b[3*j]=s2;b[3*j+1]=t;b[3*j+2]=first+i;
     }
    }
   }
 }
}