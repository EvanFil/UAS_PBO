"""Daftar anggota, detail Evomon dan pintasan pengelolaan tim."""

from rich.align import Align
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Label, ListItem, ListView, Static
from .exceptions import RuleViolationError
from .model import Trainer
from .sprites import sprite
from .komponen import (
    KUNING, MAX_COINS, MIN_EVOLVE, REDUP, TeksModal, panel_evomon, status_evolusi,
    teks_item,
)
from .aksi import AksiMixin


def panel_chain(r):
    e = r["elemen"]
    sudah = bool(r["sudah_evolusi"])
    g = Table.grid(padding=(0, 3))
    for _ in range(3):
        g.add_column(justify="center")
    g.add_row(sprite(e, False), Text("\n\n\n──────▶", style=KUNING), sprite(e, True))
    g.add_row(Text(r["nama"], style=f"bold {KUNING}" if not sudah else REDUP),
              Text(""),
              Text(f"{r['nama']} ★", style="bold #4ade80" if sudah else REDUP))
    g.add_row(Text("Bentuk Dasar", style=REDUP),
              Text(f"Syarat Lv. {MIN_EVOLVE}", style="#fb923c"),
              status_evolusi(r))
    return Align.center(g)


class ItemDaftar(ListItem):
    def __init__(self, d):
        label = Label(teks_item(d, False), classes="baris")
        super().__init__(label)
        self._label, self.d = label, d

    def aktifkan(self, aktif):
        self._label.update(teks_item(self.d, aktif))


class TimModal(AksiMixin, ModalScreen):
    BINDINGS = [
        Binding("escape,q", "tutup", "Tutup"),
        Binding("c,C", "rantai", "Jalur evolusi"),
        Binding("v,V", "anggota('evolusi')", "Evolusi"),
        Binding("h,H", "anggota('pulihkan')", "Pulihkan"),
        Binding("e,E", "tambah", "Tambah"),
        Binding("n,N", "anggota('ubah')", "Ubah nama"),
        Binding("x,X,delete", "anggota('hapus')", "Hapus"),
    ]

    def __init__(self, service, trainer_id, awal=None):
        super().__init__()
        self.service, self.trainer_id = service, trainer_id
        self.awal = awal
        self.item = None

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog lebar", id="tim-dialog"):
            yield Static(Text("Tim / Deck"), id="tim-judul", classes="dialog-title")
            with Horizontal(id="tim-body"):
                with Vertical(id="tim-kiri", classes="panel"):
                    yield ListView(id="tim-daftar")
                with VerticalScroll(id="tim-kanan"):
                    yield Static(id="tim-detail", classes="panel")
            yield Static(Text(f"V Evolusi · H Pulihkan ({self.service.BIAYA_PULIHKAN} coins) · E Tambah ({self.service.BIAYA_TAMBAH} coins) · N Ubah nama · "
                              "X Hapus · C Jalur evolusi · Enter menu · Esc tutup", style=REDUP),
                         classes="hint")

    async def on_mount(self):
        self.query_one("#tim-kiri").border_title = "Evomon"
        self.query_one("#tim-detail").border_title = "Detail"
        self.query_one("#tim-daftar").focus()
        await self.muat(self.awal)

    def action_rantai(self):
        if self.item:
            self.app.push_screen(TeksModal("Jalur evolusi", panel_chain(self.item.d)))

    async def muat(self, pilih=None):
        tr = self.service.ambil_trainer(self.trainer_id)
        self.query_one("#tim-judul", Static).update(
            Text(f"Tim {len(tr.team)}/{Trainer.MAX_TEAM} — {tr.name}   Coins {tr.coins}/{MAX_COINS}"))
        if pilih is None and self.item is not None:
            pilih = self.item.d["id"]
        tim = [e for e in self.service.daftar_evomon() if e["trainer_id"] == self.trainer_id]
        items = [ItemDaftar(e) for e in tim]
        lv = self.query_one("#tim-daftar", ListView)
        self.item = None
        await lv.clear()
        if not items:
            self.query_one("#tim-detail").update(
                Text(f"Tekan E untuk menambah Evomon ({self.service.BIAYA_TAMBAH} coins).", style=REDUP))
            return
        await lv.extend(items)
        idx = next((k for k, it in enumerate(items) if it.d["id"] == pilih), 0)
        lv.index = idx
        self._pilih(items[idx])

    def _pilih(self, item):
        if self.item is not None and self.item is not item and self.item.is_attached:
            self.item.aktifkan(False)
        self.posisi = self.query_one("#tim-daftar", ListView).index or 0
        self.item = item
        item.aktifkan(True)
        self.query_one("#tim-detail").update(panel_evomon(item.d))

    def on_list_view_highlighted(self, ev):
        if ev.item is not None and ev.list_view.id == "tim-daftar":
            self._pilih(ev.item)

    def on_list_view_selected(self, ev):
        if ev.item is not None:
            self._mulai(self._menu_aksi)

    def _eid(self):
        if self.item is None:
            raise RuleViolationError("Belum ada Evomon — tekan E untuk menambah")
        return self.item.d["id"]

    def _aksi_anggota(self):
        return {
            "evolusi": ("Evolusi", self.do_evolusi),
            "pulihkan": (f"Pulihkan HP ({self.service.BIAYA_PULIHKAN} coins)", self.do_pulihkan_evomon),
            "ubah": ("Ubah nama", self.do_ubah_evomon),
            "hapus": ("Hapus Evomon", self.do_hapus_evomon),
        }

    async def _menu_aksi(self):
        self._eid()
        opsi = [(label, kode) for kode, (label, _) in self._aksi_anggota().items()]
        kode = await self._pilih_modal(self.item.d["nama"], opsi)
        if kode:
            await self._terapkan(kode)

    async def _terapkan(self, kode):
        eid = self._eid()
        _, jalankan = self._aksi_anggota()[kode]
        if await jalankan(eid):
            if kode == "hapus":
                self.item = None
                eid = None
            await self.muat(eid)

    def action_anggota(self, kode):
        self._mulai(lambda: self._terapkan(kode))

    async def _tambah(self):
        eid = await self.do_tambah_evomon(self.trainer_id)
        if eid:
            await self.muat(eid)

    def action_tambah(self):
        self._mulai(self._tambah)

    def action_tutup(self):
        self.dismiss(None)
