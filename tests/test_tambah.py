from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from evomon.database import Database
from evomon.exceptions import (DuplicateDataError, InsufficientCoinsError,
                               TeamFullError)
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import EvomonApp, TimModal


class TambahTest(IsolatedAsyncioTestCase):
    def setUp(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        self.s = EvomonService(Repository(db.conn))

    def cek(self, tid, jumlah, saldo):
        tr = self.s.ambil_trainer(tid)
        self.assertEqual((len(tr.team), tr.coins), (jumlah, saldo))

    def test_kurang(self):
        for saldo in range(5):
            tid = self.s.tambah_trainer(f"T{saldo}", saldo)
            with self.assertRaises(InsufficientCoinsError):
                self.s.tambah_evomon(tid, "Air", "Water")
            self.cek(tid, 0, saldo)

    def test_batas(self):
        t = self.s.tambah_trainer("A", 40)
        for i in range(5):
            self.s.tambah_evomon(t, f"Api{i}", "Fire")
        self.cek(t, 5, 15)
        with self.assertRaises(TeamFullError):
            self.s.tambah_evomon(t, "Air", "Water")
        self.cek(t, 5, 15)
        b = self.s.tambah_trainer("B", 5)
        self.s.tambah_evomon(b, "Air", "Water")
        self.cek(b, 1, 0)

    def test_duplikat(self):
        t = self.s.tambah_trainer("A", 10)
        self.s.tambah_evomon(t, "Api", "Fire")
        with self.assertRaises(DuplicateDataError):
            self.s.tambah_evomon(t, "Api", "Fire")
        self.cek(t, 1, 5)

    async def test_form_dan_notifikasi(self):
        t = self.s.tambah_trainer("A", 5)
        app = EvomonApp(self.s)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            await p.press("1", "escape")
            self.cek(t, 0, 5)
            await p.press("1", "a", "p", "i", "enter", "1")
            self.cek(t, 1, 0)
            with patch.object(app, "notify", wraps=app.notify) as notif:
                await p.press("e")
                self.assertIsInstance(app.screen, TimModal)
                self.assertEqual(notif.call_args.kwargs["title"], "Uang tidak mencukupi")
                self.cek(t, 1, 0)
