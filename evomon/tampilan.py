"""Titik masuk TUI, menu awal dan navigasi beranda."""

from rich.align import Align
from rich.table import Table
from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Static
from .exceptions import RuleViolationError
from .sprites import sprite
from .komponen import (
    AKSEN, FormModal, KUNING, KonfirmasiModal, MAX_COINS, MIN_EVOLVE, PilihModal,
    REDUP, TERANG, TeksModal, WARNA_ELEMEN, aman, bar, bar_exp, daftar_menu, panel_statistik,
    status_evolusi, warna_hp,
)
from .aksi import AksiMixin
from .tim import ItemDaftar, TimModal
from .arena import BattleScreen, FormasiModal, layar_battle


class PembukaScreen(AksiMixin, Screen):
    """Pilih profil tanpa menghapus atau mengatur ulang progres siapa pun."""
    BINDINGS = [
        Binding("up,w,W", "geser(-1)", "Atas"),
        Binding("down,s,S", "geser(1)", "Bawah"),
        Binding("enter", "pilih", "Pilih"),
        Binding("q,Q", "keluar", "Keluar"),
    ]
    BARU = "Mulai Permainan Baru"
    LANJUT = "Lanjutkan Permainan"
    KELUAR = "Keluar"

    def __init__(self, service):
        super().__init__()
        self.service = service
        self.pilihan = 0
        self.profil = []
        self.opsi = (self.BARU, self.KELUAR)

    def compose(self):
        with Vertical(id="pembuka"):
            yield Static(Text("E V O M O N", style=f"bold {AKSEN}"), id="logo")
            gambar = Table.grid(padding=(0, 2))
            gambar.add_row(sprite("Fire"), sprite("Water"), sprite("Grass"))
            yield Static(Align.center(gambar), id="maskot")
            yield Static(id="opsi-awal")
            yield Static(id="info-awal")
        yield Static(Text("↑↓ Menu    Enter Pilih    Q Keluar", style=AKSEN), id="kunci-awal")

    def on_screen_resume(self):
        self.profil = list(self.service.daftar_trainer())
        self.opsi = ((self.BARU, self.LANJUT, self.KELUAR) if self.profil
                     else (self.BARU, self.KELUAR))
        self.pilihan = 1 if self.profil else 0
        self._gambar_menu()

    def _gambar_menu(self):
        daftar = daftar_menu(self.opsi, self.pilihan, 23)
        self.query_one("#opsi-awal").update(Align.center(daftar))
        info = {
            self.BARU: "Buat trainer baru. Progres lainnya tetap tersimpan." if self.profil
                       else "Buat trainer untuk memulai petualanganmu.",
            self.LANJUT: f"Pilih satu dari {len(self.profil)} trainer tersimpan.",
            self.KELUAR: "Tutup EvoMon.",
        }
        self.query_one("#info-awal").update(Text(info[self.opsi[self.pilihan]], style=REDUP))

    def action_geser(self, arah):
        if not self.sibuk:
            self.pilihan = (self.pilihan + arah) % len(self.opsi)
            self._gambar_menu()

    def action_pilih(self):
        if self.opsi[self.pilihan] == self.KELUAR:
            self.action_keluar()
        else:
            self._mulai(self._masuk)

    async def _masuk(self):
        if self.opsi[self.pilihan] == self.BARU:
            tid = await self.do_tambah_trainer()
        else:
            opsi = [(f"{t['nama']}  ·  {t['jumlah_evomon']} Evomon  ·  {t['coins']} coins",
                     t["id"]) for t in self.profil]
            tid = await self._pilih_modal("Lanjutkan Permainan", opsi)
        if tid is not None:
            await self._dialog(UtamaScreen(self.service, tid))

    def action_keluar(self):
        self.app.exit()


