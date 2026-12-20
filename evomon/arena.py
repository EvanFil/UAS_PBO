"""Pemilihan formasi, animasi dan ringkasan hasil battle."""

from rich.align import Align
from rich.console import Group
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import RichLog, Static
from .model import Evomon, Trainer
from .model.battle import Serangan
from .sprites import sprite
from .komponen import AKSEN, KUNING, MAX_COINS, NAVY, REDUP, TERANG, TeksModal, bar, warna_hp


def tim_dari(anggota):
    return [{"nama": e.name, "elemen": e.element, "level": e.level, "hp": e.hp,
             "max_hp": e.max_hp, "evo": e.sudah_evolusi} for e in anggota]


def ringkas_hasil(judul, menang, pemenang, hadiah, nominal, sebelum, total):
    t = Text()
    t.append("★ MENANG" if menang else "✖ KALAH",
             style="bold #4ade80" if menang else "bold #ef4444")
    t.append(f"   {judul}\n\n", style=REDUP)
    t.append("Pemenang: ", style=REDUP)
    t.append(f"{pemenang}\n\n", style=f"bold {KUNING}")
    if total is None:
        t.append("Tidak ada hadiah coins.", style=REDUP)
        return t
    t.append(f"Hadiah: +{hadiah} coins\n", style="bold #4ade80")
    t.append(f"Saldo {pemenang}: {sebelum} ➜ {total}/{MAX_COINS}\n", style=TERANG)
    if hadiah < nominal:
        t.append(f"Dibatasi maksimal {MAX_COINS} coins.", style="#fb923c")
    return t


class FormasiModal(ModalScreen):
    """Pilih satu atau beberapa petarung dalam urutan masuk arena."""
    BINDINGS = [
        Binding("up,w", "geser(-1)", "Atas"),
        Binding("down,s", "geser(1)", "Bawah"),
        Binding("space", "tandai", "Tandai"),
        Binding("a,A", "semua", "Semua"),
        Binding("enter", "mulai", "Lanjut"),
        Binding("escape", "batal", "Batal"),
    ]

    def __init__(self, trainer, awal=None, lanjut=False):
        super().__init__()
        self.nama = trainer.name
        self.tim = trainer.team
        self.pos = next((i for i, e in enumerate(self.tim) if e.id == awal), 0)
        self.urutan = []
        self.lanjut = lanjut

    def compose(self):
        with Vertical(classes="dialog", id="formasi"):
            yield Static(Text(f"Pilih petarung  /  {self.nama}"), classes="dialog-title")
            yield Static(id="anggota")
            yield Static(id="pilihan", classes="hint")
            aksi = "Lanjut" if self.lanjut else "Mulai"
            yield Static(Text(f"↑↓ Pilih   Spasi Tandai   A Semua   Enter {aksi}   Esc Batal",
                              style=REDUP), classes="hint")

    def on_mount(self):
        self._tampilkan()

    def _tampilkan(self):
        teks = Text()
        for i, e in enumerate(self.tim):
            nomor = self.urutan.index(e.id) + 1 if e.id in self.urutan else " "
            baris = f" [{nomor}] {e.name[:16]:16} {e.element:6} Lv.{e.level:<3} HP {e.hp}/{e.max_hp} "
            teks.append(baris, style=f"bold {NAVY} on {AKSEN}" if i == self.pos else TERANG)
            if i < len(self.tim) - 1:
                teks.append("\n")
        self.query_one("#anggota").update(teks)
        info = (f"{len(self.urutan)} dipilih · Nomor menunjukkan urutan bertarung."
                if self.urutan else "Enter untuk satu petarung. Spasi untuk menyusun tim.")
        self.query_one("#pilihan").update(Text(info, style=AKSEN))

    def action_geser(self, arah):
        self.pos = (self.pos + arah) % len(self.tim)
        self._tampilkan()

    def action_tandai(self):
        eid = self.tim[self.pos].id
        if eid in self.urutan:
            self.urutan.remove(eid)
        else:
            self.urutan.append(eid)
        self._tampilkan()

    def action_semua(self):
        self.urutan = [] if len(self.urutan) == len(self.tim) else [e.id for e in self.tim]
        self._tampilkan()

    def action_mulai(self):
        self.dismiss(self.urutan or [self.tim[self.pos].id])

    def action_batal(self):
        self.dismiss(None)


