#include <CGAL/Simple_cartesian.h>
#include <CGAL/Surface_mesh.h>
#include <CGAL/Mean_curvature_flow_skeletonization.h>
#include <CGAL/boost/graph/IO/polygon_mesh_io.h>
#include <CGAL/Polygon_mesh_processing/measure.h>
#include <CGAL/version.h>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>

using Kernel = CGAL::Simple_cartesian<double>;
using Surface = CGAL::Surface_mesh<Kernel::Point_3>;
using Flow = CGAL::Mean_curvature_flow_skeletonization<Surface>;
namespace fs = std::filesystem;
namespace pmp = CGAL::Polygon_mesh_processing;

std::ofstream output(const fs::path& path) {
    std::ofstream stream;
    stream.exceptions(std::ios::badbit | std::ios::failbit);
    stream.open(path);
    stream << std::setprecision(17);
    return stream;
}

void save_stage(const Flow::Meso_skeleton& mesh, const fs::path& dir, size_t step) {
    const auto prefix = dir / ("stage-" + std::to_string(step));
    auto geometry = output(prefix.string() + ".off");
    geometry << mesh;
    auto mapping = output(prefix.string() + ".map");
    size_t index = 0;
    for (auto vertex : vertices(mesh)) {
        for (auto source : vertex->vertices) mapping << source.idx() << ' ' << index << '\n';
        ++index;
    }
}

void contract(Flow& flow, double initial_area, const fs::path& dir) {
    double previous = 0;
    auto history = output(dir / "areas.csv");
    history << "step,area\n";
    for (size_t i = 1; i <= flow.max_iterations(); ++i) {
        flow.contract();
        const auto& mesh = flow.meso_skeleton();
        const double area = pmp::area(mesh);
        save_stage(mesh, dir, i);
        history << i << ',' << area << '\n';
        if (std::abs(previous - area) < flow.area_variation_factor() * initial_area) break;
        previous = area;
    }
}

void save_graph(const Flow::Skeleton& graph, const fs::path& dir) {
    auto nodes = output(dir / "centres.xyz");
    auto links = output(dir / "edges.txt");
    auto mapping = output(dir / "source.map");
    for (auto node : boost::make_iterator_range(vertices(graph))) {
        nodes << graph[node].point << '\n';
        for (auto vertex : graph[node].vertices) mapping << vertex.idx() << ' ' << node << '\n';
    }
    for (auto edge : boost::make_iterator_range(edges(graph)))
        links << source(edge, graph) << ' ' << target(edge, graph) << '\n';
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    Surface surface;
    if (!CGAL::IO::read_polygon_mesh(argv[1], surface) || !CGAL::is_closed(surface)) return 3;
    std::cout << "CGAL " << CGAL_VERSION_STR << std::endl;
    Flow flow(surface);
    contract(flow, pmp::area(surface), argv[2]);
    Flow::Skeleton graph;
    flow.convert_to_skeleton(graph);
    save_graph(graph, argv[2]);
}
