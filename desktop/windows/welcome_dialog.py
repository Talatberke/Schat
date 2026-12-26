"""İlk açılışta gösterilen karşılama ve gizlilik bilgilendirme ekranı."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class WelcomeDialog(QDialog):
    """Hesapsız, geçici oda modelini anlatan ilk açılış ekranı."""

    def __init__(self, theme_name: str = "dark", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Schat — Hoş geldiniz")
        self.setMinimumWidth(560)
        self.setMinimumHeight(420)
        self.result_action = "start"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(14)

        assets = Path(__file__).parents[1] / "assets"
        logo = QLabel()
        logo.setObjectName("brandLogo")
        mark = QPixmap(str(assets / ("brand_dark.png" if theme_name == "dark" else "brand_light.png")))
        logo.setPixmap(mark.scaled(210, 170, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(logo)

        eyebrow = QLabel("PRIVATE BY DEFAULT")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)

        title = QLabel("Geçici odalarda, hesapsız iletişim")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        body = QLabel(
            "Schat kalıcı profil, kişi listesi veya sohbet arşivi tutmaz.\n"
            "Mesajlar yalnızca oda açıkken bellekte durur; oda kapanınca temizlenir.\n\n"
            "Karşı tarafın güvenlik kodunu (SAS) doğrulamadan oturum başlamaz."
        )
        body.setObjectName("mutedText")
        body.setWordWrap(True)
        layout.addWidget(body)

        privacy = QLabel(
            "Gizlilik notu: RAM'de tutma tam silinme garantisi değildir; "
            "takas alanı, günlükler ve uç nokta güvenliği ayrı sorumluluktur."
        )
        privacy.setObjectName("mutedText")
        privacy.setWordWrap(True)
        layout.addWidget(privacy)
        layout.addStretch(1)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        create = QPushButton("Yeni oda oluştur")
        create.setObjectName("primaryButton")
        create.setAccessibleName("Yeni oda oluştur")
        create.clicked.connect(lambda: self._choose("create"))
        join = QPushButton("Odaya katıl")
        join.setObjectName("secondaryButton")
        join.setAccessibleName("Odaya katıl")
        join.clicked.connect(lambda: self._choose("join"))
        start = QPushButton("Başla")
        start.setObjectName("secondaryButton")
        start.clicked.connect(lambda: self._choose("start"))
        actions.addWidget(create)
        actions.addWidget(join)
        actions.addWidget(start)
        actions.addStretch(1)
        layout.addLayout(actions)

    def _choose(self, action: str) -> None:
        self.result_action = action
        self.accept()
