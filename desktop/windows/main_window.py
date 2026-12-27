"""PySide6 ana pencere: gizlilik odaklı navigasyon, sohbet ve ayar ekranları."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QImage, QKeyEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from desktop import APP_VERSION
from desktop.services import chat_export
from desktop.services.font_service import DEFAULT_FONT_FAMILY, POPULAR_FONTS, FontService
from desktop.services.session_controller import SessionController
from desktop.widgets.controls import StyledComboBox
from desktop.widgets.effects import (
    AmbientBackground,
    PulseDot,
    SlidingNavIndicator,
    SpotlightFrame,
    animate_fade_in,
)
from desktop.widgets.emoji_picker import EmojiPickerPopup
from desktop.widgets.icons import svg_icon, svg_pixmap
from desktop.widgets.message_actions import (
    HoverVisibilityFilter,
    MessageHoverActions,
    build_message_context_menu,
)
from desktop.widgets.toggle_switch import ToggleSwitch
from desktop.windows.welcome_dialog import WelcomeDialog
from secretchat import config, media


NAV_ITEMS = (
    ("chat", "chat", "Sohbet"),
    ("security", "security", "Güvenlik durumu"),
    ("connection", "connection", "Bağlantı durumu"),
    ("settings", "settings", "Ayarlar"),
    ("about", "about", "Hakkında"),
)

GITHUB_REPO_URL = "https://github.com/Talatberke/Schat"
GITHUB_RELEASES_URL = "https://github.com/Talatberke/Schat/releases"

FONT_SIZES = tuple(range(12, 19))


class MainWindow(QMainWindow):
    _font_catalog_loaded = Signal(object)
    _font_download_finished = Signal(str, bool, str)  # family, ok, loaded_or_error

    def __init__(
        self,
        theme_name: str = "dark",
        font_service: FontService | None = None,
    ) -> None:
        super().__init__()
        self.theme_name = theme_name if theme_name in {"dark", "light"} else "dark"
        self.font_service = font_service or FontService()
        self.settings = QSettings("Schat", "Schat")
        self.font_size = max(12, min(18, int(self.settings.value("appearance/font_size", 14, type=int))))
        self.font_family = str(
            self.settings.value("appearance/font_family", DEFAULT_FONT_FAMILY) or DEFAULT_FONT_FAMILY
        )
        self._active_font_family = self.font_service.load_family(self.font_family)
        self._updating_font_combo = False
        self._session_active = False
        self._session_is_host = False
        self._current_room_code = ""
        self._current_members: list[str] = []
        self._hover_filters: list[HoverVisibilityFilter] = []
        self._security_log_empty_label: QLabel | None = None
        self._spotlight_cards: list[SpotlightFrame] = []
        self._pulse_dots: list[PulseDot] = []
        self._current_page_index = 0
        self._editing_message_id = ""
        self._room_code_visible = False

        self.session_controller = SessionController(self)
        self.session_controller.status_changed.connect(self._on_status_changed)
        self.session_controller.connection_state_changed.connect(self._on_connection_state_changed)
        self.session_controller.transport_changed.connect(self._on_transport_changed)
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
        self.session_controller.security_event.connect(self._on_security_event)
        self.session_controller.security_log_cleared.connect(self._on_security_log_cleared)

        self._font_catalog_loaded.connect(self._on_font_catalog_loaded)
        self._font_download_finished.connect(self._on_font_download_finished)

        self.setWindowTitle("Schat — Private communication")
        self.setWindowIcon(QIcon(str(self._asset_path("app_mark.png"))))
        self.connection_state = "disconnected"
        self.transport = "relay"
        self.resize(1180, 760)
        self.setMinimumSize(820, 560)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.sidebar_widget = self._build_sidebar()
        root_layout.addWidget(self.sidebar_widget)

        self.ambient_bg = AmbientBackground()
        self.ambient_bg.set_theme(self.theme_name)
        ambient_layout = QVBoxLayout(self.ambient_bg)
        ambient_layout.setContentsMargins(0, 0, 0, 0)
        ambient_layout.setSpacing(0)

        self.pages = QStackedWidget()
        self.pages.setObjectName("contentArea")
        for page_id, _, title in NAV_ITEMS:
            self.pages.addWidget(self._build_page(page_id, title))
        ambient_layout.addWidget(self.pages, 1)
        root_layout.addWidget(self.ambient_bg, 1)
        self.setCentralWidget(root)

        self.emoji_picker = EmojiPickerPopup(self)
        self.emoji_picker.emoji_selected.connect(self._insert_emoji)

        self._select_page(0, animate=False)
        self._refresh_security_summary()
        self._update_export_button_state()
        self._refresh_theme_icons()
        self.statusBar().showMessage("Hazır · Hesap gerekmiyor")

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(236)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(6)

        brand = QLabel()
        brand.setObjectName("brandLogo")
        brand.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        brand.setFixedHeight(102)
        layout.addWidget(brand)
        self.brand_logo = brand
        self._update_brand_logo()
        tagline = QLabel("PRIVATE BY DEFAULT")
        tagline.setObjectName("eyebrow")
        layout.addWidget(tagline)

        divider = QFrame()
        divider.setObjectName("sidebarDivider")
        divider.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(divider)

        self.nav_indicator = SlidingNavIndicator(sidebar)
        self.nav_indicator.set_theme(self.theme_name)

        self.nav_buttons: list[QPushButton] = []
        for index, (_page_id, _icon_name, label) in enumerate(NAV_ITEMS):
            button = QPushButton(f"  {label}")
            button.setObjectName("navButton")
            button.setAccessibleName(label)
            button.setCheckable(True)
            button.setIconSize(QSize(18, 18))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, i=index: self._select_page(i))
            self.nav_buttons.append(button)
            layout.addWidget(button)

        layout.addStretch(1)
        privacy = QFrame()
        privacy.setObjectName("privacyCard")
        privacy_layout = QVBoxLayout(privacy)
        privacy_layout.setContentsMargins(12, 10, 12, 10)
        privacy_layout.setSpacing(4)
        privacy_head = QHBoxLayout()
        privacy_head.setSpacing(6)
        self._privacy_lock_icon = QLabel()
        self._privacy_lock_icon.setFixedSize(16, 16)
        privacy_title = QLabel("Gizlilik varsayılan")
        privacy_title.setObjectName("privacyTitle")
        privacy_head.addWidget(self._privacy_lock_icon)
        privacy_head.addWidget(privacy_title)
        privacy_head.addStretch(1)
        privacy_text = QLabel("Sohbet geçmişi tutulmaz.\nYalnızca aktif oturumlar.")
        privacy_text.setObjectName("mutedText")
        privacy_text.setWordWrap(True)
        privacy_layout.addLayout(privacy_head)
        privacy_layout.addWidget(privacy_text)
        layout.addWidget(privacy)
        return sidebar

    def _build_page(self, page_id: str, title: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(14)

        top = QHBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        top.addWidget(heading)
        top.addStretch(1)

        badge_wrap = QFrame()
        badge_wrap.setObjectName("sessionBadgeContainer")
        badge_layout = QHBoxLayout(badge_wrap)
        badge_layout.setContentsMargins(10, 6, 12, 6)
        badge_layout.setSpacing(6)
        pulse = PulseDot(badge_wrap)
        pulse.set_theme(self.theme_name)
        self._pulse_dots.append(pulse)
        session_badge = QLabel("OTURUM YOK")
        session_badge.setObjectName("sessionBadge")
        badge_layout.addWidget(pulse)
        badge_layout.addWidget(session_badge)
        top.addWidget(badge_wrap, 0, Qt.AlignmentFlag.AlignTop)
        if not hasattr(self, "session_badges"):
            self.session_badges: list[QLabel] = []
        self.session_badges.append(session_badge)
        layout.addLayout(top)

        descriptions = {
            "chat": "Yeni bir geçici oda başlat veya paylaşılan kodla bir oturuma katıl. Geçmiş tutulmaz.",
            "security": "Canlı şifreleme özeti ve yalnızca RAM'de tutulan anlık güvenlik olayları.",
            "connection": "P2P veya relay bağlantı yolu, çekirdekten alınan gerçek durumla burada gösterilir.",
            "settings": "Görünüm, yazı tipi, bildirim ve gizlilik tercihleri bu cihazda yönetilir.",
            "about": "Schat, hesap zorunluluğu olmadan geçici oda iletişimi için geliştirilen açık kaynaklı bir masaüstü uygulamasıdır.",
        }
        intro = QLabel(descriptions[page_id])
        intro.setObjectName("pageIntro")
        intro.setWordWrap(True)
        intro.setMaximumWidth(720)
        layout.addWidget(intro)

        if page_id == "settings":
            container = QWidget()
            container.setObjectName("settingsContainer")
            container_layout = QVBoxLayout(container)
            container_layout.setContentsMargins(0, 0, 4, 8)
            container_layout.setSpacing(14)
            self._populate_settings_card(container_layout)
            container_layout.addStretch(1)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(container)
            layout.addWidget(scroll, 1)
            return page

        if page_id == "chat":
            self._populate_chat_page(layout)
            return page

        card = QFrame()
        card.setObjectName("contentCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 22, 24, 22)
        card_layout.setSpacing(13)
        self._populate_card(page_id, card_layout)

        if page_id in {"about", "security"}:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(card)
            layout.addWidget(scroll, 1)
        else:
            layout.addWidget(card)
            layout.addStretch(1)
        return page

    def _populate_card(self, page_id: str, layout: QVBoxLayout) -> None:
        if page_id == "security":
            self._populate_security_card(layout)
            return
        if page_id == "connection":
            self._card_heading(layout, "Henüz bağlantı kurulmadı")
            self.connection_detail = QLabel(
                "Mevcut çekirdek mesaj trafiğini MQTT/TLS relay üzerinden taşır."
            )
            self.connection_detail.setObjectName("mutedText")
            self.connection_detail.setWordWrap(True)
            layout.addWidget(self.connection_detail)
            return
        if page_id == "about":
            self._populate_about_card(layout)
            return

    def _populate_chat_page(self, layout: QVBoxLayout) -> None:
        self.session_views = QStackedWidget()

        # --- Aktif oda yokken: doğrudan "Yeni oda oluştur" ve "Odaya katıl" kartları ---
        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(0, 4, 0, 0)
        empty_layout.setSpacing(14)

        actions_grid = QHBoxLayout()
        actions_grid.setSpacing(16)

        create_card = SpotlightFrame(radius=14.0)
        create_card.setObjectName("chatActionCard")
        create_card.set_theme(self.theme_name)
        self._spotlight_cards.append(create_card)
        create_layout = QVBoxLayout(create_card)
        create_layout.setContentsMargins(24, 22, 24, 22)
        create_layout.setSpacing(12)
        self._card_heading(create_layout, "Yeni oda oluştur")
        create_desc = QLabel(
            "Geçici bir şifreli oda başlat. Oluşan 5 karakterli kodu yalnızca güvendiğin kişilerle paylaş."
        )
        create_desc.setObjectName("mutedText")
        create_desc.setWordWrap(True)
        create_layout.addWidget(create_desc)
        create_nick_label = self._muted("Takma ad (isteğe bağlı)")
        self.create_nickname = self._line_edit("Örn. Berke")
        self.create_nickname.setAccessibleName("Oda kurucusu takma adı, isteğe bağlı")
        create_nick_label.setBuddy(self.create_nickname)
        create_layout.addWidget(create_nick_label)
        create_layout.addWidget(self.create_nickname)
        create_layout.addStretch(1)
        create_btn = self._action_button("Yeni oda oluştur", self._create_room)
        self.create_room_button = create_btn
        create_layout.addWidget(create_btn)

        join_card = SpotlightFrame(radius=14.0)
        join_card.setObjectName("chatActionCard")
        join_card.set_theme(self.theme_name)
        self._spotlight_cards.append(join_card)
        join_layout = QVBoxLayout(join_card)
        join_layout.setContentsMargins(24, 22, 24, 22)
        join_layout.setSpacing(12)
        self._card_heading(join_layout, "Odaya katıl")
        join_desc = QLabel(
            "Paylaşılan 5 karakterli davet kodunu girerek açık bir oturuma hemen bağlan."
        )
        join_desc.setObjectName("mutedText")
        join_desc.setWordWrap(True)
        join_layout.addWidget(join_desc)
        code_label = self._muted("Oda kodu")
        self.join_code = self._line_edit("5 karakterli kod", max_length=5)
        self.join_code.setObjectName("roomCodeInput")
        self.join_code.setAccessibleName("Beş karakterli oda kodu")
        code_label.setBuddy(self.join_code)
        join_layout.addWidget(code_label)
        join_layout.addWidget(self.join_code)
        join_nick_label = self._muted("Takma ad (isteğe bağlı)")
        self.join_nickname = self._line_edit("Örn. Berke")
        self.join_nickname.setAccessibleName("Katılımcı takma adı, isteğe bağlı")
        join_nick_label.setBuddy(self.join_nickname)
        join_layout.addWidget(join_nick_label)
        join_layout.addWidget(self.join_nickname)
        join_layout.addStretch(1)
        join_btn = self._secondary_button("Odaya katıl", self._join_room)
        self.join_room_button = join_btn
        join_layout.addWidget(join_btn)

        actions_grid.addWidget(create_card, 1)
        actions_grid.addWidget(join_card, 1)
        empty_layout.addLayout(actions_grid)
        empty_layout.addStretch(1)

        # --- Aktif oda varken: doğrudan sohbet görünümü ---
        active = QWidget()
        active_layout = QVBoxLayout(active)
        active_layout.setContentsMargins(0, 0, 0, 0)
        active_layout.setSpacing(10)
        active_top = QHBoxLayout()
        active_top.setSpacing(8)
        self.active_room_label = QLabel("Oda")
        self.active_room_label.setObjectName("cardTitle")
        active_top.addWidget(self.active_room_label)
        active_top.addStretch(1)
        active_layout.addLayout(active_top)

        room_area = QHBoxLayout()
        room_area.setSpacing(14)
        room_panel = QFrame()
        room_panel.setObjectName("sessionPanel")
        room_panel.setFixedWidth(196)
        room_panel_layout = QVBoxLayout(room_panel)
        room_panel_layout.setContentsMargins(15, 16, 15, 15)
        room_panel_layout.setSpacing(10)
        room_heading = QLabel("Oda bilgisi")
        room_heading.setObjectName("cardTitle")
        room_panel_layout.addWidget(room_heading)
        room_state = QLabel("●  GEÇİCİ OTURUM")
        room_state.setObjectName("roomState")
        room_panel_layout.addWidget(room_state)
        self.room_code_label = QLabel("Oda kodu bekleniyor")
        self.room_code_label.setObjectName("roomCodeLabel")
        self.room_code_label.setTextFormat(Qt.TextFormat.PlainText)
        room_panel_layout.addWidget(self.room_code_label)
        self.toggle_room_code_button = self._secondary_button(
            "Kodu göster", self._toggle_room_code_visibility
        )
        self.toggle_room_code_button.setAccessibleName("Oda kodunu göster veya gizle")
        self.toggle_room_code_button.setToolTip(
            "Ekran görüntülerinde oda kodunun görünmesini önlemek için varsayılan olarak gizlidir."
        )
        self.toggle_room_code_button.setVisible(False)
        room_panel_layout.addWidget(self.toggle_room_code_button)
        members_heading = QLabel("Katılımcılar")
        members_heading.setObjectName("fieldLabel")
        room_panel_layout.addWidget(members_heading)
        self.members_label = QLabel("Henüz katılımcı yok")
        self.members_label.setObjectName("mutedText")
        self.members_label.setTextFormat(Qt.TextFormat.PlainText)
        self.members_label.setWordWrap(True)
        room_panel_layout.addWidget(self.members_label)
        room_panel_layout.addStretch(1)

        self.export_chat_button = self._secondary_button("Sohbeti kaydet", self._export_chat)
        self.export_chat_button.setAccessibleName("Sohbeti kaydet")
        self.export_chat_button.setToolTip(
            "Aktif oturumdaki mesajları şifresiz düz metin veya JSON olarak cihazına kaydet."
        )
        self.export_chat_button.setEnabled(False)
        room_panel_layout.addWidget(self.export_chat_button)

        self.leave_room_button = self._secondary_button(
            "Oturumdan ayrıl", self.session_controller.leave_room
        )
        self.leave_room_button.setAccessibleName("Oturumdan ayrıl")
        room_panel_layout.addWidget(self.leave_room_button)

        room_privacy = QFrame()
        room_privacy.setObjectName("roomPrivacyCard")
        room_privacy_layout = QVBoxLayout(room_privacy)
        room_privacy_layout.setContentsMargins(11, 10, 11, 10)
        privacy_title = QLabel("Bellekte tutulur")
        privacy_title.setObjectName("privacyTitle")
        privacy_detail = QLabel("Oda kapanınca mesaj görünümü temizlenir.")
        privacy_detail.setObjectName("mutedText")
        privacy_detail.setWordWrap(True)
        room_privacy_layout.addWidget(privacy_title)
        room_privacy_layout.addWidget(privacy_detail)
        room_panel_layout.addWidget(room_privacy)
        room_area.addWidget(room_panel)

        conversation = QFrame()
        conversation.setObjectName("conversationPanel")
        conversation_layout = QVBoxLayout(conversation)
        conversation_layout.setContentsMargins(0, 0, 0, 0)
        conversation_layout.setSpacing(10)
        self.chat_history = QListWidget()
        self.chat_history.setObjectName("chatHistory")
        self.chat_history.setAccessibleName("Sohbet mesajları")
        self.chat_history.setAccessibleDescription(
            "Bu oturumdaki mesajlar. Kendi mesajının üzerine gelerek veya sağ tıklayarak düzenleyebilir veya silebilirsin."
        )
        self.chat_history.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.chat_history.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.chat_history.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.chat_history.customContextMenuRequested.connect(self._show_message_context_menu)
        self.chat_history.setToolTip("Mesajlar yalnızca bu oturum açıkken bellekte tutulur.")
        self.message_records: dict[str, dict[str, object]] = {}
        conversation_layout.addWidget(self.chat_history, 1)

        self.edit_banner = QFrame()
        self.edit_banner.setObjectName("editBanner")
        edit_banner_layout = QHBoxLayout(self.edit_banner)
        edit_banner_layout.setContentsMargins(12, 6, 8, 6)
        edit_banner_layout.setSpacing(8)
        edit_banner_label = QLabel("Mesaj düzenleniyor · Enter ile kaydet, Esc ile iptal")
        edit_banner_label.setObjectName("editBannerLabel")
        cancel_edit_btn = self._secondary_button("İptal", self._cancel_edit_mode)
        cancel_edit_btn.setAccessibleName("Düzenlemeyi iptal et")
        edit_banner_layout.addWidget(edit_banner_label)
        edit_banner_layout.addStretch(1)
        edit_banner_layout.addWidget(cancel_edit_btn)
        self.edit_banner.setVisible(False)
        conversation_layout.addWidget(self.edit_banner)

        composer = QHBoxLayout()
        composer.setSpacing(8)
        self.emoji_button = QPushButton()
        self.emoji_button.setObjectName("composerIconButton")
        self.emoji_button.setFixedSize(40, 40)
        self.emoji_button.setIconSize(QSize(18, 18))
        self.emoji_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.emoji_button.setToolTip("Emoji ekle")
        self.emoji_button.setAccessibleName("Emoji seç")
        self.emoji_button.clicked.connect(self._toggle_emoji_picker)
        composer.addWidget(self.emoji_button)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Mesaj yaz…")
        self.message_input.setMaxLength(config.MAX_MESSAGE_LENGTH)
        self.message_input.setAccessibleName("Mesaj yaz")
        self.message_input.returnPressed.connect(self._send_message)
        composer.addWidget(self.message_input, 1)

        self.photo_button = QPushButton()
        self.photo_button.setObjectName("composerIconButton")
        self.photo_button.setFixedSize(40, 40)
        self.photo_button.setIconSize(QSize(18, 18))
        self.photo_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.photo_button.setToolTip("Fotoğraf gönder")
        self.photo_button.setAccessibleName("Fotoğraf gönder")
        self.photo_button.clicked.connect(self._pick_and_send_image)
        composer.addWidget(self.photo_button)

        self.send_button = self._action_button("Gönder", self._send_message)
        composer.addWidget(self.send_button)
        conversation_layout.addLayout(composer)

        room_area.addWidget(conversation, 1)
        active_layout.addLayout(room_area, 1)
        self.session_views.addWidget(empty)
        self.session_views.addWidget(active)
        self.session_views.setCurrentIndex(0)
        layout.addWidget(self.session_views, 1)

    def _populate_security_card(self, layout: QVBoxLayout) -> None:
        self._card_heading(layout, "Oturum güvenlik özeti")
        self.security_detail = QLabel(
            "SAS doğrulaması tamamlanmadan Schat güvenli oturum kurulduğunu bildirmez."
        )
        self.security_detail.setObjectName("mutedText")
        self.security_detail.setWordWrap(True)
        layout.addWidget(self.security_detail)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.sec_encryption_value = self._add_summary_card(grid, 0, 0, "Şifreleme", "Oturum yok")
        self.sec_sas_value = self._add_summary_card(grid, 0, 1, "SAS doğrulaması", "Oturum yok")
        self.sec_members_value = self._add_summary_card(grid, 1, 0, "Katılımcılar", "Oturum yok")
        self.sec_rotation_value = self._add_summary_card(grid, 1, 1, "Anahtar rotasyonu", "0")
        self.sec_transport_value = self._add_summary_card(
            grid, 2, 0, "Taşıma", "MQTT/TLS relay (P2P etkin değil)", col_span=2
        )
        layout.addLayout(grid)

        self.sec_pending_label = QLabel("")
        self.sec_pending_label.setObjectName("privacyTitle")
        self.sec_pending_label.setVisible(False)
        self.sec_pending_label.setWordWrap(True)
        layout.addWidget(self.sec_pending_label)

        log_header = QHBoxLayout()
        log_title = QLabel("Anlık güvenlik günlüğü (yalnızca RAM)")
        log_title.setObjectName("cardTitle")
        log_header.addWidget(log_title)
        log_header.addStretch(1)
        self.clear_security_log_button = self._secondary_button(
            "Günlüğü temizle", self.session_controller.clear_security_log
        )
        self.clear_security_log_button.setAccessibleName("Güvenlik günlüğünü temizle")
        log_header.addWidget(self.clear_security_log_button)
        layout.addLayout(log_header)

        log_note = QLabel(
            "Mesaj içeriği, anahtar, oda sırrı, SAS kodu veya dosya yolu asla kaydedilmez. "
            "Oturum kapanınca günlük tamamen sıfırlanır."
        )
        log_note.setObjectName("mutedText")
        log_note.setWordWrap(True)
        layout.addWidget(log_note)

        self._security_log_empty_label = QLabel("Bu oturumda henüz güvenlik olayı yok.")
        self._security_log_empty_label.setObjectName("mutedText")
        layout.addWidget(self._security_log_empty_label)

        self.security_log_list = QListWidget()
        self.security_log_list.setObjectName("securityLogList")
        self.security_log_list.setAccessibleName("Anlık güvenlik günlüğü")
        self.security_log_list.setMinimumHeight(170)
        self.security_log_list.setMaximumHeight(280)
        layout.addWidget(self.security_log_list)

    def _add_summary_card(
        self,
        grid: QGridLayout,
        row: int,
        col: int,
        title: str,
        initial: str,
        *,
        col_span: int = 1,
    ) -> QLabel:
        frame = SpotlightFrame(radius=11.0)
        frame.setObjectName("summaryCard")
        frame.set_theme(self.theme_name)
        self._spotlight_cards.append(frame)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(14, 11, 14, 11)
        fl.setSpacing(4)
        t_lbl = QLabel(title)
        t_lbl.setObjectName("summaryCardTitle")
        v_lbl = QLabel(initial)
        v_lbl.setObjectName("summaryCardValue")
        v_lbl.setWordWrap(True)
        fl.addWidget(t_lbl)
        fl.addWidget(v_lbl)
        grid.addWidget(frame, row, col, 1, col_span)
        return v_lbl

    def _populate_settings_card(self, layout: QVBoxLayout) -> None:
        appearance = QGroupBox("Görünüm")
        appearance_layout = QVBoxLayout(appearance)
        appearance_layout.setSpacing(12)
        appearance_layout.addWidget(
            self._muted("Tema tercihi bu cihazda saklanır; koyu tema varsayılandır.")
        )
        self.theme_button = self._secondary_button("", self._toggle_theme)
        appearance_layout.addWidget(self.theme_button, 0, Qt.AlignmentFlag.AlignLeft)
        self._update_theme_button()

        size_row = QHBoxLayout()
        size_row.setSpacing(12)
        size_label = self._muted("Yazı tipi boyutu")
        self.font_size_combo = StyledComboBox()
        self.font_size_combo.set_theme(self.theme_name)
        self.font_size_combo.setMinimumWidth(112)
        self.font_size_combo.setAccessibleName("Yazı tipi boyutu")
        for size in FONT_SIZES:
            self.font_size_combo.addItem(f"{size} px", size)
        idx = self.font_size_combo.findData(self.font_size)
        self.font_size_combo.setCurrentIndex(idx if idx >= 0 else 2)
        self.font_size_combo.currentIndexChanged.connect(self._on_font_size_changed)
        size_label.setBuddy(self.font_size_combo)
        size_row.addWidget(size_label)
        size_row.addWidget(self.font_size_combo)
        size_row.addStretch(1)
        appearance_layout.addLayout(size_row)

        family_row = QHBoxLayout()
        family_row.setSpacing(12)
        family_label = self._muted("Yazı tipi ailesi (Google Fonts)")
        self.font_family_combo = StyledComboBox()
        self.font_family_combo.set_theme(self.theme_name)
        self.font_family_combo.setEditable(True)
        self.font_family_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.font_family_combo.setMinimumWidth(240)
        self.font_family_combo.setAccessibleName("Yazı tipi ailesi")
        self._populate_font_combo(self._initial_font_list())
        self.font_family_combo.activated.connect(self._on_font_family_selected)
        edit = self.font_family_combo.lineEdit()
        if edit is not None:
            edit.returnPressed.connect(self._on_font_family_entered)
        family_label.setBuddy(self.font_family_combo)
        self.fetch_fonts_button = self._secondary_button("Listeyi getir", self._fetch_font_catalog)
        self.fetch_fonts_button.setAccessibleName("Google Fonts listesini getir")
        self.fetch_fonts_button.setToolTip(
            "Google Fonts kataloğunu getir. Font dosyaları yalnızca seçildiğinde indirilir."
        )
        family_row.addWidget(family_label)
        family_row.addWidget(self.font_family_combo)
        family_row.addWidget(self.fetch_fonts_button)
        family_row.addStretch(1)
        appearance_layout.addLayout(family_row)

        self.font_status_label = QLabel("")
        self.font_status_label.setObjectName("mutedText")
        self.font_status_label.setWordWrap(True)
        self.font_status_label.setVisible(False)
        appearance_layout.addWidget(self.font_status_label)

        font_privacy = QLabel(
            "Seçtiğin Google Font anında indirilir ve bu cihazda önbelleğe alınır. "
            "Sistem fontları (ör. Segoe UI) ağ isteği yapmadan yüklenir."
        )
        font_privacy.setObjectName("mutedText")
        font_privacy.setWordWrap(True)
        appearance_layout.addWidget(font_privacy)
        layout.addWidget(appearance)

        notifications = QGroupBox("Bildirimler")
        notifications_layout = QVBoxLayout(notifications)
        notifications_layout.setSpacing(10)
        self.notifications_checkbox = ToggleSwitch(
            "Oturum dışındayken yeni mesaj bildirimi göster"
        )
        self.notifications_checkbox.set_theme(self.theme_name)
        self.notifications_checkbox.setAccessibleName("Masaüstü mesaj bildirimleri")
        self.notifications_checkbox.setChecked(
            self.settings.value("notifications/enabled", True, type=bool)
        )
        self.notifications_checkbox.toggled.connect(self._on_notifications_toggled)

        self.hide_preview_checkbox = ToggleSwitch("Bildirimde mesaj içeriğini gizle")
        self.hide_preview_checkbox.set_theme(self.theme_name)
        self.hide_preview_checkbox.setAccessibleName("Bildirimde mesaj içeriğini gizle")
        self.hide_preview_checkbox.setChecked(
            self.settings.value("notifications/hide_preview", True, type=bool)
        )
        self.hide_preview_checkbox.toggled.connect(self._on_hide_preview_toggled)

        notifications_layout.addWidget(self.notifications_checkbox)
        notifications_layout.addWidget(self.hide_preview_checkbox)
        notes = QLabel("Bildirim yalnızca işletim sistemi destekliyse gösterilir.")
        notes.setObjectName("mutedText")
        notes.setWordWrap(True)
        notifications_layout.addWidget(notes)
        layout.addWidget(notifications)

        privacy = QGroupBox("Gizlilik")
        privacy_layout = QVBoxLayout(privacy)
        privacy_layout.setSpacing(10)
        privacy_note = QLabel(
            "Kişi listesi, profil ve kalıcı sohbet arşivi tutulmaz. Mesajlar yalnızca "
            "aktif oturumda bellekte bulunur; RAM'de tutma tam silinme garantisi değildir."
        )
        privacy_note.setObjectName("mutedText")
        privacy_note.setWordWrap(True)
        privacy_layout.addWidget(privacy_note)
        privacy_layout.addWidget(
            self._secondary_button(
                "Karşılama ve gizlilik bilgisini yeniden göster", self._show_welcome
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )
        layout.addWidget(privacy)

    def _populate_about_card(self, layout: QVBoxLayout) -> None:
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        title = QLabel("Schat Desktop")
        title.setObjectName("cardTitle")
        self.about_version_badge = QLabel(f"v{APP_VERSION}")
        self.about_version_badge.setObjectName("versionBadge")
        self.about_version_badge.setAccessibleName(f"Sürüm {APP_VERSION}")
        header_row.addWidget(title)
        header_row.addWidget(self.about_version_badge)
        header_row.addStretch(1)
        layout.addLayout(header_row)

        subtitle = QLabel("Hesapsız kullanım · Geçici odalar · Açık kaynak · Beta")
        subtitle.setObjectName("mutedText")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        how_group = QGroupBox("Nasıl çalışır?")
        how_layout = QVBoxLayout(how_group)
        how_layout.setSpacing(6)
        bullets = (
            "• Hesap gerekmez; oda oluşturulur, 5 karakterli oda kodu paylaşılır ve karşı taraf bu kodla katılır.",
            "• El sıkışma: X25519 + HKDF-SHA256 → AES-256-GCM; mesajlar Ed25519 imzalı zarflarla taşınır.",
            "• Her iki taraf 6 haneli SAS kodunu doğrulamadan oda anahtarı dağıtılmaz.",
            "• Taşıma: şifreli zarflar MQTT/TLS relay üzerinden gider (P2P bu sürümde etkin değil).",
            "• Mesajlar varsayılan olarak RAM'de tutulur; oda kapanınca görünüm temizlenir (istersen cihazına dışa aktarabilirsin).",
        )
        for line in bullets:
            item = QLabel(line)
            item.setObjectName("mutedText")
            item.setWordWrap(True)
            how_layout.addWidget(item)
        layout.addWidget(how_group)

        links_group = QGroupBox("Bağlantılar")
        links_layout = QVBoxLayout(links_group)
        links_layout.setSpacing(6)
        self.github_link = QLabel(
            f'GitHub deposu: <a href="{GITHUB_REPO_URL}">{GITHUB_REPO_URL}</a>'
        )
        self.github_link.setObjectName("aboutLink")
        self.github_link.setTextFormat(Qt.TextFormat.RichText)
        self.github_link.setOpenExternalLinks(True)
        self.github_link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.github_link.setAccessibleName("GitHub deposu bağlantısı")
        self.github_link.setAccessibleDescription(GITHUB_REPO_URL)

        self.releases_link = QLabel(
            f'Sürüm notları / Releases: <a href="{GITHUB_RELEASES_URL}">{GITHUB_RELEASES_URL}</a>'
        )
        self.releases_link.setObjectName("aboutLink")
        self.releases_link.setTextFormat(Qt.TextFormat.RichText)
        self.releases_link.setOpenExternalLinks(True)
        self.releases_link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.releases_link.setAccessibleName("Sürüm notları bağlantısı")
        self.releases_link.setAccessibleDescription(GITHUB_RELEASES_URL)

        links_layout.addWidget(self.github_link)
        links_layout.addWidget(self.releases_link)
        layout.addWidget(links_group)

        notes_group = QGroupBox("Notlar ve sınırlamalar")
        notes_layout = QVBoxLayout(notes_group)
        notes_layout.setSpacing(4)
        for note in (
            "• Kod imzasız beta derlemesidir.",
            "• Bağımsız güvenlik denetimi henüz yapılmadı.",
            "• Mesajları RAM'de tutmak işletim sistemi takas dosyası gibi nedenlerle tam silinme garantisi değildir.",
        ):
            lbl = QLabel(note)
            lbl.setObjectName("mutedText")
            lbl.setWordWrap(True)
            notes_layout.addWidget(lbl)
        layout.addWidget(notes_group)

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

    # ------------------------------------------------------------ session flow

    def _create_room(self) -> None:
        self.statusBar().showMessage("Oda oluşturuluyor…")
        self.session_controller.create_room(self.create_nickname.text())

    def _join_room(self) -> None:
        self.statusBar().showMessage("Odaya bağlanılıyor…")
        self.session_controller.join_room(self.join_code.text(), self.join_nickname.text())

    def _send_message(self) -> None:
        text = self.message_input.text().strip()
        if not text:
            return
        if self._editing_message_id:
            target_id = self._editing_message_id
            self._cancel_edit_mode()
            self.session_controller.edit_message(target_id, text)
            return
        if self.send_button.isEnabled():
            self.send_button.setEnabled(False)
            self.session_controller.send_message(text)

    def _on_status_changed(self, text: str) -> None:
        self.statusBar().showMessage(text, 8000)

    def _on_connection_state_changed(self, state: str, detail: str) -> None:
        self.connection_state = state
        self._refresh_connection_detail(detail)
        if state == "reconnecting":
            self.statusBar().showMessage("Bağlantı yeniden kuruluyor…", 8000)
        elif state == "disconnected":
            self.statusBar().showMessage("Bağlantı kesildi", 8000)

    def _on_transport_changed(self, transport: str) -> None:
        self.transport = transport
        self._refresh_connection_detail()
        self._refresh_security_summary()

    def _refresh_connection_detail(self, detail: str = "") -> None:
        labels = {
            "connecting": "Bağlanıyor…",
            "connected": "Bağlandı",
            "reconnecting": "Yeniden bağlanıyor…",
            "disconnected": "Bağlantı kesildi",
        }
        transport = {
            "relay": "MQTT/TLS relay üzerinden şifreli zarf taşınır; P2P bu sürümde etkin değil.",
            "p2p": "P2P taşıma yolu etkin; relay yedek kanal olarak duruyor.",
        }.get(self.transport, "Taşıma yolu çekirdekten bildirilmedi.")
        state_text = labels.get(self.connection_state, self.connection_state)
        parts = [f"Durum: {state_text} · Kaynak: çekirdek", transport]
        if detail:
            parts.append(f"Ayrıntı: {detail}")
        self.connection_detail.setText("\n".join(parts))

    # ------------------------------------------------------------ security UI

    def _refresh_security_summary(self) -> None:
        summary = self.session_controller.get_security_summary()
        active = bool(summary["active"]) or self._session_active
        is_host = bool(summary["is_host"]) if summary["active"] else self._session_is_host
        transport = str(summary["transport"] or self.transport)

        if not active:
            self.sec_encryption_value.setText("Oturum yok")
            self.sec_sas_value.setText("Oturum yok")
            self.sec_members_value.setText("Oturum yok")
            self.sec_rotation_value.setText("0")
            self.sec_pending_label.setVisible(False)
        else:
            self.sec_encryption_value.setText(
                "Etkin · X25519 → HKDF-SHA256 → AES-256-GCM · Ed25519 imza"
            )
            member_count = len(self._current_members)
            total_peers = max(0, member_count - 1) if is_host else 1
            verified = int(summary["sas_verified_count"])
            status_map = {
                "verified": "Doğrulandı",
                "pending": "Bekliyor",
                "rejected": "Reddedildi",
                "none": "Doğrulama bekleniyor",
            }
            sas_label = status_map.get(str(summary["sas_status"]), "Bekliyor")
            self.sec_sas_value.setText(f"{sas_label} ({verified}/{total_peers})")
            role_text = "Oda kurucusu" if is_host else "Katılımcı"
            self.sec_members_value.setText(f"{member_count} aktif · {role_text}")
            self.sec_rotation_value.setText(str(summary["key_rotations"]))
            pending_nick = str(summary["pending_sas_nick"] or "")
            if pending_nick and is_host:
                self.sec_pending_label.setText(f"SAS onayı bekleniyor: {pending_nick}")
                self.sec_pending_label.setVisible(True)
            else:
                self.sec_pending_label.setVisible(False)

        self.sec_transport_value.setText(
            "P2P etkin" if transport == "p2p" else "MQTT/TLS relay (P2P etkin değil)"
        )

    def _on_security_event(self, _code: str, text: str, level: str) -> None:
        icons = {"info": "ℹ", "warning": "⚠", "security": "⛨"}
        icon = icons.get(level, "ℹ")
        stamp = datetime.now().strftime("%H:%M:%S")
        item = QListWidgetItem(f"{stamp}  {icon}  {text}")
        item.setData(Qt.ItemDataRole.UserRole, level)
        self.security_log_list.addItem(item)
        self.security_log_list.scrollToBottom()
        if self._security_log_empty_label is not None:
            self._security_log_empty_label.setVisible(False)
        self._refresh_security_summary()

    def _on_security_log_cleared(self) -> None:
        self.security_log_list.clear()
        if self._security_log_empty_label is not None:
            self._security_log_empty_label.setVisible(True)
        self._refresh_security_summary()

    # ------------------------------------------------------------ notifications

    def _on_notifications_toggled(self, enabled: bool) -> None:
        self.settings.setValue("notifications/enabled", enabled)

    def _on_hide_preview_toggled(self, enabled: bool) -> None:
        self.settings.setValue("notifications/hide_preview", enabled)

    def _show_welcome(self) -> None:
        welcome = WelcomeDialog(theme_name=self.theme_name, parent=self)
        welcome.exec()

    def _notify_message(self, sender: str, text: str) -> None:
        if not self.settings.value("notifications/enabled", True, type=bool):
            return
        if self.isActiveWindow() or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        if not hasattr(self, "_tray_icon"):
            self._tray_icon = QSystemTrayIcon(self.windowIcon(), self)
            self._tray_icon.show()
        hide_preview = self.settings.value("notifications/hide_preview", True, type=bool)
        body = "Yeni mesaj" if hide_preview or not text else text[:120]
        self._tray_icon.showMessage(
            f"Schat · {sender}", body, QSystemTrayIcon.MessageIcon.Information, 5000
        )

    # ------------------------------------------------------------ session UI

    def _toggle_room_code_visibility(self) -> None:
        self._room_code_visible = not self._room_code_visible
        self._refresh_room_code_display()

    def _refresh_room_code_display(self) -> None:
        if not self._session_active or not self._current_room_code:
            self.room_code_label.setText("Oda kodu bekleniyor")
            self.toggle_room_code_button.setVisible(False)
            self.toggle_room_code_button.setText("Kodu göster")
            self._set_session_badge("OTURUM YOK", active=False)
            return
        role = "Oda kurucusu" if self._session_is_host else "Katılımcı"
        display_code = self._current_room_code if self._room_code_visible else "•••••"
        self.active_room_label.setTextFormat(Qt.TextFormat.PlainText)
        self.active_room_label.setText(f"Oda  {display_code}  ·  {role}")
        self.room_code_label.setText(display_code)
        self.toggle_room_code_button.setVisible(True)
        self.toggle_room_code_button.setText("Kodu gizle" if self._room_code_visible else "Kodu göster")
        badge_text = self._current_room_code if self._room_code_visible else "AKTİF OTURUM"
        self._set_session_badge(badge_text, active=True)

    def _on_session_started(self, room_code: str, is_host: bool) -> None:
        self._session_active = True
        self._session_is_host = is_host
        self._current_room_code = room_code
        self._room_code_visible = False
        self._refresh_room_code_display()
        self.chat_history.clear()
        self.message_records.clear()
        self._hover_filters.clear()
        self.message_input.clear()
        self.session_views.setCurrentIndex(1)
        self.security_detail.setText(
            "Katılımcı güvenlik kodunu doğruladı. Mesaj içeriği uçtan uca şifrelenir."
            if not is_host
            else "Katılımcıların oda anahtarı almadan önce SAS kodunu doğrulaması gerekir."
        )
        self._refresh_connection_detail()
        self._refresh_security_summary()
        self._update_export_button_state()
        self._select_page(0)
        message = (
            "Oda hazır · Davet kodunu güvenli kanaldan paylaşın."
            if is_host
            else "Güvenlik kodu doğrulandı · Oturum başladı."
        )
        self.statusBar().showMessage(message, 8000)

    def _on_session_stopped(self) -> None:
        self._session_active = False
        self._session_is_host = False
        self._current_room_code = ""
        self._room_code_visible = False
        self._current_members = []
        self.session_views.setCurrentIndex(0)
        self.chat_history.clear()
        self.message_records.clear()
        self._hover_filters.clear()
        self._cancel_edit_mode()
        self.message_input.clear()
        self.emoji_picker.clear_recent()
        self.members_label.setText("Henüz katılımcı yok")
        self._refresh_room_code_display()
        self.security_detail.setText(
            "SAS doğrulaması tamamlanmadan Schat güvenli oturum kurulduğunu bildirmez."
        )
        self._refresh_connection_detail()
        self._refresh_security_summary()
        self._update_export_button_state()
        animate_fade_in(self.session_views.currentWidget(), duration_ms=180)
        self.statusBar().showMessage("Oturum kapandı; geçici mesajlar bellekten temizlendi.", 8000)

    def _on_sas_requested(self, role: str, value: str) -> None:
        if role == "host":
            nickname, _, code = value.partition(": ")
            title = "Katılımcıyı doğrula"
            prompt = (
                f"{nickname} ile bu güvenlik kodunu karşılaştırın:\n\n{code}\n\n"
                "Katılımcının odaya katılmasına izin verilsin mi?"
            )
        else:
            title = "Güvenlik kodunu doğrula"
            code = value.partition(": ")[2] or value
            prompt = (
                f"Karşı tarafla aynı kodu gördüğünüzü doğrulayın:\n\n{code}\n\n"
                "Onaylamadan oda anahtarı alınmayacak."
            )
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

    # ------------------------------------------------------------ composer / emoji

    def _toggle_emoji_picker(self) -> None:
        if self.emoji_picker.isVisible():
            self.emoji_picker.close()
        else:
            self.emoji_picker.show_above(self.emoji_button)

    def _insert_emoji(self, emoji: str) -> None:
        self.message_input.insert(emoji)
        self.message_input.setFocus()

    # ------------------------------------------------------------ messages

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
        if msg_id and identity in self.message_records:
            return
        record = {
            "sender": sender,
            "text": text,
            "mine": mine,
            "system": system,
            "image_b64": image_b64,
            "caption": caption,
            "edited": False,
            "deleted": False,
        }
        self.message_records[identity] = record
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, identity)
        item.setData(Qt.ItemDataRole.UserRole + 1, mine)
        self.chat_history.addItem(item)
        self._render_message(item, identity, record, animate=True)
        self.chat_history.scrollToBottom()
        self._update_export_button_state()

    def _render_message(
        self,
        item: QListWidgetItem,
        msg_id: str,
        record: dict[str, object],
        *,
        animate: bool = False,
    ) -> None:
        row = QWidget()
        row.setObjectName("messageRow")
        row.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(8, 3, 8, 3)
        row_layout.setSpacing(6)

        bubble = QFrame()
        bubble.setObjectName("messageBubbleMine" if record["mine"] else "messageBubble")
        bubble.setMaximumWidth(560)
        bubble.setMinimumWidth(84)
        layout = QVBoxLayout(bubble)
        layout.setContentsMargins(14, 10, 14, 11)
        layout.setSpacing(5)

        who = "Sen" if record["mine"] else str(record["sender"])
        if record.get("edited"):
            who = f"{who} · (düzenlendi)"
        meta = QLabel(who)
        meta.setObjectName("messageSender")
        meta.setTextFormat(Qt.TextFormat.PlainText)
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
                image_label.setAccessibleName(
                    str(record["caption"]).strip() or "Sohbet içinde paylaşılan fotoğraf"
                )
                layout.addWidget(image_label)
            except Exception:
                body = QLabel("[Fotoğraf görüntülenemedi]")
                body.setObjectName("messageText")
                layout.addWidget(body)

        body_text = str(record["caption"] or record["text"] or "")
        if body_text:
            body = QLabel(body_text)
            body.setObjectName("messageText")
            body.setTextFormat(Qt.TextFormat.PlainText)
            body.setWordWrap(True)
            layout.addWidget(body)

        if record["mine"]:
            actions = MessageHoverActions(
                can_edit=not bool(image_b64),
                on_edit=lambda _checked=False, mid=msg_id: self._edit_message_by_id(mid),
                on_delete=lambda _checked=False, mid=msg_id: self._delete_message_by_id(mid),
                theme_name=self.theme_name,
                parent=row,
            )
            hover_filter = HoverVisibilityFilter(actions, row)
            row.installEventFilter(hover_filter)
            self._hover_filters.append(hover_filter)
            row_layout.addStretch(1)
            row_layout.addWidget(actions, 0, Qt.AlignmentFlag.AlignVCenter)
            row_layout.addWidget(bubble)
        else:
            row_layout.addWidget(bubble)
            row_layout.addStretch(1)

        self.chat_history.setItemWidget(item, row)
        item.setSizeHint(row.sizeHint())
        if animate and self.isVisible():
            animate_fade_in(bubble, duration_ms=170)

    def _show_message_context_menu(self, pos: QPoint) -> None:
        item = self.chat_history.itemAt(pos) or self.chat_history.currentItem()
        if item is None:
            return
        msg_id = str(item.data(Qt.ItemDataRole.UserRole) or "")
        record = self.message_records.get(msg_id)
        if record is None:
            return
        is_image = bool(record.get("image_b64"))
        copy_text = str(record.get("caption") if is_image else record.get("text") or "")
        menu = build_message_context_menu(
            self,
            mine=bool(record.get("mine")),
            is_image=is_image,
            can_copy=bool(copy_text),
            on_edit=lambda _checked=False, mid=msg_id: self._edit_message_by_id(mid),
            on_delete=lambda _checked=False, mid=msg_id: self._delete_message_by_id(mid),
            on_copy=lambda _checked=False, txt=copy_text: self._copy_text(txt),
        )
        if not menu.isEmpty():
            menu.exec(self.chat_history.viewport().mapToGlobal(pos))

    def _copy_text(self, text: str) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None and text:
            clipboard.setText(text)
            self.statusBar().showMessage("Kopyalandı.", 3000)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape and self._editing_message_id:
            self._cancel_edit_mode()
            event.accept()
            return
        is_context_key = event.key() == Qt.Key.Key_Menu or (
            event.key() == Qt.Key.Key_F10 and bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        )
        if is_context_key and self.chat_history.hasFocus():
            item = self.chat_history.currentItem()
            if item is not None:
                rect = self.chat_history.visualItemRect(item)
                self._show_message_context_menu(rect.center())
                event.accept()
                return
        super().keyPressEvent(event)

    def _on_message_received(self, sender: str, text: str, system: bool, msg_id: str) -> None:
        if msg_id and msg_id in self.message_records:
            return
        self._add_message(sender, text, msg_id=msg_id, system=system)
        if not system:
            self._notify_message(sender, text)

    def _on_image_received(self, sender: str, image_b64: str, caption: str, msg_id: str) -> None:
        if msg_id and msg_id in self.message_records:
            return
        self._add_message(sender, "", msg_id=msg_id, image_b64=image_b64, caption=caption)
        self._notify_message(sender, caption or "[Fotoğraf]")

    def _on_message_send_finished(self, text: str, succeeded: bool, msg_id: str, sender: str) -> None:
        self.send_button.setEnabled(True)
        if succeeded:
            self._add_message(sender, text, msg_id=msg_id, mine=True)
            if self.message_input.text() == text:
                self.message_input.clear()
        else:
            self.statusBar().showMessage("Mesaj gönderilemedi; metin taslakta bırakıldı.", 8000)

    def _on_image_sent(
        self, msg_id: str, sender: str, image_b64: str, caption: str, _fmt: str
    ) -> None:
        self._add_message(
            sender, "", msg_id=msg_id, mine=True, image_b64=image_b64, caption=caption
        )
        if self.message_input.text().strip() == caption:
            self.message_input.clear()

    def _on_message_edited(self, sender: str, msg_id: str, text: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or record["sender"] != sender:
            return
        record["text"] = text
        record["image_b64"] = ""
        record["caption"] = ""
        record["edited"] = True
        item = self._find_message_item(msg_id)
        if item is not None:
            self._render_message(item, msg_id, record)

    def _on_message_deleted(self, sender: str, msg_id: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or record["sender"] != sender:
            return
        item = self._find_message_item(msg_id)
        if item is not None:
            self.chat_history.takeItem(self.chat_history.row(item))
        self.message_records.pop(msg_id, None)
        if self._editing_message_id == msg_id:
            self._cancel_edit_mode()
        self._update_export_button_state()
        self.statusBar().showMessage("Mesaj silindi.", 4000)

    def _on_members_changed(self, names: list[str]) -> None:
        self._current_members = list(names)
        self.members_label.setText("\n".join(names) if names else "Henüz katılımcı yok")
        self._refresh_security_summary()

    def _find_message_item(self, msg_id: str) -> QListWidgetItem | None:
        for index in range(self.chat_history.count()):
            item = self.chat_history.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == msg_id:
                return item
        return None

    def _edit_message_by_id(self, msg_id: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or not record.get("mine"):
            return
        if record.get("image_b64"):
            self.statusBar().showMessage(
                "Fotoğraf mesajları düzenlenemez; açıklama için yeni mesaj gönderin.", 6000
            )
            return
        self._editing_message_id = msg_id
        self.edit_banner.setVisible(True)
        self.send_button.setText("Kaydet")
        self.message_input.setText(str(record.get("text", "")))
        self.message_input.selectAll()
        self.message_input.setFocus()

    def _cancel_edit_mode(self) -> None:
        if not self._editing_message_id and not (hasattr(self, "edit_banner") and self.edit_banner.isVisible()):
            return
        self._editing_message_id = ""
        if hasattr(self, "edit_banner"):
            self.edit_banner.setVisible(False)
        if hasattr(self, "send_button"):
            self.send_button.setText("Gönder")
        if hasattr(self, "message_input"):
            self.message_input.clear()

    def _delete_message_by_id(self, msg_id: str) -> None:
        record = self.message_records.get(msg_id)
        if record is None or not record.get("mine"):
            return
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

    # ------------------------------------------------------------ chat export

    def _update_export_button_state(self) -> None:
        if hasattr(self, "export_chat_button"):
            self.export_chat_button.setEnabled(bool(self.message_records))

    def _export_chat(self) -> None:
        if not self.message_records:
            self.statusBar().showMessage("Kaydedilecek mesaj yok.", 5000)
            return
        answer = QMessageBox.warning(
            self,
            "Sohbeti kaydet",
            "Kaydedilen dosya şifrelenmeden (düz metin olarak) yalnızca bu cihazda seçtiğiniz "
            "konuma yazılır. Oda kapandığında uygulama belleği yine temizlenir. Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        default_name = f"schat-{self._current_room_code or 'oda'}.txt"
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Sohbeti kaydet",
            default_name,
            "Düz metin (*.txt);;JSON (*.json)",
        )
        if not path:
            return
        fmt = "json" if "json" in selected_filter.lower() or path.lower().endswith(".json") else "txt"
        if not path.lower().endswith(f".{fmt}"):
            path = f"{path}.{fmt}"
        try:
            chat_export.export_messages(
                path,
                self._current_room_code or "ODA",
                list(self.message_records.values()),
                fmt=fmt,
            )
        except OSError:
            QMessageBox.warning(
                self,
                "Kaydedilemedi",
                "Sohbet kaydedilemedi. Lütfen başka bir konum seçin.",
            )
            return
        self.session_controller.record_chat_exported()
        self.statusBar().showMessage("Sohbet kaydedildi.", 5000)

    # ------------------------------------------------------------ appearance / fonts

    def _initial_font_list(self) -> list[str]:
        items: list[str] = [DEFAULT_FONT_FAMILY]
        for name in list(POPULAR_FONTS) + self.font_service.cached_families():
            if name and name not in items:
                items.append(name)
        if self.font_family and self.font_family not in items:
            items.append(self.font_family)
        return items

    def _populate_font_combo(self, families: list[str]) -> None:
        self._updating_font_combo = True
        try:
            self.font_family_combo.clear()
            for family in families:
                self.font_family_combo.addItem(family)
            idx = self.font_family_combo.findText(self.font_family, Qt.MatchFlag.MatchFixedString)
            if idx >= 0:
                self.font_family_combo.setCurrentIndex(idx)
            else:
                self.font_family_combo.setCurrentText(self.font_family)
        finally:
            self._updating_font_combo = False

    def _on_font_size_changed(self, index: int) -> None:
        data = self.font_size_combo.itemData(index)
        if data is None:
            return
        self.font_size = max(12, min(18, int(data)))
        self.settings.setValue("appearance/font_size", self.font_size)
        self._apply_appearance_stylesheet()

    def _on_font_family_selected(self, index: int) -> None:
        if self._updating_font_combo:
            return
        family = self.font_family_combo.itemText(index).strip()
        self._apply_or_download_font(family)

    def _on_font_family_entered(self) -> None:
        if self._updating_font_combo:
            return
        family = self.font_family_combo.currentText().strip()
        self._apply_or_download_font(family)

    def _apply_or_download_font(self, family: str) -> None:
        if not family:
            return
        # Sistem fontları ağ isteği olmadan doğrudan uygulanır.
        if family == DEFAULT_FONT_FAMILY or self.font_service.is_system_font(family):
            self.font_family = family
            self._active_font_family = family
            self.settings.setValue("appearance/font_family", family)
            self._apply_appearance_stylesheet()
            self._set_font_status(f"{family} (sistem) uygulandı." if family != DEFAULT_FONT_FAMILY else "")
            return
        if self.font_service.cached_font_files(family):
            self._finish_apply_font(family)
            return
        self._set_font_status(f"{family} indiriliyor…")
        threading.Thread(
            target=self._download_font_worker,
            args=(family,),
            name="schat-font-download",
            daemon=True,
        ).start()

    def _download_font_worker(self, family: str) -> None:
        try:
            self.font_service.download_family(family)
        except Exception as exc:
            msg = str(exc) or "Yazı tipi indirilemedi; mevcut yazı tipi korundu."
            self._font_download_finished.emit(family, False, msg)
            return
        self._font_download_finished.emit(family, True, "")

    def _on_font_download_finished(self, family: str, ok: bool, error: str) -> None:
        if not ok:
            self._set_font_status(error or "Yazı tipi indirilemedi; mevcut yazı tipi korundu.")
            idx = self.font_family_combo.findText(self.font_family, Qt.MatchFlag.MatchFixedString)
            if idx >= 0:
                self._updating_font_combo = True
                try:
                    self.font_family_combo.setCurrentIndex(idx)
                finally:
                    self._updating_font_combo = False
            return
        self._finish_apply_font(family)

    def _finish_apply_font(self, family: str) -> None:
        loaded = self.font_service.load_family(family)
        self.font_family = family
        self._active_font_family = loaded
        self.settings.setValue("appearance/font_family", family)
        self._apply_appearance_stylesheet()
        self._set_font_status(f"{family} uygulandı.")

    def _fetch_font_catalog(self) -> None:
        self.fetch_fonts_button.setEnabled(False)
        self._set_font_status("Google Fonts listesi alınıyor…")
        threading.Thread(
            target=self._fetch_catalog_worker,
            name="schat-font-catalog",
            daemon=True,
        ).start()

    def _fetch_catalog_worker(self) -> None:
        names = self.font_service.list_catalog(fetch_remote=True)
        self._font_catalog_loaded.emit(names)

    def _on_font_catalog_loaded(self, names: object) -> None:
        self.fetch_fonts_button.setEnabled(True)
        catalog = list(names) if isinstance(names, (list, tuple)) else list(POPULAR_FONTS)
        merged = [DEFAULT_FONT_FAMILY] + [str(n) for n in catalog if n and n != DEFAULT_FONT_FAMILY]
        self._populate_font_combo(merged)
        self._set_font_status(f"{len(merged)} yazı tipi listelendi.")

    def _set_font_status(self, text: str) -> None:
        self.font_status_label.setText(text)
        self.font_status_label.setVisible(bool(text))

    def _apply_appearance_stylesheet(self) -> None:
        app = QApplication.instance()
        if app is None:
            return
        stylesheet = Path(__file__).parents[1] / "styles" / f"{self.theme_name}.qss"
        base_qss = stylesheet.read_text(encoding="utf-8")
        safe_family = (self._active_font_family or DEFAULT_FONT_FAMILY).replace('"', "").strip()
        override = (
            f'\nQWidget {{ font-family: "{safe_family}", "Segoe UI"; font-size: {self.font_size}px; }}\n'
        )
        app.setStyleSheet(base_qss + override)

    def _set_session_badge(self, text: str, *, active: bool = False) -> None:
        for badge in self.session_badges:
            badge.setText(text)
        for dot in self._pulse_dots:
            dot.set_active(active)

    @staticmethod
    def _asset_path(filename: str) -> Path:
        return Path(__file__).parents[1] / "assets" / filename

    def _update_brand_logo(self) -> None:
        filename = "brand_dark.png" if self.theme_name == "dark" else "brand_light.png"
        pixmap = QPixmap(str(self._asset_path(filename)))
        self.brand_logo.setPixmap(
            pixmap.scaled(
                118,
                96,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _refresh_theme_icons(self) -> None:
        dark = self.theme_name == "dark"
        nav_idle = "#9E96AB" if dark else "#6C6476"
        nav_active = "#D7B6FF" if dark else "#5D2E85"
        for btn, (_pid, icon_name, _label) in zip(self.nav_buttons, NAV_ITEMS):
            btn.setIcon(
                svg_icon(icon_name, color=nav_idle, active_color=nav_active, size=18, stroke_width=1.75)
            )
        if hasattr(self, "_privacy_lock_icon"):
            self._privacy_lock_icon.setPixmap(
                svg_pixmap("lock", color=nav_active, size=14, stroke_width=1.85)
            )
        composer_idle = "#CFC4DE" if dark else "#5D4573"
        composer_hover = "#C28AFF" if dark else "#70408F"
        if hasattr(self, "emoji_button"):
            self.emoji_button.setIcon(
                svg_icon("smile", color=composer_idle, active_color=composer_hover, size=19, stroke_width=1.7)
            )
        if hasattr(self, "photo_button"):
            self.photo_button.setIcon(
                svg_icon("camera", color=composer_idle, active_color=composer_hover, size=19, stroke_width=1.7)
            )

    def _toggle_theme(self) -> None:
        self._apply_theme("light" if self.theme_name == "dark" else "dark")

    def _apply_theme(self, theme_name: str) -> None:
        if theme_name not in {"dark", "light"}:
            return
        self.theme_name = theme_name
        self._apply_appearance_stylesheet()
        self.settings.setValue("appearance/theme", theme_name)
        self._update_theme_button()
        self._update_brand_logo()
        self.ambient_bg.set_theme(theme_name)
        self.nav_indicator.set_theme(theme_name)
        for dot in self._pulse_dots:
            dot.set_theme(theme_name)
        for card in self._spotlight_cards:
            card.set_theme(theme_name)
        self._refresh_theme_icons()
        if hasattr(self, "font_size_combo") and isinstance(self.font_size_combo, StyledComboBox):
            self.font_size_combo.set_theme(theme_name)
        if hasattr(self, "font_family_combo") and isinstance(self.font_family_combo, StyledComboBox):
            self.font_family_combo.set_theme(theme_name)
        if hasattr(self, "notifications_checkbox"):
            self.notifications_checkbox.set_theme(theme_name)
        if hasattr(self, "hide_preview_checkbox"):
            self.hide_preview_checkbox.set_theme(theme_name)

    def _update_theme_button(self) -> None:
        self.theme_button.setText(
            "Açık temaya geç" if self.theme_name == "dark" else "Koyu temaya geç"
        )

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        QTimer.singleShot(
            0, lambda: self.nav_indicator.move_to(self.nav_buttons[self._current_page_index], animate=False)
        )

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        if hasattr(self, "nav_indicator") and hasattr(self, "nav_buttons"):
            self.nav_indicator.move_to(self.nav_buttons[self._current_page_index], animate=False)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.emoji_picker.clear_recent()
        self.session_controller.shutdown()
        event.accept()

    def _select_page(self, index: int, *, animate: bool = True) -> None:
        self._current_page_index = index
        self.pages.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setChecked(position == index)
        if hasattr(self, "nav_indicator") and 0 <= index < len(self.nav_buttons):
            self.nav_indicator.move_to(self.nav_buttons[index], animate=animate and self.isVisible())
        if animate and self.isVisible():
            current = self.pages.currentWidget()
            if current is not None:
                animate_fade_in(current, duration_ms=160)
