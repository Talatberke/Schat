"""İlk PySide6 kabuğu: gizlilik odaklı navigasyon ve ekranlar."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from desktop.services.session_controller import SessionController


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
    def __init__(self) -> None:
        super().__init__()
        self.session_controller = SessionController(self)
        self.session_controller.status_changed.connect(self._on_status_changed)
        self.session_controller.session_started.connect(self._on_session_started)
        self.session_controller.session_stopped.connect(self._on_session_stopped)
        self.session_controller.sas_requested.connect(self._on_sas_requested)
        self.session_controller.message_received.connect(self._on_message_received)
        self.session_controller.message_sent.connect(self._on_message_sent)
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
            active_top.addWidget(self._secondary_button("Oturumdan ayrıl", self.session_controller.leave_room))
            active_layout.addLayout(active_top)
            self.chat_history = QPlainTextEdit()
            self.chat_history.setObjectName("chatHistory")
            self.chat_history.setReadOnly(True)
            self.chat_history.setPlaceholderText("Mesajlar yalnızca bu oturum açıkken bellekte tutulur.")
            active_layout.addWidget(self.chat_history, 1)
            composer = QHBoxLayout()
            self.message_input = QLineEdit()
            self.message_input.setPlaceholderText("Mesaj yaz…")
            self.message_input.returnPressed.connect(self._send_message)
            composer.addWidget(self.message_input, 1)
            composer.addWidget(self._action_button("Gönder", self._send_message))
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
            "settings": ("Görünüm", "Koyu tema etkin. Açık tema ve bildirim tercihleri sonraki adımda eklenecek."),
            "about": ("Schat Desktop", "Hesapsız kullanım · Geçici odalar · Açık kaynak\n\nArayüz geçişi geliştirme aşamasındadır."),
        }
        title, detail = info[page_id]
        self._card_heading(layout, title)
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
        if text:
            self.session_controller.send_message(text)
            self.message_input.clear()

    def _on_status_changed(self, text: str) -> None:
        self.statusBar().showMessage(text, 8000)

    def _on_session_started(self, room_code: str, is_host: bool) -> None:
        role = "Oda kurucusu" if is_host else "Katılımcı"
        self.active_room_label.setText(f"Oda  {room_code}  ·  {role}")
        self.chat_history.clear()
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

    def _on_message_received(self, sender: str, text: str, system: bool) -> None:
        prefix = "Sistem" if system else sender
        self.chat_history.appendPlainText(f"{prefix}: {text}")

    def _on_message_sent(self, text: str) -> None:
        self.chat_history.appendPlainText(f"Sen: {text}")

    def _set_session_badge(self, text: str) -> None:
        for badge in self.session_badges:
            badge.setText(text)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.session_controller.shutdown()
        event.accept()

    def _select_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setChecked(position == index)
