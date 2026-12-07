from __future__ import annotations
import json, shutil, sys, uuid
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QIcon, QFont
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget)

SIZE = QSize(172, 320)
FORMATS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

def data_dir():
    p = (Path.home() / "AppData/Local/NexusBandOS") if sys.platform == "win32" else (Path.home() / ".nexus-band-os")
    (p / "wallpapers").mkdir(parents=True, exist_ok=True)
    return p

class Store:
    def __init__(self):
        self.root = data_dir()
        self.images = self.root / "wallpapers"
        self.index = self.root / "library.json"
        self.items = []
        self.load()
    def load(self):
        try:
            rows = json.loads(self.index.read_text(encoding="utf-8"))
            self.items = [x for x in rows if (self.images / x["file"]).is_file()]
        except (OSError, ValueError, KeyError, TypeError):
            self.items = []
    def save(self):
        self.index.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8")
    def add(self, source):
        src = Path(source)
        if not src.is_file() or src.suffix.lower() not in FORMATS:
            return False
        name = uuid.uuid4().hex + src.suffix.lower()
        shutil.copy2(src, self.images / name)
        self.items.append({"file": name, "name": src.stem})
        self.save()
        return True
    def remove(self, i):
        item = self.items.pop(i)
        (self.images / item["file"]).unlink(missing_ok=True)
        self.save()

