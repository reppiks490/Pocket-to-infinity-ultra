import importlib.metadata as md, mujoco, numpy as np
xml="<mujoco><worldbody><body><joint type=\"hinge\"/><geom type=\"capsule\" size=\"0.05 0.5\" pos=\"0 0 -0.5\"/></body></worldbody></mujoco>"
model=mujoco.MjModel.from_xml_string(xml); data=mujoco.MjData(model)
data.qpos[0]=0.5
for _ in range(50): mujoco.mj_step(model,data)
assert np.all(np.isfinite(data.qpos)), data.qpos
print("PASS mujoco", md.version("mujoco"), "qpos after 50 steps", [round(float(v),5) for v in data.qpos])
print("QUALIFICATION: full offline physics stepping on synthetic pendulum XML; no rendering")
