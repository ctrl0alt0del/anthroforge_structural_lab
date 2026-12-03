// Headless entry to Kaimo Hu's 2019 author implementation. Input must be an oriented manifold.
#include <CGAL/Simple_cartesian.h>
#include <CGAL/IO/Color.h>
#include <CGAL/boost/graph/Euler_operations.h>
#include <fstream>
#include <iomanip>
#include <GL/gl.h>
#include <filesystem>
#include <set>
#include <array>
bool phase31_lock_boundary = false;
std::set<std::array<double, 3>> fixed_points;
template<typename Point> bool fixed(const Point& p) {
    return fixed_points.count({p.x(), p.y(), p.z()}) != 0;
}
#include "Minangle_remesh.h"

using Remesher = CGAL::Polygon_mesh_processing::Minangle_remesh<CGAL::Simple_cartesian<double>>;

void reduce(Remesher::Mesh& input, Remesher::Mesh& output, double tolerance) {
    Remesher remesher;
    auto policy = remesher.get_remesher();
    policy->set_max_error_threshold(tolerance);
    if (phase31_lock_boundary) {
        policy->set_flip_after_split_and_collapse(false);
        policy->set_relocate_after_local_operations(false);
    }
    remesher.set_input(&input, false);
    remesher.set_remesh(&output, false);
    remesher.generate_samples_and_links();
    if (phase31_lock_boundary) remesher.initial_mesh_simplification();
    else remesher.minangle_remeshing();
}

void load_constraints(const std::filesystem::path& path) {
    if (!phase31_lock_boundary) return;
    std::ifstream file(path.parent_path()/"locked.xyz");
    if (!file) throw std::runtime_error("Missing global seam coordinates");
    std::array<double, 3> xyz;
    while (file >> xyz[0] >> xyz[1] >> xyz[2]) fixed_points.insert(xyz);
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    phase31_lock_boundary = std::string(argv[4]) == "locked";
    load_constraints(argv[1]);
    Remesher::Mesh input;
    std::ifstream stream(argv[1]);
    if (!(stream >> input) || input.is_empty() || !CGAL::is_triangle_mesh(input)) return 3;
    auto output = input;
    reduce(input, output, std::stod(argv[3]));
    std::ofstream file(argv[2]);
    return (file << std::setprecision(17) << output) ? 0 : 4;
}
