"""Yerel emoji seçici popup bileşeni (ağ kullanmaz, son kullanılanlar RAM'dedir)."""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


# (emoji, arama anahtar kelimeleri — Türkçe + İngilizce)
EMOJI_CATEGORIES: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Gülümsemeler",
        [
            ("😀", "gülümseme mutlu smile grin"),
            ("😁", "sırıtma diş mutlu grin happy"),
            ("😂", "gülme kahkaha gözyaşı laugh lol"),
            ("🤣", "kahkaha yerlerde rofl laugh"),
            ("😃", "mutlu sevinçli happy smile"),
            ("😄", "neşeli gülümseme smile happy"),
            ("😅", "terli gülme rahatlama sweat smile"),
            ("😆", "kısık göz gülme laugh"),
            ("😉", "göz kırpma wink"),
            ("😊", "utangaç mutlu blush smile"),
            ("😋", "lezzetli yum"),
            ("😎", "havalı güneş gözlüğü cool sunglasses"),
            ("😍", "aşık kalp göz heart eyes love"),
            ("🥰", "sevgi kalpler love"),
            ("😘", "öpücük kiss"),
            ("😗", "öpücük kiss"),
            ("🙂", "hafif gülümseme slight smile"),
            ("🤗", "sarılma hug"),
            ("🤩", "yıldız göz hayran star eyes"),
            ("🤔", "düşünme thinking hmm"),
            ("🤨", "şüphe kaş raised eyebrow"),
            ("😐", "nötr düz neutral"),
            ("😑", "ifadesiz expressionless"),
            ("🙄", "göz devirme eye roll"),
            ("😏", "sinsi gülme smirk"),
            ("😣", "zorlanma persevere"),
            ("😥", "üzgün terli sad"),
            ("😮", "şaşırma wow open mouth"),
            ("🤐", "fermuar ağız sır zipper"),
            ("😴", "uyku yorgun sleep zzz"),
            ("😌", "huzurlu rahat relieved"),
            ("😛", "dil çıkarma tongue"),
            ("😜", "göz kırpma dil wink tongue"),
            ("🤤", "ağız sulanma drool"),
            ("😒", "memnuniyetsiz unamused"),
            ("😔", "kederli üzgün pensive sad"),
            ("😕", "kafası karışık confused"),
            ("🙃", "ters yüz upside down"),
            ("🫠", "erime utanç melting"),
            ("😲", "şok şaşkın astonished"),
            ("🙁", "mutsuz üzgün frown"),
            ("😖", "sıkıntılı confounded"),
            ("😞", "hayal kırıklığı disappointed"),
            ("😟", "endişeli worried"),
            ("😢", "ağlama gözyaşı cry sad"),
            ("😭", "hüngür ağlama sob cry"),
            ("😤", "kızgın burun huff angry"),
            ("😠", "kızgın sinirli angry"),
            ("😡", "öfkeli çok kızgın rage angry"),
            ("🤬", "küfür sansür angry"),
            ("😱", "çığlık korku scream shock"),
            ("😨", "korkmuş fearful"),
            ("😰", "endişeli soğuk ter anxious"),
            ("🥵", "sıcak hot"),
            ("🥶", "soğuk üşüme cold"),
            ("😳", "kızarmış şaşkın flushed"),
            ("🤪", "çılgın goofy crazy"),
            ("😵", "sersem dizzy"),
            ("🥳", "parti kutlama party celebrate"),
            ("🥺", "yalvarma masum pleading"),
            ("🥹", "duygusal gözyaşı holding back tears"),
            ("🤭", "kıkırdama giggle"),
            ("🤫", "şşş sessiz shush"),
            ("🫡", "selam salute"),
            ("🤫", "sessiz quiet"),
            ("🤓", "inek gözlük nerd"),
            ("🧐", "monokl inceleme monocle"),
            ("😇", "melek masum angel"),
            ("🤠", "kovboy cowboy"),
            ("🤡", "palyaço clown"),
            ("👻", "hayalet ghost"),
            ("💀", "kafatası skull dead"),
            ("🤖", "robot"),
            ("👽", "uzaylı alien"),
        ],
    ),
    (
        "El hareketleri",
        [
            ("👍", "beğen tamam evet ok thumbs up"),
            ("👎", "beğenme hayır thumbs down"),
            ("👏", "alkış clap bravo"),
            ("🙌", "yaşasın eller yukarı hooray"),
            ("👐", "açık eller open hands"),
            ("🤲", "dua avuç palms up"),
            ("🤝", "el sıkışma anlaşma handshake"),
            ("🙏", "teşekkür lütfen dua pray thanks"),
            ("✌️", "zafer barış peace victory"),
            ("🤞", "şans parmak çapraz crossed fingers"),
            ("🤟", "seni seviyorum love you"),
            ("🤘", "rock"),
            ("👌", "harika tamam ok"),
            ("🤌", "italyan pinched fingers"),
            ("🤏", "azıcık küçük pinch"),
            ("👈", "sol left point"),
            ("👉", "sağ right point"),
            ("👆", "yukarı up point"),
            ("👇", "aşağı down point"),
            ("☝️", "bir uyarı index up"),
            ("✋", "dur el el sallama hand stop"),
            ("👋", "merhaba el sallama wave hi hello"),
            ("🤙", "ara beni shaka call me"),
            ("💪", "güçlü kas strong muscle"),
            ("✍️", "yazma kalem write"),
            ("🫶", "kalp eller heart hands"),
            ("👊", "yumruk fist bump"),
            ("✊", "yumruk güç fist"),
        ],
    ),
    (
        "Kalpler",
        [
            ("❤️", "kırmızı kalp aşk sevgi red heart love"),
            ("🧡", "turuncu kalp orange heart"),
            ("💛", "sarı kalp yellow heart"),
            ("💚", "yeşil kalp green heart"),
            ("💙", "mavi kalp blue heart"),
            ("💜", "mor kalp schat purple heart"),
            ("🖤", "siyah kalp black heart"),
            ("🤍", "beyaz kalp white heart"),
            ("🤎", "kahverengi kalp brown heart"),
            ("🩷", "pembe kalp pink heart"),
            ("🩵", "açık mavi kalp light blue heart"),
            ("💔", "kırık kalp broken heart"),
            ("❣️", "kalp ünlem heart"),
            ("💕", "iki kalp two hearts"),
            ("💞", "dönen kalpler revolving hearts"),
            ("💓", "atan kalp beating heart"),
            ("💗", "büyüyen kalp growing heart"),
            ("💖", "parlak kalp sparkling heart"),
            ("💘", "oklu kalp cupid heart"),
            ("💝", "hediye kalp gift heart"),
            ("💟", "kalp süs heart decoration"),
            ("💋", "öpücük dudak kiss mark"),
            ("💯", "yüzde yüz harika hundred"),
            ("🔥", "ateş mükemmel fire hot"),
            ("✨", "parıltı yıldız sparkles"),
        ],
    ),
    (
        "Hayvanlar",
        [
            ("🐶", "köpek yavru dog puppy"),
            ("🐱", "kedi cat kitty"),
            ("🐭", "fare mouse"),
            ("🐹", "hamster"),
            ("🐰", "tavşan rabbit bunny"),
            ("🦊", "tilki fox"),
            ("🐻", "ayı bear"),
            ("🐼", "panda"),
            ("🐨", "koala"),
            ("🐯", "kaplan tiger"),
            ("🦁", "aslan lion"),
            ("🐮", "inek cow"),
            ("🐸", "kurbağa frog"),
            ("🐵", "maymun monkey"),
            ("🙈", "görmedim maymun see no evil"),
            ("🙉", "duymadım maymun hear no evil"),
            ("🙊", "bilmiyorum maymun speak no evil"),
            ("🐔", "tavuk chicken"),
            ("🐧", "penguen penguin"),
            ("🐦", "kuş bird"),
            ("🦆", "ördek duck"),
            ("🦅", "kartal eagle"),
            ("🦉", "baykuş owl"),
            ("🐺", "kurt wolf"),
            ("🦋", "kelebek butterfly"),
            ("🐝", "arı bee"),
            ("🐢", "kaplumbağa turtle"),
            ("🐍", "yılan snake"),
            ("🐬", "yunus dolphin"),
            ("🐳", "balina whale"),
            ("🐙", "ahtapot octopus"),
            ("🦄", "tek boynuz unicorn"),
        ],
    ),
    (
        "Yiyecek",
        [
            ("☕", "kahve sıcak çay coffee tea"),
            ("🍵", "çay yeşil tea"),
            ("🧋", "bubble tea boba"),
            ("🥤", "içecek soda drink"),
            ("🍕", "pizza"),
            ("🍔", "hamburger burger"),
            ("🍟", "patates kızartması fries"),
            ("🌭", "sosisli hotdog"),
            ("🥪", "sandviç sandwich"),
            ("🌮", "taco"),
            ("🍜", "ramen erişte noodle"),
            ("🍝", "makarna pasta"),
            ("🍣", "suşi sushi"),
            ("🥗", "salata salad"),
            ("🍳", "yumurta kahvaltı egg"),
            ("🥐", "kruvasan croissant"),
            ("🍞", "ekmek bread"),
            ("🧁", "kek muffin cupcake"),
            ("🍰", "pasta cake"),
            ("🎂", "doğum günü pastası birthday cake"),
            ("🍫", "çikolata chocolate"),
            ("🍪", "kurabiye cookie"),
            ("🍩", "donut"),
            ("🍦", "dondurma ice cream"),
            ("🍎", "elma apple"),
            ("🍌", "muz banana"),
            ("🍓", "çilek strawberry"),
            ("🍉", "karpuz watermelon"),
            ("🍇", "üzüm grapes"),
            ("🍒", "kiraz cherry"),
            ("🥑", "avokado avocado"),
            ("🍿", "patlamış mısır popcorn"),
        ],
    ),
    (
        "Nesneler",
        [
            ("🔒", "kilit güvenli şifre lock secure"),
            ("🔓", "açık kilit unlock"),
            ("🔑", "anahtar key"),
            ("🛡️", "kalkan güvenlik shield security"),
            ("💻", "bilgisayar laptop"),
            ("📱", "telefon phone mobile"),
            ("🎧", "kulaklık müzik headphones"),
            ("📷", "kamera fotoğraf camera photo"),
            ("🎥", "video kamera"),
            ("🎤", "mikrofon mic"),
            ("🎮", "oyun konsol game"),
            ("📚", "kitaplar books"),
            ("📝", "not yazma note memo"),
            ("📌", "raptiye iğne pin"),
            ("📎", "ataç paperclip"),
            ("💡", "ampul fikir idea bulb"),
            ("⏰", "saat alarm clock"),
            ("📅", "takvim calendar"),
            ("🎁", "hediye paket gift present"),
            ("🎉", "konfeti kutlama party"),
            ("🎊", "kutlama confetti"),
            ("🏆", "kupa ödül trophy win"),
            ("🎯", "hedef dart target"),
            ("🚀", "roket hız rocket"),
            ("✈️", "uçak airplane travel"),
            ("🚗", "araba car"),
            ("🏠", "ev home house"),
            ("🌙", "ay gece moon night"),
            ("☀️", "güneş sun"),
            ("🌈", "gökkuşağı rainbow"),
            ("⚡", "şimşek hız lightning"),
            ("🌧️", "yağmur rain"),
            ("❄️", "kar kış snow"),
        ],
    ),
    (
        "Semboller",
        [
            ("✅", "onay tamam check done yes"),
            ("❌", "çarpı iptal hayır cross no"),
            ("⚠️", "uyarı dikkat warning"),
            ("ℹ️", "bilgi info"),
            ("❓", "soru question"),
            ("❗", "ünlem exclamation"),
            ("⭐", "yıldız star"),
            ("🌟", "parlak yıldız glowing star"),
            ("💎", "elmas diamond"),
            ("🔔", "zil bildirim bell"),
            ("🔕", "sessiz bildirim kapalı mute"),
            ("🔄", "yenile dön refresh"),
            ("➕", "artı ekle plus"),
            ("➖", "eksi çıkar minus"),
            ("🎵", "müzik nota music"),
            ("🎶", "notalar şarkı music"),
            ("💬", "konuşma balonu chat message"),
            ("💭", "düşünce balonu thought"),
            ("🔴", "kırmızı nokta red circle"),
            ("🟠", "turuncu nokta orange circle"),
            ("🟡", "sarı nokta yellow circle"),
            ("🟢", "yeşil nokta green circle"),
            ("🔵", "mavi nokta blue circle"),
            ("🟣", "mor nokta purple circle"),
            ("⚫", "siyah nokta black circle"),
            ("⚪", "beyaz nokta white circle"),
            ("🏁", "bayrak bitiş flag"),
            ("🚩", "kırmızı bayrak red flag"),
        ],
    ),
]


