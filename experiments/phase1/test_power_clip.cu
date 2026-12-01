// Frozen float inputs from the primary scapula extraction. Each tetrahedron
// has three rows (x, y, z), as does the array of sphere centers.
#include "convex_cell.cu"
#include <cstdio>

namespace {
__device__ float points[] = {
    595.481995f, 584.217529f, 590.157471f, 593.341675f,
    678.584351f, 678.180786f, 680.450256f, 678.256470f,
    169.590439f, 168.145004f, 165.746155f, 164.674301f,
    595.481995f, 584.217529f, 593.341675f, 589.807190f,
    678.584351f, 678.180786f, 678.256470f, 673.060303f,
    169.590439f, 168.145004f, 164.674301f, 177.153152f,
    593.341675f, 584.217529f, 583.000427f, 589.807190f,
    678.256470f, 678.180786f, 670.434937f, 673.060303f,
    164.674301f, 168.145004f, 164.674301f, 177.153152f};
__device__ float centers[] = {
    593.586121f, 585.417847f, 594.341003f,
    685.878235f, 685.240112f, 685.632385f,
    172.635681f, 157.177139f, 169.128693f};
__device__ float squared_radii[] = {
    43.8227501f, 62.9796486f, 22.1723061f};

__device__ int shared_endpoints(const ConvexCell& cell) {
  int count = 0;
  for (int i = 0; i < cell.nb_v; ++i) {
    const uchar3 planes = ver3(i);
    // Planes 0..3 bound the tetrahedron. Planes 4 and 5 are the bisectors.
    count += (int(planes.x >= 4) + int(planes.y >= 4) + int(planes.z >= 4) == 2);
  }
  return count;
}

__global__ void check_cell(int* counts) {
  const int test = blockIdx.x, tet = test / 6, seed = test / 2 % 3, reverse = test % 2;
  const int ids[] = {0,1,2,3}, adjacency[] = {1,1,1,1};
  // Sparse edge adjacency for a single tetrahedron (four offsets and a sentinel).
  const int edges[] = {5,11,15,17,17,1,1,2,1,3,1,2,1,3,1,3,1};
  const unsigned flags[] = {0,0,0};
  Status status;
  ConvexCell cell(seed, centers, 3, squared_radii, flags, &status, 0,
                  points + 12*tet, 4, 4, ids, 1, adjacency, edges, adjacency, ids);
  cell.clip_by_plane((seed + (reverse ? 2 : 1)) % 3);
  cell.clip_by_plane((seed + (reverse ? 1 : 2)) % 3);
  counts[test] = (status == success) ? shared_endpoints(cell) : -1;
}

int report(const int* counts) {
  const int tetrahedra[] = {59431, 259443, 372699};
  int failures = 0;
  for (int i = 0; i < 18; ++i) {
    std::printf("tet %d site %d reversed %d endpoints %d\n",
                tetrahedra[i / 6], 1707 + i / 2 % 3, i % 2, counts[i]);
    failures += (counts[i] != 2);
  }
  return failures ? 1 : 0;
}
}  // namespace

int main() {
  int* counts = nullptr;
  cudaError_t status = cudaMallocManaged(&counts, 18*sizeof(int));
  if (status == cudaSuccess) {
    check_cell<<<18,1>>>(counts);
    status = cudaDeviceSynchronize();
  }
  if (status != cudaSuccess) std::fprintf(stderr, "%s\n", cudaGetErrorString(status));
  const int result = status == cudaSuccess ? report(counts) : 2;
  cudaFree(counts);
  return result;
}
