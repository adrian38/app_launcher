import sys
import ctypes
from PySide6.QtWidgets import QApplication
from ui import LauncherUI

ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
    "adrian.app_launcher"
)

app = QApplication(sys.argv)

# 🔴 CLAVE ABSOLUTA PARA APPS DE TRAY
app.setQuitOnLastWindowClosed(False)

window = LauncherUI()
sys.exit(app.exec())
