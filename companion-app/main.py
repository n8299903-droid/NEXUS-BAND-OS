from __future__ import annotations

import asyncio
import json
import shutil
import sys
import threading
import uuid
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QThread, Signal
from PySide6.QtGui import QPixmap, QIcon, QFont, QPainter, QColor
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget
)

DISPLAY_SIZE = QSize(172, 320)
IMAGE_FORMATS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def app_data_dir() -> Path:
    base = (Path.home() / "AppData/Local/NexusBandOS") if sys.platform == "win32" else (Path.home() / ".nexus-band-os")
    (base / "wallpapers").mkdir(parents=True, exist_ok=True)
    return base


class WallpaperStore:
    def __init__(self):
        self.root = app_data_dir()
        self.folder = self.root / "wallpapers"
        self.index = self.root / "wallpapers.json"
        self.items = []
        self.load()

    def load(self):
        try:
            data = json.loads(self.index.read_text(encoding="utf-8"))
            self.items = [x for x in data if (self.folder / x["file"]).is_file()]
        except (OSError, ValueError, TypeError, KeyError):
            self.items = []

    def save(self):
        self.index.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, source: str) -> bool:
        src = Path(source)
        if not src.is_file() or src.suffix.lower() not in IMAGE_FORMATS:
            return False
        filename = uuid.uuid4().hex + src.suffix.lower()
        shutil.copy2(src, self.folder / filename)
        self.items.append({"file": filename, "name": src.stem})
        self.save()
        return True

    def remove(self, index: int):
        item = self.items.pop(index)
        (self.folder / item["file"]).unlink(missing_ok=True)
        self.save()


