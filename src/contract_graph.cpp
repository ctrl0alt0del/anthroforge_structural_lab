// Geometric edge-collapse quotient of a contracted triangle complex.
// Not CGAL skeletonization: no medial attraction or topology guarantee.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <stdexcept>
#include <vector>
using P=std::array<double,3>;using F=std::array<int,3>;
struct Item{double d;int a,b,va,vb;bool operator<(const Item&o)const{return d>o.d||(d==o.d&&(a>o.a||(a==o.a&&b>o.b)));}};
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("usage: aflab_contract_graph input.txt output.txt");
 std::ifstream in(argv[1]);int n,m; if(!(in>>n>>m)||n<1||m<1)throw std::runtime_error("bad header");
 std::vector<P> p(n);for(auto&v:p)if(!(in>>v[0]>>v[1]>>v[2]))throw std::runtime_error("bad vertex");
 std::vector<std::set<int>> adj(n),inc(n);std::map<F,int> unique;std::vector<F> fs;std::vector<bool> alive;std::vector<int> parent(n),weight(n,1),version(n,0);
 for(int i=0;i<n;++i)parent[i]=i;
 auto addface=[&](F f){std::sort(f.begin(),f.end());if(f[0]==f[1]||f[1]==f[2]||unique.count(f))return;int id=fs.size();fs.push_back(f);alive.push_back(true);unique[f]=id;for(int i=0;i<3;++i){inc[f[i]].insert(id);int a=f[i],b=f[(i+1)%3];adj[a].insert(b);adj[b].insert(a);}};
 for(int i=0;i<m;++i){F f;if(!(in>>f[0]>>f[1]>>f[2])||*std::min_element(f.begin(),f.end())<0||*std::max_element(f.begin(),f.end())>=n)throw std::runtime_error("bad face");addface(f);}
 std::priority_queue<Item> heap;
 auto push=[&](int a,int b){if(a>b)std::swap(a,b);double d=0;for(int j=0;j<3;++j)d+=(p[a][j]-p[b][j])*(p[a][j]-p[b][j]);heap.push({d,a,b,version[a],version[b]});};
 for(int a=0;a<n;++a)for(int b:adj[a])if(a<b)push(a,b);
 auto sharedface=[&](int a,int b){const auto &x=inc[a],&y=inc[b];for(int t:x)if(y.count(t))return true;return false;};
 int merges=0;
 while(!unique.empty()){
 if(heap.empty())throw std::runtime_error("queue exhausted");auto q=heap.top();heap.pop();int a=q.a,b=q.b;
 if(parent[a]!=a||parent[b]!=b||q.va!=version[a]||q.vb!=version[b]||!adj[a].count(b)||!sharedface(a,b))continue;
 std::vector<F> replacements;std::vector<int> affected(inc[b].begin(),inc[b].end());
 for(int id:affected){F f=fs[id];unique.erase(f);for(int v:f)inc[v].erase(id);alive[id]=false;for(int&v:f)if(v==b)v=a;replacements.push_back(f);}
 std::vector<int> neighbors(adj[b].begin(),adj[b].end());for(int v:neighbors){adj[v].erase(b);if(v!=a){adj[v].insert(a);adj[a].insert(v);}}adj[a].erase(b);adj[b].clear();
 for(int j=0;j<3;++j)p[a][j]=(weight[a]*p[a][j]+weight[b]*p[b][j])/(weight[a]+weight[b]);weight[a]+=weight[b];parent[b]=a;version[a]++;merges++;
 for(F f:replacements)addface(f);for(int v:adj[a])push(a,v);
 }
 std::vector<int> index(n,-1);int nv=0,ne=0;for(int i=0;i<n;++i)if(parent[i]==i){index[i]=nv++;for(int j:adj[i])if(i<j)ne++;}
 std::ofstream out(argv[2]);out.precision(17);out<<nv<<' '<<ne<<' '<<n<<'\n';for(int i=0;i<n;++i)if(parent[i]==i)out<<p[i][0]<<' '<<p[i][1]<<' '<<p[i][2]<<'\n';for(int i=0;i<n;++i)if(parent[i]==i)for(int j:adj[i])if(i<j)out<<index[i]<<' '<<index[j]<<'\n';for(int i=0;i<n;++i){int a=i;while(parent[a]!=a)a=parent[a];out<<index[a]<<'\n';}std::cout<<"merged "<<merges<<" vertices\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
