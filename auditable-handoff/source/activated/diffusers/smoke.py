import importlib.metadata as md
from diffusers import DDIMScheduler
s=DDIMScheduler(num_train_timesteps=100)
s.set_timesteps(5)
ts=[int(t) for t in s.timesteps]
assert len(ts)==5, ts
print("PASS diffusers", md.version("diffusers"), "DDIMScheduler timesteps", ts)
print("QUALIFICATION: scheduler-config/timesteps only; no model weights downloaded or run")
