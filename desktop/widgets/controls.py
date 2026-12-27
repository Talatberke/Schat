"""Temaya uyumlu, dönen SVG ok ikonlu ve scroll-korumalı ComboBox bileşeni."""

from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QEvent, QPointF, QPropertyAnimation, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import QComboBox, QWidget


class StyledComboBox(QComboBox):
    """Kapalıyken fare tekerleğiyle değer değiştirmeyen, dönen chevron ikonlu ComboBox."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = "dark"
        self._hovered = False
        self._popup_open = False
        self._arrow_angle = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"arrowAngle", self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def _get_arrow_angle(self) -> float:
        return self._arrow_angle

    def _set_arrow_angle(self, value: float) -> None:
        self._arrow_angle = float(value)
        self.update()

    arrowAngle = Property(float, _get_arrow_angle, _set_arrow_angle)  # noqa: N815 - Qt Property

    def _animate_arrow(self, target_angle: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._arrow_angle)
        self._anim.setEndValue(target_angle)
        self._anim.start()

    def showPopup(self) -> None:  # noqa: N802 - Qt override
        self._popup_open = True
        self._animate_arrow(180.0)
        super().showPopup()

    def hidePopup(self) -> None:  # noqa: N802 - Qt override
        self._popup_open = False
        self._animate_arrow(0.0)
        super().hidePopup()

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 - Qt override
        # Liste kapalıyken tekerlek olayını yutma; üst kaydırma alanına (QScrollArea) ilet.
        if not self._popup_open and not (self.view() is not None and self.view().isVisible()):
            event.ignore()
            return
        super().wheelEvent(event)

    def event(self, ev: QEvent) -> bool:  # noqa: N802 - Qt override
        if ev.type() in (QEvent.Type.HoverEnter, QEvent.Type.Enter):
            self._hovered = True
            self.update()
        elif ev.type() in (QEvent.Type.HoverLeave, QEvent.Type.Leave):
            self._hovered = False
            self.update()
        return super().event(ev)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        dark = self._theme == "dark"
        if self._popup_open or self._hovered or self.hasFocus():
            color = QColor("#B16BFF" if dark else "#70408F")
        else:
            color = QColor("#A19CB3" if dark else "#6C6476")

        cx = self.width() - 18.0
        cy = self.height() / 2.0

        painter.translate(cx, cy)
        painter.rotate(self._arrow_angle)

        pen = QPen(color, 1.75, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline([QPointF(-4.5, -2.0), QPointF(0.0, 2.5), QPointF(4.5, -2.0)])
        painter.end()
