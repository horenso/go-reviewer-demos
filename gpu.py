"""GPU selection and a warm, serialized KataGo analysis process."""
import ctypes as ct
import json
import queue
import subprocess
import threading
import time


def opencl_gpus():
    """Match KataGo 1.16.5's platform order and CPU|GPU|accelerator device numbering."""
    try:
        lib = ct.CDLL("libOpenCL.so.1")
    except OSError as exc:
        raise ValueError("Install the OpenCL ICD loader and your GPU vendor's runtime.") from exc
    platforms = (ct.c_void_p * 64)()
    count = ct.c_uint()
    if lib.clGetPlatformIDs(len(platforms), platforms, ct.byref(count)) != 0:
        return []
    indices = []
    offset = 0
    for platform in platforms[:count.value]:
        devices = (ct.c_void_p * 256)()
        # OpenCL constants CL_DEVICE_TYPE_CPU, GPU and ACCELERATOR.
        status = lib.clGetDeviceIDs(ct.c_void_p(platform), ct.c_ulong(2 | 4 | 8),
                                    len(devices), devices, ct.byref(count))
        if status == -1:  # CL_DEVICE_NOT_FOUND
            continue
        if status or count.value > len(devices):
            raise ValueError("Could not enumerate OpenCL devices.")
        for index, device in enumerate(devices[:count.value]):
            kind = ct.c_ulong()
            if lib.clGetDeviceInfo(ct.c_void_p(device), 0x1000, ct.sizeof(kind), ct.byref(kind), None):
                raise ValueError("Could not determine OpenCL device type.")
            if kind.value & 4:
                indices.append(offset + index)
        offset += count.value
    return indices


def select_device(backend, requested):
    if backend == "cuda":
        return requested if requested is not None else 0
    gpus = opencl_gpus()
    if not gpus:
        raise ValueError("No OpenCL GPU found. Check the vendor driver and GPU access, or use --gpu cuda.")
    if requested is not None and requested not in gpus:
        raise ValueError(f"Choose an OpenCL GPU index from {gpus}.")
    return requested if requested is not None else gpus[0]


class Worker:
    """One reader drains stdout. The caller serializes queries with ENGINE_LOCK."""

    def __init__(self, command):
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, bufsize=1)
        self.lines = queue.Queue()
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        try:
            for line in self.process.stdout:
                self.lines.put(line)
        finally:
            self.lines.put(None)

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.thread.join()
        self.process.stdout.close()
        self.process.stdin.close()

    def run(self, query, timeout):
        if self.process.poll() is not None:
            raise OSError("KataGo exited. Restart the server.")
        deadline = time.monotonic() + timeout
        self.process.stdin.write(json.dumps(query) + "\n")
        self.process.stdin.flush()
        rows = {}
        while len(rows) < len(query["analyzeTurns"]):
            try:
                line = self.lines.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                self.close()
                raise TimeoutError("KataGo timed out. Restart the server.") from None
            if line is None:
                raise OSError("KataGo exited. Check the server log for GPU errors.")
            row = json.loads(line)
            if "error" in row:
                raise ValueError(row["error"])
            if "rootInfo" in row and not row.get("isDuringSearch"):
                rows[row["turnNumber"]] = row
        return rows
