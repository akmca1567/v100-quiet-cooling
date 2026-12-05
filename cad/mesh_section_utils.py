"""
Exact 3D Mesh Plane-Slicing & High-Resolution Lit Offscreen Rendering Utilities
for Gate 3 Engineering Cross-Sections and Isometric Multi-View PNGs.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import matplotlib.patches as mpatches
import matplotlib.path as mpath
import numpy as np
import trimesh
import cadquery as cq


def cq_to_trimesh(
    wp: cq.Workplane,
    tolerance: float = 0.08,
    angular_tolerance: float = 0.15,
) -> trimesh.Trimesh:
    """Tessellate a CadQuery Workplane solid directly in memory into a `trimesh.Trimesh`."""
    verts_cq, tris = wp.val().tessellate(tolerance, angular_tolerance)
    verts = np.array([[v.x, v.y, v.z] for v in verts_cq], dtype=np.float64)
    faces = np.array(tris, dtype=np.int64)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    return mesh


def slice_mesh_to_2d_loops(
    mesh: trimesh.Trimesh,
    plane_origin: Tuple[float, float, float],
    plane_normal: Tuple[float, float, float],
    u_axis: Tuple[float, float, float],
    v_axis: Tuple[float, float, float],
) -> List[np.ndarray]:
    """
    Slice `mesh` with `(plane_origin, plane_normal)` and project all closed 3D intersection
    polylines onto orthonormal 2D axes `(u_axis, v_axis)`.
    """
    lines_3d = trimesh.intersections.mesh_plane(
        mesh,
        plane_normal=np.asarray(plane_normal, dtype=float),
        plane_origin=np.asarray(plane_origin, dtype=float),
    )
    if lines_3d is None or len(lines_3d) == 0:
        return []

    u = np.asarray(u_axis, dtype=float)
    u = u / np.linalg.norm(u)
    v = np.asarray(v_axis, dtype=float)
    v = v / np.linalg.norm(v)

    # Project segment endpoints (N, 2, 3) -> (N, 2, 2)
    segs_2d = np.empty((len(lines_3d), 2, 2), dtype=float)
    segs_2d[:, :, 0] = np.einsum("ijk,k->ij", lines_3d, u)
    segs_2d[:, :, 1] = np.einsum("ijk,k->ij", lines_3d, v)

    # Stitch unordered 2D line segments into closed loops
    eps = 1e-4
    used = np.zeros(len(segs_2d), dtype=bool)
    loops: List[np.ndarray] = []

    for start_idx in range(len(segs_2d)):
        if used[start_idx]:
            continue
        used[start_idx] = True
        chain = [segs_2d[start_idx, 0].copy(), segs_2d[start_idx, 1].copy()]
        while True:
            tail = chain[-1]
            # Find unused segment with endpoint matching tail
            rem = np.where(~used)[0]
            if len(rem) == 0:
                break
            d0 = np.linalg.norm(segs_2d[rem, 0] - tail, axis=1)
            d1 = np.linalg.norm(segs_2d[rem, 1] - tail, axis=1)
            i0 = int(np.argmin(d0))
            i1 = int(np.argmin(d1))
            if d0[i0] <= d1[i1] and d0[i0] < 0.05:
                seg_i = int(rem[i0])
                used[seg_i] = True
                chain.append(segs_2d[seg_i, 1].copy())
            elif d1[i1] < 0.05:
                seg_i = int(rem[i1])
                used[seg_i] = True
                chain.append(segs_2d[seg_i, 0].copy())
            else:
                break
            if np.linalg.norm(chain[-1] - chain[0]) < eps and len(chain) >= 4:
                break
        if len(chain) >= 3:
            loops.append(np.asarray(chain, dtype=float))
    return loops


def draw_sliced_solid_on_ax(
    ax,
    loops: Sequence[np.ndarray],
    facecolor: str,
    edgecolor: str = "#111827",
    linewidth: float = 1.1,
    alpha: float = 0.92,
    hatch: Optional[str] = None,
    zorder: int = 3,
    label: Optional[str] = None,
) -> None:
    """
    Draw a list of 2D slice loops (including interior holes via winding orientation / even-odd
    compound path!) cleanly onto a Matplotlib `Axes`.
    """
    if not loops:
        return

    # Orient outer loops CCW and hole loops CW by checking point-in-polygon nesting parity!
    def signed_area(poly: np.ndarray) -> float:
        x, y = poly[:, 0], poly[:, 1]
        return 0.5 * float(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))

    def point_in_poly(pt: np.ndarray, poly: np.ndarray) -> bool:
        p = mpath.Path(poly)
        return bool(p.contains_point((float(pt[0]), float(pt[1]))))

    cleaned = []
    for lp in loops:
        if np.linalg.norm(lp[0] - lp[-1]) > 1e-5:
            lp = np.vstack([lp, lp[0]])
        if len(lp) >= 4 and abs(signed_area(lp)) > 1e-4:
            cleaned.append(lp)

    if not cleaned:
        return

    vertices_list = []
    codes_list = []
    for i, lp in enumerate(cleaned):
        # Count how many other loops contain lp[0]
        depth = sum(
            1 for j, other in enumerate(cleaned)
            if j != i and abs(signed_area(other)) > abs(signed_area(lp)) and point_in_poly(lp[0], other)
        )
        want_ccw = (depth % 2 == 0)
        is_ccw = signed_area(lp) > 0.0
        if is_ccw != want_ccw:
            lp = lp[::-1]
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(lp) - 2) + [mpath.Path.CLOSEPOLY]
        vertices_list.append(lp)
        codes_list.extend(codes)

    compound_path = mpath.Path(np.vstack(vertices_list), codes_list)
    patch = mpatches.PathPatch(
        compound_path,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        alpha=alpha,
        hatch=hatch,
        zorder=zorder,
        label=label,
    )
    ax.add_patch(patch)


def render_meshes_vtk_offscreen(
    mesh_items: Sequence[Tuple[trimesh.Trimesh, Tuple[float, float, float], float]],
    camera_pos: Tuple[float, float, float],
    focal_point: Tuple[float, float, float],
    view_up: Tuple[float, float, float] = (0.0, 1.0, 0.0),
    width: int = 2200,
    height: int = 1300,
    bg_color: Tuple[float, float, float] = (0.965, 0.973, 0.984),
    parallel_projection: bool = False,
    parallel_scale: Optional[float] = None,
) -> np.ndarray:
    """
    Render a list of `(trimesh, rgb_0_to_1, opacity)` using VTK 9.6 offscreen hardware/EGL
    rendering with multi-light studio shading and return an `(H, W, 3)` uint8 RGB image array.
    """
    import vtk
    from vtk.util import numpy_support

    ren = vtk.vtkRenderer()
    ren.SetBackground(*bg_color)
    ren.SetUseDepthPeeling(1)
    ren.SetMaximumNumberOfPeels(8)

    for tm, rgb, opacity in mesh_items:
        if len(tm.faces) == 0:
            continue
        poly = vtk.vtkPolyData()
        pts = vtk.vtkPoints()
        pts.SetData(numpy_support.numpy_to_vtk(tm.vertices.astype(np.float32), deep=True))
        poly.SetPoints(pts)

        cells = np.hstack([np.full((len(tm.faces), 1), 3, dtype=np.int64), tm.faces.astype(np.int64)]).ravel()
        cell_arr = vtk.vtkCellArray()
        cell_arr.SetCells(len(tm.faces), numpy_support.numpy_to_vtkIdTypeArray(cells, deep=True))
        poly.SetPolys(cell_arr)

        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(42.0)
        normals.ComputePointNormalsOn()
        normals.Update()

        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())

        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        prop = actor.GetProperty()
        prop.SetColor(*rgb)
        prop.SetOpacity(float(opacity))
        prop.SetAmbient(0.28)
        prop.SetDiffuse(0.72)
        prop.SetSpecular(0.25)
        prop.SetSpecularPower(28.0)
        ren.AddActor(actor)

        # Crisp subtle feature edges for CAD engineering clarity
        if opacity >= 0.85:
            feat = vtk.vtkFeatureEdges()
            feat.SetInputData(poly)
            feat.BoundaryEdgesOn()
            feat.FeatureEdgesOn()
            feat.SetFeatureAngle(38.0)
            feat.ManifoldEdgesOff()
            feat.NonManifoldEdgesOff()
            feat.ColoringOff()
            edge_mapper = vtk.vtkPolyDataMapper()
            edge_mapper.SetInputConnection(feat.GetOutputPort())
            edge_actor = vtk.vtkActor()
            edge_actor.SetMapper(edge_mapper)
            edge_actor.GetProperty().SetColor(0.12, 0.15, 0.20)
            edge_actor.GetProperty().SetLineWidth(1.1)
            edge_actor.GetProperty().SetOpacity(0.55)
            ren.AddActor(edge_actor)

    light_kit = vtk.vtkLightKit()
    light_kit.SetKeyLightIntensity(0.90)
    light_kit.SetKeyToFillRatio(2.6)
    light_kit.SetKeyToHeadRatio(3.2)
    light_kit.AddLightsToRenderer(ren)

    cam = ren.GetActiveCamera()
    cam.SetPosition(*camera_pos)
    cam.SetFocalPoint(*focal_point)
    cam.SetViewUp(*view_up)
    if parallel_projection:
        cam.ParallelProjectionOn()
    ren.ResetCameraClippingRange()
    if parallel_projection and parallel_scale is not None:
        cam.SetParallelScale(parallel_scale)

    rw = vtk.vtkRenderWindow()
    rw.SetOffScreenRendering(1)
    rw.SetMultiSamples(4)
    rw.SetSize(width, height)
    rw.AddRenderer(ren)
    rw.Render()

    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(rw)
    w2i.SetInputBufferTypeToRGB()
    w2i.ReadFrontBufferOff()
    w2i.Update()

    vtk_img = w2i.GetOutput()
    cols, rows, _ = vtk_img.GetDimensions()
    arr = numpy_support.vtk_to_numpy(vtk_img.GetPointData().GetScalars())
    arr = arr.reshape(rows, cols, 3)[::-1, :, :].copy()
    return arr
