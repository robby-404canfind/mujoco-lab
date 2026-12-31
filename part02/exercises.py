"""Motions and checks for each exercise. Each folder has its own model."""

from math import atan2, pi
import runpy
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np


class ExerciseError(Exception):
    def __init__(self, message, *, expected=False):
        super().__init__(message)
        self.expected = expected


def require(ok, message):
    if not ok:
        raise ExerciseError(message)


def same(numbers, reference, tolerance=1e-6):
    return np.allclose(numbers, reference, atol=tolerance, rtol=0)


def values(numbers):
    # Avoid displaying a tiny rounding error as -0.0000.
    return "(" + ", ".join(f"{v + 0.0:.4f}" if abs(v) >= 0.00005 else "0.0000"
                          for v in numbers) + ")"


def links(model, source, pictures):
    data = mj.MjData(model)
    if model.njnt < 2:
        mj.mj_forward(model, data)
        pictures.save("start", data)
        raise ExerciseError("Add link2 and elbow inside arm, then attach tcp.")

    require(model.njnt == 2 and model.nsite == 1, "The model needs two hinges and one tool site.")
    require(model.body("link2").parentid[0] == model.body("arm").id,
            "Nest link2 inside arm. Check the closing body tag.")
    require(model.site("tcp").bodyid[0] == model.body("link2").id, "Place tcp inside link2.")
    require(np.all(model.jnt_type == mj.mjtJoint.mjJNT_HINGE) and
            same(model.jnt_axis, [[0, 0, 1], [0, 0, 1]]), "Both hinges must turn about positive z.")

    # Set angles directly to check the kinematic tree before testing control.
    for name, shoulder, elbow, expected_e, expected_t in [
        ("straight", 0, 0, (-.010, 0, .308), (.190, 0, .308)),
        ("elbow", 0, pi / 2, (-.010, 0, .308), (-.010, .200, .308)),
        ("shoulder", pi / 2, 0, (-.260, .250, .308), (-.260, .450, .308)),
    ]:
        data.joint("shoulder").qpos[0] = shoulder
        data.joint("elbow").qpos[0] = elbow
        mj.mj_forward(model, data)
        s = data.body("arm").xpos
        e = data.body("link2").xpos
        t = data.site("tcp").xpos
        print(f"{name}: elbow={values(e)} m, tcp={values(t)} m")
        pictures.save(name, data)
        if name == "straight":
            distance = np.linalg.norm(t[:2] - s[:2])
            print(f"horizontal reach={distance:.3f} m")
            require(same(distance, .45), "Check the horizontal reach of 0.250 + 0.200 m.")
        require(same(e, expected_e) and same(t, expected_t),
                "Check the positions of link2 and tcp in their parent frames.")


def move(model, goals):
    """Interpolate for 0.6 s, then hold the target for another 0.6 s."""
    data = mj.MjData(model)
    count = round(.6 / model.opt.timestep)
    for step in range(1, count + 1):
        t = step / count
        data.ctrl[:] = (3 * t**2 - 2 * t**3) * np.asarray(goals)
        mj.mj_step(model, data)
    mj.mj_step(model, data, nstep=count)
    mj.mj_forward(model, data)
    return data


def yaw(data):
    x_axis = data.body("wrist").xmat.reshape(3, 3)[:, 0]
    return atan2(x_axis[1], x_axis[0])


def wrist(model, source, pictures):
    require(model.njnt == model.nu == 4, "Add z and w, then uncomment both actuators.")
    require(model.joint("z").type[0] == mj.mjtJoint.mjJNT_SLIDE and
            model.joint("w").type[0] == mj.mjtJoint.mjJNT_HINGE and
            same(model.joint("z").axis, [0, 0, 1]) and same(model.joint("w").axis, [0, 0, 1]),
            "Use a vertical slide for z and a hinge about the vertical axis for w.")
    script = "solution.py" if source.stem == "solution" else "targets.py"
    targets = runpy.run_path(str(source.with_name(script)))["targets"]
    for name, a, b in [("A", -1.00, 1.50), ("B", 1.10, -1.70)]:
        before = move(model, (a, b, 0, 0))
        top = move(model, targets(a, b, 0))
        low = move(model, targets(a, b, -.080))
        p, q = top.site("tcp").xpos, low.site("tcp").xpos
        print(f"{name}: yaw {yaw(before):.3f} -> {round(yaw(top), 3) + 0.0:.3f} rad")
        print(f"{name}: tcp {values(p)} -> {values(q)} m")
        for suffix, data in [("before", before), ("after", top), ("low", low)]:
            pictures.save(name.lower() + "-" + suffix, data)
        require(same(top.ctrl, [a, b, 0, -(a + b)]) and
                same(low.ctrl, [a, b, -.080, -(a + b)]) and
                abs(yaw(top)) < .001 and abs(yaw(low)) < .001,
                "In targets.py, set wrist yaw to the negative sum of the two arm angles.")
        require(same(q - p, [0, 0, -.080], 1e-5), "Only the height should change by 80 mm.")


