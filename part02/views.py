"""MuJoCo가 계산한 각 장면을 PNG로 저장하는 제공 코드입니다."""

import os
from tempfile import NamedTemporaryFile

import mujoco as mj
import numpy as np
from PIL import Image


class Pictures:
    def __init__(self, model, output, prefix, enabled):
        self.model = model
        self.output = output
        self.prefix = prefix
        self.exercise = prefix.split("-")[0]
        self.enabled = enabled
        self.renderer = None

    def __enter__(self):
        if self.enabled:
            self.model.vis.global_.offwidth = 1200
            self.model.vis.global_.offheight = 800
            if self.exercise == "urdf":
                self.model.vis.headlight.ambient[:] = [.40, .44, .48]
                self.model.vis.headlight.diffuse[:] = [.72, .73, .72]
            self.renderer = mj.Renderer(self.model, height=800, width=1200)
        return self

    def __exit__(self, *exc):
        if self.renderer is not None:
            self.renderer.close()

    def camera(self, name, data):
        cam = mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        if self.exercise == "links":
            center = (-.260, .225, .29) if name == "shoulder" else (-.08, .065, .29)
            azimuth, elevation, distance = 90, -80, 1.02
        elif self.exercise == "wrist":
            center = data.site("tcp").xpos.copy()
            center[2] = .16
            azimuth, elevation, distance = 123, -35, .56
        elif self.exercise == "gripper":
            center = (.190, 0, .135)
            azimuth, elevation, distance = 180, -9, .245
        elif self.exercise == "contact":
            center = (.190, 0, .136)
            azimuth, elevation, distance = 166, -8, .275
        elif self.exercise == "cad":
            center = (-.053, -.035, .227)
            azimuth, elevation, distance = 121, -32, .945
        else:
            center = (.120, .028, .24)
            azimuth, elevation, distance = 90, -50, .32
        cam.lookat[:] = center
        cam.azimuth, cam.elevation, cam.distance = azimuth, elevation, distance
        return cam

    def save(self, name, data, collision=False):
        if not self.enabled:
            return
        flags = mj.MjvOption()
        flags.geomgroup[3] = int(collision)
        flags.geomgroup[2] = int(not collision)
        flags.sitegroup[:] = int(self.exercise == "links")
        original = self.model.geom_group.copy()
        if self.exercise in ("gripper", "contact"):
            # 손가락 뒤로 멀리 보이는 고정 받침대만 숨깁니다.
            mask = (self.model.geom_bodyid == 0) & (original == 2)
            self.model.geom_group[mask] = 4
        if collision:
            # 잘못 연결된 외장도 실제로 충돌하면 굵은 볼록 형상으로 보입니다.
            guard = self.model.geom("guard_shell")
            if guard.contype[0] or guard.conaffinity[0]:
                guard.group[0] = 3
            flags.flags[mj.mjtVisFlag.mjVIS_CONVEXHULL] = True
        if self.exercise == "cad" and self.model.nmesh > 1:
            # mm를 그대로 읽은 외장은 화면보다 훨씬 큽니다. 둘째 링크의 원점만 비교합니다.
            if self.model.mesh_scale[self.model.mesh("proximal").id, 0] > .01:
                self.model.geom("upper_shell").group[0] = 4
        try:
            self.renderer.update_scene(data, camera=self.camera(name, data), scene_option=flags)
        finally:
            self.model.geom_group[:] = original

        if self.exercise == "wrist":
            # 기준 부품은 화면에만 표시합니다. 긴 변은 작업대의 y축과 평행합니다.
            x, y, _ = data.site("tcp").xpos
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.046, .065, .006], [x, y, .006], [.10, .17, .23])
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.023, .033, .013], [x, y, .025], [1, .32, .02])
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.003, .059, .001], [x+.039, y, .013], [1, .56, .09])
        elif self.exercise == "urdf":
            # 두 참조점과 배경은 변환된 모델의 ngeom에 포함되지 않습니다.
            self.marker(mj.mjtGeom.mjGEOM_BOX, [2, 2, .01], [0, 0, -.01], [.145, .215, .285])
            self.marker(mj.mjtGeom.mjGEOM_CYLINDER, [.035, .109, 0], [0, 0, .109], [.50, .60, .70])
            tip = data.body("arm").xpos + .25 * data.body("arm").xmat.reshape(3, 3)[:, 0]
            self.marker(mj.mjtGeom.mjGEOM_SPHERE, [.026, 0, 0], tip, [1, .32, .02])
        image = Image.fromarray(self.renderer.render())
        path = self.output / f"{self.prefix}-{name}.png"
        with NamedTemporaryFile(dir=self.output, delete=False) as tmp:
            try:
                image.save(tmp, format="PNG")
                tmp.close()
                os.replace(tmp.name, path)
            except BaseException:
                os.unlink(tmp.name)
                raise
        print(f"saved {path}")


    def marker(self, shape, size, position, color):
        """참조 도형을 물리 모델에 추가하지 않고 화면에 그립니다."""
        scene = self.renderer.scene
        geom = scene.geoms[scene.ngeom]
        mj.mjv_initGeom(geom, shape, np.asarray(size, dtype=float),
                        np.asarray(position, dtype=float), np.eye(3).ravel(),
                        np.asarray([*color, 1.0], dtype=np.float32))
        scene.ngeom += 1
