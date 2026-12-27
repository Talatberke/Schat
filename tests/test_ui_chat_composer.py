"""İstek 5: sohbet yazma alanı, emoji seçici ve mesaj eylemleri testleri."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton

from desktop.widgets.emoji_picker import EmojiPickerPopup, all_emojis
from desktop.widgets.message_actions import build_message_context_menu
from desktop.windows.main_window import MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_composer_has_emoji_and_photo_buttons_and_no_legacy_top_buttons() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    assert win.emoji_button.accessibleName() == "Emoji seç"
    assert win.photo_button.accessibleName() == "Fotoğraf gönder"
    assert not hasattr(win, "edit_message_button")
    assert not hasattr(win, "delete_message_button")
    assert win.leave_room_button is not None
    assert win.export_chat_button is not None
    all_button_texts = {b.text() for b in win.findChildren(QPushButton)}
    assert "Düzenle" not in all_button_texts
    assert "Sil" not in all_button_texts
    assert "Fotoğraf" not in all_button_texts
    win.close()
    app.processEvents()


def test_emoji_picker_search_and_insert_at_cursor() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    assert len(list(all_emojis())) >= 150

    win.message_input.setText("Selam !")
    win.message_input.setCursorPosition(6)
    win._insert_emoji("💜")
    assert win.message_input.text() == "Selam 💜!"

    picker = EmojiPickerPopup(win)
    picker.search_input.setText("kilit")
    app.processEvents()
    assert any(b.text() == "🔒" for b in picker._emoji_buttons)
    picker._choose("🔒")
    assert picker._recent[0] == "🔒"
    picker.clear_recent()
    assert picker._recent == []
    win.close()
    app.processEvents()


def test_message_context_menu_respects_ownership_and_image_rules() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    noop = lambda: None

    own_text = build_message_context_menu(
        win, mine=True, is_image=False, can_copy=True, on_edit=noop, on_delete=noop, on_copy=noop
    )
    assert [a.text() for a in own_text.actions() if not a.isSeparator()] == [
        "Düzenle",
        "Sil",
        "Kopyala",
    ]

    own_image = build_message_context_menu(
        win, mine=True, is_image=True, can_copy=True, on_edit=noop, on_delete=noop, on_copy=noop
    )
    assert [a.text() for a in own_image.actions() if not a.isSeparator()] == [
        "Sil",
        "Açıklamayı kopyala",
    ]

    peer_text = build_message_context_menu(
        win, mine=False, is_image=False, can_copy=True, on_edit=noop, on_delete=noop, on_copy=noop
    )
    assert [a.text() for a in peer_text.actions() if not a.isSeparator()] == ["Kopyala"]
    win.close()
    app.processEvents()
