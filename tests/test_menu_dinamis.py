"""Perpindahan menu melalui keyboard dengan database terpisah."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from evomon.database import Database
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import EvomonApp, PembukaScreen, TeksModal

AWAL = ["Buat Trainer", "Keluar"]
KOSONG = ["Tambah Evomon", "Trainer", "Statistik", "Keluar"]
LENGKAP = ["Tim", "Battle liar", "Battle PvP", "Evolusi",
           "Pulihkan", "Trainer", "Statistik", "Keluar"]


class MenuDinamisTest(IsolatedAsyncioTestCase):
    def setUp(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        self.s = EvomonService(Repository(db.conn))
        self.app = EvomonApp(self.s)

    def cek(self, daftar):
        self.assertEqual([nama for nama, _, _ in self.app.screen.menu], daftar)
        self.assertIn(self.app.screen.pilihan, range(len(daftar)))

    async def test_mulai_dan_hapus_terakhir(self):
        async with self.app.run_test(size=(80, 24)) as p:
            self.assertIsInstance(self.app.screen, PembukaScreen)
            await p.press("enter", "escape")
            self.assertIsInstance(self.app.screen, PembukaScreen)
            await p.press("enter", "e", "v", "a", "n", "enter")
            self.cek(KOSONG)
            await p.press("3")
            self.assertIsInstance(self.app.screen, TeksModal)
            await p.press("escape", "enter", "escape")
            self.cek(KOSONG)
            await p.press("enter", "a", "p", "i", "enter")
            self.cek(LENGKAP)
            self.assertEqual(self.s.ambil_trainer(self.app.screen.trainer_id).coins, 95)
            await p.press("1", "x", "y", "escape")
            self.cek(KOSONG)
            await p.press("2", "down", "down", "down", "enter", "y")
            self.cek(AWAL)

    async def test_ganti_trainer(self):
        a = self.s.tambah_trainer("A")
        b = self.s.tambah_trainer("B")
        self.s.tambah_evomon(a, "Air", "Water")
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            self.cek(LENGKAP)
            await p.press("2", "enter", "down", "enter")
            self.assertEqual(self.app.screen.trainer_id, b)
            self.cek(KOSONG)
            await p.press("2", "enter", "enter")
            self.assertEqual(self.app.screen.trainer_id, a)
            self.cek(LENGKAP)

    async def test_tim_pingsan(self):
        tid = self.s.tambah_trainer("A")
        eid = self.s.tambah_evomon(tid, "Air", "Water")
        e = self.s.ambil_evomon(eid)
        e.take_damage(e.max_hp)
        self.s.repo.simpan_perubahan([e])
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            self.cek(LENGKAP)
            await p.press(*(["down"] * 4), "enter")
            self.assertEqual(self.s.ambil_evomon(eid).hp, e.max_hp)

    async def test_saldo_kurang(self):
        tid = self.s.tambah_trainer("A", 4)
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            with patch.object(self.app, "notify", wraps=self.app.notify) as pesan:
                await p.press("enter")
                self.assertEqual(pesan.call_args.kwargs["title"], "Uang tidak mencukupi")
            self.cek(KOSONG)
            self.assertEqual(self.s.ambil_trainer(tid).coins, 4)