class WatchPreview(QLabel):
    def __init__(self):
        super().__init__()
        self.setFixedSize(DISPLAY_SIZE)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background:#0b0b13;border:1px solid #554078;border-radius:24px;color:#aaa")
        self.setText("Выбери изображение")

    def render_face(self, path: Path, fit: str, position: str, color: str, size: str):
        source = QPixmap(str(path))
        if source.isNull():
            self.setText("Не удалось открыть фото")
            return
        mode = Qt.AspectRatioMode.KeepAspectRatio if fit == "Вписать" else Qt.AspectRatioMode.KeepAspectRatioByExpanding
        pix = source.scaled(DISPLAY_SIZE, mode, Qt.TransformationMode.SmoothTransformation)
        canvas = QPixmap(DISPLAY_SIZE)
        canvas.fill(QColor("#101018"))
        painter = QPainter(canvas)
        x = (172 - pix.width()) // 2 if fit == "Вписать" else 0
        y = (320 - pix.height()) // 2 if fit == "Вписать" else 0
        painter.drawPixmap(x, y, pix)
        ink = {"Белый": "#ffffff", "Чёрный": "#17131f", "Лавандовый": "#d4b8ff"}.get(color, "#ffffff")
        font = QFont("Segoe UI", 25 if size == "Крупные" else 21)
        font.setBold(size == "Крупные")
        painter.setFont(font)
        painter.setPen(QColor(ink))
        metrics = painter.fontMetrics()
        top, date_y = {"Сверху": (52, 75), "По центру": (166, 188), "Снизу": (260, 282)}[position]
        painter.drawText((172 - metrics.horizontalAdvance("10:08")) // 2, top, "10:08")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText((172 - painter.fontMetrics().horizontalAdvance("ПН, 07 ДЕК")) // 2, date_y, "ПН, 07 ДЕК")
        painter.end()
        self.setPixmap(canvas)

    def save_png(self, path: str):
        if self.pixmap() and not self.pixmap().isNull():
            self.pixmap().save(path, "PNG")


class BleScanWorker(QThread):
    found = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            from bleak import BleakScanner

            async def scan():
                # Return advertisements as well as devices: many BLE peripherals
                # publish their local name only in the advertisement payload.
                try:
                    result = await BleakScanner.discover(timeout=12.0, return_adv=True)
                    entries = result.values() if isinstance(result, dict) else []
                    rows = []
                    for device, advertisement in entries:
                        name = (getattr(advertisement, "local_name", None)
                                or getattr(device, "name", None)
                                or "Имя не передаётся (BLE)")
                        manufacturer = getattr(advertisement, "manufacturer_data", {}) or {}
                        service_data = getattr(advertisement, "service_data", {}) or {}
                        service_uuids = list(getattr(advertisement, "service_uuids", []) or [])
                        company_ids = [int(x) for x in manufacturer.keys()]
                        has_xiaomi_company = 0x038F in company_ids
                        has_mibeacon = any(str(x).lower().replace("-", "").startswith("fe95") or "0000fe95" in str(x).lower() for x in service_data.keys())
                        name_lower = str(name).lower()
                        exact_redmi_name = "redmi smart band 2" in name_lower
                        if exact_redmi_name:
                            identity = "REDMI SMART BAND 2 • имя совпало"
                            confidence = "model-name"
                        elif has_xiaomi_company or has_mibeacon:
                            identity = "Возможное Xiaomi • модель не подтверждена"
                            confidence = "xiaomi-advertisement"
                        else:
                            identity = "Не определено • это может быть любое BLE-устройство"
                            confidence = "unknown"
                        rows.append({
                            "name": name,
                            "address": device.address,
                            "rssi": getattr(advertisement, "rssi", None),
                            "services": service_uuids,
                            "manufacturer_ids": company_ids,
                            "service_data_uuids": [str(x) for x in service_data.keys()],
                            "identity": identity,
                            "confidence": confidence,
                        })
                    return rows
                except TypeError:
                    devices = await BleakScanner.discover(timeout=12.0)
                    return [{
                        "name": d.name or "Имя не передаётся (BLE)",
                        "address": d.address,
                        "rssi": getattr(d, "rssi", None),
                        "services": [],
                        "manufacturer_ids": [],
                        "service_data_uuids": [],
                        "identity": ("REDMI SMART BAND 2 • имя совпало" if "redmi smart band 2" in str(d.name or "").lower() else "Не определено • реклама без данных"),
                        "confidence": ("model-name" if "redmi smart band 2" in str(d.name or "").lower() else "unknown"),
                    } for d in devices]

            self.found.emit(asyncio.run(scan()))
        except Exception as exc:
            self.failed.emit(str(exc))


class BleConnectWorker(QThread):
    connected = Signal(list)
    failed = Signal(str)
    disconnected = Signal()

    def __init__(self, address: str):
        super().__init__()
        self.address = address
        self.stop_event = threading.Event()
        self.client = None

    def stop(self):
        self.stop_event.set()

    def run(self):
        try:
            asyncio.run(self.session())
        except Exception as exc:
            self.failed.emit(str(exc))

    async def session(self):
        from bleak import BleakClient
        self.client = BleakClient(self.address, timeout=20)
        await self.client.connect()
        if not self.client.is_connected:
            raise RuntimeError("Устройство не подтвердило подключение.")
        services = [{"uuid": s.uuid, "description": s.description or "Служба BLE"} for s in self.client.services]
        self.connected.emit(services)
        while self.client.is_connected and not self.stop_event.is_set():
            await asyncio.sleep(0.5)
        if self.client.is_connected:
            await self.client.disconnect()
        self.disconnected.emit()


class FirmwarePage(QWidget):
    def __init__(self, store: WallpaperStore):
        super().__init__()
        self.store = store
        self.selected_path = None
        outer = QVBoxLayout(self)
        heading = QLabel("Циферблаты и прошивка")
        heading.setObjectName("pageTitle")
        outer.addWidget(heading)
        subtitle = QLabel("Создай оформление под экран 172 × 320. Совместимость с установкой на браслет пока проверяется.")
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        body = QHBoxLayout()
        self.gallery = QListWidget()
        self.gallery.setMinimumWidth(235)
        self.gallery.setIconSize(QSize(42, 72))
        self.gallery.currentRowChanged.connect(self.select_wallpaper)
        body.addWidget(self.gallery, 1)

        panel = QFrame()
        panel.setObjectName("panel")
        controls = QVBoxLayout(panel)
        label = QLabel("ПРЕДПРОСМОТР  •  172 × 320")
        label.setObjectName("eyebrow")
        controls.addWidget(label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.preview = WatchPreview()
        controls.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignHCenter)

        settings = QHBoxLayout()
        self.fit = QComboBox(); self.fit.addItems(["Заполнить", "Вписать"])
        self.clock_position = QComboBox(); self.clock_position.addItems(["Сверху", "По центру", "Снизу"])
        self.clock_color = QComboBox(); self.clock_color.addItems(["Белый", "Чёрный", "Лавандовый"])
        self.clock_size = QComboBox(); self.clock_size.addItems(["Тонкие", "Крупные"])
        for control in (self.fit, self.clock_position, self.clock_color, self.clock_size):
            control.currentTextChanged.connect(self.refresh_preview)
            settings.addWidget(control)
        controls.addLayout(settings)

        actions = QHBoxLayout()
        add = QPushButton("＋ Добавить фото"); add.setObjectName("primary"); add.clicked.connect(self.import_images)
        export = QPushButton("Экспорт PNG"); export.clicked.connect(self.export_face)
        delete = QPushButton("Удалить"); delete.clicked.connect(self.delete_selected)
        actions.addWidget(add); actions.addWidget(export); actions.addWidget(delete)
        controls.addLayout(actions)
        self.install_status = QLabel("Установка на Redmi пока недоступна: формат и безопасный способ передачи не подтверждены.")
        self.install_status.setObjectName("notice")
        self.install_status.setWordWrap(True)
        controls.addWidget(self.install_status)
        body.addWidget(panel, 2)
        outer.addLayout(body, 1)
        self.refresh_gallery()

    def refresh_gallery(self):
        self.gallery.clear()
        for item in self.store.items:
            path = self.store.folder / item["file"]
            thumb = QPixmap(str(path)).scaled(42, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.gallery.addItem(QListWidgetItem(QIcon(thumb), item["name"]))
        if self.store.items:
            self.gallery.setCurrentRow(0)
        else:
            self.selected_path = None
            self.preview.setText("Добавь фото слева")

    def import_images(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Выбери изображения", "", "Изображения (*.png *.jpg *.jpeg *.webp *.bmp)")
        added = sum(1 for path in paths if self.store.add(path))
        if added:
            self.refresh_gallery()
        elif paths:
            QMessageBox.warning(self, "Импорт", "Не удалось добавить выбранные изображения.")

    def select_wallpaper(self, index: int):
        if 0 <= index < len(self.store.items):
            self.selected_path = self.store.folder / self.store.items[index]["file"]
            self.refresh_preview()

    def refresh_preview(self):
        if self.selected_path:
            self.preview.render_face(self.selected_path, self.fit.currentText(), self.clock_position.currentText(), self.clock_color.currentText(), self.clock_size.currentText())

    def export_face(self):
        if not self.preview.pixmap() or self.preview.pixmap().isNull():
            QMessageBox.information(self, "Экспорт", "Сначала выбери фото.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить изображение циферблата", "nexus-watchface.png", "PNG (*.png)")
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            self.preview.save_png(path)
            QMessageBox.information(self, "Готово", "PNG сохранён в размере 172 × 320. Это готовое изображение, но ещё не устанавливаемый пакет циферблата.")

    def delete_selected(self):
        index = self.gallery.currentRow()
        if 0 <= index < len(self.store.items):
            self.store.remove(index)
            self.refresh_gallery()


class AppsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Приложения")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        intro = QLabel("Раздел для функций, которые поддерживает именно Redmi Smart Band 2. Android APK на этот браслет установить нельзя.")
        intro.setObjectName("muted")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        for name, state, detail in [
            ("Синхронизация расписания", "Исследуется", "Нужен подтверждённый протокол передачи данных."),
            ("Сторонние мини-приложения", "Не подтверждено", "У браслета нет подтверждённой среды для установки APK."),
            ("Анимации и дополнительные циферблаты", "Исследуется", "Сначала нужно разобрать родной формат циферблатов."),
        ]:
            card = QFrame(); card.setObjectName("panel")
            row = QHBoxLayout(card)
            info = QVBoxLayout()
            h = QLabel(name); h.setObjectName("cardTitle")
            d = QLabel(detail); d.setObjectName("muted"); d.setWordWrap(True)
            info.addWidget(h); info.addWidget(d)
            status = QLabel(state); status.setObjectName("statusPill")
            row.addLayout(info, 1); row.addWidget(status)
            layout.addWidget(card)
        layout.addStretch()


class DevicePage(QWidget):
    def __init__(self):
        super().__init__()
        self.scan_worker = None
        self.connect_worker = None
        self.selected_address = None
        self.connected = False
        layout = QVBoxLayout(self)
        title = QLabel("Устройство")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        subtitle = QLabel("Ищем точное имя Redmi Smart Band 2. Также показываем Xiaomi-подобные BLE-сигналы отдельно, но они не считаются подтверждением модели.")
        subtitle.setObjectName("muted"); subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        self.status = QLabel("Состояние: не сканировали")
        self.status.setObjectName("notice")
        layout.addWidget(self.status)
        self.devices = QListWidget()
        self.devices.currentItemChanged.connect(self.on_selected)
        layout.addWidget(self.devices, 1)
        buttons = QHBoxLayout()
        self.scan_button = QPushButton("Искать устройства"); self.scan_button.setObjectName("primary"); self.scan_button.clicked.connect(self.scan)
        self.connect_button = QPushButton("Подключиться"); self.connect_button.setEnabled(False); self.connect_button.clicked.connect(self.toggle_connection)
        buttons.addWidget(self.scan_button); buttons.addWidget(self.connect_button)
        layout.addLayout(buttons)
        services_title = QLabel("Службы устройства")
        services_title.setObjectName("cardTitle")
        layout.addWidget(services_title)
        self.services = QListWidget(); self.services.setMaximumHeight(150)
        layout.addWidget(self.services)
        note = QLabel("Официальное имя браслета обычно выглядит как Redmi Smart Band 2 XXXX. Сигнал Xiaomi или неизвестное имя сами по себе не доказывают, что это твой браслет. Не отвязывай его от Mi Fitness и не выбирай неизвестные устройства наугад.")
        note.setObjectName("muted"); note.setWordWrap(True)
        layout.addWidget(note)

    def scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            return
        if self.connected:
            QMessageBox.information(self, "Bluetooth", "Сначала отключи устройство.")
            return
        self.devices.clear(); self.services.clear(); self.selected_address = None
        self.connect_button.setEnabled(False)
        self.status.setText("Сканирование BLE в течение 12 секунд…")
        self.scan_button.setEnabled(False)
        self.scan_worker = BleScanWorker()
        self.scan_worker.found.connect(self.scan_complete)
        self.scan_worker.failed.connect(self.scan_failed)
        self.scan_worker.finished.connect(lambda: self.scan_button.setEnabled(True))
        self.scan_worker.start()

    def scan_complete(self, rows):
        self.devices.clear()
        for device in rows:
            rssi = f' • {device["rssi"]} dBm' if device["rssi"] is not None else ""
            label = f'{device["identity"]}\\n{device["name"]}  |  {device["address"]}{rssi}'
            details = []
            if device.get("manufacturer_ids"):
                details.append("Производители: " + ", ".join(f"0x{x:04X}" for x in device["manufacturer_ids"]))
            if device.get("service_data_uuids"):
                details.append("Service data: " + ", ".join(device["service_data_uuids"]))
            if device.get("services"):
                details.append("Службы: " + ", ".join(device["services"]))
            item = QListWidgetItem(label + (("\\n" + " • ".join(details)) if details else ""))
            item.setData(Qt.ItemDataRole.UserRole, device["address"])
            item.setData(Qt.ItemDataRole.UserRole + 1, device)
            if device["confidence"] == "model-name":
                item.setForeground(Qt.GlobalColor.green)
            elif device["confidence"] == "xiaomi-advertisement":
                item.setForeground(Qt.GlobalColor.yellow)
            self.devices.addItem(item)
        exact = sum(1 for x in rows if x.get("confidence") == "model-name")
        xiaomi = sum(1 for x in rows if x.get("confidence") == "xiaomi-advertisement")
        self.status.setText(f"Найдено BLE-устройств: {len(rows)} • Redmi по имени: {exact} • возможные Xiaomi: {xiaomi}. Остальные не выдаются за браслет.")
        if not rows:
            self.status.setText("Ничего не найдено. Проверь Bluetooth Windows и держи браслет рядом.")
        elif exact == 0:
            self.status.setText(self.status.text() + " Если Redmi не появился, Windows пока не получает его рекламное имя. Не выбирай неизвестное устройство наугад.")

    def scan_failed(self, error):
        self.status.setText("Ошибка сканирования: " + error)

    def on_selected(self, current, previous):
        self.selected_address = current.data(Qt.ItemDataRole.UserRole) if current else None
        self.connect_button.setEnabled(bool(self.selected_address) or self.connected)

    def toggle_connection(self):
        if self.connected and self.connect_worker:
            self.status.setText("Отключение…")
            self.connect_button.setEnabled(False)
            self.connect_worker.stop()
            return
        if not self.selected_address:
            return
        self.status.setText("Подключаемся…")
        self.connect_button.setEnabled(False)
        self.scan_button.setEnabled(False)
        self.connect_worker = BleConnectWorker(self.selected_address)
        self.connect_worker.connected.connect(self.connection_complete)
        self.connect_worker.failed.connect(self.connection_failed)
        self.connect_worker.disconnected.connect(self.connection_closed)
        self.connect_worker.finished.connect(lambda: self.scan_button.setEnabled(True))
        self.connect_worker.start()

    def connection_complete(self, services):
        self.connected = True
        self.status.setText(f"Подключено. Служб BLE: {len(services)}. Режим только для чтения.")
        self.connect_button.setText("Отключиться")
        self.connect_button.setEnabled(True)
        self.services.clear()
        for service in services:
            self.services.addItem(f'{service["description"]} • {service["uuid"]}')

    def connection_failed(self, error):
        self.connected = False
        self.status.setText("Не удалось подключиться: " + error)
        self.connect_button.setText("Подключиться")
        self.connect_button.setEnabled(bool(self.selected_address))

    def connection_closed(self):
        self.connected = False
        self.status.setText("Соединение закрыто.")
        self.connect_button.setText("Подключиться")
        self.connect_button.setEnabled(bool(self.selected_address))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = WallpaperStore()
        self.setWindowTitle("NEXUS BAND OS")
        self.resize(1120, 760)
        self.setMinimumSize(900, 620)
        self.setStyleSheet("""
            QMainWindow,QWidget { background:#0d0b13; color:#f4efff; font-family:'Segoe UI'; font-size:10pt; }
            QFrame#sidebar,QFrame#panel { background:#171321; border:1px solid #30253f; border-radius:16px; }
            QLabel#brand { color:#c7a6ff; font-size:25pt; font-weight:800; letter-spacing:2px; }
            QLabel#pageTitle { font-size:23pt; font-weight:750; color:#fff; }
            QLabel#muted { color:#a99fb9; }
            QLabel#eyebrow { color:#c7a6ff; font-size:9pt; font-weight:700; letter-spacing:1px; }
            QLabel#cardTitle { color:#fff; font-size:12pt; font-weight:700; }
            QLabel#notice { color:#d8c8f5; background:#211a30; border:1px solid #49365f; border-radius:10px; padding:11px; }
            QLabel#statusPill { color:#d9c6ff; background:#302344; border-radius:9px; padding:7px 10px; }
            QPushButton { background:#241d30; color:#f4efff; border:1px solid #443456; border-radius:10px; padding:11px 14px; font-weight:650; }
            QPushButton:hover { background:#352746; border-color:#8060ac; }
            QPushButton#primary { background:#7547d8; border:0; color:white; }
            QPushButton#primary:hover { background:#895ce9; }
            QPushButton:disabled { color:#756d80; background:#1b1722; border-color:#2b2533; }
            QListWidget { background:#15111d; border:1px solid #342a43; border-radius:12px; padding:7px; }
            QListWidget::item { padding:10px; border-radius:8px; }
            QListWidget::item:selected { background:#493267; }
            QComboBox { background:#211a2b; color:#f4efff; border:1px solid #49365f; border-radius:8px; padding:8px; }
        """)
        root = QWidget()
        outer = QHBoxLayout(root); outer.setContentsMargins(18,18,18,18); outer.setSpacing(16)
        sidebar = QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar); side.setContentsMargins(16,20,16,16)
        brand = QLabel("NEXUS"); brand.setObjectName("brand")
        side.addWidget(brand)
        caption = QLabel("BAND OS  /  REDMI BAND 2"); caption.setObjectName("muted")
        side.addWidget(caption); side.addSpacing(28)
        self.navigation = QListWidget()
        self.navigation.setIconSize(QSize(20,20))
        self.navigation.addItems(["◈   Прошивка", "▦   Приложения", "⌁   Устройство"])
        self.navigation.setCurrentRow(0)
        side.addWidget(self.navigation, 1)
        footer = QLabel("DEVICE PROFILE\nRedmi Smart Band 2\n172 × 320 px")
        footer.setObjectName("muted")
        side.addWidget(footer)
        self.pages = QStackedWidget()
        self.pages.addWidget(FirmwarePage(self.store))
        self.pages.addWidget(AppsPage())
        self.pages.addWidget(DevicePage())
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        outer.addWidget(sidebar); outer.addWidget(self.pages, 1)
        self.setCentralWidget(root)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NEXUS BAND OS")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
