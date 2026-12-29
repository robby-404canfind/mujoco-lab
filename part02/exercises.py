"""수업에서 사용할 동작과 검사 기준입니다. 모델은 각 강의 하위 폴더에 있습니다."""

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
    # 작은 반올림 오차가 -0.0000으로 표시되지 않게 합니다.
    return "(" + ", ".join(f"{v + 0.0:.4f}" if abs(v) >= 0.00005 else "0.0000"
                          for v in numbers) + ")"


def links(model, source, pictures):
    data = mj.MjData(model)
    if model.njnt < 2:
        mj.mj_forward(model, data)
        pictures.save("start", data)
        raise ExerciseError("arm 안에 link2와 elbow를 추가한 뒤 tcp를 붙이세요.")

    require(model.njnt == 2 and model.nsite == 1, "어깨와 팔꿈치 두 관절, tcp 한 개가 필요합니다.")
    require(model.body("link2").parentid[0] == model.body("arm").id,
            "link2의 부모는 arm입니다. </body> 위치를 확인하세요.")
    require(model.site("tcp").bodyid[0] == model.body("link2").id, "tcp는 link2 안에 둡니다.")
    require(np.all(model.jnt_type == mj.mjtJoint.mjJNT_HINGE) and
            same(model.jnt_axis, [[0, 0, 1], [0, 0, 1]]), "두 회전축 모두 +z를 향합니다.")

    # 제어기를 시험하기 전, 관절 각도를 지정해 연결 구조만 확인합니다.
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
            require(same(distance, .45), "수평 거리 0.250 + 0.200 m를 확인하세요.")
        require(same(e, expected_e) and same(t, expected_t),
                "link2와 tcp의 pos를 각각의 부모 좌표계에서 확인하세요.")


def move(model, goals):
    """같은 초기 상태에서 0.6초간 목표를 보간한 뒤 0.6초 더 계산합니다."""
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
    require(model.njnt == model.nu == 4, "z와 w를 만들고 구동기 두 줄의 주석을 푸세요.")
    require(model.joint("z").type[0] == mj.mjtJoint.mjJNT_SLIDE and
            model.joint("w").type[0] == mj.mjtJoint.mjJNT_HINGE and
            same(model.joint("z").axis, [0, 0, 1]) and same(model.joint("w").axis, [0, 0, 1]),
            "z는 수직 slide, w는 수직축 주위의 hinge입니다.")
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
                "targets.py에서 손목 목표가 어깨와 팔꿈치 각도 합의 반대인지 확인하세요.")
        require(same(q - p, [0, 0, -.080], 1e-5), "높이만 80 mm 내려가는지 확인하세요.")


def gap_and_center(model, data):
    """패드의 중심 간 거리에서 두 패드의 반두께를 뺍니다."""
    left = data.geom("padL").xpos[1]
    right = data.geom("padR").xpos[1]
    gap = left - right - model.geom("padL").size[1] - model.geom("padR").size[1]
    return gap, (left + right) / 2


def gripper(model, source, pictures):
    if model.nu < 6:
        data = mj.MjData(model)
        mj.mj_forward(model, data)
        pictures.save("start", data)
        raise ExerciseError("오른쪽 손가락과 R 구동기를 추가하세요.")
    require(model.njnt == model.nu == 6, "팔 4축과 손가락 2축의 연결을 확인하세요.")
    for name, target, reference in [("open", 0, .080), ("closed", .024, .032)]:
        data = move(model, [0, 0, 0, 0, target, target])
        gap, center = gap_and_center(model, data)
        print(f"{name}: gap={gap * 1000:.1f} mm, center={round(center * 1000, 1) + 0.0:.1f} mm")
        pictures.save(name, data)
        if not same([gap, center], [reference, 0], 1e-5):
            raise ExerciseError("R의 시작 위치와 axis 부호를 확인하세요.",
                                expected=name == "closed" and same([gap, center], [.080, -.024], 1e-5))
        require(same(data.qpos[4:], [target, target], 1e-5), "L과 R이 모두 목표까지 움직여야 합니다.")


