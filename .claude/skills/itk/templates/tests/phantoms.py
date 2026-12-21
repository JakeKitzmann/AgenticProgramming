"""Analytic phantoms: ground truth for tests (reference/testing.md).

Shapes are closed-form indicator functions evaluated on the image's PHYSICAL grid, so the
same physical object is produced under any spacing / origin / direction. They never use the
filters under test (independence, R14.3). NumPy is sanctioned here only because this builds
test ground truth, not an image algorithm. `itk` is used only to wrap the result as an image.

Every shape returns (mask, truth): mask is a uint8 array in z,y,x order (like
itk.array_view_from_image); truth holds closed-form properties of the continuous shape.
"""
import math

import numpy as np


# ---------- grids ----------
def grid(size=(64, 64, 64), spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0), direction=None):
    """Physical sampling grid. size/spacing/origin in x,y,z order (ITK convention)."""
    size, spacing, origin = tuple(int(s) for s in size), np.asarray(spacing, float), np.asarray(origin, float)
    D = np.eye(len(size)) if direction is None else np.asarray(direction, float)
    idx = np.indices(size[::-1]).reshape(len(size), -1)[::-1]          # rows: x, y, z indices
    pts = origin[:, None] + D @ (spacing[:, None] * idx)               # physical points, shape (dim, N)
    return {"size": size, "spacing": spacing, "origin": origin, "direction": D, "points": pts}


def rotation_z(degrees):
    t = math.radians(degrees)
    return np.array([[math.cos(t), -math.sin(t), 0.0], [math.sin(t), math.cos(t), 0.0], [0.0, 0.0, 1.0]])


def variants(g):
    """Grids that sample the same physical region differently (invariance tests, R14.5)."""
    size, sp, org = np.array(g["size"]), g["spacing"], g["origin"]
    extent = sp * (size - 1)
    centre = org + extent / 2
    aniso_sp = sp * np.array([1.0, 1.0, 3.0])
    aniso_size = np.maximum(1, np.round(extent / aniso_sp).astype(int) + 1)
    R = rotation_z(30)
    rot_origin = centre - R @ (extent / 2)                              # rotate about the centre
    yield "isotropic", g
    yield "anisotropic", grid(aniso_size, aniso_sp, org, g["direction"])
    yield "rotated", grid(size, sp, rot_origin, R)
    yield "translated", grid(size, sp, org + np.array([7.3, -4.1, 2.9]), g["direction"])


def _mask(g, inside):
    return inside.reshape(g["size"][::-1]).astype(np.uint8)


def voxel_volume(g):
    return float(np.prod(g["spacing"]) * abs(np.linalg.det(g["direction"])))


def measured_volume(mask, g):
    """Voxel-count volume in mm³ (for convergence checks of the phantom itself)."""
    return float(mask.sum()) * voxel_volume(g)


# ---------- shapes (physical units, mm) ----------
def _dist_to_segment(p, a, b):
    a, b = np.asarray(a, float)[:, None], np.asarray(b, float)[:, None]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(0) / float((ab * ab).sum()), 0.0, 1.0)
    return np.linalg.norm(p - (a + t * ab), axis=0)


def sphere(g, center, radius):
    c = np.asarray(center, float)[:, None]
    inside = np.linalg.norm(g["points"] - c, axis=0) <= radius
    return _mask(g, inside), {"volume_mm3": 4.0 / 3.0 * math.pi * radius ** 3,
                              "endpoints": 0, "branch_points": 0, "cycles": 0, "components": 1}


def capsule(g, a, b, radius):
    """Cylinder segment a→b with hemispherical caps. Its medial axis is exactly the segment."""
    L = float(np.linalg.norm(np.subtract(b, a)))
    inside = _dist_to_segment(g["points"], a, b) <= radius
    return _mask(g, inside), {"centreline_mm": L, "volume_mm3": math.pi * radius ** 2 * L + 4.0 / 3.0 * math.pi * radius ** 3,
                              "endpoints": 2, "branch_points": 0, "cycles": 0, "components": 1}


def y_bifurcation(g, junction, ends, radius):
    """Union of capsules from one junction to three ends: 1 branch point, 3 endpoints."""
    if len(ends) != 3:
        raise ValueError("a Y needs exactly three ends")
    inside = np.zeros(g["points"].shape[1], bool)
    for e in ends:
        inside |= _dist_to_segment(g["points"], junction, e) <= radius
    length = sum(float(np.linalg.norm(np.subtract(e, junction))) for e in ends)
    return _mask(g, inside), {"centreline_mm": length, "endpoints": 3, "branch_points": 1, "cycles": 0, "components": 1}


def torus(g, center, major, minor, axis_rotation=None):
    """Ring of tube radius `minor` around a circle of radius `major` (in the local x-y plane)."""
    R = np.eye(3) if axis_rotation is None else np.asarray(axis_rotation, float)
    q = R.T @ (g["points"] - np.asarray(center, float)[:, None])
    inside = (np.hypot(q[0], q[1]) - major) ** 2 + q[2] ** 2 <= minor ** 2
    return _mask(g, inside), {"volume_mm3": 2.0 * math.pi ** 2 * major * minor ** 2,
                              "centreline_mm": 2.0 * math.pi * major,
                              "endpoints": 0, "branch_points": 0, "cycles": 1, "components": 1}


def box(g, lo, hi):
    lo, hi = np.asarray(lo, float)[:, None], np.asarray(hi, float)[:, None]
    inside = np.all((g["points"] >= lo) & (g["points"] <= hi), axis=0)
    return _mask(g, inside), {"volume_mm3": float(np.prod(hi - lo)), "components": 1, "cycles": 0}


def empty(g):
    return _mask(g, np.zeros(g["points"].shape[1], bool)), {"volume_mm3": 0.0, "components": 0}


def full(g):
    return _mask(g, np.ones(g["points"].shape[1], bool)), {"components": 1}


# ---------- to ITK ----------
def to_image(mask, g):
    """Wrap a mask as an itk.Image with the grid's spacing, origin and direction."""
    import itk  # imported here so the geometry above is usable (and testable) without ITK

    image = itk.image_from_array(np.ascontiguousarray(mask))
    image.SetSpacing(g["spacing"].tolist())
    image.SetOrigin(g["origin"].tolist())
    image.SetDirection(itk.matrix_from_array(np.ascontiguousarray(g["direction"])))
    return image
