from __future__ import annotations
import ast, asyncio, json, shutil, sys, uuid, threading
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, QSize, QThread, Signal, QTimer
from PySide6.QtGui import QPixmap, QIcon, QFont, QPainter, QColor
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget, QLineEdit, QTextEdit, QCheckBox, QGridLayout,
    QInputDialog, QFormLayout)

SIZE = QSize(172, 320)
FORMATS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

def data_dir():
    p = (Path.home() / "AppData/Local/NexusBandOS") if sys.platform == "win32" else (Path.home() / ".nexus-band-os")
    for folder in ("wallpapers", "data"): (p / folder).mkdir(parents=True, exist_ok=True)
    return p

class Store:
    def __init__(self):
        self.root=data_dir(); self.images=self.root/"wallpapers"; self.index=self.root/"library.json"; self.items=[]; self.load()
    def load(self):
        try:
            rows=json.loads(self.index.read_text(encoding="utf-8")); self.items=[x for x in rows if (self.images/x["file"]).is_file()]
        except (OSError,ValueError,KeyError,TypeError): self.items=[]
    def save(self): self.index.write_text(json.dumps(self.items,ensure_ascii=False,indent=2),encoding="utf-8")
    def add(self,source):
        src=Path(source)
        if not src.is_file() or src.suffix.lower() not in FORMATS: return False
        name=uuid.uuid4().hex+src.suffix.lower(); shutil.copy2(src,self.images/name)
        self.items.append({"file":name,"name":src.stem}); self.save(); return True
    def remove(self,i):
        item=self.items.pop(i); (self.images/item["file"]).unlink(missing_ok=True); self.save()

