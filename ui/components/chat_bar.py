import os
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QEvent
from PyQt6.QtGui import QFont, QAction, QIcon, QTextCursor, QKeySequence
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QComboBox, QMenu, QFrame, QLabel, QSizePolicy, QFileDialog, QSpacerItem
)
from ui.theme import Theme as C
from ui.config_toolbar import _COMBO_STYLE
from ui.components.lucide_icons import get_lucide_icon

class AutoExpandingTextEdit(QTextEdit):
    returnPressed = pyqtSignal()
    commandTriggered = pyqtSignal(str) # Emits the command character (@, /, !, #)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(QFont("Segoe UI", 11))
        self.setPlaceholderText("Use @ / ! # for helpers... (Shift+Enter for new line)")
        self.setStyleSheet(f"""
            QTextEdit {{
                background: transparent; 
                color: {C.WHITE};
                border: none;
                padding: 4px;
            }}
            QScrollBar:vertical {{ width: 0px; }}
        """)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.textChanged.connect(self._adjust_height)
        self.textChanged.connect(self._check_commands)
        self._min_height = 40
        self._max_height = 200
        self.setFixedHeight(self._min_height)
        self._last_text = ""

    def _adjust_height(self):
        doc_height = int(self.document().size().height())
        margins = self.contentsMargins()
        new_height = doc_height + margins.top() + margins.bottom() + 10
        if new_height < self._min_height:
            new_height = self._min_height
        if new_height > self._max_height:
            new_height = self._max_height
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        else:
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            
        self.setFixedHeight(new_height)

    def _check_commands(self):
        text = self.toPlainText()
        # Trigger if the user just typed one of the command characters as the last char
        # and it's either at the start of the line or after a space.
        if text and len(text) > len(self._last_text):
            last_char = text[-1]
            if last_char in ['@', '/', '!', '#']:
                if len(text) == 1 or text[-2] in [' ', '\\n']:
                    self.commandTriggered.emit(last_char)
        self._last_text = text

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.returnPressed.emit()
        else:
            super().keyPressEvent(event)

