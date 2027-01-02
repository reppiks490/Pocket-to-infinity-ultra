# CPU jit+grad on synthetic array, offline.
import os
os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import importlib.metadata as md
import jax, jax.numpy as jnp
x = jnp.array([1.0, 2.0, 3.0])
f = jax.jit(lambda v: jnp.sum(v ** 2))
val = float(f(x))
grad = jax.grad(lambda v: jnp.sum(v ** 2))(x)
grad_list = [float(g) for g in grad]
assert abs(val - 14.0) < 1e-5, val
assert grad_list == [2.0, 4.0, 6.0], grad_list
print("PASS jax", md.version("jax"), "devices", jax.devices(), "jit sum(x^2)=", val, "grad=", grad_list)
print("QUALIFICATION: full offline CPU jit+grad execution on synthetic array")
