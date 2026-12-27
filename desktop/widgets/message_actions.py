"""Kendi mesajları için hover ikonları ve bağlam menüsü yardımcıları."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QMenu, QPushButton, QWidget

from desktop.widgets.icons import svg_icon


class MessageHoverActions(QWidget):
    """Kendi mesaj satırına fareyle gelince görünen küçük Düzenle/Sil ikonları."""

    def __init__(
        self,
        *,
        can_edit: bool,
        on_edit: Callable[[], None],
        on_delete: Callable[[], None],
        theme_name: str = "dark",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("messageActions")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(4)

        icon_color = "#C7BDD4" if theme_name == "dark" else "#5D5368"
        hover_color = "#FFFFFF" if theme_name == "dark" else "#3D1F5A"
        danger_color = "#FF9EB2" if theme_name == "dark" else "#A6324B"

        self.edit_button: QPushButton | None = None
        if can_edit:
            edit_btn = QPushButton()
            edit_btn.setIcon(svg_icon("edit", color=icon_color, active_color=hover_color, size=14, stroke_width=1.8))
            edit_btn.setIconSize(QSize(14, 14))
            edit_btn.setObjectName("messageActionButton")
            edit_btn.setToolTip("Düzenle")
            edit_btn.setAccessibleName("Mesajı düzenle")
            edit_btn.setFixedSize(26, 26)
            edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            # QPushButton.clicked(bool) sinyalindeki checked argümanını yut.
            edit_btn.clicked.connect(lambda _checked=False: on_edit())
            layout.addWidget(edit_btn)
            self.edit_button = edit_btn

        delete_btn = QPushButton()
        delete_btn.setIcon(svg_icon("trash", color=icon_color, active_color=danger_color, size=14, stroke_width=1.8))
        delete_btn.setIconSize(QSize(14, 14))
        delete_btn.setObjectName("messageActionButtonDanger")
        delete_btn.setToolTip("Sil")
        delete_btn.setAccessibleName("Mesajı sil")
        delete_btn.setFixedSize(26, 26)
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # QPushButton.clicked(bool) sinyalindeki checked argümanını yut.
        delete_btn.clicked.connect(lambda _checked=False: on_delete())
        layout.addWidget(delete_btn)
        self.delete_button = delete_btn

        self.setVisible(False)


class HoverVisibilityFilter(QObject):
    """Mesaj satırı üzerinde fare hover olduğunda işlem ikonlarını gösterir."""

    def __init__(self, target_actions: QWidget, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._actions = target_actions

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        event_type = event.type()
        if event_type in (QEvent.Type.Enter, QEvent.Type.HoverEnter):
            self._actions.setVisible(True)
        elif event_type in (QEvent.Type.Leave, QEvent.Type.HoverLeave):
            self._actions.setVisible(False)
        return False


def build_message_context_menu(
    parent: QWidget,
    *,
    mine: bool,
    is_image: bool,
    can_copy: bool,
    on_edit: Callable[[], None],
    on_delete: Callable[[], None],
    on_copy: Callable[[], None],
) -> QMenu:
    """Mesaj türüne göre sağ tık / Menu tuşu bağlam menüsü üretir."""
    menu = QMenu(parent)
    if mine and not is_image:
        edit_action = menu.addAction("Düzenle")
        edit_action.triggered.connect(lambda _checked=False: on_edit())
    if mine:
        delete_action = menu.addAction("Sil")
        delete_action.triggered.connect(lambda _checked=False: on_delete())
    if can_copy:
        if mine:
            menu.addSeparator()
        label = "Açıklamayı kopyala" if is_image else "Kopyala"
        copy_action = menu.addAction(label)
        copy_action.triggered.connect(lambda _checked=False: on_copy())
    return menu
