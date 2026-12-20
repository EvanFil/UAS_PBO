"""Uji navigasi dengan SQLite sementara, tanpa menyentuh evomon.db."""
from unittest import IsolatedAsyncioTestCase

from evomon.database import Database
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import (BattleScreen, EvomonApp, PilihModal,
                             FormasiModal, TeksModal, TimModal)


class CompactTest(IsolatedAsyncioTestCase):
    def setUp(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        self.service = EvomonService(Repository(db.conn))
        self.app = EvomonApp(self.service)

    def siapkan_tim(self):
        a = self.service.tambah_trainer("A")
        b = self.service.tambah_trainer("B")
        self.service.tambah_starter(a, "Api", "Fire")
        self.service.tambah_starter(a, "Daun", "Grass")
        self.service.tambah_starter(b, "Air", "Water")

    async def test_notifikasi_naik_level(self):
        tid = self.service.tambah_trainer("Evan")
        eid = self.service.tambah_evomon(tid, "Api", "Fire")
        e = self.service.ambil_evomon(eid)
        e.terima_exp(99)
        e.take_damage(32)
        self.service.repo.simpan_perubahan([e])
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter", "down", "enter", "enter", "enter")
            self.assertIsInstance(self.app.screen, TeksModal)
            teks = self.app.screen.isi.plain
            for bagian in ("NAIK LEVEL!", "Max HP +3", "Attack +1", "HP pulih penuh!  36/36"):
                self.assertIn(bagian, teks)
            await p.press("enter")
            hasil = self.service.ambil_evomon(eid)
            self.assertEqual((hasil.level, hasil.hp, hasil.attack), (2, 36, 9))
            self.assertIn(hasil.exp, range(29, 40))

    async def test_kosong(self):
        from evomon.tampilan import FormModal
        async with self.app.run_test(size=(80, 24)) as p:
            home = self.app.screen
            self.assertEqual(home.opsi, ("Mulai Permainan Baru", "Keluar"))
            await p.press("1", "3", "4", "5")
            self.assertIs(self.app.screen, home)
            self.assertFalse(self.service.daftar_trainer())
            await p.press("enter")
            self.assertIsInstance(self.app.screen, FormModal)

    async def test_menu(self):
        self.siapkan_tim()
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            home = self.app.screen
            await p.press("right", "1")
            self.assertIsInstance(self.app.screen, TimModal)
            self.assertEqual(self.app.screen.item.d["id"], home.evs[1]["id"])
            await p.press("c")
            self.assertIsInstance(self.app.screen, TeksModal)
            await p.press("escape", "escape")
            for key, screen in [("2", PilihModal), ("3", TeksModal)]:
                await p.press(key)
                self.assertIsInstance(self.app.screen, screen)
                await p.press("escape")

    async def test_liar(self):
        self.siapkan_tim()
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            home = self.app.screen
            await p.press("down", "enter")
            self.assertIsInstance(self.app.screen, FormasiModal)
            await p.press("enter")
            self.assertIsInstance(self.app.screen, BattleScreen)
            await p.press("enter", "enter")
            self.assertIs(self.app.screen, home)
            self.assertEqual(self.service.statistik(home.trainer_id)["total"], 1)

    async def test_enter_setelah_animasi_selesai(self):
        self.siapkan_tim()
        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            home = self.app.screen
            await p.press("down", "enter")
            self.assertIsInstance(self.app.screen, FormasiModal)
            await p.press("enter")
            battle = self.app.screen
            self.assertIsInstance(battle, BattleScreen)
            # Biarkan timer layar menyelesaikan animasi tanpa tombol lewati.
            battle._timer.stop()
            battle._timer = battle.set_interval(0.02, battle._langkah)
            for _ in range(100):
                if isinstance(self.app.screen, TeksModal):
                    break
                await p.pause(0.05)
            self.assertIsInstance(self.app.screen, TeksModal)
            await p.press("enter")
            self.assertIs(self.app.screen, home)
            await p.press("1")
            self.assertIsInstance(self.app.screen, TimModal)
            self.assertEqual(self.service.statistik(home.trainer_id)["total"], 1)

    def test_ascii(self):
        from evomon.sprites import sprite
        for jenis in ("Fire", "Water", "Grass"):
            for evo in (True, False):
                for balik in (True, False):
                    art = sprite(jenis, evo, balik).plain
                    self.assertTrue(art.isascii())
                    self.assertEqual(len(art.splitlines()), 8)
                    self.assertTrue(all(len(line) == 16 for line in art.splitlines()))

    async def test_battle(self):
        self.siapkan_tim()
        async with self.app.run_test(size=(100, 30)) as p:
            await p.press("enter", "enter")
            home = self.app.screen
            await p.press("down", "down", "enter", "enter", "a", "enter", "enter")
            self.assertIsInstance(self.app.screen, BattleScreen)
            await p.press("enter", "enter")
            self.assertIs(self.app.screen, home)
            self.assertEqual(self.service.statistik(home.trainer_id)["total"], 1)
            self.assertTrue(any(e["exp"] > 0 for e in home.tim_aktif))
            await p.press("down", "down", "enter")
            tim = [e for e in home.evs if e["trainer_id"] == home.trainer_id]
            self.assertTrue(all(e["hp"] == e["max_hp"] for e in tim))

    async def test_pulihkan_tui(self):
        from unittest.mock import patch
        t = self.service.tambah_trainer("Evan", 100)
        a = self.service.tambah_evomon(t, "A", "Water")

        def luka():
            e = self.service.ambil_evomon(a)
            e.take_damage(5)
            self.service.repo.simpan_perubahan([e])

        async with self.app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            with patch.object(self.app, "notify", wraps=self.app.notify) as notif:
                await p.press(*(["down"] * 4), "enter")
                self.assertIn("sudah penuh", notif.call_args.args[0])
                self.assertEqual(self.service.ambil_trainer(t).coins, 95)
                luka()
                await p.press("enter", "enter")
                self.assertEqual(self.service.ambil_trainer(t).coins, 85)
                luka()
                await p.press("1", "h", "h", "escape")
                self.assertEqual(self.service.ambil_trainer(t).coins, 75)
