import flet as ft
from ui.theme import Theme as C
import psutil
import time
import asyncio
import platform
import subprocess

_OS = platform.system()

class SysMonitor(ft.Container):
    def __init__(self):
        super().__init__()
        self.width = 160
        self.bgcolor = C.DARK
        self.border = ft.Border(right=ft.BorderSide(1, C.BORDER))
        self.padding = 10
        
        self.cpu_bar = ft.ProgressBar(value=0, color=C.PRI, bgcolor=C.BAR_BG)
        self.cpu_lbl = ft.Text("CPU  0%", size=11, color=C.TEXT_MED)
        
        self.mem_bar = ft.ProgressBar(value=0, color=C.ACC2, bgcolor=C.BAR_BG)
        self.mem_lbl = ft.Text("MEM  0%", size=11, color=C.TEXT_MED)
        
        self.net_bar = ft.ProgressBar(value=0, color=C.GREEN, bgcolor=C.BAR_BG)
        self.net_lbl = ft.Text("NET  0KB/s", size=11, color=C.TEXT_MED)

        self.gpu_bar = ft.ProgressBar(value=0, color=C.ACC, bgcolor=C.BAR_BG)
        self.gpu_lbl = ft.Text("GPU  0%", size=11, color=C.TEXT_MED)

        self.uptime_lbl = ft.Text("UP  --:--", color=C.GREEN, weight=ft.FontWeight.BOLD)
        self.proc_lbl = ft.Text("PROC  --", color=C.TEXT_MED, size=11)
        self.temp_lbl = ft.Text("TEMP  --°C", color=C.TEXT_MED, size=11)

        self._last_net_io = psutil.net_io_counters()
        self._last_net_time = time.time()
        
        self.content = ft.Column([
            ft.Text("◈ SYS MONITOR", weight=ft.FontWeight.BOLD, color=C.PRI),
            ft.Divider(color=C.BORDER),
            ft.Column([self.cpu_lbl, self.cpu_bar], spacing=0),
            ft.Column([self.mem_lbl, self.mem_bar], spacing=0),
            ft.Column([self.net_lbl, self.net_bar], spacing=0),
            ft.Column([self.gpu_lbl, self.gpu_bar], spacing=0),
            ft.Container(height=10),
            ft.Container(
                bgcolor=C.PANEL2,
                border_radius=8,
                padding=10,
                content=ft.Column([self.uptime_lbl, self.proc_lbl, self.temp_lbl], spacing=2)
            )
        ])

    def did_mount(self):
        self.page.run_task(self.update_loop)

    def _get_gpu(self) -> float:
        # NVIDIA
        try:
            r = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=2
            )
            if r.returncode == 0:
                vals = [float(v.strip()) for v in r.stdout.strip().split("\n") if v.strip()]
                if vals:
                    return sum(vals) / len(vals)
        except Exception:
            pass

        # AMD (Linux)
        if _OS == "Linux":
            try:
                r = subprocess.run(
                    ["rocm-smi", "--showuse", "--csv"],
                    capture_output=True, text=True, timeout=2
                )
                if r.returncode == 0:
                    for line in r.stdout.strip().split("\n"):
                        parts = line.split(",")
                        if len(parts) >= 2:
                            try:
                                return float(parts[1].strip().replace("%", ""))
                            except ValueError:
                                pass
            except Exception:
                pass

            # Intel GPU (Linux)
            try:
                r = subprocess.run(
                    ["intel_gpu_top", "-J", "-s", "500"],
                    capture_output=True, text=True, timeout=1
                )
                if r.returncode == 0 and "Render/3D" in r.stdout:
                    import re
                    m = re.search(r'"busy":\s*([\d.]+)', r.stdout)
                    if m:
                        return float(m.group(1))
            except Exception:
                pass

        # macOS — powermetrics (GPU Engine)
        if _OS == "Darwin":
            try:
                r = subprocess.run(
                    ["sudo", "-n", "powermetrics", "-n", "1", "-i", "500",
                     "--samplers", "gpu_power"],
                    capture_output=True, text=True, timeout=2
                )
                if r.returncode == 0 and "GPU" in r.stdout:
                    import re
                    m = re.search(r'GPU\s+Active:\s+([\d.]+)%', r.stdout)
                    if m:
                        return float(m.group(1))
            except Exception:
                pass

        return -1.0

    def _get_temp(self) -> float:
        try:
            temps = psutil.sensors_temperatures()
            candidates = ["coretemp", "k10temp", "cpu_thermal", "acpitz",
                          "cpu-thermal", "zenpower", "it8688"]
            for name in candidates:
                if name in temps:
                    entries = temps[name]
                    if entries:
                        return entries[0].current
            for entries in temps.values():
                if entries:
                    return entries[0].current
        except Exception:
            pass
        if _OS == "Darwin":
            try:
                r = subprocess.run(
                    ["osx-cpu-temp"], capture_output=True, text=True, timeout=1
                )
                if r.returncode == 0 and r.stdout.strip():
                    return float(r.stdout.strip().replace("°C", "").strip())
            except Exception:
                pass
        return -1.0

    async def update_loop(self):
        while True:
            # CPU
            cpu = psutil.cpu_percent(interval=None)
            self.cpu_bar.value = cpu / 100
            self.cpu_lbl.value = f"CPU  {cpu:.0f}%"

            # MEM
            mem = psutil.virtual_memory().percent
            self.mem_bar.value = mem / 100
            self.mem_lbl.value = f"MEM  {mem:.0f}%"

            # NET
            now = time.time()
            net_io = psutil.net_io_counters()
            dt = now - self._last_net_time
            if dt > 0:
                bytes_sent = net_io.bytes_sent - self._last_net_io.bytes_sent
                bytes_recv = net_io.bytes_recv - self._last_net_io.bytes_recv
                mbps = (bytes_sent + bytes_recv) / dt / 1024 / 1024
                if mbps < 1.0:
                    self.net_lbl.value = f"NET  {mbps*1024:.0f}KB/s"
                else:
                    self.net_lbl.value = f"NET  {mbps:.1f}MB/s"
                self.net_bar.value = min(1.0, mbps / 10.0)
                
            self._last_net_io = net_io
            self._last_net_time = now

            # GPU
            gpu = self._get_gpu()
            if gpu >= 0:
                self.gpu_bar.value = gpu / 100
                self.gpu_lbl.value = f"GPU  {gpu:.0f}%"
                self.gpu_bar.visible = True
                self.gpu_lbl.visible = True
            else:
                self.gpu_bar.visible = False
                self.gpu_lbl.visible = False

            # UPTIME / PROC / TEMP
            try:
                boot_t = psutil.boot_time()
                elapsed = time.time() - boot_t
                h = int(elapsed // 3600)
                m = int((elapsed % 3600) // 60)
                self.uptime_lbl.value = f"UP  {h:02d}:{m:02d}"
                self.proc_lbl.value = f"PROC  {len(psutil.pids())}"
            except Exception:
                pass

            temp = self._get_temp()
            if temp >= 0:
                self.temp_lbl.value = f"TEMP  {temp:.1f}°C"
                self.temp_lbl.visible = True
            else:
                self.temp_lbl.visible = False

            try:
                self.update()
            except Exception:
                break
            await asyncio.sleep(2)
