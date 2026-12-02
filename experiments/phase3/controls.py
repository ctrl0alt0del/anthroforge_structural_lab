"""Analytic supplemental controls for compact regions and a sweep-to-bulb transition."""
from pathlib import Path
import sys

import numpy as np
import trimesh


def bulb_surface():
    radius, neck, end = .22, .055, .72
    cutoff = np.arccos(neck / radius)
    angles = np.linspace(-np.pi / 2, cutoff, 53)
    bulb = np.column_stack((radius * np.cos(angles), radius * np.sin(angles)))
    cap = np.linspace(0, np.pi / 2, 15)
    tip = np.column_stack((neck * np.cos(cap), end + neck * np.sin(cap)))
    profile = np.vstack((bulb, tip))
    profile[[0, -1], 0] = 0
    return trimesh.creation.revolve(profile, sections=72)


def generators(name):
    if name == "sphere":
        return np.zeros((1, 3)), np.array([.22])
    height = np.linspace(0, .72, 49)
    radii = np.full(len(height), .055)
    radii[0] = .22
    return np.column_stack((0 * height, 0 * height, height)), radii


def write_generators(path, name):
    points, radii = generators(name)
    rows = [f"{len(points)} {len(points) - 1} 0"]
    rows.extend("v " + " ".join(map(str, row)) for row in np.column_stack((points, radii)))
    rows.extend(f"e {i} {i + 1}" for i in range(len(points) - 1))
    path.write_text("\n".join(rows) + "\n", encoding="utf8")


def create_controls(out):
    out.mkdir(parents=True, exist_ok=False)
    shapes = {"sphere": trimesh.creation.icosphere(subdivisions=3, radius=.22), "bulb_sweep": bulb_surface()}
    for name, surface in shapes.items():
        if not surface.is_volume:
            raise ValueError(f"Invalid analytic control {name}")
        surface.export(out / f"{name}.obj", digits=12)
        write_generators(out / f"{name}.ma", name)


if __name__ == "__main__":
    create_controls(Path(sys.argv[1]))
