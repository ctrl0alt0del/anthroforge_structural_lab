// Diagnostic triangle/triangle self-intersection checker. Double precision SAT,
// BVH broad phase; incident pairs tested after a tiny inward trim (see docs).
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>
struct V {double x[3]; double operator[](int i)const{return x[i];} double& operator[](int i){return x[i];}};
V operator+(V a,V b){return {{a[0]+b[0],a[1]+b[1],a[2]+b[2]}};}
V operator-(V a,V b){return {{a[0]-b[0],a[1]-b[1],a[2]-b[2]}};}
V operator*(V a,double s){return {{a[0]*s,a[1]*s,a[2]*s}};}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
V cross(V a,V b){return {{a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]}};}
using Tri=std::array<V,3>;
struct Box{V lo{{INFINITY,INFINITY,INFINITY}},hi{{-INFINITY,-INFINITY,-INFINITY}};void add(V p){for(int k=0;k<3;k++){lo[k]=std::min(lo[k],p[k]);hi[k]=std::max(hi[k],p[k]);}} void add(const Box& b){add(b.lo);add(b.hi);} bool overlaps(const Box& b)const{for(int k=0;k<3;k++)if(hi[k]+1e-12<b.lo[k]||b.hi[k]+1e-12<lo[k])return false;return true;}};
struct Face{std::array<uint32_t,3> ids;Tri t;Box b;V c;};
bool separated(const Tri& a,const Tri& b,V axis){double n=std::sqrt(dot(axis,axis));if(n<1e-28)return false;axis=axis*(1/n);double x=dot(a[0],axis),y=dot(b[0],axis),al=x,ah=x,bl=y,bh=y;for(int i=1;i<3;i++){x=dot(a[i],axis);y=dot(b[i],axis);al=std::min(al,x);ah=std::max(ah,x);bl=std::min(bl,y);bh=std::max(bh,y);}return ah+1e-12<bl||bh+1e-12<al;}
bool intersects(const Face& f,const Face& g){int shared=0;for(auto i:f.ids)for(auto j:g.ids)shared+=i==j;Tri a=f.t,b=g.t;if(shared==3)return true; if(shared){for(auto& p:a)p=p+(f.c-p)*1e-6;for(auto& p:b)p=p+(g.c-p)*1e-6;}V ea[3],eb[3];for(int i=0;i<3;i++){ea[i]=a[(i+1)%3]-a[i];eb[i]=b[(i+1)%3]-b[i];}V na=cross(ea[0],ea[1]),nb=cross(eb[0],eb[1]);if(separated(a,b,na)||separated(a,b,nb))return false;for(auto e:ea)for(auto h:eb)if(separated(a,b,cross(e,h)))return false; // in-plane axes also handle coplanar triangles
for(auto e:ea)if(separated(a,b,cross(na,e)))return false;for(auto e:eb)if(separated(a,b,cross(nb,e)))return false;return true;}
struct Node{Box box;size_t begin,end;int l=-1,r=-1;};
struct BVH{std::vector<Face> faces;std::vector<size_t> ids;std::vector<Node> nodes;int build(size_t s,size_t e){int ix=int(nodes.size());Node node;node.begin=s;node.end=e;Box centers;for(size_t i=s;i<e;i++){node.box.add(faces[ids[i]].b);centers.add(faces[ids[i]].c);}nodes.push_back(node);if(e-s>8){V w=centers.hi-centers.lo;int a=w[1]>w[0]?1:0;if(w[2]>w[a])a=2;size_t m=(s+e)/2;std::nth_element(ids.begin()+s,ids.begin()+m,ids.begin()+e,[&](size_t x,size_t y){return faces[x].c[a]<faces[y].c[a];});int l=build(s,m),r=build(m,e);nodes[ix].l=l;nodes[ix].r=r;}return ix;}
uint64_t count=0,candidates=0;std::vector<std::array<size_t,2>> examples;
void query(int n,size_t i){const auto& node=nodes[n];const auto& f=faces[i];if(!f.b.overlaps(node.box))return;if(node.l>=0){query(node.l,i);query(node.r,i);return;}for(size_t k=node.begin;k<node.end;k++){size_t j=ids[k];if(j<=i||!f.b.overlaps(faces[j].b))continue;++candidates;if(intersects(f,faces[j])){++count;if(examples.size()<20)examples.push_back({i,j});}}}
};
int main(int argc,char**argv){try{if(argc!=2)throw std::runtime_error("usage: aflab_intersections input.bin");std::ifstream in(argv[1],std::ios::binary);uint32_t nv=0,nf=0;in.read(reinterpret_cast<char*>(&nv),4);in.read(reinterpret_cast<char*>(&nf),4);if(!in||!nv||!nf)throw std::runtime_error("bad header");std::vector<V> v(nv);in.read(reinterpret_cast<char*>(v.data()),nv*sizeof(V));BVH b;b.faces.resize(nf);for(auto& f:b.faces){in.read(reinterpret_cast<char*>(f.ids.data()),12);for(int i=0;i<3;i++){if(f.ids[i]>=nv)throw std::runtime_error("bad index");f.t[i]=v[f.ids[i]];f.b.add(f.t[i]);}f.c=(f.t[0]+f.t[1]+f.t[2])*(1./3.);}if(!in)throw std::runtime_error("truncated mesh");b.ids.resize(nf);std::iota(b.ids.begin(),b.ids.end(),0);b.build(0,nf);for(size_t i=0;i<nf;i++)b.query(0,i);std::cout<<"{\"pair_count\":"<<b.count<<",\"broad_phase_candidates\":"<<b.candidates<<",\"examples\":[";for(size_t i=0;i<b.examples.size();i++){if(i)std::cout<<",";std::cout<<"["<<b.examples[i][0]<<","<<b.examples[i][1]<<"]";}std::cout<<"]}\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
