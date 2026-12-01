// Exact combinatorial Betti numbers over GF(2) for an abstract point/edge/triangle complex.
// Geometry, embedding, and homology of a union of balls are separate questions.
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <queue>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using Edge=std::array<int,2>;using Face=std::array<int,3>;
int main(int argc,char**argv){try{
 if(argc!=2)throw std::runtime_error("usage: aflab_homology FILE.ma");
 std::ifstream in(argv[1]);int n,ne,nf;if(!(in>>n>>ne>>nf)||n<0||ne<0||nf<0)throw std::runtime_error("invalid MA header");
 char tag;double x,y,z,r;for(int i=0;i<n;i++)if(!(in>>tag>>x>>y>>z>>r)||tag!='v')throw std::runtime_error("invalid MA vertex");
 std::map<Edge,int> edges;std::vector<int> parent(n);std::iota(parent.begin(),parent.end(),0);
 auto find=[&](int v){while(parent[v]!=v){parent[v]=parent[parent[v]];v=parent[v];}return v;};int b0=n;
 auto add=[&](int a,int b){if(a<0||b<0||a>=n||b>=n||a==b)throw std::runtime_error("invalid edge");if(a>b)std::swap(a,b);Edge e{a,b};auto [it,fresh]=edges.emplace(e,static_cast<int>(edges.size()));if(fresh){int u=find(a),v=find(b);if(u!=v){parent[u]=v;b0--;}}return it->second;};
 for(int i=0;i<ne;i++){int a,b;if(!(in>>tag>>a>>b)||tag!='e')throw std::runtime_error("invalid MA edge record");add(a,b);}
 std::set<Face> seen;std::vector<Face> triangles;triangles.reserve(nf);
 for(int i=0;i<nf;i++){Face f;if(!(in>>tag>>f[0]>>f[1]>>f[2])||tag!='f')throw std::runtime_error("invalid MA face record");std::sort(f.begin(),f.end());if(!seen.insert(f).second)continue;Face e{add(f[0],f[1]),add(f[1],f[2]),add(f[0],f[2])};std::sort(e.begin(),e.end());triangles.push_back(e);}
 if(in>>tag)throw std::runtime_error("unexpected data");int E=edges.size(),F=triangles.size();
 std::vector<std::vector<int>> incident(E);std::vector<int> degree(E);std::vector<bool> active(F,true);
 for(int i=0;i<F;i++)for(int e:triangles[i]){incident[e].push_back(i);degree[e]++;}
 std::queue<int> q;for(int i=0;i<E;i++)if(degree[i]==1)q.push(i);int rank=0;
 while(!q.empty()){int e=q.front();q.pop();if(degree[e]!=1)continue;int t=-1;for(int k:incident[e])if(active[k]){t=k;break;}if(t<0)throw std::runtime_error("incidence mismatch");active[t]=false;rank++;for(int a:triangles[t])if(--degree[a]==1)q.push(a);}
 int peeled=rank;
 // Remaining boundary columns are reduced using sparse symmetric difference.
 std::vector<std::vector<int>> pivots(E);std::size_t entries=0;
 for(int i=0;i<F;i++)if(active[i]){std::vector<int> col(triangles[i].begin(),triangles[i].end());while(!col.empty()){int pivot=col.back();auto &old=pivots[pivot];if(old.empty()){entries+=col.size();if(entries>100000000)throw std::runtime_error("sparse elimination fill limit exceeded");old=std::move(col);rank++;break;}std::vector<int> next;next.reserve(col.size()+old.size());std::set_symmetric_difference(col.begin(),col.end(),old.begin(),old.end(),std::back_inserter(next));col.swap(next);}}
 int b1=E-n+b0-rank,b2=F-rank;if(b1<0||b2<0)throw std::runtime_error("negative Betti number");std::cout<<"{\"vertices\":"<<n<<",\"edges\":"<<E<<",\"faces\":"<<F<<",\"betti_z2\":["<<b0<<","<<b1<<","<<b2<<"],\"boundary2_rank\":"<<rank<<",\"peeled_faces\":"<<peeled<<",\"residual_faces\":"<<F-peeled<<"}\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
