"""Warna, panel status, notifikasi kesalahan dan dialog umum."""

from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, OptionList, Select, Static
from textual.widgets.option_list import Option
from .exceptions import (
    DatabaseError, DuplicateDataError, EvomonError, FullHPError, InsufficientCoinsError,
    RuleViolationError, TeamFullError, ValidationError,
)
from .model import KELAS_ELEMEN, EvolveMixin, Evomon, Trainer
from .sprites import sprite


NAVY, SLATE, KUNING = "#101014", "#484755", "#facc15"
AKSEN = "#b49aff"
REDUP, TERANG = "#94a3b8", "#e2e8f0"
BADGE = {"Fire": "#dc2626", "Water": "#2563eb", "Grass": "#16a34a"}
WARNA_ELEMEN = {"Fire": "#f97316", "Water": "#38bdf8", "Grass": "#4ade80"}
MAX_COINS = Trainer.MAX_COINS
MIN_EVOLVE = EvolveMixin.MIN_EVOLVE_LEVEL
LEBAR_DAFTAR = 17
JENIS_ERROR = [
    (DuplicateDataError, "Pilih nama lain"),
    (ValidationError, "Cek lagi isianmu"),
    (FullHPError, "Pemulihan dibatalkan"),
    (InsufficientCoinsError, "Uang tidak mencukupi"),
    (TeamFullError, "Tim penuh"),
    (RuleViolationError, "Belum bisa"),
    (DatabaseError, "Progres belum tersimpan"),
]


# ───────────────────────── helper tampilan ─────────────────────────
def aman(teks):
    return str(teks).replace("[", "(").replace("]", ")")


def lapor(app, e, judul=None):
    sev = "error"
    for kelas, j in JENIS_ERROR:
        if isinstance(e, kelas):
            judul = judul or j
            sev = "error" if kelas is DatabaseError else "warning"
            break
    if isinstance(e, DuplicateDataError):
        pesan = str(e)
    elif isinstance(e, DatabaseError) or not isinstance(e, EvomonError):
        pesan = "Coba lagi. Kalau masih gagal, buka ulang game."
    else:
        pesan = aman(e)
    app.notify(pesan, title=judul or "Aksi gagal", severity=sev, timeout=4)


def daftar_menu(nama_menu, pilihan, lebar, pemisah=()):
    """Beri sorotan pada pilihan aktif dan jarak sebelum kelompok menu."""
    menu = Text()
    for i, nama in enumerate(nama_menu):
        if i:
            menu.append("\n\n" if nama in pemisah else "\n")
        aktif = i == pilihan
        awalan = " › " if aktif else "   "
        warna = f"bold {NAVY} on {AKSEN}" if aktif else TERANG
        menu.append(awalan + nama.ljust(lebar), style=warna)
    return menu


def badge(elemen):
    return Text(f" {elemen} ", style=f"bold white on {BADGE[elemen]}")


def warna_hp(rasio):
    return "#22c55e" if rasio > 0.5 else "#eab308" if rasio > 0.2 else "#ef4444"


def bar(nilai, maks, lebar=14, warna=KUNING):
    n = round(lebar * min(nilai, maks) / maks) if maks else 0
    t = Text()
    t.append("█" * n, style=warna)
    t.append("░" * (lebar - n), style="#2d3a5a")
    return t


def baris_stat(label, nilai, maks, teks, warna, lebar=14):
    t = Text(f"{label:<8}", style=TERANG)
    t.append(f"{teks:<8}", style="bold")
    t.append_text(bar(nilai, maks, lebar, warna))
    return t


def bar_exp(r, ringkas=False):
    maks = Evomon.target_exp(r["level"])
    penuh = r["level"] >= Evomon.MAX_LEVEL
    nilai = maks if penuh else r["exp"]
    label = "MAX" if penuh else f"{nilai}/{maks}"
    warna = "#67caff"
    if ringkas:
        return Text.assemble("EXP ", bar(nilai, maks, 14, warna), f"  {label}")
    return baris_stat("EXP", nilai, maks, label, warna)