class Preview(QLabel):
    def __init__(self):
        super().__init__(); self.setFixedSize(SIZE); self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background:#101018;border:5px solid #493b68;border-radius:20px;color:#aaa"); self.setText("Добавь первое фото")
    def display(self,path,mode,position="Сверху",style="Тонкие",color="Белый"):
        source=QPixmap(str(path))
        if source.isNull(): self.setText("Ошибка изображения"); return
        aspect=Qt.AspectRatioMode.KeepAspectRatio if mode=="Вписать" else Qt.AspectRatioMode.KeepAspectRatioByExpanding
        pix=source.scaled(SIZE,aspect,Qt.TransformationMode.SmoothTransformation); canvas=QPixmap(SIZE); canvas.fill(QColor("#101018"))
        painter=QPainter(canvas); x=(172-pix.width())//2 if mode=="Вписать" else 0; y=(320-pix.height())//2 if mode=="Вписать" else 0
        painter.drawPixmap(x,y,pix); ink={"Белый":"#fff","Чёрный":"#17131f","Фиолетовый":"#c7a6ff"}.get(color,"#fff")
        font=QFont("Segoe UI",25 if style=="Крупные" else 21); font.setBold(style=="Крупные"); painter.setFont(font); painter.setPen(QColor(ink))
        tm=painter.fontMetrics(); ty,dy={"Сверху":(52,75),"По центру":(166,188),"Снизу":(260,282)}.get(position,(52,75))
        painter.drawText((172-tm.horizontalAdvance("10:08"))//2,ty,"10:08"); painter.setFont(QFont("Segoe UI",8))
        painter.drawText((172-painter.fontMetrics().horizontalAdvance("ПН, 07 ДЕК"))//2,dy,"ПН, 07 ДЕК"); painter.end(); self.setPixmap(canvas)
    def export_image(self,path):
        if self.pixmap() and not self.pixmap().isNull(): self.pixmap().save(str(path),"PNG")

class BleScanWorker(QThread):
    found=Signal(list); failed=Signal(str)
    def run(self):
        try:
            from bleak import BleakScanner
            devices=asyncio.run(BleakScanner.discover(timeout=9.0))
            rows=[]
            for d in devices:
                name=d.name or getattr(d,"local_name",None) or "Неизвестное устройство"
                rows.append({"name":name,"address":d.address,"rssi":getattr(d,"rssi",None)})
            self.found.emit(rows)
        except Exception as e: self.failed.emit(str(e))

class BleConnectWorker(QThread):
    connected = Signal(list)
    failed = Signal(str)
    disconnected = Signal()

    def __init__(self, address):
        super().__init__()
        self.address = address
        self._stop_event = threading.Event()
        self.client = None

    def stop(self):
        self._stop_event.set()

    def run(self):
        try:
            asyncio.run(self._session())
        except Exception as e:
            self.failed.emit(str(e))

    async def _session(self):
        from bleak import BleakClient
        self.client = BleakClient(self.address, timeout=20.0)
        await self.client.connect()
        if not self.client.is_connected:
            raise RuntimeError("Устройство не подтвердило BLE-подключение.")
        services = []
        for service in self.client.services:
            services.append({"uuid": service.uuid, "description": service.description or "Служба BLE"})
        self.connected.emit(services)
        # Keep the UI honest if the band or Windows drops the BLE link unexpectedly.
        while self.client and self.client.is_connected and not self._stop_event.is_set():
            await asyncio.sleep(0.5)
        if self.client and self.client.is_connected:
            await self.client.disconnect()
        self.disconnected.emit()


class AppsPage(QWidget):
    def __init__(self,root):
        super().__init__(); self.root=root; self.data=root/"data"; self.data.mkdir(exist_ok=True)
        self.tasks=[]; self.lessons=[]; self.load_data()
        self.pages=QStackedWidget(); outer=QVBoxLayout(self)
        self.menu=QWidget(); m=QVBoxLayout(self.menu)
        title=QLabel("Мини-приложения"); title.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); m.addWidget(title)
        desc=QLabel("Рабочие инструменты внутри NEXUS BAND OS на компьютере. Перенос на браслет пока отдельно исследуется."); desc.setObjectName("muted"); desc.setWordWrap(True); m.addWidget(desc)
        grid=QGridLayout(); m.addLayout(grid)
        for i,(name,sub) in enumerate([("SchoolTime","Расписание уроков"),("Tasks","Список задач"),("Calculator","Калькулятор"),("Timer","Таймер и секундомер"),("Notes","Заметки")]):
            b=QPushButton(name+"\n"+sub); b.setMinimumHeight(78); b.clicked.connect(lambda checked=False,n=name:self.open_app(n)); grid.addWidget(b,i//2,i%2)
        m.addStretch(); self.pages.addWidget(self.menu)
        self.school=self.make_school(); self.tasks_page=self.make_tasks(); self.calc=self.make_calc(); self.timer=self.make_timer(); self.notes=self.make_notes()
        for p in (self.school,self.tasks_page,self.calc,self.timer,self.notes): self.pages.addWidget(p)
        outer.addWidget(self.pages)
    def load_data(self):
        try: self.tasks=json.loads((self.data/"tasks.json").read_text(encoding="utf-8"))
        except Exception: self.tasks=[]
        try: self.lessons=json.loads((self.data/"lessons.json").read_text(encoding="utf-8"))
        except Exception: self.lessons=[]
    def save(self,name,items): (self.data/name).write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
    def back_button(self,layout):
        b=QPushButton("← Назад к приложениям"); b.clicked.connect(lambda:self.pages.setCurrentIndex(0)); layout.addWidget(b)
    def make_school(self):
        w=QWidget(); l=QVBoxLayout(w); self.back_button(l); h=QLabel("SchoolTime"); h.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); l.addWidget(h)
        row=QHBoxLayout(); self.lesson_name=QLineEdit(); self.lesson_name.setPlaceholderText("Название урока"); self.lesson_time=QLineEdit(); self.lesson_time.setPlaceholderText("09:00–09:40")
        self.lesson_room=QLineEdit(); self.lesson_room.setPlaceholderText("Кабинет"); add=QPushButton("Добавить"); add.clicked.connect(self.add_lesson)
        row.addWidget(self.lesson_name); row.addWidget(self.lesson_time); row.addWidget(self.lesson_room); row.addWidget(add); l.addLayout(row)
        self.lesson_list=QListWidget(); l.addWidget(self.lesson_list)
        controls=QHBoxLayout()
        remove=QPushButton("Удалить выбранный урок")
        remove.clicked.connect(self.delete_lesson)
        controls.addWidget(remove)
        controls.addStretch()
        l.addLayout(controls)
        self.refresh_lessons(); return w
    def add_lesson(self):
        name=self.lesson_name.text().strip(); time=self.lesson_time.text().strip(); room=self.lesson_room.text().strip()
        if not name or not time: QMessageBox.information(self,"SchoolTime","Укажи название и время урока."); return
        self.lessons.append({"name":name,"time":time,"room":room}); self.save("lessons.json",self.lessons); self.lesson_name.clear(); self.lesson_time.clear(); self.lesson_room.clear(); self.refresh_lessons()
    def delete_lesson(self):
        row=self.lesson_list.currentRow()
        if row < 0:
            QMessageBox.information(self,"SchoolTime","Сначала выбери урок, который нужно удалить.")
            return
        del self.lessons[row]
        self.save("lessons.json",self.lessons)
        self.refresh_lessons()
    def refresh_lessons(self):
        if not hasattr(self,"lesson_list"): return
        self.lesson_list.clear()
        for x in self.lessons: self.lesson_list.addItem(x["time"]+"  •  "+x["name"]+(("  •  "+x["room"]) if x["room"] else ""))
    def make_tasks(self):
        w=QWidget(); l=QVBoxLayout(w); self.back_button(l); h=QLabel("Tasks"); h.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); l.addWidget(h)
        row=QHBoxLayout(); self.task_input=QLineEdit(); self.task_input.setPlaceholderText("Новая задача"); b=QPushButton("Добавить"); b.clicked.connect(self.add_task); row.addWidget(self.task_input); row.addWidget(b); l.addLayout(row)
        self.task_list=QListWidget(); l.addWidget(self.task_list); self.refresh_tasks(); done=QPushButton("Удалить выбранную задачу"); done.clicked.connect(self.remove_task); l.addWidget(done); return w
    def add_task(self):
        t=self.task_input.text().strip()
        if t: self.tasks.append({"text":t,"done":False}); self.save("tasks.json",self.tasks); self.task_input.clear(); self.refresh_tasks()
    def refresh_tasks(self):
        if not hasattr(self,"task_list"): return
        self.task_list.clear()
        for x in self.tasks: self.task_list.addItem(("☑ " if x["done"] else "□ ")+x["text"])
    def remove_task(self):
        i=self.task_list.currentRow()
        if 0<=i<len(self.tasks): self.tasks.pop(i); self.save("tasks.json",self.tasks); self.refresh_tasks()
    def make_calc(self):
        w=QWidget(); l=QVBoxLayout(w); self.back_button(l); h=QLabel("Calculator"); h.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); l.addWidget(h)
        self.calc_input=QLineEdit(); self.calc_input.setPlaceholderText("Например: (12 + 8) * 3"); l.addWidget(self.calc_input)
        b=QPushButton("Вычислить"); b.clicked.connect(self.calculate); l.addWidget(b); self.calc_result=QLabel("Результат появится здесь"); self.calc_result.setFont(QFont("Segoe UI",18,QFont.Weight.Bold)); l.addWidget(self.calc_result); l.addStretch(); return w
    def calculate(self):
        try:
            node=ast.parse(self.calc_input.text(),mode="eval")
            def ev(n):
                if isinstance(n,ast.Expression): return ev(n.body)
                if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return n.value
                if isinstance(n,ast.BinOp) and type(n.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div,ast.Pow,ast.Mod): return {ast.Add:lambda:ev(n.left)+ev(n.right),ast.Sub:lambda:ev(n.left)-ev(n.right),ast.Mult:lambda:ev(n.left)*ev(n.right),ast.Div:lambda:ev(n.left)/ev(n.right),ast.Pow:lambda:ev(n.left)**ev(n.right),ast.Mod:lambda:ev(n.left)%ev(n.right)}[type(n.op)]()
                if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub): return ev(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
                raise ValueError("Недопустимое выражение")
            result=ev(node)
            if abs(result)>1e100: raise ValueError("Слишком большое число")
            self.calc_result.setText("= "+str(result))
        except Exception: self.calc_result.setText("Проверь выражение")
    def make_timer(self):
        w=QWidget(); l=QVBoxLayout(w); self.back_button(l); h=QLabel("Timer / Stopwatch"); h.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); l.addWidget(h)
        self.timer_label=QLabel("00:00:00"); self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter); self.timer_label.setFont(QFont("Segoe UI",34,QFont.Weight.Bold)); l.addWidget(self.timer_label)
        row=QHBoxLayout(); start=QPushButton("Старт"); start.clicked.connect(self.start_timer); stop=QPushButton("Стоп"); stop.clicked.connect(self.stop_timer); reset=QPushButton("Сброс"); reset.clicked.connect(self.reset_timer)
        for b in (start,stop,reset): row.addWidget(b)
        l.addLayout(row); self.elapsed=0; self.timer_clock=QTimer(self); self.timer_clock.setInterval(1000); self.timer_clock.timeout.connect(self.tick); l.addStretch(); return w
    def start_timer(self): self.timer_clock.start()
    def stop_timer(self): self.timer_clock.stop()
    def reset_timer(self): self.timer_clock.stop(); self.elapsed=0; self.update_timer()
    def tick(self): self.elapsed+=1; self.update_timer()
    def update_timer(self):
        h=self.elapsed//3600; m=(self.elapsed%3600)//60; s=self.elapsed%60; self.timer_label.setText(f"{h:02d}:{m:02d}:{s:02d}")
    def make_notes(self):
        w=QWidget(); l=QVBoxLayout(w); self.back_button(l); h=QLabel("Notes"); h.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); l.addWidget(h)
        self.note_edit=QTextEdit(); self.note_edit.setPlaceholderText("Твои заметки..."); l.addWidget(self.note_edit)
        path=self.data/"notes.txt"
        try: self.note_edit.setPlainText(path.read_text(encoding="utf-8"))
        except OSError: pass
        b=QPushButton("Сохранить заметки"); b.clicked.connect(lambda:path.write_text(self.note_edit.toPlainText(),encoding="utf-8")); l.addWidget(b); return w
    def open_app(self,name):
        self.pages.setCurrentWidget({"SchoolTime":self.school,"Tasks":self.tasks_page,"Calculator":self.calc,"Timer":self.timer,"Notes":self.notes}[name])

