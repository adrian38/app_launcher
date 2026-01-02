import sys
from PySide6.QtWidgets import QApplication
from ui import LauncherUI

app = QApplication(sys.argv)
window = LauncherUI()
window.showMinimized()
sys.exit(app.exec())