def power(r):
    return round(1.5 * r["attack"] + 0.5 * r["max_hp"] + 2.0 * r["level"], 1)


def status_evolusi(r):
    if r["sudah_evolusi"]:
        return Text("Sudah Evolusi ✓", style="bold #94a3b8")
    if r["level"] >= MIN_EVOLVE:
        return Text("Siap Evolusi ★", style="bold #4ade80")
    return Text(f"Belum Lv.{MIN_EVOLVE} (Lv.{r['level']}/{MIN_EVOLVE})", style="#fb923c")


def _baris(kiri, kanan, lebar=LEBAR_DAFTAR):
    ruang = lebar - len(kiri) - len(kanan)
    if ruang < 1:
        kiri = kiri[:max(1, lebar - len(kanan) - 1)]
        ruang = 1
    return kiri + " " * ruang + kanan


def teks_item(d, aktif):
    """Baris daftar Evomon (dipakai di Tim/Deck)."""
    ptr = "▶" if aktif else " "
    tanda = "✓ " if d["sudah_evolusi"] else "★ " if d["level"] >= MIN_EVOLVE else ""
    kanan = ("✖ " if d["hp"] == 0 else "") + tanda + f"Lv{d['level']}"
    t = Text(_baris(f"{ptr} {d['nama']}", kanan))
    if aktif:
        t.stylize("bold #000000 on #b49aff")
    else:
        t.stylize(TERANG if d["hp"] else "#f87171")

    t.append("\n  " + d["elemen"], style="#101014" if aktif else WARNA_ELEMEN[d["elemen"]])
    return t


def panel_evomon(r):
    """Renderable detail satu Evomon (dict dari service.daftar_evomon)."""
    info = Text()
    info.append(r["nama"], style=f"bold {KUNING}")
    info.append(f"   #{r['id']:04d}\n", style=REDUP)
    info.append("Trainer: ", style=REDUP)
    info.append(f"{r['trainer']}\n", style=TERANG)
    info.append("Tipe:    ", style=REDUP)
    info.append_text(badge(r["elemen"]))
    info.append(f"  Lv. {r['level']}\n\n", style="bold #fb923c")
    for nama, p in KELAS_ELEMEN[r["elemen"]].DEFAULT_MOVES:
        info.append("  ⚔ ", style=WARNA_ELEMEN[r["elemen"]])
        info.append(f"{nama:<12}", style=TERANG)
        info.append(f"P{p}\n", style=REDUP)
    info.append("\n")
    rasio = r["hp"] / r["max_hp"] if r["max_hp"] else 0
    hp_teks = f"{r['hp']}/{r['max_hp']}" if r["hp"] else "PINGSAN"
    info.append_text(baris_stat("HP", r["hp"], r["max_hp"], hp_teks,
                                warna_hp(rasio)))
    info.append("\n")
    info.append_text(bar_exp(r))
    info.append("\n")
    info.append_text(baris_stat("Attack", r["attack"], 100, str(r["attack"]), "#f59e0b"))
    info.append("\n")
    p = power(r)
    info.append_text(baris_stat("Power", p, 300, str(p), "#a78bfa"))
    grid = Table.grid(padding=(0, 3))
    grid.add_row(sprite(r["elemen"], bool(r["sudah_evolusi"])), info)
    return grid