def vertices_in_link(model, data, body_name, geom_name):
    """컴파일러가 재정렬한 메시 정점을 링크 좌표계로 되돌려 치수를 잽니다."""
    geom = model.geom(geom_name)
    mesh = model.mesh(int(geom.dataid[0]))
    start = int(mesh.vertadr[0])
    vertices = model.mesh_vert[start:start + int(mesh.vertnum[0])]
    world = vertices @ data.geom(geom_name).xmat.reshape(3, 3).T + data.geom(geom_name).xpos
    body = data.body(body_name)
    local = (world - body.xpos) @ body.xmat.reshape(3, 3)
    return local


def hole_spacing(vertices, center, scale, nominal):
    """도면상 지름 32 mm인 두 관통 구멍의 중심을 STL 정점에서 찾습니다."""
    points = ((vertices - center) / scale)[:, :2]
    centers = []
    for sign in (-1, 1):
        reference = [sign * nominal * 1000 / 2, 0]
        radii = np.linalg.norm(points - reference, axis=1)
        ring = points[np.abs(radii - 16) < .05]
        require(len(ring) >= 8, "링크의 관통 구멍을 찾지 못했습니다. STL을 확인하세요.")
        # (x-a)² + (y-b)² = r²을 풀어 중심 (a, b)를 구합니다.
        matrix = np.column_stack([2 * ring, np.ones(len(ring))])
        params = np.linalg.lstsq(matrix, (ring ** 2).sum(axis=1), rcond=None)[0]
        centers.append(params[:2] * scale[:2])
    return np.linalg.norm(centers[1] - centers[0])


def cad(model, source, pictures):
    require(model.nmesh >= 3, "두 링크의 STL을 등록하고 외장 geom을 추가하세요.")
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
            require(geo.bodyid[0] == model.body(body).id, "외장을 해당 링크에 넣으세요.")
            require(geo.dataid[0] == model.mesh(mesh).id and geo.group[0] == 2,
                    "mesh 이름과 외장용 class를 확인하세요.")
        pictures.save(name, data)
    if issues:
        raise ExerciseError(", ".join(dict.fromkeys(issues)) + " 확인",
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
        raise ExerciseError("guard_shell의 contype, conaffinity, density를 확인하세요.",
                            expected=opened == {"guard_shell"} and actual > original)
    require(same(actual, original), "외장의 density를 0으로 설정하세요.")
    guard = model.geom("guard_shell")
    require(guard.contype[0] == guard.conaffinity[0] == 0,
            "guard_shell은 접촉 검사에서 제외해야 합니다.")

    # 닫는 동안 위치를 1 mm씩 지정합니다. 중력, 접촉력, 파지 성공을 다루는 시험은 아닙니다.
    for mm in range(1, 25):
        for joint in ("L", "R"):
            data.joint(joint).qpos[0] = mm / 1000
        mj.mj_forward(model, data)
        pads = touching(model, data)
        if pads:
            print(f"first contact at {mm} mm per finger: payload touches " + ", ".join(sorted(pads)))
            pictures.save("closed", data, collision=True)
            require(pads == {"padL", "padR"} and mm in (20, 21), "두 패드의 위치와 크기를 확인하세요.")
            return
    raise ExerciseError("padL, padR의 box와 접촉 설정을 확인하세요.")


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
                "one-link.urdf와 discardvisual 설정을 확인하세요.")
    print(f"edited: njnt={model.njnt}, ngeom={model.ngeom}, nu={model.nu}")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    pictures.save("start", data)
    require(model.nu == 1, "first.xml의 actuator 안에 position 구동기를 추가하세요.")
    require(model.njnt == 1 and model.ngeom == 2 and
            model.actuator_trnid[0, 0] == model.joint("shoulder").id,
            "외장과 충돌 형상을 유지하고 구동기를 shoulder에 연결하세요.")
    data.ctrl[0] = .60
    mj.mj_step(model, data, nstep=round(1.0 / model.opt.timestep))
    mj.mj_forward(model, data)
    print(f"target=0.60 rad, actual={data.qpos[0]:.4f} rad, time={data.time:.3f} s")
    pictures.save("moved", data)
    require(abs(data.qpos[0] - .60) <= .01, "구동기의 kp, kv를 확인하세요.")


LESSONS = {"links": links, "wrist": wrist, "gripper": gripper,
           "cad": cad, "contact": contact, "urdf": urdf}
