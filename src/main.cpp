#include <algorithm>
#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
namespace fs = std::filesystem;
struct Point { double x,y,z; };
struct Sphere { Point p; double r; };
using Edge = std::pair<std::size_t,std::size_t>;
using Face = std::array<std::size_t,3>;
struct Medial { std::vector<Sphere> vertices; std::vector<Edge> edges; std::vector<Face> faces; };
struct Surface { std::vector<Point> vertices; std::vector<Face> faces; };
Edge edge(std::size_t a,std::size_t b) { return std::minmax(a,b); }
std::set<Edge> face_edges(const Medial& m) {
    std::set<Edge> out;
    for (auto f : m.faces) for (int i=0;i<3;++i) out.insert(edge(f[i],f[(i+1)%3]));
    return out;
}
std::ifstream input(const fs::path& p) { std::ifstream f(p); if (!f) throw std::runtime_error("cannot open " + p.string()); return f; }
std::ofstream output(const fs::path& p) { std::ofstream f(p); if (!f) throw std::runtime_error("cannot write " + p.string()); f << std::setprecision(12); return f; }
Medial read_ma(const fs::path& p,int base) {
    auto in=input(p); long long nv,ne,nf;
    if (!(in>>nv>>ne>>nf) || nv<0 || ne<0 || nf<0 || nv>10000000 || ne>30000000 || nf>20000000)
        throw std::runtime_error("invalid MA header or safety limit exceeded");
    Medial m; m.vertices.reserve(static_cast<std::size_t>(nv)); m.edges.reserve(static_cast<std::size_t>(ne)); m.faces.reserve(static_cast<std::size_t>(nf));
    auto index=[&](long long x) { if(x<base || x-base>=nv) throw std::runtime_error("MA index out of range; check index base"); return static_cast<std::size_t>(x-base); };
    std::string tag;
    for(long long i=0;i<nv;++i) {
        Sphere s{};
        if(!(in>>tag>>s.p.x>>s.p.y>>s.p.z>>s.r)||tag!="v"||!std::isfinite(s.p.x)||!std::isfinite(s.p.y)||!std::isfinite(s.p.z)||!std::isfinite(s.r)||s.r<0) throw std::runtime_error("invalid MA vertex");
        m.vertices.push_back(s);
    }
    for(long long i=0;i<ne;++i) {
        long long a,b;
        if(!(in>>tag>>a>>b)||tag!="e"||a==b) throw std::runtime_error("invalid MA edge");
        m.edges.push_back(edge(index(a),index(b)));
    }
    for(long long i=0;i<nf;++i) {
        long long a,b,c;
        if(!(in>>tag>>a>>b>>c)||tag!="f"||a==b||b==c||c==a) throw std::runtime_error("invalid MA face");
        m.faces.push_back({index(a),index(b),index(c)});
    }
    if(in>>tag) throw std::runtime_error("unexpected extra MA content");
    return m;
}
void write_ma(const fs::path& p, const Medial& m) {
    auto f=output(p); f<<m.vertices.size()<<' '<<m.edges.size()<<' '<<m.faces.size()<<'\n';
    for(auto s:m.vertices) f<<"v "<<s.p.x<<' '<<s.p.y<<' '<<s.p.z<<' '<<s.r<<'\n';
    for(auto e:m.edges) f<<"e "<<e.first<<' '<<e.second<<'\n';
    for(auto t:m.faces) f<<"f "<<t[0]<<' '<<t[1]<<' '<<t[2]<<'\n';
    if(!f) throw std::runtime_error("failed writing MA");
}
void write_obj(const fs::path& p,const Surface& m) {
    auto f=output(p); f<<"# Analytic synthetic fixture, not anatomical data\n";
    for(auto v:m.vertices) f<<"v "<<v.x<<' '<<v.y<<' '<<v.z<<'\n';
    for(auto t:m.faces) f<<"f "<<t[0]+1<<' '<<t[1]+1<<' '<<t[2]+1<<'\n';
    if(!f) throw std::runtime_error("failed writing OBJ");
}
void inspect(const Medial& m) {
    auto fe=face_edges(m), all=fe;
    all.insert(m.edges.begin(),m.edges.end());
    std::vector<std::size_t> parent(m.vertices.size()); std::iota(parent.begin(),parent.end(),0);
    auto root=[&](std::size_t x){while(parent[x]!=x){parent[x]=parent[parent[x]];x=parent[x];}return x;};
    std::vector<bool> connected(m.vertices.size(),false);
    for(auto e:all){parent[root(e.first)]=root(e.second);connected[e.first]=connected[e.second]=true;}
    std::size_t components=0,isolated=0;
    for(std::size_t i=0;i<parent.size();++i){if(root(i)==i)++components;if(!connected[i])++isolated;}
    std::set<Face> unique_faces;
    for(auto f:m.faces){std::sort(f.begin(),f.end());unique_faces.insert(f);}
    auto chi=static_cast<long long>(m.vertices.size())-static_cast<long long>(all.size())+static_cast<long long>(unique_faces.size());
    std::cout<<"{\n  \"vertices\": "<<m.vertices.size()<<",\n  \"explicit_edges\": "<<m.edges.size()
             <<",\n  \"unique_edges\": "<<all.size()<<",\n  \"curve_edges\": "<<all.size()-fe.size()
             <<",\n  \"sheet_edges\": "<<fe.size()<<",\n  \"faces\": "<<unique_faces.size()
             <<",\n  \"duplicate_faces\": "<<m.faces.size()-unique_faces.size()
             <<",\n  \"isolated_vertices\": "<<isolated<<",\n  \"connected_components\": "<<components
             <<",\n  \"euler_characteristic\": "<<chi<<"\n}\n";
}
namespace plate {
constexpr std::size_t nx=6, ny=10;
std::size_t idx(std::size_t i, std::size_t j) { return j*(nx+1)+i; }
void vertices(Medial& m, Surface& s) {
    for(std::size_t j=0;j<=ny;++j) for(std::size_t i=0;i<=nx;++i){
        double v=static_cast<double>(j)/ny, u=2.*i/nx-1.;
        double x=u*(1.5-.92*v)+.28*v, y=3.8*v, z=.6*u*u+.22*u*v+.2*v;
        double r=.10+.035*v;
        m.vertices.push_back({{x,y,z},r});
        // Vertical offset defines the synthetic reference, not a true computed MAT.
        s.vertices.push_back({x,y,z+r});
    }
}
void faces(Medial& m, Surface& s) {
    auto n=m.vertices.size();
    for(auto a:m.vertices) s.vertices.push_back({a.p.x,a.p.y,a.p.z-a.r});
    for(std::size_t j=0;j<ny;++j) for(std::size_t i=0;i<nx;++i){
        auto a=idx(i,j),b=idx(i+1,j),c=idx(i+1,j+1),d=idx(i,j+1);
        m.faces.push_back({a,b,c});m.faces.push_back({a,c,d});
        s.faces.push_back({a,b,c});s.faces.push_back({a,c,d});
        s.faces.push_back({a+n,c+n,b+n});s.faces.push_back({a+n,d+n,c+n});
    }
}
void walls(Surface& s, std::size_t n) {
    auto wall=[&](std::size_t a,std::size_t b){s.faces.push_back({a,a+n,b+n});s.faces.push_back({a,b+n,b});};
    for(std::size_t i=0;i<nx;++i){wall(idx(i,0),idx(i+1,0));wall(idx(i+1,ny),idx(i,ny));}
    for(std::size_t j=0;j<ny;++j){wall(idx(nx,j),idx(nx,j+1));wall(idx(0,j+1),idx(0,j));}
}
}
void demo_plate(const fs::path& dir) {
    Medial m; Surface s;
    plate::vertices(m,s);
    plate::faces(m,s);
    plate::walls(s,m.vertices.size());
    auto e=face_edges(m);m.edges.assign(e.begin(),e.end());
    write_obj(dir/"bent_plate.obj",s);write_ma(dir/"bent_plate.ma",m);
}
void demo_tube(const fs::path& dir) {
    constexpr std::size_t n=40,k=24; const double pi=std::acos(-1.);
    Surface s;Medial m;
    for(std::size_t i=0;i<=n;++i){
        double t=static_cast<double>(i)/n,a=-1.35+2.7*t,r=.19+.07*t;
        Point c{2.8*std::sin(a),2.8*(1-std::cos(a)),.25*t};
        m.vertices.push_back({c,r});if(i)m.edges.push_back({i-1,i});
        for(std::size_t j=0;j<k;++j){double b=2*pi*j/k;
            s.vertices.push_back({c.x-r*std::cos(b)*std::sin(a),c.y+r*std::cos(b)*std::cos(a),c.z+.75*r*std::sin(b)});}
    }
    for(std::size_t i=0;i<n;++i)for(std::size_t j=0;j<k;++j){auto a=i*k+j,b=i*k+(j+1)%k,c=(i+1)*k+(j+1)%k,d=(i+1)*k+j;s.faces.push_back({a,b,c});s.faces.push_back({a,c,d});}
    auto start=s.vertices.size();s.vertices.push_back(m.vertices.front().p);auto end=s.vertices.size();s.vertices.push_back(m.vertices.back().p);
    for(std::size_t j=0;j<k;++j){s.faces.push_back({start,(j+1)%k,j});s.faces.push_back({end,n*k+j,n*k+(j+1)%k});}
    write_obj(dir/"curved_tube.obj",s);write_ma(dir/"curved_tube.ma",m);
}
int main(int argc,char** argv){
    try {
        if(argc>=2 && std::string(argv[1])=="inspect-ma" && (argc==3||argc==4)){
            int base=0;if(argc==4){if(std::string(argv[3])=="--one-based")base=1;else throw std::runtime_error("unknown option");}inspect(read_ma(argv[2],base));return 0;
        }
        if(argc==3 && std::string(argv[1])=="demo"){
            fs::path dir=argv[2];fs::create_directories(dir);
            for(auto name:{"bent_plate.obj","bent_plate.ma","curved_tube.obj","curved_tube.ma"}) if(fs::exists(dir/name)) throw std::runtime_error("fixture already exists; choose a fresh directory");
            demo_plate(dir);demo_tube(dir);std::cout<<"Created two synthetic fixtures in "<<dir<<'\n';return 0;
        }
        std::cerr<<"Usage:\n  aflab inspect-ma FILE.ma [--one-based]\n  aflab demo NEW_OUTPUT_DIRECTORY\n";return 2;
    } catch(const std::exception& e){std::cerr<<"aflab: "<<e.what()<<'\n';return 1;}
}