def _dedupe_category(items: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[str] = set()
    result: list[tuple[str, str]] = []
    for emoji, keywords in items:
        if emoji in seen:
            continue
        seen.add(emoji)
        result.append((emoji, keywords))
    return result


EMOJI_CATEGORIES = [(name, _dedupe_category(items)) for name, items in EMOJI_CATEGORIES]


class EmojiPickerPopup(QFrame):
    """Dışarı tıklayınca veya Esc ile kapanan yerel emoji seçici."""

    emoji_selected = Signal(str)

    MAX_RECENT = 10
    COLUMNS = 8

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("emojiPicker")
        self.setFixedSize(336, 368)
        self._recent: list[str] = []
        self._active_category = EMOJI_CATEGORIES[0][0]
        self._emoji_buttons: list[QPushButton] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("emojiSearch")
        self.search_input.setPlaceholderText("Emoji ara…")
        self.search_input.setAccessibleName("Emoji ara")
        self.search_input.textChanged.connect(self._render_grid)
        root.addWidget(self.search_input)

        tabs_row = QHBoxLayout()
        tabs_row.setSpacing(4)
        self._category_buttons: dict[str, QPushButton] = {}
        tab_icons = {
            "Gülümsemeler": "😀",
            "El hareketleri": "👍",
            "Kalpler": "💜",
            "Hayvanlar": "🐱",
            "Yiyecek": "☕",
            "Nesneler": "🔒",
            "Semboller": "✅",
        }
        for name, _items in EMOJI_CATEGORIES:
            btn = QPushButton(tab_icons.get(name, "•"))
            btn.setObjectName("emojiTabButton")
            btn.setCheckable(True)
            btn.setToolTip(name)
            btn.setAccessibleName(name)
            btn.setFixedSize(36, 30)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, cat=name: self._select_category(cat))
            tabs_row.addWidget(btn)
            self._category_buttons[name] = btn
        tabs_row.addStretch(1)
        root.addLayout(tabs_row)

        self.recent_container = QWidget()
        recent_root = QVBoxLayout(self.recent_container)
        recent_root.setContentsMargins(0, 0, 0, 0)
        recent_root.setSpacing(4)
        recent_label = QLabel("Son kullanılanlar")
        recent_label.setObjectName("fieldLabel")
        recent_root.addWidget(recent_label)
        self.recent_row = QHBoxLayout()
        self.recent_row.setSpacing(2)
        recent_root.addLayout(self.recent_row)
        self.recent_container.setVisible(False)
        root.addWidget(self.recent_container)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(4)
        scroll.setWidget(self._grid_host)
        root.addWidget(scroll, 1)

        self._select_category(self._active_category)

    def clear_recent(self) -> None:
        """RAM'deki son kullanılan emoji listesini temizle."""
        self._recent.clear()
        self._render_recent()

    def show_above(self, anchor: QWidget) -> None:
        top_left = anchor.mapToGlobal(QPoint(0, -self.height() - 6))
        if top_left.y() < 12:
            top_left = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        self.move(top_left)
        self._render_recent()
        self.show()
        self.search_input.setFocus()

    def _select_category(self, category: str) -> None:
        self._active_category = category
        for name, btn in self._category_buttons.items():
            btn.setChecked(name == category)
        self._render_grid()

    def _matching_emojis(self) -> list[str]:
        query = self.search_input.text().strip().lower()
        if not query:
            for name, items in EMOJI_CATEGORIES:
                if name == self._active_category:
                    return [emoji for emoji, _kw in items]
            return []
        matches: list[str] = []
        seen: set[str] = set()
        for _name, items in EMOJI_CATEGORIES:
            for emoji, keywords in items:
                if emoji in seen:
                    continue
                if query in keywords.lower() or query in emoji:
                    seen.add(emoji)
                    matches.append(emoji)
        return matches

    def _clear_layout(self, layout: QGridLayout | QHBoxLayout) -> None:
        while layout.count():
            child = layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

    def _make_emoji_button(self, emoji: str) -> QPushButton:
        btn = QPushButton(emoji)
        btn.setObjectName("emojiCellButton")
        btn.setFixedSize(36, 36)
        btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setAccessibleName(f"Emoji {emoji}")
        btn.clicked.connect(lambda _checked=False, value=emoji: self._choose(value))
        return btn

    def _render_recent(self) -> None:
        self._clear_layout(self.recent_row)
        if not self._recent:
            self.recent_container.setVisible(False)
            return
        self.recent_container.setVisible(True)
        for emoji in self._recent:
            self.recent_row.addWidget(self._make_emoji_button(emoji))
        self.recent_row.addStretch(1)

    def _render_grid(self) -> None:
        self._clear_layout(self._grid)
        self._emoji_buttons.clear()
        emojis = self._matching_emojis()
        if not emojis:
            empty = QLabel("Eşleşen emoji bulunamadı.")
            empty.setObjectName("mutedText")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._grid.addWidget(empty, 0, 0, 1, self.COLUMNS)
            return
        for idx, emoji in enumerate(emojis):
            row, col = divmod(idx, self.COLUMNS)
            btn = self._make_emoji_button(emoji)
            self._grid.addWidget(btn, row, col)
            self._emoji_buttons.append(btn)

    def _choose(self, emoji: str) -> None:
        if emoji in self._recent:
            self._recent.remove(emoji)
        self._recent.insert(0, emoji)
        self._recent = self._recent[: self.MAX_RECENT]
        self._render_recent()
        self.emoji_selected.emit(emoji)
        self.close()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.search_input.hasFocus():
            if self._emoji_buttons:
                self._emoji_buttons[0].click()
                event.accept()
                return
        if event.key() == Qt.Key.Key_Down and self.search_input.hasFocus() and self._emoji_buttons:
            self._emoji_buttons[0].setFocus()
            event.accept()
            return
        super().keyPressEvent(event)


def all_emojis() -> Iterable[str]:
    """Tanımlı tüm benzersiz emojileri döndürür (testler için)."""
    seen: set[str] = set()
    for _name, items in EMOJI_CATEGORIES:
        for emoji, _kw in items:
            if emoji not in seen:
                seen.add(emoji)
                yield emoji
