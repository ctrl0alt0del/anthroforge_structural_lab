#include <CGAL/Simple_cartesian.h>
#include <CGAL/Surface_mesh.h>
#include <CGAL/boost/graph/IO/OBJ.h>
#include <CGAL/mesh_segmentation.h>
#include <CGAL/version.h>
#include <fstream>
#include <iomanip>
#include <iostream>

using Mesh = CGAL::Surface_mesh<CGAL::Simple_cartesian<double>::Point_3>;

bool segment(Mesh& mesh, std::ostream& out) {
    auto sdf = mesh.add_property_map<Mesh::Face_index, double>("f:sdf", 0).first;
    auto ids = mesh.add_property_map<Mesh::Face_index, std::size_t>("f:segment", 0).first;
    CGAL::sdf_values(mesh, sdf, 2.0 * CGAL_PI / 3.0, 25, true);
    auto count = CGAL::segmentation_from_sdf_values(mesh, sdf, ids, 5, 0.26);
    std::cerr << "CGAL " << CGAL_VERSION_STR << ", segments " << count << '\n';
    out << std::setprecision(17);
    for (auto f : mesh.faces()) {
        for (auto v : mesh.vertices_around_face(mesh.halfedge(f))) out << v.idx() << ' ';
        out << sdf[f] << ' ' << ids[f] << '\n';
    }
    return out.good();
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    Mesh mesh;
    if (!CGAL::IO::read_OBJ(argv[1], mesh) || !CGAL::is_triangle_mesh(mesh) ||
        !CGAL::is_closed(mesh) || mesh.number_of_faces() == 0) return 3;
    std::ofstream output(argv[2]);
    return output && segment(mesh, output) ? 0 : 4;
}
