from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from evomon.database import Database
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import EvomonApp, PembukaScreen, UtamaScreen


class PembukaTest(IsolatedAsyncioTestCase):
    async def test_baru_lalu_lanjut_setelah_restart(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "game.db"
            db = Database(file)
            try:
                service = EvomonService(Repository(db.conn))
                lama = service.tambah_trainer("Evan", 45)
                eid = service.tambah_evomon(lama, "Air", "Water")
                service.battle_liar(lama)
                sebelum = service.ambil_trainer(lama)
                statistik = service.statistik(lama)
                app = EvomonApp(service)
                async with app.run_test(size=(80, 24)) as p:
                    self.assertEqual(app.screen.pilihan, 1)
                    await p.press("up", "enter", "k", "e", "i", "enter")
                    self.assertIsInstance(app.screen, UtamaScreen)
                    baru = app.screen.trainer_id
                    self.assertNotEqual(lama, baru)
                    self.assertEqual(app.screen.tim_aktif, [])
                    await p.press("enter", "a", "p", "i", "enter", "escape")
                    self.assertIsInstance(app.screen, PembukaScreen)
                    await p.press("enter", "down", "enter")
                    self.assertEqual(app.screen.trainer_id, baru)
                    self.assertEqual(app.screen.tim_aktif[0]["nama"], "api")
            finally:
                db.tutup()
            db = Database(file)
            try:
                service = EvomonService(Repository(db.conn))
                app = EvomonApp(service)
                async with app.run_test(size=(80, 24)) as p:
                    await p.press("enter", "enter")
                    self.assertEqual(app.screen.trainer_id, lama)
                    self.assertEqual(service.ambil_trainer(lama).coins, sebelum.coins)
                    self.assertEqual(service.ambil_evomon(eid).hp, sebelum.team[0].hp)
                    self.assertEqual(service.statistik(lama), statistik)
                    self.assertEqual(service.ambil_trainer(baru).coins, 95)
            finally:
                db.tutup()

    async def test_kosong_dan_batal(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        service = EvomonService(Repository(db.conn))
        app = EvomonApp(service)
        async with app.run_test(size=(80, 24)) as p:
            self.assertEqual(app.screen.pilihan, 0)
            self.assertEqual(app.screen.opsi, ("Mulai Permainan Baru", "Keluar"))
            await p.press("down")
            self.assertEqual(app.screen.opsi[app.screen.pilihan], "Keluar")
            await p.press("up", "enter", "escape")
            self.assertEqual(service.daftar_trainer(), [])

    async def test_nama_sama_tidak_menimpa(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        service = EvomonService(Repository(db.conn))
        tid = service.tambah_trainer("evan", 37)
        app = EvomonApp(service)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("up", "enter", *"evan", "enter")
            self.assertIsInstance(app.screen, PembukaScreen)
            self.assertEqual(len(service.daftar_trainer()), 1)
            self.assertEqual(service.ambil_trainer(tid).coins, 37)

    async def test_opsi_dan_saldo_otomatis(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        service = EvomonService(Repository(db.conn))
        app = EvomonApp(service)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter")
            self.assertEqual([f["id"] for f in app.screen.fields], ["nama"])
            await p.press(*"evan", "enter")
            self.assertEqual(service.ambil_trainer(app.screen.trainer_id).coins, 100)
            await p.press("escape")
            self.assertEqual(app.screen.opsi, ("Mulai Permainan Baru", "Lanjutkan Permainan", "Keluar"))
            await p.press("enter", "enter", "2", "down", "enter")
            self.assertEqual([f["id"] for f in app.screen.fields], ["nama"])
            await p.press("escape", "2", "down", "down", "down", "enter", "y", "escape")
            self.assertEqual(app.screen.opsi, ("Mulai Permainan Baru", "Keluar"))
            self.assertEqual(app.screen.pilihan, 0)
