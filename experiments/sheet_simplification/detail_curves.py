"""Fit native rim and junction polylines with shared, bounded 3D control points."""
import numpy as np
from rim_graph import point_contacts, runs
from rim_fair import offenders, safe_move, stroke_update
from sheet_curves import network


def arclength(points):
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def corner_angles(points, arc, span):
    left = np.column_stack([np.interp(arc - span, arc, col) for col in points.T])
    right = np.column_stack([np.interp(arc + span, arc, col) for col in points.T])
    incoming, outgoing = points - left, right - points
    norm = np.linalg.norm(incoming, axis=1) * np.linalg.norm(outgoing, axis=1)
    cosine = np.sum(incoming * outgoing, axis=1) / np.maximum(norm, 1e-20)
    supported = (arc >= span) & (arc <= arc[-1] - span)
    return np.where(supported, np.arccos(np.clip(cosine, -1, 1)), 0.)


def protected_indices(points, path, contacts, diagonal):
    arc = arclength(points[path])
    scale = .02 * diagonal
    strength = np.minimum(corner_angles(points[path], arc, scale), corner_angles(points[path], arc, 2 * scale))
    peaks = set(np.flatnonzero(np.isin(path, list(contacts)))) | {0, len(path) - 1}
    for i in np.flatnonzero(strength > np.pi / 3):
        neighbors = np.flatnonzero(abs(arc - arc[i]) <= scale)
        if i == neighbors[np.argmax(strength[neighbors])]:
            peaks.add(int(i))
    if path[0] == path[-1]:
        peaks.update((len(path) // 3, 2 * len(path) // 3))
    return sorted(peaks)


def sections(vertices, faces, diagonal):
    graph, _ = network(faces)
    contacts = point_contacts(faces)
    for path, degree in runs(graph):
        cuts = protected_indices(vertices, path, contacts, diagonal)
        for start, end in zip(cuts, cuts[1:]):
            yield path[start:end + 1], int(degree)


def rounded(vertices, faces, chains, tol):
    trial = vertices.copy()
    for path, _ in chains:
        if len(path) > 2:
            move = stroke_update(vertices[path], 4 * tol)
            length = np.linalg.norm(move, axis=1)
            scale = np.minimum(1., .5 * tol / np.maximum(length, 1e-20))
            trial[path[1:-1]] += scale[:, None] * move
    return safe_move(vertices, trial, faces)


def chord(points, radii, path, reference):
    arc = arclength(reference[path])
    fraction = arc / max(arc[-1], 1e-20)
    a, b = path[[0, -1]]
    position = points[a] + fraction[:, None] * (points[b] - points[a])
    field = radii[a] + fraction * (radii[b] - radii[a])
    return position, field, fraction


def fits(reference, smooth, radii, path, tol):
    position, field, _ = chord(smooth, radii, path, reference)
    distance = np.linalg.norm(position - reference[path], axis=1)
    return max(distance.max(), np.abs(field - radii[path]).max()) <= tol


def minimum_links(reference, smooth, radii, path, tol):
    lengths = [0] + [len(path)] * (len(path) - 1)
    previous = [0] * len(path)
    for end in range(1, len(path)):
        for start in sorted(range(end), key=lambda i: lengths[i]):
            if end == start + 1 or fits(reference, smooth, radii, path[start:end + 1], tol):
                lengths[end], previous[end] = lengths[start] + 1, start
                break
    cuts = [len(path) - 1]
    while cuts[-1]:
        cuts.append(previous[cuts[-1]])
    return cuts[::-1]


def install_chord(reference, xyz, radii, faces, path, tol, allowed):
    if len(path) == 2:
        return [(path, np.array([0., 1.]))]
    position, field, t = chord(xyz, radii, path, reference)
    trial = xyz.copy()
    trial[path] = position
    if fits(reference, xyz, radii, path, tol) and not len(offenders(reference, trial, faces)) and (allowed is None or allowed(trial, faces)):
        xyz[path], radii[path] = position, field
        return [(path, t)]
    middle = len(path) // 2
    return (install_chord(reference, xyz, radii, faces, path[:middle + 1], tol, allowed) +
            install_chord(reference, xyz, radii, faces, path[middle:], tol, allowed))


def path_record(parts, degree):
    return dict(incidence=degree, controls=[int(p[0]) for p, _ in parts] + [int(parts[-1][0][-1])],
                vertices=[p.tolist() for p, _ in parts], weights=[t.tolist() for _, t in parts])


def bounded_rounding(reference, faces, chains, tol, allowed):
    if not tol:
        return reference.copy()
    proposal = rounded(reference, faces, chains, tol)
    if allowed is None or allowed(proposal, faces):
        return proposal
    for fraction in (.5, .25, .125, .0625):
        trial = reference + fraction * (proposal - reference)
        if allowed(trial, faces) and not len(offenders(reference, trial, faces)):
            return trial
    return reference.copy()


def fit_network(model, tol, diagonal, allowed=None):
    reference, faces, _, _, field = model
    chains = list(sections(reference, faces, diagonal))
    xyz = bounded_rounding(reference, faces, chains, tol, allowed)
    radii = field.copy()
    records = []
    for path, degree in chains:
        cuts = minimum_links(reference, xyz, radii, path, tol) if tol else range(len(path))
        parts = []
        for start, end in zip(cuts, cuts[1:]):
            parts.extend(install_chord(reference, xyz, radii, faces, path[start:end + 1], tol, allowed))
        records.append(path_record(parts, degree))
    return (xyz, faces, [], [], radii), records
