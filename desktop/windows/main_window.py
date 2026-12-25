"""İlk PySide6 kabuğu: gizlilik odaklı navigasyon ve ekranlar."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QApplication,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from desktop.services.session_controller import SessionController
from secretchat import media


NAV_ITEMS = (
    ("sessions", "◉", "Aktif oturumlar"),
    ("create", "+", "Yeni oda oluştur"),
    ("join", "↗", "Odaya katıl"),
    ("security", "◇", "Güvenlik durumu"),
    ("connection", "⌁", "Bağlantı durumu"),
    ("settings", "⚙", "Ayarlar"),
    ("about", "ⓘ", "Hakkında"),
)


class MainWindow(QMainWindow):
    def __init__(self, theme_name: str = "dark") -> None:
        super().__init__()
        self.theme_name = theme_name if theme_name in {"dark", "light"} else "dark"
        self.session_controller = SessionController(self)
        self.session_controller.status_changed.connect(self._on_status_changed)
        self.session_controller.session_started.connect(self._on_session_started)
        self.session_controller.session_stopped.connect(self._on_session_stopped)
        self.session_controller.sas_requested.connect(self._on_sas_requested)
        self.session_controller.members_changed.connect(self._on_members_changed)
        self.session_controller.message_received.connect(self._on_message_received)
        self.session_controller.image_received.connect(self._on_image_received)
        self.session_controller.message_edited.connect(self._on_message_edited)
        self.session_controller.message_deleted.connect(self._on_message_deleted)
        self.session_controller.message_send_finished.connect(self._on_message_send_finished)
        self.session_controller.image_sent.connect(self._on_image_sent)
        self.setWindowTitle("Schat — Private communication")
        self.resize(1180, 760)
        self.setMinimumSize(820, 560)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._build_sidebar())

        self.pages = QStackedWidget()
        self.pages.setObjectName("contentArea")
        for page_id, _, title in NAV_ITEMS:
            self.pages.addWidget(self._build_page(page_id, title))
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        self._select_page(0)
        self.statusBar().showMessage("Hazır · Hesap gerekmiyor")

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(248)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 16, 18)
        layout.setSpacing(8)

        brand = QLabel("schat")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        tagline = QLabel("PRIVATE COMMUNICATION")
        tagline.setObjectName("eyebrow")
        layout.addWidget(tagline)

        divider = QFrame()
        divider.setObjectName("sidebarDivider")
        divider.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(divider)

        self.nav_buttons: list[QPushButton] = []
        for index, (page_id, icon, label) in enumerate(NAV_ITEMS):
            button = QPushButton(f"{icon}     {label}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, i=index: self._select_page(i))
            self.nav_buttons.append(button)
            layout.addWidget(button)

        layout.addStretch(1)
        privacy = QFrame()
        privacy.setObjectName("privacyCard")
        privacy_layout = QVBoxLayout(privacy)
        privacy_layout.setContentsMargins(13, 12, 13, 12)
        privacy_title = QLabel("◈  Gizlilik varsayılan")
        privacy_title.setObjectName("privacyTitle")
        privacy_text = QLabel("Sohbet geçmişi tutulmaz.\nYalnızca aktif oturumlar.")
        privacy_text.setObjectName("mutedText")
        privacy_text.setWordWrap(True)
        privacy_layout.addWidget(privacy_title)
        privacy_layout.addWidget(privacy_text)
        layout.addWidget(privacy)
        return sidebar

    def _build_page(self, page_id: str, title: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(42, 34, 42, 34)
        layout.setSpacing(18)

        top = QHBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        top.addWidget(heading)
        top.addStretch(1)
        session_badge = QLabel("●  OTURUM YOK")
        session_badge.setObjectName("sessionBadge")
        top.addWidget(session_badge, 0, Qt.AlignmentFlag.AlignTop)
        if not hasattr(self, "session_badges"):
            self.session_badges: list[QLabel] = []
        self.session_badges.append(session_badge)
        layout.addLayout(top)

        descriptions = {
            "sessions": "Şu anda açık olan odalar burada görünür. Oturumlar kapandığında bu liste temizlenir.",
            "create": "Yeni bir geçici oda başlat. Oda kodunu yalnızca katılmasını istediğin kişilerle paylaş.",
            "join": "Paylaşılan oda kodunu girerek mevcut bir oturuma katıl.",
            "security": "Şifreleme ve katılımcı doğrulama bilgileri oturum açıldığında burada gösterilir.",
            "connection": "P2P veya relay bağlantı yolu, çekirdekten alınan gerçek durumla burada gösterilir.",
            "settings": "Görünüm ve gizlilik tercihleri bu cihazda yönetilir.",
            "about": "Schat, hesap zorunluluğu olmadan geçici oda iletişimi için geliştirilen açık kaynaklı bir masaüstü uygulamasıdır.",
        }
        intro = QLabel(descriptions[page_id])
        intro.setObjectName("pageIntro")
        intro.setWordWrap(True)
        intro.setMaximumWidth(720)
        layout.addWidget(intro)

        card = QFrame()
        card.setObjectName("contentCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 22, 24, 22)
        card_layout.setSpacing(13)
        self._populate_card(page_id, card_layout)
        layout.addWidget(card)
        layout.addStretch(1)
        return page

    def _populate_card(self, page_id: str, layout: QVBoxLayout) -> None:
        if page_id == "sessions":
            self.session_views = QStackedWidget()
            empty = QWidget()
            empty_layout = QVBoxLayout(empty)
            empty_layout.setContentsMargins(0, 0, 0, 0)
            title = QLabel("Henüz aktif oturum yok")
            title.setObjectName("cardTitle")
            detail = QLabel("Bir oda oluştur veya davet koduyla katıl. Geçmiş sohbetler saklanmaz.")
            detail.setObjectName("mutedText")
            detail.setWordWrap(True)
            empty_layout.addWidget(title)
            empty_layout.addWidget(detail)
            actions = QHBoxLayout()
            actions.addWidget(self._action_button("Yeni oda oluştur", lambda: self._select_page(1)))
            actions.addWidget(self._secondary_button("Odaya katıl", lambda: self._select_page(2)))
            actions.addStretch(1)
            empty_layout.addLayout(actions)

            active = QWidget()
            active_layout = QVBoxLayout(active)
            active_layout.setContentsMargins(0, 0, 0, 0)
            active_layout.setSpacing(12)
            active_top = QHBoxLayout()
            self.active_room_label = QLabel("Oda")
            self.active_room_label.setObjectName("cardTitle")
            active_top.addWidget(self.active_room_label)
            active_top.addStretch(1)
            self.edit_message_button = self._secondary_button("Düzenle", self._edit_selected_message)
            self.delete_message_button = self._secondary_button("Sil", self._delete_selected_message)
            self.edit_message_button.setEnabled(False)
            self.delete_message_button.setEnabled(False)
            active_top.addWidget(self.edit_message_button)
            active_top.addWidget(self.delete_message_button)
            active_top.addWidget(self._secondary_button("Fotoğraf", self._pick_and_send_image))
            active_top.addWidget(self._secondary_button("Oturumdan ayrıl", self.session_controller.leave_room))
            active_layout.addLayout(active_top)
            self.members_label = QLabel("Katılımcılar: —")
            self.members_label.setObjectName("mutedText")
            active_layout.addWidget(self.members_label)
            self.chat_history = QListWidget()
            self.chat_history.setObjectName("chatHistory")
            self.chat_history.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
            self.chat_history.setToolTip("Mesajlar yalnızca bu oturum açıkken bellekte tutulur.")
            self.chat_history.currentItemChanged.connect(self._on_message_selection_changed)
            self.message_records: dict[str, dict[str, object]] = {}
            active_layout.addWidget(self.chat_history, 1)
            composer = QHBoxLayout()
            self.message_input = QLineEdit()
            self.message_input.setPlaceholderText("Mesaj yaz…")
            self.message_input.returnPressed.connect(self._send_message)
            composer.addWidget(self.message_input, 1)
            self.send_button = self._action_button("Gönder", self._send_message)
            composer.addWidget(self.send_button)
            active_layout.addLayout(composer)
            self.session_views.addWidget(empty)
            self.session_views.addWidget(active)
            self.session_views.setCurrentIndex(0)
            layout.addWidget(self.session_views, 1)
            return

        if page_id == "create":
            self._card_heading(layout, "Yeni oda")
            layout.addWidget(self._muted("Takma ad (isteğe bağlı)"))
            self.create_nickname = self._line_edit("Örn. Berke")
            layout.addWidget(self.create_nickname)
            layout.addWidget(self._action_button("Odayı oluştur", self._create_room))
            return

        if page_id == "join":
            self._card_heading(layout, "Oda koduyla katıl")
            layout.addWidget(self._muted("Oda kodu"))
            self.join_code = self._line_edit("5 karakterli kod", max_length=5)
            self.join_code.setObjectName("roomCodeInput")
            layout.addWidget(self.join_code)
            layout.addWidget(self._muted("Takma ad (isteğe bağlı)"))
            self.join_nickname = self._line_edit("Örn. Berke")
            layout.addWidget(self.join_nickname)
            layout.addWidget(self._action_button("Odaya katıl", self._join_room))
            return

        info = {
            "security": ("Güvenlik durumu oturum açıldığında gösterilir", "SAS doğrulaması tamamlanmadan Schat güvenli oturum kurulduğunu bildirmez."),
            "connection": ("Henüz bağlantı kurulmadı", "Mevcut çekirdek mesaj trafiğini MQTT/TLS relay üzerinden taşır."),
            "settings": ("Görünüm", "Tema tercihi bu cihazda saklanır."),
            "about": ("Schat Desktop", "Hesapsız kullanım · Geçici odalar · Açık kaynak\n\nArayüz geçişi geliştirme aşamasındadır."),
        }
        title, detail = info[page_id]
        self._card_heading(layout, title)
        if page_id == "settings":
            summary = QLabel("Tema tercihi bu cihazda saklanır.")
            summary.setObjectName("mutedText")
            layout.addWidget(summary)
            self.theme_button = self._secondary_button("", self._toggle_theme)
            layout.addWidget(self.theme_button, 0, Qt.AlignmentFlag.AlignLeft)
            self._update_theme_button()
            return
        if page_id == "security":
            self.security_detail = QLabel(detail)
            body = self.security_detail
        elif page_id == "connection":
            self.connection_detail = QLabel(detail)
            body = self.connection_detail
        else:
            body = QLabel(detail)
        body.setObjectName("mutedText")
        body.setWordWrap(True)
        layout.addWidget(body)

    @staticmethod
    def _card_heading(layout: QVBoxLayout, text: str) -> None:
        label = QLabel(text)
        label.setObjectName("cardTitle")
        layout.addWidget(label)

    @staticmethod
    def _muted(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("fieldLabel")
        return label

    @staticmethod
    def _line_edit(placeholder: str, max_length: int | None = None) -> QLineEdit:
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        if max_length is not None:
            field.setMaxLength(max_length)
            field.setFixedWidth(210)
        field.setMaximumWidth(380)
        return field

    @staticmethod
    def _action_button(text: str, callback: Callable[[], None]) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("primaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    @staticmethod
    def _secondary_button(text: str, callback: Callable[[], None]) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("secondaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        return button

    def _create_room(self) -> None:
        self.statusBar().showMessage("Oda oluşturuluyor…")
        self.session_controller.create_room(self.create_nickname.text())

    def _join_room(self) -> None:
        self.statusBar().showMessage("Odaya bağlanılıyor…")
        self.session_controller.join_room(self.join_code.text(), self.join_nickname.text())

    def _send_message(self) -> None:
        text = self.message_input.text().strip()
        if text and self.send_button.isEnabled():
            self.send_button.setEnabled(False)
            self.session_controller.send_message(text)

    def _on_status_changed(self, text: str) -> None:
        self.statusBar().showMessage(text, 8000)

    def _on_session_started(self, room_code: str, is_host: bool) -> None:
        role = "Oda kurucusu" if is_host else "Katılımcı"
        self.active_room_label.setText(f"Oda  {room_code}  ·  {role}")
        self.chat_history.clear()
        self.message_records.clear()
        self.session_views.setCurrentIndex(1)
        self._set_session_badge(f"●  {room_code}")
        self.security_detail.setText(
            "Katılımcı güvenlik kodunu doğruladı. Mesaj içeriği uçtan uca şifrelenir."
            if not is_host
            else "Katılımcıların oda anahtarı almadan önce SAS kodunu doğrulaması gerekir."
        )
        self.connection_detail.setText(
            "Relay · MQTT/TLS bağlantısı etkin. P2P taşıma yolu bu sürümde etkin değil."
        )
        self._select_page(0)
        message = (
            "Oda hazır · Davet kodunu güvenli kanaldan paylaşın."
            if is_host
            else "Güvenlik kodu doğrulandı · Oturum başladı."
        )
        self.statusBar().showMessage(message, 8000)

    def _on_session_stopped(self) -> None:
        self.session_views.setCurrentIndex(0)
        self.chat_history.clear()
        self.message_records.clear()
        self.members_label.setText("Katılımcılar: —")
        self._set_session_badge("●  OTURUM YOK")
        self.security_detail.setText(
            "SAS doğrulaması tamamlanmadan Schat güvenli oturum kurulduğunu bildirmez."
        )
        self.connection_detail.setText(
            "Mevcut çekirdek mesaj trafiğini MQTT/TLS relay üzerinden taşır."
        )
        self.statusBar().showMessage("Oturum kapandı; geçici mesaj görünümü temizlendi.", 8000)

    def _on_sas_requested(self, role: str, value: str) -> None:
        if role == "host":
            nickname, _, code = value.partition(": ")
            title = "Katılımcıyı doğrula"
            prompt = f"{nickname} ile bu güvenlik kodunu karşılaştırın:\n\n{code}\n\nKatılımcının odaya katılmasına izin verilsin mi?"
        else:
            title = "Güvenlik kodunu doğrula"
            code = value.partition(": ")[2] or value
            prompt = f"Karşı tarafla aynı kodu gördüğünüzü doğrulayın:\n\n{code}\n\nOnaylamadan oda anahtarı alınmayacak."
        answer = QMessageBox.question(
            self,
            title,
            prompt,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.session_controller.approve_sas(value)
        else:
            self.session_controller.reject_sas(value)

    def _add_message(
        self,
        sender: str,
        text: str,
        *,
        msg_id: str = "",
        mine: bool = False,
        system: bool = False,
        image_b64: str = "",
        caption: str = "",
    ) -> None:
        identity = msg_id or uuid.uuid4().hex
        record = {
            "sender": sender,
            "text": text,
            "mine": mine,
            "system": system,
            "image_b64": image_b64,
            "caption": caption,
        }
        self.message_records[identity] = record
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, identity)
        item.setData(Qt.ItemDataRole.UserRole + 1, mine)
        self.chat_history.addItem(item)
        self._render_message(item, record)
        self.chat_history.scrollToBottom()

    def _render_message(self, item: QListWidgetItem, record: dict[str, object]) -> None:
        row = QWidget()
        row.setObjectName("messageRow")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(3, 2, 3, 2)
        bubble = QFrame()
        bubble.setObjectName("messageBubbleMine" if record["mine"] else "messageBubble")
        bubble.setMaximumWidth(560)
        layout = QVBoxLayout(bubble)
        layout.setContentsMargins(12, 8, 12, 9)
        layout.setSpacing(4)
        who = "Sen" if record["mine"] else str(record["sender"])
        meta = QLabel(who)
        meta.setObjectName("messageSender")
        layout.addWidget(meta)
        image_b64 = str(record["image_b64"] or "")
        if image_b64:
            try:
                image = media.make_thumbnail(image_b64, max_w=420, max_h=300)
                raw = image.tobytes()
                qimage = QImage(
                    raw,
                    image.width,
                    image.height,
                    image.width * 3,
                    QImage.Format.Format_RGB888,
                ).copy()
                image_label = QLabel()
                image_label.setPixmap(QPixmap.fromImage(qimage))
                image_label.setObjectName("messageImage")
                layout.addWidget(image_label)
            except Exception:
                body = QLabel("[Fotoğraf görüntülenemedi]")
                body.setObjectName("messageText")
                layout.addWidget(body)
        body_text = str(record["caption"] or record["text"] or "")
        if body_text:
            body = QLabel(body_text)
            body.setObjectName("messageText")
            body.setWordWrap(True)
            layout.addWidget(body)
        if record["mine"]:
            row_layout.addStretch(1)
            row_layout.addWidget(bubble)
        else:
            row_layout.addWidget(bubble)
            row_layout.addStretch(1)
        self.chat_history.setItemWidget(item, row)
        item.setSizeHint(row.sizeHint())

    def _on_message_received(self, sender: str, text: str, system: bool, msg_id: str) -> None:
        self._add_message(sender, text, msg_id=msg_id, system=system)

    def _on_image_received(self, sender: str, image_b64: str, caption: str, msg_id: str) -> None:
        self._add_message(sender, "", msg_id=msg_id, image_b64=image_b64, caption=caption)

    def _on_message_send_finished(self, text: str, succeeded: bool, msg_id: str, sender: str) -> None:
        self.send_button.setEnabled(True)
        if succeeded:
            self._add_message(sender, text, msg_id=msg_id, mine=True)
            if self.message_input.text() == text:
                self.message_input.clear()
        else:
            self.statusBar().showMessage("Mesaj gönderilemedi; metin taslakta bırakıldı.", 8000)

    def _on_image_sent(self, msg_id: str, sender: str, image_b64: str, caption: str, _fmt: str) -> None:
        self._add_message(sender, "", msg_id=msg_id, mine=True, image_b64=image_b64, caption=caption)
        if self.message_input.text().strip() == caption:
            self.message_input.clear()

    def _on_message_edited(self, sender: str, msg_id: str, text: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or record["sender"] != sender:
            return
        record["text"] = text
        record["image_b64"] = ""
        record["caption"] = ""
        item = self._find_message_item(msg_id)
        if item is not None:
            self._render_message(item, record)

    def _on_message_deleted(self, sender: str, msg_id: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or record["sender"] != sender:
            return
        item = self._find_message_item(msg_id)
        if item is not None:
            self.chat_history.takeItem(self.chat_history.row(item))
        self.message_records.pop(msg_id, None)
        self._on_message_selection_changed(self.chat_history.currentItem(), None)

    def _on_members_changed(self, names: list[str]) -> None:
        self.members_label.setText("Katılımcılar: " + (", ".join(names) if names else "—"))

    def _find_message_item(self, msg_id: str) -> QListWidgetItem | None:
        for index in range(self.chat_history.count()):
            item = self.chat_history.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == msg_id:
                return item
        return None

    def _on_message_selection_changed(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        own_message = bool(
            current is not None and current.data(Qt.ItemDataRole.UserRole + 1)
        )
        self.edit_message_button.setEnabled(own_message)
        self.delete_message_button.setEnabled(own_message)

    def _edit_selected_message(self) -> None:
        item = self.chat_history.currentItem()
        if item is None or not item.data(Qt.ItemDataRole.UserRole + 1):
            return
        msg_id = str(item.data(Qt.ItemDataRole.UserRole))
        record = self.message_records.get(msg_id, {})
        if record.get("image_b64"):
            self.statusBar().showMessage("Fotoğraf mesajları düzenlenemez; açıklama için yeni mesaj gönderin.", 6000)
            return
        text, accepted = QInputDialog.getMultiLineText(
            self, "Mesajı düzenle", "Yeni mesaj metni:", str(record.get("text", ""))
        )
        if accepted and text.strip():
            self.session_controller.edit_message(msg_id, text.strip())

    def _delete_selected_message(self) -> None:
        item = self.chat_history.currentItem()
        if item is None or not item.data(Qt.ItemDataRole.UserRole + 1):
            return
        msg_id = str(item.data(Qt.ItemDataRole.UserRole))
        answer = QMessageBox.question(
            self,
            "Mesajı sil",
            "Bu mesajı tüm katılımcılar için silmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.session_controller.delete_message(msg_id)

    def _pick_and_send_image(self) -> None:
        path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Fotoğraf seç",
            "",
            "Görüntüler (*.png *.jpg *.jpeg *.gif *.webp *.bmp);;Tüm dosyalar (*.*)",
        )
        if path:
            self.session_controller.send_image(path, self.message_input.text().strip())

    def _set_session_badge(self, text: str) -> None:
        for badge in self.session_badges:
            badge.setText(text)

    def _toggle_theme(self) -> None:
        self._apply_theme("light" if self.theme_name == "dark" else "dark")

    def _apply_theme(self, theme_name: str) -> None:
        if theme_name not in {"dark", "light"}:
            return
        app = QApplication.instance()
        if app is None:
            return
        stylesheet = Path(__file__).parents[1] / "styles" / f"{theme_name}.qss"
        app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))
        QSettings("Schat", "Schat").setValue("appearance/theme", theme_name)
        self.theme_name = theme_name
        self._update_theme_button()

    def _update_theme_button(self) -> None:
        self.theme_button.setText(
            "Açık temaya geç" if self.theme_name == "dark" else "Koyu temaya geç"
        )

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.session_controller.shutdown()
        event.accept()

    def _select_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setChecked(position == index)
