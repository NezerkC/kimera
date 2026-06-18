import flet as ft
from ui.theme import Theme as C
import psutil
import time
import asyncio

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

        self.uptime_lbl = ft.Text("UP  --:--", color=C.GREEN, weight=ft.FontWeight.BOLD)
        self.proc_lbl = ft.Text("PROC  --", color=C.TEXT_MED, size=11)

        self._last_net_io = psutil.net_io_counters()
        self._last_net_time = time.time()
        
        self.content = ft.Column([
            ft.Text("◈ SYS MONITOR", weight=ft.FontWeight.BOLD, color=C.PRI),
            ft.Divider(color=C.BORDER),
            ft.Column([self.cpu_lbl, self.cpu_bar], spacing=0),
            ft.Column([self.mem_lbl, self.mem_bar], spacing=0),
            ft.Column([self.net_lbl, self.net_bar], spacing=0),
            ft.Container(height=10),
            ft.Container(
                bgcolor=C.PANEL2,
                border_radius=8,
                padding=10,
                content=ft.Column([self.uptime_lbl, self.proc_lbl], spacing=2)
            )
        ])

    def did_mount(self):
        self.page.run_task(self.update_loop)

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

            # UPTIME / PROC
            try:
                boot_t = psutil.boot_time()
                elapsed = time.time() - boot_t
                h = int(elapsed // 3600)
                m = int((elapsed % 3600) // 60)
                self.uptime_lbl.value = f"UP  {h:02d}:{m:02d}"
                self.proc_lbl.value = f"PROC  {len(psutil.pids())}"
            except Exception:
                pass

            try:
                self.update()
            except Exception:
                break
            await asyncio.sleep(2)
