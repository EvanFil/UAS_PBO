from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch

from evomon.database import Database
from evomon.exceptions import DuplicateDataError, RuleViolationError
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import BattleScreen, EvomonApp


class StatistikTest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.tutup)
        self.s = EvomonService(Repository(self.db.conn))
        self.a = self.s.tambah_trainer("A")
        self.b = self.s.tambah_trainer("B")
        self.api = self.s.tambah_evomon(self.a, "Api", "Fire")
        self.air = self.s.tambah_evomon(self.a, "Api", "Water")
        self.lawan = self.s.tambah_evomon(self.b, "Api", "Water")

    def test_nama(self):
        e = self.s.tambah_evomon(self.a, "Biru", "Water")
        with self.assertRaisesRegex(DuplicateDataError, "^Nama Evomon sudah ada[.]$"):
            self.s.ubah_evomon(e, "Api")
        self.assertEqual(self.s.ambil_evomon(e).name, "Biru")
        self.s.ubah_evomon(self.api, "Biru")
        self.assertEqual(self.s.ambil_evomon(self.api).name, "Biru")

    def test_id_salah(self):
        for ids in ([], [self.api, self.api], [self.lawan]):
            with self.assertRaises(RuleViolationError):
                self.s.battle_liar(self.a, ids)
        self.assertEqual(self.s.statistik(self.a)["total"], 0)

    def test_pvp(self):
        self.s.battle_pvp(self.a, self.b, [self.api], [self.lawan])
        self.assertEqual(self.s.ambil_evomon(self.air).hp, 33)
        a = self.s.statistik(self.a)
        b = self.s.statistik(self.b)
        self.assertEqual(a["menang"], b["kalah"])
        self.assertEqual(a["kalah"], b["menang"])
        self.assertEqual(a["total"], 1)
        self.assertEqual(a["mode"]["Liar"], (0, 0))
        kalah = self.api if a["kalah"] else self.lawan
        with self.assertRaises(RuleViolationError):
            self.s.susun_tim(self.a if a["kalah"] else self.b, [kalah])
        self.s.hapus_trainer(self.b)
        self.assertEqual(self.s.statistik(self.a), a)

    async def test_formasi(self):
        app = EvomonApp(self.s)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            await p.press("down", "enter", "space", "escape")
            self.assertEqual(self.s.statistik(self.a)["total"], 0)
            await p.press("enter", "down", "space", "up", "space", "enter")
            self.assertIsInstance(app.screen, BattleScreen)
            self.assertEqual([e["elemen"] for e in app.screen.sisi[0]["tim"]],
                             ["Water", "Fire"])
            await p.press("enter", "enter")
            self.assertEqual(self.s.statistik(self.a)["total"], 1)

    async def test_dua_elemen_dari_form(self):
        tid = self.s.tambah_trainer("Evan", 45)
        self.s.tambah_evomon(tid, "Umbreon", "Water")
        app = EvomonApp(self.s)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            await app.screen.segarkan(tid)
            await p.press("1", "e", *"Umbreon", "enter")
            with patch.object(app, "notify", wraps=app.notify) as notif:
                await p.press("e", *"Umbreon", "tab", "enter", "down", "enter", "tab", "enter")
                self.assertEqual(notif.call_args.args[0], "Nama Evomon sudah ada.")
            tim = self.s.ambil_trainer(tid)
            self.assertEqual(tim.coins, 35)
            self.assertEqual([(e.name, e.element) for e in tim.team],
                             [("Umbreon", "Water"), ("Umbreon", "Fire")])

    async def test_notifikasi(self):
        app = EvomonApp(self.s)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter")
            with patch.object(app, "notify", wraps=app.notify) as notif:
                await p.press("1", "e", "A", "p", "i", "enter")
                self.assertEqual(notif.call_args.args[0], "Nama Evomon sudah ada.")
                self.assertNotIn("SQL", str(notif.call_args))
                self.assertEqual(self.s.ambil_trainer(self.a).coins, 90)


class MigrasiTest(TestCase):
    def test_buka_dua_kali(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "lama.db"
            conn = sqlite3.connect(path)
            conn.executescript("""
            CREATE TABLE trainer(id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, coins INT);
            INSERT INTO trainer VALUES (1,'Baru',70),(2,'Lawan',55);
            CREATE TABLE evomon(id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT,
                elemen TEXT, level INT, max_hp INT, hp INT, attack INT,
                trainer_id INT, UNIQUE(trainer_id,nama));
            INSERT INTO evomon VALUES(4,'Api','Fire',5,55,20,8,1);
            CREATE TABLE riwayat_battle(trainer_a_id INT, trainer_b_id INT,
                jenis TEXT, pihak_a TEXT, pihak_b TEXT, pemenang TEXT);
            INSERT INTO riwayat_battle VALUES (1,2,'PvP','Lama','Lawan','Lama'),
                (1,NULL,'Liar','Lama','Liar','Liar');
            """)
            conn.close()
            for i in range(2):
                db = Database(path)
                try:
                    s = EvomonService(Repository(db.conn))
                    self.assertEqual(s.statistik(1)["persen"], 50)
                    self.assertEqual(s.statistik(1)["total"], 2)
                    self.assertEqual(s.statistik(2)["kalah"], 1)
                    self.assertEqual(s.ambil_evomon(4).hp, 20)
                    if i == 0:
                        s.tambah_evomon(1, "Api", "Grass")
                    self.assertEqual(s.ambil_trainer(1).coins, 65)
                    backup, = Path(folder).glob("lama-cadangan-*.db")
                    old = sqlite3.connect(backup)
                    try:
                        self.assertEqual(old.execute("SELECT coins FROM trainer WHERE id=1").fetchone()[0], 70)
                        self.assertEqual(old.execute("SELECT count(*) FROM evomon").fetchone()[0], 1)
                    finally:
                        old.close()
                finally:
                    db.tutup()
