"""Machine resources and batched numerics for the laboratory. The game never needs this package.

Everything here is optional: with the standard library alone the profiles, the governor and a
basic monitor work, and every calculation runs in the reference implementation. NumPy adds the
vectorised kernels, CuPy adds the NVIDIA backend, psutil and NVML add detail to the monitor.
"""
