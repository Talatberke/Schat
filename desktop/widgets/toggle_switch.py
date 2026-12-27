"""Koyu/açık temada net okunan özel anahtar (toggle switch) bileşeni."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath, QPen, QWheelEvent
from PySide6.QtWidgets import QCheckBox, QWidget


class ToggleSwitch(QCheckBox):
    """QCheckBox uyumlu (toggled/isChecked/setChecked) modern toggle switch.

    Durum üç kanaldan birden anlaşılır: renk, başlık konumu ve onay işareti (✓).
    Fare tekerleğiyle (scroll) istemsiz değişmez; yalnızca tıklama veya Space/Enter ile değişir.
    """

    TRACK_WIDTH = 44
    TRACK_HEIGHT = 24
    MARGIN = 2

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._theme = "dark"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCheckable(True)
        self.setMinimumHeight(28)
        self.toggled.connect(self._sync_accessibility)
        self._sync_accessibility(self.isChecked())

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def _sync_accessibility(self, checked: bool) -> None:
        self.setAccessibleDescription("Açık" if checked else "Kapalı")
        self.update()

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 - Qt override
        # Sayfa kaydırılırken anahtarın istemsiz değişmesini önle.
        event.ignore()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.toggle()
            event.accept()
            return
        super().keyPressEvent(event)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        fm = self.fontMetrics()
        label_w = fm.horizontalAdvance(self.text()) + (10 if self.text() else 0)
        state_w = fm.horizontalAdvance("Kapalı") + 10
        width = self.TRACK_WIDTH + label_w + state_w + 16
        height = max(self.TRACK_HEIGHT + 4, fm.height() + 8)
        return QSize(width, height)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.sizeHint()

    def hitButton(self, pos) -> bool:  # noqa: N802 - Qt override
        return self.rect().contains(pos)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        dark = self._theme == "dark"
        checked = self.isChecked()
        enabled = self.isEnabled()

        if checked:
            track_color = QColor("#8E4DE0" if dark else "#75439A")
            track_border = QColor("#B16BFF" if dark else "#633581")
            knob_color = QColor("#FFFFFF")
            check_color = QColor("#7339BD" if dark else "#5D347B")
        else:
            track_color = QColor("#2A2433" if dark else "#D9D2E0")
            track_border = QColor("#564B66" if dark else "#AEA1BA")
            knob_color = QColor("#B8B0C2" if dark else "#FFFFFF")
            check_color = QColor("#00000000")

        if not enabled:
            track_color.setAlpha(120)
            knob_color.setAlpha(150)

        y = (self.height() - self.TRACK_HEIGHT) / 2
        track_rect = QRectF(2, y, self.TRACK_WIDTH, self.TRACK_HEIGHT)
        radius = self.TRACK_HEIGHT / 2

        if self.hasFocus():
            focus_pen = QPen(QColor("#C28AFF" if dark else "#674084"), 2)
            painter.setPen(focus_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(track_rect.adjusted(-2, -2, 2, 2), radius + 2, radius + 2)

        painter.setPen(QPen(track_border, 1))
        painter.setBrush(track_color)
        painter.drawRoundedRect(track_rect, radius, radius)

        knob_d = self.TRACK_HEIGHT - self.MARGIN * 2
        knob_x = (
            track_rect.right() - self.MARGIN - knob_d
            if checked
            else track_rect.left() + self.MARGIN
        )
        knob_rect = QRectF(knob_x, track_rect.top() + self.MARGIN, knob_d, knob_d)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(knob_color)
        painter.drawEllipse(knob_rect)

        if checked:
            path = QPainterPath()
            cx = knob_rect.center().x()
            cy = knob_rect.center().y()
            path.moveTo(cx - 4.0, cy + 0.2)
            path.lineTo(cx - 1.2, cy + 3.0)
            path.lineTo(cx + 4.3, cy - 3.0)
            pen = QPen(check_color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

        text_color = QColor("#F3F0F8" if dark else "#28232F")
        state_color = QColor("#D7B6FF" if dark else "#70468F") if checked else QColor("#9C94A6" if dark else "#706978")
        if not enabled:
            text_color.setAlpha(140)
            state_color.setAlpha(140)

        text_x = int(track_rect.right()) + 10
        text_rect = QRectF(text_x, 0, self.width() - text_x, self.height())
        if self.text():
            painter.setPen(text_color)
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self.text(),
            )
            label_w = self.fontMetrics().horizontalAdvance(self.text())
            state_rect = QRectF(text_x + label_w + 10, 0, self.width() - text_x - label_w - 10, self.height())
        else:
            state_rect = text_rect

        state_label = "Açık" if checked else "Kapalı"
        painter.setPen(state_color)
        painter.drawText(
            state_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            state_label,
        )
        painter.end()