class Preview(QLabel):
    def __init__(self):
        super().__init__()
        self.setFixedSize(SIZE)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background:#101018;border:5px solid #493b68;border-radius:20px;color:#aaa")
        self.setText("Добавь первое фото")
    def display(self, path, mode):
        pix = QPixmap(str(path))
        if pix.isNull():
            self.setText("Ошибка изображения")
            return
        aspect = Qt.AspectRatioMode.KeepAspectRatio if mode == "Вписать" else Qt.AspectRatioMode.KeepAspectRatioByExpanding
        pix = pix.scaled(SIZE, aspect, Qt.TransformationMode.SmoothTransformation)
        if mode == "Заполнить":
            pix = pix.copy(max(0, (pix.width()-172)//2), max(0, (pix.height()-320)//2), min(172,pix.width()), min(320,pix.height()))
        self.setPixmap(pix)

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = Store()
        self.setWindowTitle("NEXUS BAND OS • Companion")
        self.resize(1000, 680)
        self.setMinimumSize(800, 540)
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#111018;color:#f2efff}
        QLabel#muted{color:#aaa4bd}
        QPushButton{background:#282239;border:1px solid #493b68;border-radius:9px;padding:10px;color:#f5f0ff;font-weight:600}
        QPushButton:hover{background:#3a2d55}
        QPushButton#primary{background:#7547d8;border:0}
        QListWidget{background:#191622;border:1px solid #30283e;border-radius:10px;padding:6px}
        QListWidget::item{padding:9px;border-radius:6px}
        QListWidget::item:selected{background:#443064}
        QComboBox{background:#211c2c;border:1px solid #493b68;border-radius:8px;padding:8px}
        QFrame#panel{background:#191622;border:1px solid #30283e;border-radius:14px}
        """)
        root = QWidget(); outer = QHBoxLayout(root); outer.setContentsMargins(18,18,18,18); outer.setSpacing(16)
        sidebox = QFrame(); sidebox.setObjectName("panel"); sidebox.setFixedWidth(200)
        side = QVBoxLayout(sidebox)
        logo = QLabel("NEXUS"); logo.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); logo.setStyleSheet("color:#b99aff")
        side.addWidget(logo); side.addWidget(QLabel("BAND OS / COMPANION")); side.addSpacing(20)
        self.nav = QListWidget(); self.nav.addItems(["Обои","Приложения","Устройство","Настройки"])
        self.nav.setCurrentRow(0); side.addWidget(self.nav); side.addStretch()
        side.addWidget(QLabel("REDMI SMART BAND 2\n172 × 320"))
        self.stack = QStackedWidget()
        self.stack.addWidget(self.wallpaper_page())
        self.stack.addWidget(self.info_page("Мини-приложения","Здесь появятся SchoolTime, Tasks, Calculator, Timer и другие модули.\n\nПока это библиотека контента компаньона. Запуск стороннего кода на браслете не подтверждён."))
        self.stack.addWidget(self.info_page("Устройство","Xiaomi Redmi Smart Band 2\nСвязь: Bluetooth Low Energy\nСостояние: не подключено\n\nПередачу данных добавим только после проверки безопасного и поддерживаемого протокола."))
        self.stack.addWidget(self.info_page("Настройки",f"Локальная библиотека:\n{self.store.root}\n\nИзображения не загружаются в облако."))
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        outer.addWidget(sidebox); outer.addWidget(self.stack,1); self.setCentralWidget(root)
        self.refresh()
    def wallpaper_page(self):
        page=QWidget(); layout=QVBoxLayout(page)
        head=QHBoxLayout(); title=QLabel("Моя галерея"); title.setFont(QFont("Segoe UI",22,QFont.Weight.Bold))
        head.addWidget(title); head.addStretch()
        add=QPushButton("＋ Добавить обои"); add.setObjectName("primary"); add.clicked.connect(self.import_images); head.addWidget(add)
        layout.addLayout(head)
        hint=QLabel("Импортируй фотографии и проверь кадрирование под экран браслета."); hint.setObjectName("muted"); layout.addWidget(hint)
        row=QHBoxLayout(); self.list=QListWidget(); self.list.setIconSize(QSize(42,70)); self.list.setMinimumWidth(260); self.list.currentRowChanged.connect(self.select)
        row.addWidget(self.list,1)
        panel=QFrame(); panel.setObjectName("panel"); box=QVBoxLayout(panel); box.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        box.addWidget(QLabel("ПРЕДПРОСМОТР • 172 × 320"))
        self.preview=Preview(); box.addWidget(self.preview)
        controls=QHBoxLayout(); self.mode=QComboBox(); self.mode.addItems(["Заполнить","Вписать"]); self.mode.currentTextChanged.connect(self.update_preview); controls.addWidget(self.mode)
        delete=QPushButton("Удалить"); delete.clicked.connect(self.delete_selected); controls.addWidget(delete); box.addLayout(controls)
        note=QLabel("Предпросмотр не отправляет файл на браслет."); note.setObjectName("muted"); box.addWidget(note)
        row.addWidget(panel); layout.addLayout(row,1); return page
    def info_page(self, title, body):
        page=QFrame(); page.setObjectName("panel"); box=QVBoxLayout(page)
        h=QLabel(title); h.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); t=QLabel(body); t.setWordWrap(True); t.setObjectName("muted")
        box.addWidget(h); box.addSpacing(12); box.addWidget(t); box.addStretch(); return page
    def refresh(self):
        self.list.clear()
        for item in self.store.items:
            path=self.store.images/item["file"]; pix=QPixmap(str(path)).scaled(42,70,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            row=QListWidgetItem(item["name"]); row.setIcon(QIcon(pix)); self.list.addItem(row)
        if self.store.items: self.list.setCurrentRow(0)
        else: self.preview.setText("Добавь первое фото")
    def import_images(self):
        paths,_=QFileDialog.getOpenFileNames(self,"Выбери изображения","","Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        count=sum(1 for p in paths if self.store.add(p))
        if count: self.refresh()
        elif paths: QMessageBox.warning(self,"Импорт","Не удалось импортировать файлы.")
    def select(self,i):
        if 0<=i<len(self.store.items): self.preview.display(self.store.images/self.store.items[i]["file"],self.mode.currentText())
    def update_preview(self): self.select(self.list.currentRow())
    def delete_selected(self):
        i=self.list.currentRow()
        if 0<=i<len(self.store.items) and QMessageBox.question(self,"Удалить","Удалить выбранные обои?")==QMessageBox.StandardButton.Yes:
            self.store.remove(i); self.refresh()

def main():
    app=QApplication(sys.argv); app.setApplicationName("NEXUS BAND OS")
    window=Window(); window.show(); return app.exec()

if __name__=="__main__":
    raise SystemExit(main())