class BattleScreen(Screen):
    BINDINGS = [Binding("escape,enter,space", "lewati", "Lewati")]

    def __init__(self, judul, sisi_a, sisi_b, log, hasil):
        super().__init__()
        self.judul, self.log_data, self.hasil = judul, list(log), hasil
        self.sisi = [self._siapkan(sisi_a), self._siapkan(sisi_b)]
        self.i, self.selesai = 0, False

    @staticmethod
    def _siapkan(s):
        tim = [dict(e) for e in s["tim"]]
        pos = next((k for k, e in enumerate(tim) if e["hp"] > 0), 0)
        return {"nama": s["nama"], "tim": tim, "pos": pos}

    def compose(self) -> ComposeResult:
        yield Static(Text(f"⚔  {self.judul}", style=f"bold {KUNING}"), id="b-judul")
        with Horizontal(id="arena"):
            yield Static(id="sisiA", classes="panel kartu")
            yield Static(id="sisiB", classes="panel kartu")
        yield RichLog(id="b-log", wrap=True, highlight=False, markup=False)
        yield Static(Text("Enter / Esc: lewati animasi", style=REDUP), id="b-hint")

    def on_mount(self):
        self.query_one("#sisiA").border_title = self.sisi[0]["nama"]
        self.query_one("#sisiB").border_title = self.sisi[1]["nama"]
        self._gambar()
        self._timer = self.set_interval(0.7, self._langkah)

    def _kartu(self, k, balik):
        s = self.sisi[k]
        e = s["tim"][s["pos"]]
        lv = e.get("level")
        spr = sprite(e["elemen"], bool(e.get("evo")), balik)
        rasio = e["hp"] / e["max_hp"] if e["max_hp"] else 0
        nama = Text(e["nama"] + " · " + e["elemen"] + (f"  Lv.{lv}" if lv else ""), style=f"bold {KUNING}")
        status = Text(f"HP {e['hp']}/{e['max_hp']}" if e["hp"] else "PINGSAN",
                      style=TERANG if e["hp"] else "bold #ef4444")
        sisa = sum(1 for x in s["tim"] if x["hp"] > 0)
        info = Text(f"Tersisa {sisa}/{len(s['tim'])}", style=REDUP)
        return Align.center(Group(nama, spr, bar(e["hp"], e["max_hp"], 20,
                                                 warna_hp(rasio)), status, info))

    def _gambar(self):
        self.query_one("#sisiA").update(self._kartu(0, False))
        self.query_one("#sisiB").update(self._kartu(1, True))

    def _langkah(self):
        if self.i >= len(self.log_data):
            return self._akhir()
        baris = self.log_data[self.i]
        self.i += 1
        log = self.query_one("#b-log", RichLog)
        if isinstance(baris, Serangan):
            asal = self.sisi[1 - baris.sasaran]
            target = self.sisi[baris.sasaran]
            pen = asal["tim"][asal["pos"]]
            e = target["tim"][target["pos"]]
            e["hp"] = baris.sisa_hp
            if not e["hp"] and target["pos"] + 1 < len(target["tim"]):
                target["pos"] += 1
            log.write(Text(f"  {pen['nama']} ({pen['elemen']}) ➜ {baris.jurus} ➜ "
                           f"{e['nama']} ({e['elemen']})  ", style=TERANG)
                      + Text(f"-{baris.damage}", style="bold #ef4444"))
        elif baris.startswith("---"):
            log.write(Text(baris, style=REDUP))
        else:
            log.write(Text(baris, style=f"bold {KUNING}"))
        self._gambar()
        if self.i >= len(self.log_data):
            self._akhir()

    def _akhir(self):
        if self.selesai:
            return
        self.selesai = True
        self._timer.stop()
        self.app.push_screen(
            TeksModal("Hasil Battle", self.hasil,
                      "Enter / Esc untuk kembali ke menu", kecil=self.hasil.plain.count("\n") < 9),
            self._kembali_ke_menu)

    def _kembali_ke_menu(self, _hasil):
        # Textual menunggu nilai balik callback. Jangan kembalikan AwaitComplete
        # dari dismiss() saat callback berjalan di layar battle itu sendiri.
        self.dismiss(True)

    def action_lewati(self):
        if self.selesai:
            return
        while self.i < len(self.log_data) and not self.selesai:
            self._langkah()
        self._akhir()


def layar_battle(hasil, service):
    a, b = hasil.kiri, hasil.kanan
    pvp = isinstance(b, Trainer)
    judul = "Battle PvP" if pvp else "Battle Evomon Liar"
    kiri = {"nama": a.name, "tim": tim_dari(a.team)}
    kanan = {"nama": b.name if pvp else "Evomon liar",
             "tim": tim_dari(b.team if pvp else [b])}
    pemenang = a if hasil.menang else b
    nominal = service.HADIAH_PVP if pvp else service.HADIAH_LIAR
    teks = ringkas_hasil(judul, hasil.menang, pemenang.name, hasil.hadiah,
                         nominal, getattr(pemenang, "coins", 0), hasil.saldo)
    teks.append("\n\nEXP BATTLE", style=f"bold {AKSEN}")
    for trainer, nama, elemen, awal, naik, bonus in hasil.progres:
        pemilik = f"{trainer} · " if pvp else ""
        teks.append(f"\n{pemilik}{nama} ({elemen})  ")
        if awal == Evomon.MAX_LEVEL:
            teks.append("Lv.100 MAX", style=KUNING)
        else:
            teks.append(f"+{bonus} EXP", style="#67caff")
            if naik:
                teks.append(f"\n  ★ NAIK LEVEL!  Lv.{awal} → Lv.{naik.level}", style=f"bold {KUNING}")
                teks.append(f"\n  Max HP +{naik.tambahan_hp}  ·  Attack +{naik.tambahan_attack}", style=TERANG)
                teks.append(f"\n  HP pulih penuh!  {naik.max_hp}/{naik.max_hp}", style="bold #4ade80")
    if pvp:
        judul += f" · Arena Lv.{a.team[0].level}"
    return BattleScreen(judul, kiri, kanan, hasil.log, teks)
