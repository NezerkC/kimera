import flet as ft
from ui.theme import Theme as C, border_all

class ActivityPanel(ft.Container):
    def __init__(self):
        super().__init__()
        self.bgcolor = C.PANEL2
        self.border_radius = 8
        self.padding = 10
        self.border = border_all(1, C.BORDER)
        
        self.icon = ft.Icon(ft.Icons.FLASH_ON, color=C.GREEN)
        self.text = ft.Text("AI CORE IDLE", color=C.GREEN, weight=ft.FontWeight.BOLD, size=14)
        
        self.content = ft.Row([self.icon, self.text], alignment=ft.MainAxisAlignment.CENTER)

    def set_state(self, state: str):
        state = state.upper()
        
        if state == "IDLE":
            self.text.value = "AI CORE IDLE"
            self.text.color = C.GREEN
            
            # Use static icon for IDLE
            if not isinstance(self.content.controls[0], ft.Icon):
                self.content.controls[0] = ft.Icon(ft.Icons.FLASH_ON, color=C.GREEN)
            else:
                self.content.controls[0].name = ft.Icons.FLASH_ON
                self.content.controls[0].color = C.GREEN
                
            self.border = border_all(1, C.BORDER)
            self.bgcolor = C.PANEL2
        else:
            # Active states use an animated progress ring as a "visualizer"
            if not isinstance(self.content.controls[0], ft.ProgressRing):
                self.content.controls[0] = ft.ProgressRing(width=16, height=16, stroke_width=2)
                
            if state == "ESCUCHANDO":
                self.text.value = "ESCUCHANDO..."
                self.text.color = C.PRI
                self.content.controls[0].color = C.PRI
                self.border = border_all(1, C.PRI_DIM)
                self.bgcolor = C.PRI_GHO
            elif state == "PENSANDO":
                self.text.value = "PENSANDO..."
                self.text.color = C.ACC
                self.content.controls[0].color = C.ACC
                self.border = border_all(1, C.ACC)
                self.bgcolor = "#3a2a00"
            elif state == "BUSCANDO":
                self.text.value = "BUSCANDO DATOS..."
                self.text.color = C.ACC2
                self.content.controls[0].color = C.ACC2
                self.border = border_all(1, C.ACC2)
            elif state == "ANALIZANDO":
                self.text.value = "ANALIZANDO..."
                self.text.color = ft.colors.PURPLE_300
                self.content.controls[0].color = ft.colors.PURPLE_300
                self.border = border_all(1, ft.colors.PURPLE_300)
            elif state == "RESUMIENDO":
                self.text.value = "RESUMIENDO..."
                self.text.color = ft.colors.BLUE_300
                self.content.controls[0].color = ft.colors.BLUE_300
                self.border = border_all(1, ft.colors.BLUE_300)
            elif state == "DELEGANDO":
                self.text.value = "DELEGANDO A SUB-AGENTE..."
                self.text.color = ft.colors.ORANGE_300
                self.content.controls[0].color = ft.colors.ORANGE_300
                self.border = border_all(1, ft.colors.ORANGE_300)
            else:
                self.text.value = state
            
        try:
            self.update()
        except AssertionError:
            # Can happen if called before mounting
            pass
