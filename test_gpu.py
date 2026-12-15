import sys
import unittest
from unittest.mock import patch

import engine_setup
import gpu
import serve


class GpuTests(unittest.TestCase):
    def test_device_selection(self):
        with patch("gpu.opencl_gpus", return_value=[1, 3]):
            self.assertEqual(gpu.select_device("opencl", None), 1)
            self.assertEqual(gpu.select_device("opencl", 3), 3)
            with self.assertRaises(ValueError):
                gpu.select_device("opencl", 0)
        with patch("gpu.opencl_gpus", return_value=[]):
            with self.assertRaisesRegex(ValueError, "No OpenCL GPU"):
                gpu.select_device("opencl", None)
        self.assertEqual(gpu.select_device("cuda", None), 0)

    def test_cache_separation(self):
        builds = engine_setup.BUILDS
        self.assertEqual(len({entry[2] for entry in builds.values()}), 3)
        self.assertIn("cuda12.8", builds["cuda"][0])
        self.assertIn("opencl", builds["opencl"][0])

    def test_managed_gpu_startup(self):
        with patch.object(sys, "argv", ["serve.py", "--gpu", "cuda", "--device", "2"]), \
             patch("serve.make_server") as server, patch("gpu.Worker") as worker, \
             patch("engine_setup.ensure_engine", return_value=["katago", "model", "cfg"]) as setup:
            serve.main()
            self.assertEqual(setup.call_args.args[1], "cuda")
            self.assertIn("cudaDeviceToUse=2", worker.call_args.args[0][-1])
            worker.return_value.run.assert_called_once()
            worker.return_value.close.assert_called_once()
            server.return_value.serve_forever.assert_called_once()

    def test_no_cpu_fallback_on_gpu_failure(self):
        with patch.object(sys, "argv", ["serve.py", "--gpu"]), patch("serve.make_server") as server, \
             patch("gpu.opencl_gpus", return_value=[]), patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                serve.main()
            server.return_value.serve_forever.assert_not_called()

    def test_process_reuse_and_out_of_order_results(self):
        program = """
import json, sys
for line in sys.stdin:
    for turn in reversed(json.loads(line)['analyzeTurns']):
        print(json.dumps(dict(turnNumber=turn,rootInfo={})),flush=True)
"""
        worker = gpu.Worker([sys.executable, "-u", "-c", program])
        self.addCleanup(worker.close)
        for turns in ([0], [1, 2], [6, 7]):
            self.assertEqual(sorted(worker.run({"analyzeTurns": turns}, 5)), turns)