# ───────────────────────── modal ─────────────────────────
class FormModal(ModalScreen):
    BINDINGS = [Binding("escape", "batal", "Batal")]

    def __init__(self, judul, fields):
        super().__init__()
        self.judul, self.fields = judul, fields

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(Text(self.judul), classes="dialog-title")
            for f in self.fields:
                yield Label(Text(f["label"]), classes="lbl")
                if f.get("pilihan"):
                    yield Select([(p, p) for p in f["pilihan"]], value=f["value"],
                                 allow_blank=False, id=f"f_{f['id']}")
                else:
                    yield Input(value=str(f.get("value", "")), id=f"f_{f['id']}")
            with Horizontal(classes="tombol"):
                yield Button("Simpan", variant="warning", id="ok")
                yield Button("Batal (Esc)", id="batal")

    def on_mount(self):
        for w in self.query(Input):
            w.focus()
            break

    def _kirim(self):
        self.dismiss({f["id"]: self.query_one(f"#f_{f['id']}").value
                      for f in self.fields})

    def on_button_pressed(self, ev):
        self._kirim() if ev.button.id == "ok" else self.dismiss(None)

    def on_input_submitted(self, ev):
        self._kirim()

    def action_batal(self):
        self.dismiss(None)


class KonfirmasiModal(ModalScreen):
    BINDINGS = [Binding("escape,n", "tidak", "Batal"), Binding("y", "ya", "Ya")]

    def __init__(self, pesan, judul="Konfirmasi"):
        super().__init__()
        self.pesan, self.judul = pesan, judul

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(Text(self.judul), classes="dialog-title")
            yield Static(self.pesan if isinstance(self.pesan, Text) else Text(self.pesan))
            with Horizontal(classes="tombol"):
                yield Button("Ya (Y)", variant="warning", id="ya")
                yield Button("Batal (Esc)", id="tidak")

    def on_button_pressed(self, ev):
        self.dismiss(ev.button.id == "ya")

    def action_ya(self):
        self.dismiss(True)

    def action_tidak(self):
        self.dismiss(False)


class PilihModal(ModalScreen):
    BINDINGS = [Binding("escape", "batal", "Batal")]

    def __init__(self, judul, opsi):
        super().__init__()
        self.judul, self.opsi = judul, opsi

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(Text(self.judul), classes="dialog-title")
            yield OptionList(*[Option(Text(" " + lbl), id=str(i))
                               for i, (lbl, _) in enumerate(self.opsi)])
            yield Static(Text("↑/↓ pilih · Enter OK · Esc batal", style=REDUP),
                         classes="hint")

    def on_option_list_option_selected(self, ev):
        self.dismiss(self.opsi[ev.option_index][1])

    def action_batal(self):
        self.dismiss(None)


class TeksModal(ModalScreen):
    BINDINGS = [Binding("escape,enter,q", "tutup", "Tutup")]

    def __init__(self, judul, isi, hint="Esc / Enter untuk menutup", kecil=False):
        super().__init__()
        self.judul, self.isi, self.hint, self.kecil = judul, isi, hint, kecil

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog" if self.kecil else "dialog lebar"):
            yield Static(Text(self.judul), classes="dialog-title")
            with VerticalScroll(classes="isi"):
                yield Static(self.isi)
            yield Static(Text(self.hint, style=REDUP), classes="hint")

    def action_tutup(self):
        self.dismiss(None)


def panel_statistik(tr, data):
    isi = Text()
    isi.append(tr.name, style=f"bold {AKSEN}")
    isi.append(f"   {tr.coins} coins\n", style=KUNING)
    isi.append(f"Tim {len(tr.team)}/{Trainer.MAX_TEAM}   ·   {sum(e.hp > 0 for e in tr.team)} siap bertarung\n\n")
    isi.append(f"{data['total']} battle   ·   {data['persen']:.1f}% kemenangan\n", style="bold")
    isi.append_text(bar(data["menang"], data["total"], 32, "#4ade80"))
    isi.append("\n\nMode          Main   Menang   Kalah\n", style=REDUP)
    for mode, (m, k) in [*data["mode"].items(), ("Total", (data["menang"], data["kalah"]))]:
        isi.append(f"{mode:<12}{m+k:6}{m:9}{k:8}\n", style="bold" if mode == "Total" else TERANG)
    if not data["total"]:
        isi.append("\nAyo mulai battle pertamamu!", style=AKSEN)
    return isi


# ───────────────────────── layar battle ─────────────────────────