def gap_and_center(model, data):
    """Subtract both pad half widths from the distance between the pad centers."""
    left = data.geom("padL").xpos[1]
    right = data.geom("padR").xpos[1]
    gap = left - right - model.geom("padL").size[1] - model.geom("padR").size[1]
    return gap, (left + right) / 2


def gripper(model, source, pictures):
    if model.nu < 6:
        data = mj.MjData(model)
        mj.mj_forward(model, data)
        pictures.save("start", data)
        raise ExerciseError("Add the right finger and the R actuator.")
    require(model.njnt == model.nu == 6, "Check the four arm joints and two finger joints.")
    for name, target, reference in [("open", 0, .080), ("closed", .024, .032)]:
        data = move(model, [0, 0, 0, 0, target, target])
        gap, center = gap_and_center(model, data)
        print(f"{name}: gap={gap * 1000:.1f} mm, center={round(center * 1000, 1) + 0.0:.1f} mm")
        pictures.save(name, data)
        if not same([gap, center], [reference, 0], 1e-5):
            raise ExerciseError("Check the initial position and axis sign of R.",
                                expected=name == "closed" and same([gap, center], [.080, -.024], 1e-5))
        require(same(data.qpos[4:], [target, target], 1e-5), "Both L and R must reach their targets.")


def vertices_in_link(model, data, body_name, geom_name):
    """Measure the compiled mesh in its link frame."""
    geom = model.geom(geom_name)
    mesh = model.mesh(int(geom.dataid[0]))
    start = int(mesh.vertadr[0])
    vertices = model.mesh_vert[start:start + int(mesh.vertnum[0])]
    world = vertices @ data.geom(geom_name).xmat.reshape(3, 3).T + data.geom(geom_name).xpos
    body = data.body(body_name)
    local = (world - body.xpos) @ body.xmat.reshape(3, 3)
    return local


def hole_spacing(vertices, center, scale, nominal):
    """Recover the centers of the two 32 mm through holes from the STL vertices."""
    points = ((vertices - center) / scale)[:, :2]
    centers = []
    for sign in (-1, 1):
        reference = [sign * nominal * 1000 / 2, 0]
        radii = np.linalg.norm(points - reference, axis=1)
        ring = points[np.abs(radii - 16) < .05]
        require(len(ring) >= 8, "Check the holes in the STL file.")
        # Fit the circle to find its center (a, b).
        matrix = np.column_stack([2 * ring, np.ones(len(ring))])
        params = np.linalg.lstsq(matrix, (ring ** 2).sum(axis=1), rcond=None)[0]
        centers.append(params[:2] * scale[:2])
    return np.linalg.norm(centers[1] - centers[0])


def cad(model, source, pictures):
    require(model.nmesh >= 3, "Register both meshes and attach their shells.")
    data = mj.MjData(model)
    specs = [
        ("arm", "upper_shell", "proximal", .250, [.332, .082, .039]),
        ("link2", "lower_shell", "distal", .200, [.270, .070, .042]),
    ]
    issues = []
    for name, pose in [("straight", [0, 0]), ("turned", [-.85, 1.55])]:
        data.qpos[:2] = pose
        mj.mj_forward(model, data)
        for body, shell, mesh, spacing, extents in specs:
            vertices = vertices_in_link(model, data, body, shell)
            lo, hi = vertices.min(axis=0), vertices.max(axis=0)
            center, size = (lo + hi) / 2, hi - lo
            scale = model.mesh_scale[model.mesh(mesh).id]
            measured = hole_spacing(vertices, center, scale, spacing)
            if name == "straight":
                print(f"{mesh}: length={size[0]:.3f} m, center x={center[0]:.3f} m, "
                      f"hole spacing={measured:.3f} m")
            if not (same(scale, [.001] * 3) and same(size, extents, .0005) and
                    same(measured, spacing, .0001)):
                issues.append(mesh + " scale")
            if not same(center, [spacing / 2, 0, 0], .0005):
                issues.append(shell + " pos")
            geo = model.geom(shell)
            require(geo.bodyid[0] == model.body(body).id, "Attach each shell to its own link.")
            require(geo.dataid[0] == model.mesh(mesh).id and geo.group[0] == 2,
                    "Check the mesh names and the cover class.")
        pictures.save(name, data)
    if issues:
        raise ExerciseError(", ".join(dict.fromkeys(issues)) + " need attention",
                            expected=set(issues) == {"proximal scale", "lower_shell pos"})
    print("rotated: both shells aligned")