class DevicePage(QWidget):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.selected_address = None
        self.connected = False
        l = QVBoxLayout(self)
        h = QLabel("Устройство")
        h.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        l.addWidget(h)
        intro = QLabel("Найди браслет через Bluetooth Low Energy (BLE), выбери его и попробуй подключиться. Кабель нужен только для зарядки.")
        intro.setWordWrap(True)
        l.addWidget(intro)
        self.status = QLabel("Состояние: поиск ещё не запускался")
        self.status.setObjectName("muted")
        l.addWidget(self.status)
        self.devices = QListWidget()
        self.devices.currentItemChanged.connect(self.device_selected)
        l.addWidget(self.devices)
        row = QHBoxLayout()
        self.scan = QPushButton("Найти BLE-устройства")
        self.scan.setObjectName("primary")
        self.scan.clicked.connect(self.start_scan)
        row.addWidget(self.scan)
        self.connect_button = QPushButton("Подключиться")
        self.connect_button.setEnabled(False)
        self.connect_button.clicked.connect(self.toggle_connection)
        row.addWidget(self.connect_button)
        self.clear = QPushButton("Очистить список")
        self.clear.clicked.connect(self.clear_devices)
        row.addWidget(self.clear)
        l.addLayout(row)
        l.addWidget(QLabel("Обнаруженные службы BLE (только просмотр):"))
        self.services = QListWidget()
        self.services.setMaximumHeight(150)
        l.addWidget(self.services)
        note = QLabel("Если браслет уже связан с Mi Fitness, приложение на телефоне может удерживать соединение. Не отвязывай и не сбрасывай браслет специально. Успешное подключение ещё не означает, что известен протокол загрузки циферблатов.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        l.addWidget(note)
        l.addStretch()

    def clear_devices(self):
        if self.connected:
            QMessageBox.information(self, "BLE", "Сначала отключи текущее устройство.")
            return
        self.devices.clear()
        self.services.clear()
        self.selected_address = None
        self.connect_button.setEnabled(False)

    def device_selected(self, current, previous):
        self.selected_address = current.data(Qt.ItemDataRole.UserRole) if current else None
        self.connect_button.setEnabled(bool(self.selected_address) or self.connected)
        if self.selected_address and not self.connected:
            self.status.setText("Выбрано устройство. Нажми «Подключиться» для проверки связи.")

    def start_scan(self):
        if self.worker and self.worker.isRunning():
            return
        if self.connected:
            QMessageBox.information(self, "BLE", "Сначала отключи текущее устройство.")
            return
        self.devices.clear()
        self.services.clear()
        self.selected_address = None
        self.connect_button.setEnabled(False)
        self.status.setText("Сканирование 9 секунд…")
        self.scan.setEnabled(False)
        self.worker = BleScanWorker()
        self.worker.found.connect(self.scan_done)
        self.worker.failed.connect(self.scan_failed)
        self.worker.finished.connect(lambda: self.scan.setEnabled(True))
        self.worker.start()

    def scan_done(self, rows):
        self.devices.clear()
        for d in rows:
            rssi = (" • " + str(d["rssi"]) + " dBm") if d["rssi"] is not None else ""
            item = QListWidgetItem(f'{d["name"]}  |  {d["address"]}{rssi}')
            item.setData(Qt.ItemDataRole.UserRole, d["address"])
            self.devices.addItem(item)
        self.status.setText(f"Найдено устройств: {len(rows)}. Выбери свой Redmi Smart Band 2.")

    def scan_failed(self, msg):
        self.status.setText("Ошибка BLE: " + msg + "\\nПроверь Bluetooth и разрешения Windows.")

    def toggle_connection(self):
        if self.connected and self.worker:
            self.status.setText("Отключение…")
            self.connect_button.setEnabled(False)
            self.worker.stop()
            return
        if not self.selected_address:
            return
        self.status.setText("Подключение к выбранному устройству…")
        self.connect_button.setEnabled(False)
        self.scan.setEnabled(False)
        self.worker = BleConnectWorker(self.selected_address)
        self.worker.connected.connect(self.connection_done)
        self.worker.failed.connect(self.connection_failed)
        self.worker.disconnected.connect(self.connection_closed)
        self.worker.finished.connect(lambda: self.scan.setEnabled(True))
        self.worker.start()

    def connection_done(self, services):
        self.connected = True
        self.status.setText(f"BLE-соединение установлено. Найдено служб: {len(services)}. Пока только просмотр.")
        self.connect_button.setText("Отключиться")
        self.connect_button.setEnabled(True)
        self.services.clear()
        for service in services:
            self.services.addItem(f'{service["description"]} • {service["uuid"]}')

    def connection_failed(self, msg):
        self.connected = False
        self.status.setText("Не удалось подключиться: " + msg)
        self.connect_button.setText("Подключиться")
        self.connect_button.setEnabled(bool(self.selected_address))

    def connection_closed(self):
        self.connected = False
        self.status.setText("Соединение закрыто.")
        self.connect_button.setText("Подключиться")
        self.connect_button.setEnabled(bool(self.selected_address))

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.store=Store(); self.setWindowTitle("NEXUS BAND OS • Companion"); self.resize(1050,720); self.setMinimumSize(850,580)
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#111018;color:#f2efff}
        QLabel#muted{color:#aaa4bd}
        QPushButton{background:#282239;border:1px solid #493b68;border-radius:9px;padding:10px;color:#f5f0ff;font-weight:600}
        QPushButton:hover{background:#3a2d55}
        QPushButton#primary{background:#7547d8;border:0}
        QListWidget{background:#191622;border:1px solid #30283e;border-radius:10px;padding:6px}
        QListWidget::item{padding:9px;border-radius:6px}
        QListWidget::item:selected{background:#443064}
        QComboBox,QLineEdit,QTextEdit{background:#211c2c;border:1px solid #493b68;border-radius:8px;padding:8px;color:#f5f0ff}
        QFrame#panel{background:#191622;border:1px solid #30283e;border-radius:14px}
        """)
        root=QWidget(); outer=QHBoxLayout(root); outer.setContentsMargins(18,18,18,18); outer.setSpacing(16)
        sidebox=QFrame(); sidebox.setObjectName("panel"); sidebox.setFixedWidth(200); side=QVBoxLayout(sidebox)
        logo=QLabel("NEXUS"); logo.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); logo.setStyleSheet("color:#b99aff")
        side.addWidget(logo); side.addWidget(QLabel("BAND OS / COMPANION")); side.addSpacing(20)
        self.nav=QListWidget(); self.nav.addItems(["Обои","Приложения","Устройство","Настройки"]); self.nav.setCurrentRow(0); side.addWidget(self.nav); side.addStretch(); side.addWidget(QLabel("REDMI SMART BAND 2\n172 × 320"))
        self.stack=QStackedWidget(); self.stack.addWidget(self.wallpaper_page()); self.stack.addWidget(AppsPage(self.store.root)); self.stack.addWidget(DevicePage())
        self.stack.addWidget(self.info_page("Настройки",f"Локальная библиотека:\n{self.store.root}\n\nИзображения хранятся только на этом компьютере."))
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex); outer.addWidget(sidebox); outer.addWidget(self.stack,1); self.setCentralWidget(root); self.refresh()
    def wallpaper_page(self):
        page=QWidget(); layout=QVBoxLayout(page); head=QHBoxLayout(); title=QLabel("Моя галерея"); title.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); head.addWidget(title); head.addStretch()
        add=QPushButton("＋ Добавить обои"); add.setObjectName("primary"); add.clicked.connect(self.import_images); head.addWidget(add); layout.addLayout(head)
        hint=QLabel("Импортируй фотографии и настрой циферблат под экран браслета."); hint.setObjectName("muted"); layout.addWidget(hint)
        row=QHBoxLayout(); self.list=QListWidget(); self.list.setIconSize(QSize(42,70)); self.list.setMinimumWidth(260); self.list.currentRowChanged.connect(self.select); row.addWidget(self.list,1)
        panel=QFrame(); panel.setObjectName("panel"); box=QVBoxLayout(panel); box.setAlignment(Qt.AlignmentFlag.AlignHCenter); box.addWidget(QLabel("ПРЕДПРОСМОТР • 172 × 320"))
        self.preview=Preview(); box.addWidget(self.preview); controls=QHBoxLayout()
        self.mode=QComboBox(); self.mode.addItems(["Заполнить","Вписать"]); self.mode.currentTextChanged.connect(self.update_preview); controls.addWidget(self.mode)
        self.position=QComboBox(); self.position.addItems(["Сверху","По центру","Снизу"]); self.position.currentTextChanged.connect(self.update_preview); controls.addWidget(self.position)
        self.style=QComboBox(); self.style.addItems(["Тонкие","Крупные"]); self.style.currentTextChanged.connect(self.update_preview); controls.addWidget(self.style)
        self.color=QComboBox(); self.color.addItems(["Белый","Чёрный","Фиолетовый"]); self.color.currentTextChanged.connect(self.update_preview); controls.addWidget(self.color); box.addLayout(controls)
        actions=QHBoxLayout(); export=QPushButton("Экспорт PNG"); export.clicked.connect(self.export_watchface); actions.addWidget(export); delete=QPushButton("Удалить фото"); delete.clicked.connect(self.delete_selected); actions.addWidget(delete); box.addLayout(actions)
        note=QLabel("Предпросмотр не отправляет файл на браслет."); note.setObjectName("muted"); box.addWidget(note); row.addWidget(panel); layout.addLayout(row,1); return page
    def info_page(self,title,body):
        page=QFrame(); page.setObjectName("panel"); box=QVBoxLayout(page); h=QLabel(title); h.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); t=QLabel(body); t.setWordWrap(True); t.setObjectName("muted"); box.addWidget(h); box.addSpacing(12); box.addWidget(t); box.addStretch(); return page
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
        if 0<=i<len(self.store.items): self.preview.display(self.store.images/self.store.items[i]["file"],self.mode.currentText(),self.position.currentText(),self.style.currentText(),self.color.currentText())
    def update_preview(self): self.select(self.list.currentRow())
    def export_watchface(self):
        if not self.preview.pixmap() or self.preview.pixmap().isNull(): QMessageBox.information(self,"Экспорт","Сначала выбери фотографию."); return
        path,_=QFileDialog.getSaveFileName(self,"Сохранить циферблат","nexus-watchface.png","PNG (*.png)")
        if path:
            if not path.lower().endswith(".png"): path+=".png"
            self.preview.export_image(path); QMessageBox.information(self,"Экспорт","PNG сохранён в размере 172 × 320. Это изображение, не прошивка браслета.")
    def delete_selected(self):
        i=self.list.currentRow()
        if 0<=i<len(self.store.items) and QMessageBox.question(self,"Удалить","Удалить выбранные обои?")==QMessageBox.StandardButton.Yes: self.store.remove(i); self.refresh()

def main():
    app=QApplication(sys.argv); app.setApplicationName("NEXUS BAND OS"); window=Window(); window.show(); return app.exec()
if __name__=="__main__": raise SystemExit(main())