# ───────────────────────── beranda ─────────────────────────
class UtamaScreen(AksiMixin, Screen):
    BINDINGS = [
        Binding("up,w,W", "gerak(0,-1)", "Atas", show=False),
        Binding("down,s,S", "gerak(0,1)", "Bawah", show=False),
        Binding("left,a,A", "gerak(-1,0)", "Kiri", show=False),
        Binding("right,d,D", "gerak(1,0)", "Kanan", show=False),
        Binding("enter", "pilih", "Pilih"),
        Binding("1", "menu_tim", "Tim/Deck"),
        Binding("2", "menu_trainer", "Trainer"),
        Binding("3", "statistik", "Statistik"),
        Binding("escape", "pembuka", "Menu awal"),
        Binding("q,Q", "keluar", "Keluar"),
    ]

    def __init__(self, service, trainer_id):
        super().__init__()
        self.service = service
        self.trainer_id = trainer_id
        self.trainers, self.evs = {}, []
        self.pilihan = self.indeks = 0
        self.tim_aktif = []
        self.menu = []

    def _susun_menu(self):
        """Bentuk menu dari koleksi trainer aktif, termasuk anggota yang pingsan."""
        service = self.service
        keluar = ("Keluar", self.action_keluar, "Tutup EvoMon.")
        if self.trainer_id is None:
            return [
                ("Buat Trainer", self.action_menu_trainer, "Pilih nama untuk trainer pertamamu."),
                keluar,
            ]
        umum = [
            ("Trainer", self.action_menu_trainer, "Tambah, ganti, ubah nama, atau hapus trainer."),
            ("Statistik", self.action_statistik, "Cek kemenangan dan kekalahan trainer aktif."),
            keluar,
        ]
        if not self.tim_aktif:
            return [
                ("Tambah Evomon", self.action_menu_tim,
                 f"Rekrut Evomon pertama dengan {service.BIAYA_TAMBAH} coins."),
                *umum,
            ]
        return [
            ("Tim", self.action_menu_tim, "Kelola Evomon, jurus, dan jalur evolusi."),
            ("Battle liar", lambda: self._mulai(self._liar), "Lawan setara hingga 2 level lebih tinggi. Dapatkan 30–40 EXP."),
            ("Battle PvP", lambda: self._mulai(self._pvp), "Level disetarakan selama PvP. Petarung mendapat 30–40 EXP."),
            ("Evolusi", lambda: self._mulai(self._evolusi), f"Evolusi tersedia mulai Lv.{MIN_EVOLVE}."),
            ("Pulihkan", lambda: self._mulai(self._pulihkan_tim),
             f"Pulihkan HP seluruh tim dengan {service.BIAYA_PULIHKAN} coins."),
            *umum,
        ]

    # ---------- tampilan ----------
    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static("E V O M O N", id="judul")
            yield Static(id="info")
        with Horizontal(id="beranda"):
            yield Static(id="navigasi")
            yield Static(id="profil")
        yield Static(id="status")
        yield Static(id="footer")

    async def on_mount(self):
        await self.segarkan()

    def _beranda(self):
        nama_menu = [nama for nama, _, _ in self.menu]
        pemisah = {"Keluar"} if len(self.menu) > 2 else set()
        if self.tim_aktif:
            pemisah.add("Trainer")
        menu = daftar_menu(nama_menu, self.pilihan, 15, pemisah)
        self.query_one("#navigasi").update(menu)
        self.query_one("#status").update(Text(self.menu[self.pilihan][2], style=REDUP))
        if self.trainer_id is None:
            tombol = "↑↓ Menu   Enter Pilih   2 Buat trainer   Esc Awal   Q Keluar"
        elif not self.tim_aktif:
            tombol = "↑↓ Menu  Enter Pilih  1 Tambah  2 Trainer  3 Statistik   Esc Awal   Q Keluar"
        else:
            tombol = "↑↓ Menu   ←→ Evomon   Enter Pilih   3 Statistik   Esc Awal   Q Keluar"
        self.query_one("#footer").update(Text(tombol))
        self._profil()

    def _profil(self):
        tim = self.tim_aktif
        if not tim:
            if self.trainer_id is None:
                judul = "Selamat datang di EvoMon!"
                ajakan = "Buat trainer untuk memulai petualanganmu."
            else:
                judul = "Tim kamu masih kosong"
                ajakan = "Pilih Evomon pertamamu untuk bertarung."
            pesan = Text(justify="center")
            pesan.append(judul + "\n\n", style=f"bold {AKSEN}")
            pesan.append(ajakan, style=TERANG)
            self.query_one("#profil").update(pesan)
            return
        self.indeks %= len(tim)
        e = tim[self.indeks]
        el = e["elemen"]
        kartu = Table.grid()
        kartu.add_column(justify="center")
        if len(tim) > 1:
            kartu.add_row(Text(f"{self.indeks + 1} / {len(tim)}", style=REDUP))
        kartu.add_row(sprite(el, bool(e["sudah_evolusi"])))
        kartu.add_row(Text(""))
        kartu.add_row(Text.assemble((e["nama"], "bold"), (f"   Lv.{e['level']}", AKSEN)))
        kartu.add_row(Text.assemble((el, WARNA_ELEMEN[el]), (f"   ·   ATK {e['attack']}", REDUP)))
        hp, maks = e["hp"], e["max_hp"]
        kartu.add_row(Text.assemble("HP  ", bar(hp, maks, 14, warna_hp(hp / maks)),
                                    f"  {hp}/{maks}"))
        kartu.add_row(bar_exp(e, ringkas=True))
        kartu.add_row(status_evolusi(e) if hp else Text("Pingsan", style="bold red"))
        self.query_one("#profil").update(Align.center(kartu))

    def action_pilih(self):
        if self.menu and not self.sibuk:
            self.menu[self.pilihan][1]()

    def _status(self):
        t = Text()
        tr = self.trainers.get(self.trainer_id)
        if tr:
            t.append(tr["nama"], style=f"bold {TERANG}")
            t.append(f"    {tr['coins']}/{MAX_COINS} coins", style=KUNING)
        else:
            t.append("Belum ada trainer", style=REDUP)
        self.query_one("#info").update(t)
        self._beranda()

    async def segarkan(self, pilih_trainer=None):
        sebelumnya = self.trainer_id
        self.trainers = {t["id"]: t for t in self.service.daftar_trainer()}
        self.evs = list(self.service.daftar_evomon())
        if pilih_trainer in self.trainers:
            self.trainer_id = pilih_trainer
        elif self.trainer_id not in self.trainers:
            self.trainer_id = next(iter(self.trainers), None)
        self.tim_aktif = [e for e in self.evs if e["trainer_id"] == self.trainer_id]
        menu = self._susun_menu()
        if sebelumnya != self.trainer_id or len(menu) != len(self.menu):
            self.indeks = self.pilihan = 0
        self.menu = menu
        self._status()

    def _trainer_aktif(self):
        if self.trainer_id is None:
            raise RuleViolationError("Belum ada trainer — tekan 2 untuk membuat trainer")
        return self.trainer_id

    # ---------- gerak ----------
    def action_gerak(self, dx, dy):
        if self.sibuk or not self.menu:
            return
        self.pilihan = (self.pilihan + dy) % len(self.menu)
        if self.tim_aktif:
            self.indeks += dx
        self._beranda()

    async def _evolusi(self):
        tid = self._trainer_aktif()
        eid = await self.pilih_evomon(tid, "Pilih Evomon untuk Evolusi", self.indeks)
        if eid is not None and await self.do_evolusi(eid):
            await self.segarkan()

    # ---------- battle ----------
    async def _formasi(self, tid, lanjut=False):
        siap = self.service.susun_tim(tid)
        tim = [e for e in self.evs if e["trainer_id"] == tid]
        awal = tim[self.indeks]["id"] if tid == self.trainer_id and tim else None
        return await self._dialog(FormasiModal(siap, awal, lanjut))

    async def _pvp(self):
        a = self._trainer_aktif()
        lawan = [(f"{t['nama']}  ({t['jumlah_evomon']} Evomon)", t["id"])
                 for t in self.trainers.values() if t["id"] != a]
        if not lawan:
            raise RuleViolationError("Tambah satu trainer lagi untuk membuka PvP.")
        b = await self._pilih_modal("Pilih lawan PvP", lawan)
        if b is None:
            return
        kiri = await self._formasi(a, lanjut=True)
        if not kiri:
            return
        kanan = await self._formasi(b)
        if kanan:
            await self._tayangkan(self.service.battle_pvp(a, b, kiri, kanan))

    async def _liar(self):
        tid = self._trainer_aktif()
        ids = await self._formasi(tid)
        if ids:
            await self._tayangkan(self.service.battle_liar(tid, ids))


    async def _tayangkan(self, hasil):
        await self._dialog(layar_battle(hasil, self.service))
        await self.segarkan()

    # ---------- menu pintasan ----------
    def action_menu_tim(self):
        if self.trainer_id is not None:
            self._mulai(self._menu_tim)

    def action_menu_trainer(self):
        self._mulai(self._menu_trainer)

    def action_statistik(self):
        if self.trainer_id is not None:
            self._mulai(self._statistik)

    def action_pembuka(self):
        if not self.sibuk:
            self.dismiss()

    def action_keluar(self):
        self.app.exit()

    async def _menu_tim(self):
        tid = self._trainer_aktif()
        if not self.tim_aktif:
            if await self.do_tambah_evomon(tid):
                await self.segarkan()
            return
        awal = self.tim_aktif[self.indeks]["id"]
        modal = TimModal(self.service, tid, awal)
        await self._dialog(modal)
        if modal.item:
            self.indeks = modal.posisi
        await self.segarkan()

    async def _menu_trainer(self):
        if not self.trainers:
            await self._tambah_trainer()
            return
        opsi = [
            ("Ganti trainer aktif", self._ganti_trainer),
            ("Tambah Trainer", self._tambah_trainer),
            ("Ubah nama trainer", self._ubah_trainer),
            ("Hapus trainer aktif", self._hapus_trainer),
        ]
        if self.tim_aktif:
            opsi.append((f"Pulihkan seluruh tim ({self.service.BIAYA_PULIHKAN} coins)",
                         self._pulihkan_tim))
        fn = await self._pilih_modal("Trainer", opsi)
        if fn:
            await fn()

    async def _ganti_trainer(self):
        if not self.trainers:
            raise RuleViolationError("Belum ada trainer")
        opsi = [(f"{t['nama']}  ·  {t['jumlah_evomon']} Evomon  ·  {t['coins']}c", t["id"])
                for t in self.trainers.values()]
        tid = await self._pilih_modal("Ganti Trainer Aktif", opsi)
        if tid is not None:
            await self.segarkan(tid)
            self.app.notify(f"Giliran {aman(self.trainers[tid]['nama'])} memimpin tim!")

    async def _tambah_trainer(self):
        tid = await self.do_tambah_trainer()
        if tid:
            await self.segarkan(tid)

    async def _ubah_trainer(self):
        if await self.do_ubah_trainer(self._trainer_aktif()):
            await self.segarkan()

    async def _hapus_trainer(self):
        if await self.do_hapus_trainer(self._trainer_aktif()):
            self.trainer_id = None
            await self.segarkan()

    async def _pulihkan_tim(self):
        await self.do_pulihkan_tim(self._trainer_aktif())
        await self.segarkan()

    async def _statistik(self):
        tid = self._trainer_aktif()
        isi = panel_statistik(self.service.ambil_trainer(tid), self.service.statistik(tid))
        await self._dialog(TeksModal("Statistik pemain", isi, kecil=True))


class EvomonApp(App):
    TITLE = "Evomon"
    CSS_PATH = "style.tcss"
    ENABLE_COMMAND_PALETTE = False

    def __init__(self, service):
        super().__init__()
        self.service = service

    def on_mount(self):
        self.push_screen(PembukaScreen(self.service))


class Tampilan:
    def __init__(self, service):
        self.service = service

    def jalankan(self):
        EvomonApp(self.service).run()
