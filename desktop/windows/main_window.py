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
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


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
            title = QLabel("Henüz aktif oturum yok")
            title.setObjectName("cardTitle")
            detail = QLabel("Bir oda oluştur veya davet koduyla katıl. Geçmiş sohbetler saklanmaz.")
            detail.setObjectName("mutedText")
            detail.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(detail)
            actions = QHBoxLayout()
            actions.addWidget(self._action_button("Yeni oda oluştur", lambda: self._select_page(1)))
            actions.addWidget(self._secondary_button("Odaya katıl", lambda: self._select_page(2)))
            actions.addStretch(1)
            layout.addLayout(actions)
            return

        if page_id == "create":
            self._card_heading(layout, "Yeni oda")
            layout.addWidget(self._muted("Takma ad (isteğe bağlı)"))
            layout.addWidget(self._line_edit("Örn. Berke"))
            layout.addWidget(self._action_button("Odayı oluştur", lambda: self._show_notice(layout, "Oda servisi sonraki entegrasyon adımında bağlanacak.")))
            return

        if page_id == "join":
            self._card_heading(layout, "Oda koduyla katıl")
            layout.addWidget(self._muted("Oda kodu"))
            code = self._line_edit("5 karakterli kod", max_length=5)
            code.setObjectName("roomCodeInput")
            layout.addWidget(code)
            layout.addWidget(self._muted("Takma ad (isteğe bağlı)"))
            layout.addWidget(self._line_edit("Örn. Berke"))
            layout.addWidget(self._action_button("Odaya katıl", lambda: self._show_notice(layout, "Oda servisi sonraki entegrasyon adımında bağlanacak.")))
            return

        info = {
            "security": ("Güvenlik durumu oturum açıldığında gösterilir", "SAS doğrulaması tamamlanmadan Schat güvenli oturum kurulduğunu bildirmez."),
            "connection": ("Henüz bağlantı kurulmadı", "Bağlantı yolu ancak çekirdek gerçek durumu bildirdiğinde gösterilir."),
            "settings": ("Görünüm", "Koyu tema etkin. Açık tema ve bildirim tercihleri sonraki adımda eklenecek."),
            "about": ("Schat Desktop", "Hesapsız kullanım · Geçici odalar · Açık kaynak\n\nArayüz geçişi geliştirme aşamasındadır."),
        }
        title, detail = info[page_id]
        self._card_heading(layout, title)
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

    def _show_notice(self, layout: QVBoxLayout, text: str) -> None:
        notice = QLabel(text)
        notice.setObjectName("noticeText")
        notice.setWordWrap(True)
        layout.addWidget(notice)

    def _select_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setChecked(position == index)
