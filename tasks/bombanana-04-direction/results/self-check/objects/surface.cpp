// Parallel orthographic first hits on a regular grid. Each sample goes to
// the nearest point on any triangle of the other geometry, using an AABB tree.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct Point {
    double a[3];
    double& operator[](int i) {return a[i];}
    Point operator+(Point q) {return {a[0]+q[0],a[1]+q[1],a[2]+q[2]};}
    Point operator-(Point q) {return {a[0]-q[0],a[1]-q[1],a[2]-q[2]};}
    Point operator*(double t) {return {a[0]*t,a[1]*t,a[2]*t};}
    double dot(Point q) {return a[0]*q[0]+a[1]*q[1]+a[2]*q[2];}
    double norm2() {return dot(*this);}
    Point cross(Point q) {return {a[1]*q[2]-a[2]*q[1],a[2]*q[0]-a[0]*q[2],a[0]*q[1]-a[1]*q[0]};}
};
struct Face {
    Point a,b,c;
    double dist2(Point p) {
        Point x=b-a, y=c-a, n=x.cross(y);
        if (n.norm2()>1e-25) {
            double u=(p-a).cross(y).dot(n), v=x.cross(p-a).dot(n);
            if(u>=0 && v>=0 && u+v<=n.norm2()){
                double z=n.dot(p-a);
                return z*z/n.norm2();
            }
        }
        auto edge=[&](Point s, Point t){
            Point d=t-s;
            return (s-p + d*clamp((p-s).dot(d)/max(1e-30,d.norm2()),0.,1.)).norm2();
        };
        return min({edge(a,b),edge(b,c),edge(c,a)});
    }
};
struct Tree {
    Point lo{1e8,1e8,1e8},hi{-1e8,-1e8,-1e8};
    Face *first,*last;
    Tree *left=nullptr,*right=nullptr;
    Tree(Face *start,Face *end):first(start),last(end){
        for(auto it=start;it!=end;it++) for(auto v:{it->a,it->b,it->c})
            for(int k=0;k<3;k++){lo[k]=min(lo[k],v[k]); hi[k]=max(hi[k],v[k]);}
        if(end-start>6){
            auto mid=start+(end-start)/2;
            Point extent=hi-lo;
            int axis=max_element(extent.a,extent.a+3)-extent.a;
            auto less=[&](Face f,Face g){return (f.a+f.b+f.c)[axis]<(g.a+g.b+g.c)[axis];};
            nth_element(start,mid,end,less);
            left=new Tree(start,mid);
            right=new Tree(mid,end);
        }
    }
    ~Tree(){delete left; delete right;}
    double bound(Point p){
        double sum=0;
        for(int k=0;k<3;k++){double d=max({lo[k]-p[k],p[k]-hi[k],0.});sum+=d*d;}
        return sum;
    }
    double query(Point p,double best){
        if(!left){
            for(auto it=first;it!=last;it++) best=min(best,it->dist2(p));
        }else{
            auto l=left, r=right;
            double a=l->bound(p),b=r->bound(p);
            if(a>b){swap(a,b);swap(l,r);}
            if(a<best) best=l->query(p,best);
            if(b<best) best=r->query(p,best);
        }
        return best;
    }
};
extern "C" void compare(Face *source,int n,Face *target,int nt,int *id,
                        int axis,int nx,int ny,Point *base,double step,double *result){
    vector<Face> copy(target,target+nt);
    Tree tree(copy.data(),copy.data()+nt);
    int x=(axis+1)%3,y=(axis+2)%3;
    // Per cell keep z and source geom id from both sides.
    struct Hit {double low=1e8,high=-1e8;int il=-1,ih=-1;};
    vector<Hit> hits(nx*ny);
    for(int i=0;i<n;i++){
        auto f=source[i];
        Point a=f.a-*base, b=f.b-*base, c=f.c-*base;
        Point u=b-a,v=c-a;
        double det=u[x]*v[y]-v[x]*u[y];
        if(abs(det)<1e-16) continue;
        auto lower=[&](int k){return max(0,(int)ceil(min({a[k],b[k],c[k]})/step));};
        auto upper=[&](int k){return (int)floor(max({a[k],b[k],c[k]})/step);};
        int xm=min(nx-1,upper(x)), ym=min(ny-1,upper(y));
        for(int j=lower(y);j<=ym;j++)for(int k=lower(x);k<=xm;k++){
            double X=k*step-a[x],Y=j*step-a[y];
            double r=(X*v[y]-Y*v[x])/det,s=(Y*u[x]-X*u[y])/det;
            if(r< -1e-10 || s< -1e-10 || r+s>1+1e-10) continue;
            double z=f.a[axis]+r*u[axis]+s*v[axis];
            auto &h=hits[j*nx+k];
            if(z>h.high){h.high=z;h.ih=id[i];}
            if(z<h.low){h.low=z;h.il=id[i];}
        }
    }
    for(int j=0;j<ny;j++)for(int k=0;k<nx;k++){
        auto &h=hits[j*nx+k];
        if(h.il<0) continue;
        Point p=*base;p[x]+=k*step;p[y]+=j*step;
        for(int side=0;side<2;side++){
            p[axis]=side?h.high:h.low;
            double *out=result+6*(2*(j*nx+k)+side);
            out[0]=side?h.ih:h.il;
            out[1]=sqrt(tree.query(p,1e16));
            for(int c=0;c<3;c++)out[2+c]=p[c];
            out[5]=axis*(side?1:-1)+(side?1:-1);
        }
    }
}
extern "C" double distance_mm(Face *target,int nt,Point *query) {
    double best=1e16;
    for(int i=0;i<nt;++i) best=min(best,target[i].dist2(*query));
    return sqrt(best);
}
