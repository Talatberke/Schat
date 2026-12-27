"""Fütüristik mikro-animasyonlar ve hafif atmosfer bileşenleri."""

from __future__ import annotations

import math

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QWidget


class PulseDot(QWidget):
    """Canlı şifreli oturum durumunu gösteren yavaş nefes alan nokta."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._active = False
        self._theme = "dark"
        self._phase = 0.0
        self.setFixedSize(14, 14)

        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        if self._active:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.09) % (2.0 * math.pi)
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(14, 14)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        if self._active:
            pulse = 0.5 + 0.5 * math.sin(self._phase)
            glow_color = QColor("#B16BFF" if self._theme == "dark" else "#75439A")
            glow_color.setAlpha(int(45 + 75 * pulse))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow_color)
            r_glow = 4.2 + 2.4 * pulse
            painter.drawEllipse(QPointF(cx, cy), r_glow, r_glow)

            core = QColor("#C68DFF" if self._theme == "dark" else "#75439A")
            painter.setBrush(core)
            painter.drawEllipse(QPointF(cx, cy), 3.2, 3.2)
        else:
            idle = QColor("#7E768A" if self._theme == "dark" else "#9A90A6")
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(idle)
            painter.drawEllipse(QPointF(cx, cy), 3.0, 3.0)
        painter.end()


class SpotlightFrame(QFrame):
    """Hover sırasında fare imlecini takip eden hafif mor kenarlık ışımalı kart."""

    def __init__(self, radius: float = 12.0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._radius = radius
        self._theme = "dark"
        self._hover_pos: QPointF | None = None
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def event(self, ev: QEvent) -> bool:  # noqa: N802 - Qt override
        t = ev.type()
        if t in (QEvent.Type.HoverMove, QEvent.Type.MouseMove):
            if hasattr(ev, "position"):
                self._hover_pos = ev.position()
                self.update()
        elif t in (QEvent.Type.HoverLeave, QEvent.Type.Leave):
            self._hover_pos = None
            self.update()
        return super().event(ev)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().paintEvent(event)
        if self._hover_pos is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)

        glow_color = QColor("#B16BFF" if self._theme == "dark" else "#75439A")
        grad = QRadialGradient(self._hover_pos, 150.0)
        c_center = QColor(glow_color)
        c_center.setAlpha(125 if self._theme == "dark" else 90)
        c_edge = QColor(glow_color)
        c_edge.setAlpha(0)
        grad.setColorAt(0.0, c_center)
        grad.setColorAt(1.0, c_edge)

        pen = QPen(grad, 1.4)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        painter.drawPath(path)
        painter.end()


class AmbientBackground(QWidget):
    """İnce nokta ızgara (dot grid) ve hafif köşe ışıması çizen arka plan kapsayıcısı."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = "dark"

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        w, h = float(self.width()), float(self.height())
        if w <= 0 or h <= 0:
            painter.end()
            return

        # Yumuşak ana degrade
        bg = QLinearGradient(0, 0, w, h)
        if self._theme == "dark":
            bg.setColorAt(0.0, QColor("#111016"))
            bg.setColorAt(0.65, QColor("#15121C"))
            bg.setColorAt(1.0, QColor("#1B1426"))
        else:
            bg.setColorAt(0.0, QColor("#F7F5F9"))
            bg.setColorAt(0.65, QColor("#F2EEF6"))
            bg.setColorAt(1.0, QColor("#ECE5F3"))
        painter.fillRect(self.rect(), bg)

        # Köşede çok hafif mor ambient ışıma
        ambient = QRadialGradient(QPointF(w * 0.88, h * 0.14), max(w, h) * 0.45)
        glow = QColor("#8E4DE0" if self._theme == "dark" else "#9E6AC9")
        glow.setAlpha(20 if self._theme == "dark" else 14)
        ambient.setColorAt(0.0, glow)
        glow_end = QColor(glow)
        glow_end.setAlpha(0)
        ambient.setColorAt(1.0, glow_end)
        painter.fillRect(self.rect(), ambient)

        # Çok düşük opaklıklı ince dot-grid (opacity ~ 0.04)
        dot_color = QColor(255, 255, 255, 11) if self._theme == "dark" else QColor(60, 40, 80, 10)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(dot_color)
        step = 28
        for x in range(14, int(w), step):
            for y in range(14, int(h), step):
                painter.drawRect(x, y, 1, 1)
        painter.end()


def animate_fade_in(widget: QWidget, duration_ms: int = 180) -> None:
    """Bileşeni kısa bir opacity animasyonuyla yumuşakça ekrana getirir."""
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)

    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _cleanup() -> None:
        if widget.graphicsEffect() is effect:
            widget.setGraphicsEffect(None)

    anim.finished.connect(_cleanup)
    widget._fade_anim = anim  # type: ignore[attr-defined]
    anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


class SlidingNavIndicator(QWidget):
    """Sol menüde aktif sekme arasında dikey eksende kayan mor vurgu göstergesi."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._theme = "dark"
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.hide()

    def set_theme(self, theme_name: str) -> None:
        self._theme = theme_name if theme_name in {"dark", "light"} else "dark"
        self.update()

    def move_to(self, target: QWidget, *, animate: bool = True) -> None:
        rect = target.geometry()
        if rect.isEmpty():
            return
        if not self.isVisible() or not animate:
            self.setGeometry(rect)
            self.show()
            self.lower()
            return
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(rect)
        self.lower()
        self.show()
        self._anim.start()

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self._theme == "dark":
            bg = QColor("#30213F")
            border = QColor("#5B3A75")
            accent = QColor("#B16BFF")
        else:
            bg = QColor("#E7DAF2")
            border = QColor("#CEB5E2")
            accent = QColor("#75439A")

        painter.setPen(QPen(border, 1))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 10, 10)

        # Sol kenarda ince mor vurgu şeridi
        bar = QRectF(rect.left() + 1.5, rect.top() + 8, 3.0, max(6.0, rect.height() - 16))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRoundedRect(bar, 1.5, 1.5)
        painter.end()
