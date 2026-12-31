"""Save each MuJoCo view as a PNG."""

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
            # Hide the fixed support behind the fingers.
            mask = (self.model.geom_bodyid == 0) & (original == 2)
            self.model.geom_group[mask] = 4
        if collision:
            # Draw the hull if a decorative shell participates in collisions.
            guard = self.model.geom("guard_shell")
            if guard.contype[0] or guard.conaffinity[0]:
                guard.group[0] = 3
            flags.flags[mj.mjtVisFlag.mjVIS_CONVEXHULL] = True
        if self.exercise == "cad" and self.model.nmesh > 1:
            # Hide the oversized first shell so the second origin is visible.
            if self.model.mesh_scale[self.model.mesh("proximal").id, 0] > .01:
                self.model.geom("upper_shell").group[0] = 4
        try:
            self.renderer.update_scene(data, camera=self.camera(name, data), scene_option=flags)
        finally:
            self.model.geom_group[:] = original

        if self.exercise == "wrist":
            # Draw a reference part with its long side parallel to the table y axis.
            x, y, _ = data.site("tcp").xpos
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.046, .065, .006], [x, y, .006], [.10, .17, .23])
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.023, .033, .013], [x, y, .025], [1, .32, .02])
            self.marker(mj.mjtGeom.mjGEOM_BOX, [.003, .059, .001], [x+.039, y, .013], [1, .56, .09])
        elif self.exercise == "urdf":
            # Both markers and the backdrop are outside the imported model.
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
        """Draw the reference shapes without changing the physics model."""
        scene = self.renderer.scene
        geom = scene.geoms[scene.ngeom]
        mj.mjv_initGeom(geom, shape, np.asarray(size, dtype=float),
                        np.asarray(position, dtype=float), np.eye(3).ravel(),
                        np.asarray([*color, 1.0], dtype=np.float32))
        scene.ngeom += 1