class ChatBarWidget(QWidget):
    send_requested = pyqtSignal(str)
    file_selected = pyqtSignal(str)
    folder_selected = pyqtSignal(str)
    tool_command_requested = pyqtSignal(str)
    provider_changed = pyqtSignal(str)
    permissions_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Command Bar Card (The unified container)
        self.card = QFrame()
        self.card.setObjectName("CommandBar")
        self.card.setStyleSheet(f"""
            #CommandBar {{
                background-color: {C.CMD_BAR_BG};
                border: 1px solid {C.BORDER_A};
                border-radius: 16px;
            }}
        """)
        
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(8)
        
        # Top: Text Input
        self.text_input = AutoExpandingTextEdit()
        self.text_input.returnPressed.connect(self._on_send)
        self.text_input.commandTriggered.connect(self._on_command_triggered)
        card_layout.addWidget(self.text_input)
        
        # Bottom: Action Row
        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(6)
        
        # LEFT SIDE
        flat_btn_style = f"""
            QPushButton {{ background: transparent; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background: {C.PANEL2}; }}
        """
        
        # 1. Attachment (Clip)
        self.attach_btn = QPushButton()
        self.attach_btn.setIcon(get_lucide_icon("paperclip", C.TEXT_DIM))
        self.attach_btn.setFixedSize(32, 32)
        self.attach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.attach_btn.setStyleSheet(flat_btn_style)
        
        self._attach_menu = QMenu(self)
        self._attach_menu.setStyleSheet(f"QMenu {{ background-color: {C.DARK}; color: {C.TEXT}; border: 1px solid {C.BORDER_B}; padding: 4px; }} QMenu::item:selected {{ background-color: {C.PRI_GHO}; }}")
        
        act_file = QAction("📄 Subir Archivo...", self)
        act_file.triggered.connect(self._select_file)
        self._attach_menu.addAction(act_file)
        act_folder = QAction("📁 Subir Carpeta...", self)
        act_folder.triggered.connect(self._select_folder)
        self._attach_menu.addAction(act_folder)
        self.attach_btn.setMenu(self._attach_menu)
        action_row.addWidget(self.attach_btn)
        
        # 2. Expand (Focus Mode)
        self.expand_btn = QPushButton()
        self.expand_btn.setIcon(get_lucide_icon("maximize", C.TEXT_DIM))
        self.expand_btn.setFixedSize(32, 32)
        self.expand_btn.setToolTip("Focus mode: Ctrl+Shift+E")
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.setStyleSheet(flat_btn_style)
        action_row.addWidget(self.expand_btn)
        
        # 3. Shield (Permissions)
        self.shield_btn = QPushButton()
        self.shield_btn.setIcon(get_lucide_icon("shield-alert", C.ACC)) # Default Safe/Alert
        self.shield_btn.setFixedSize(32, 32)
        self.shield_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shield_btn.setStyleSheet(flat_btn_style)
        
        self._perms_menu = QMenu(self)
        self._perms_menu.setStyleSheet(self._attach_menu.styleSheet())
        
        # Permission levels
        self.perm_level = "safe" # safe, medium, yolo
        
        act_safe = QAction(get_lucide_icon("shield-alert", C.ACC), "Safe (Pregunta todo)", self)
        act_safe.triggered.connect(lambda: self._set_perm_level("safe"))
        self._perms_menu.addAction(act_safe)
        
        act_med = QAction(get_lucide_icon("shield", C.PRI), "Medium (Implementaciones)", self)
        act_med.triggered.connect(lambda: self._set_perm_level("medium"))
        self._perms_menu.addAction(act_med)
        
        act_yolo = QAction(get_lucide_icon("shield-check", C.GREEN), "YOLO (Sin permisos)", self)
        act_yolo.triggered.connect(lambda: self._set_perm_level("yolo"))
        self._perms_menu.addAction(act_yolo)
        
        self.shield_btn.setMenu(self._perms_menu)
        action_row.addWidget(self.shield_btn)
        
        # MIDDLE (Spacer)
        action_row.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        
        # RIGHT SIDE
        combo_flat_style = f"""
            QComboBox {{
                background: {C.PANEL}; color: {C.TEXT}; border: 1px solid {C.BORDER};
                border-radius: 8px; padding: 2px 10px;
            }}
            QComboBox:hover {{ border: 1px solid {C.PRI_DIM}; }}
            QComboBox::drop-down {{ border: none; width: 0px; }}
        """
        
        # Model Selector (with Network icon)
        self.model_combo = QComboBox()
        self.model_combo.setFont(QFont("Segoe UI", 9))
        self.model_combo.setFixedHeight(28)
        self.model_combo.setStyleSheet(combo_flat_style)
        # Assuming the main window populates this
        action_row.addWidget(self.model_combo)
        
        # Thinking Level Combo
        self.thinking_combo = QComboBox()
        self.thinking_combo.setFont(QFont("Segoe UI", 9))
        self.thinking_combo.setFixedHeight(28)
        self.thinking_combo.setStyleSheet(combo_flat_style)
        self.thinking_combo.addItems(["Low Thinking", "Standard", "Deep Think", "Architect"])
        action_row.addWidget(self.thinking_combo)
        
        # Agent Selector (with User icon style)
        self.agent_combo = QComboBox()
        self.agent_combo.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.agent_combo.setFixedHeight(28)
        self.agent_combo.setStyleSheet(f"""
            QComboBox {{ background: transparent; color: {C.ACC}; border: none; padding: 2px 5px; }}
            QComboBox:hover {{ background: {C.PANEL2}; border-radius: 6px; }}
            QComboBox::drop-down {{ border: none; width: 0px; }}
        """)
        self.agent_combo.addItems(["Gentle-orchestrator", "Plan Executor", "Code Reviewer"])
        action_row.addWidget(self.agent_combo)
        
        # Send Button (Play arrow)
        self.send_btn = QPushButton()
        self.send_btn.setIcon(get_lucide_icon("send", C.PRI))
        self.send_btn.setFixedSize(32, 32)
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.setStyleSheet(f"""
            QPushButton {{ background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
            QPushButton:hover {{ background: {C.PRI_GHO}; border-color: {C.PRI}; }}
        """)
        self.send_btn.clicked.connect(self._on_send)
        action_row.addWidget(self.send_btn)
        
        card_layout.addLayout(action_row)
        main_layout.addWidget(self.card)
        
        # Provider Selector
        self.provider_combo = QComboBox()
        self.provider_combo.setFont(QFont("Segoe UI", 9))
        self.provider_combo.setFixedHeight(28)
        self.provider_combo.setStyleSheet(combo_flat_style)
        self.provider_combo.addItems(["gemini", "ollama", "openrouter", "lmstudio"])
        self.provider_combo.currentTextChanged.connect(self.provider_changed.emit)
        action_row.insertWidget(action_row.indexOf(self.model_combo), self.provider_combo)


    def _set_perm_level(self, level: str):
        self.perm_level = level
        if level == "safe":
            self.shield_btn.setIcon(get_lucide_icon("shield-alert", C.ACC))
            self.shield_btn.setToolTip("Safe Mode: Requiere validación humana para todo")
        elif level == "medium":
            self.shield_btn.setIcon(get_lucide_icon("shield", C.PRI))
            self.shield_btn.setToolTip("Medium Mode: Pregunta al implementar")
        elif level == "yolo":
            self.shield_btn.setIcon(get_lucide_icon("shield-check", C.GREEN))
            self.shield_btn.setToolTip("YOLO Mode: Autonomía total")

    def _on_command_triggered(self, cmd: str):
        # We can implement a popover here later. For now, just a visual cue or simple action.
        print(f"Command triggered: {cmd}")

    def _select_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar archivo a enviar")
        if path:
            self.file_selected.emit(path)
            
    def _select_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta a enviar")
        if path:
            self.folder_selected.emit(path)

    def _on_send(self):
        text = self.text_input.toPlainText().strip()
        if text:
            self.send_requested.emit(text)
            self.text_input.clear()
            self.text_input._adjust_height()