def touching(model, data):
    pairs = set()
    for c in data.contact:
        names = [model.geom(i).name for i in c.geom]
        if "payload" in names:
            names.remove("payload")
            pairs.add(names[0])
    return pairs


def contact(model, source, pictures):
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    before = mj.MjModel.from_xml_path(str(source.parents[1] / "cad/solution.xml"))
    original, actual = before.body("wrist").mass[0], model.body("wrist").mass[0]
    print(f"wrist mass: {original:.4f} -> {actual:.4f} kg")
    opened = touching(model, data)
    print("open: payload touches", ", ".join(sorted(opened)) or "none")
    pictures.save("visual", data)
    pictures.save("collision", data, collision=True)
    if opened:
        raise ExerciseError("Check contype, conaffinity and density on guard_shell.",
                            expected=opened == {"guard_shell"} and actual > original)
    require(same(actual, original), "Set the shell density to zero.")
    guard = model.geom("guard_shell")
    require(guard.contype[0] == guard.conaffinity[0] == 0,
            "Exclude guard_shell from contacts.")

    # Test one millimeter at a time. This checks geometry only.
    for mm in range(1, 25):
        for joint in ("L", "R"):
            data.joint(joint).qpos[0] = mm / 1000
        mj.mj_forward(model, data)
        pads = touching(model, data)
        if pads:
            print(f"first contact at {mm} mm per finger: payload touches " + ", ".join(sorted(pads)))
            pictures.save("closed", data, collision=True)
            require(pads == {"padL", "padR"} and mm in (20, 21), "Check both pad positions and sizes.")
            return
    raise ExerciseError("Check the boxes and contact settings for padL and padR.")


def import_model(source, keep):
    text = source.read_text(encoding="utf-8")
    if keep:
        robot = ET.fromstring(text)
        extension = ET.fromstring('<mujoco><compiler discardvisual="false"/></mujoco>')
        robot.insert(0, extension)
        text = ET.tostring(robot, encoding="unicode")
    return mj.MjModel.from_xml_string(text)


def urdf(model, source, pictures):
    for mode, count in [("default", 1), ("keep", 2)]:
        converted = import_model(source.with_name("one-link.urdf"), mode == "keep")
        mj.mj_saveLastXML(str(pictures.output / (mode + ".xml")), converted)
        print(f"{mode}: njnt={converted.njnt}, ngeom={converted.ngeom}, nu={converted.nu}")
        require((converted.njnt, converted.ngeom, converted.nu) == (1, count, 0),
                "Check one-link.urdf and discardvisual.")
    print(f"edited: njnt={model.njnt}, ngeom={model.ngeom}, nu={model.nu}")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    pictures.save("start", data)
    require(model.nu == 1, "Add a position actuator inside actuator in first.xml.")
    require(model.njnt == 1 and model.ngeom == 2 and
            model.actuator_trnid[0, 0] == model.joint("shoulder").id,
            "Keep both geometries and connect the actuator to shoulder.")
    data.ctrl[0] = .60
    mj.mj_step(model, data, nstep=round(1.0 / model.opt.timestep))
    mj.mj_forward(model, data)
    print(f"target=0.60 rad, actual={data.qpos[0]:.4f} rad, time={data.time:.3f} s")
    pictures.save("moved", data)
    require(abs(data.qpos[0] - .60) <= .01, "Check kp and kv.")


LESSONS = {"links": links, "wrist": wrist, "gripper": gripper,
           "cad": cad, "contact": contact, "urdf": urdf}
