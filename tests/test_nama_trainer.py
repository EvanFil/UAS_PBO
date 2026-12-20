from unittest import IsolatedAsyncioTestCase

from evomon.database import Database
from evomon.exceptions import DuplicateDataError, InvalidNameError
from evomon.repository import Repository
from evomon.service import EvomonService
from evomon.tampilan import EvomonApp


class NamaTrainerTest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.tutup)
        self.s = EvomonService(Repository(self.db.conn))
        self.tid = self.s.tambah_trainer("Evan", 45)
        self.eid = self.s.tambah_evomon(self.tid, "Air", "Water")
        with self.db.conn.begin() as c:
            c.exec_driver_sql("""CREATE TRIGGER larang_saldo BEFORE UPDATE OF coins ON trainer
                                  BEGIN SELECT RAISE(ABORT, 'saldo tidak boleh ditulis'); END""")

    async def test_form_nama(self):
        app = EvomonApp(self.s)
        async with app.run_test(size=(80, 24)) as p:
            await p.press("enter", "enter", "2", "down", "down", "enter")
            self.assertEqual([f["id"] for f in app.screen.fields], ["nama"])
            await p.press("end", "x", "enter")
            tr = self.s.ambil_trainer(self.tid)
            self.assertEqual((tr.name, tr.coins), ("Evanx", 40))
            self.assertEqual(tr.team[0].id, self.eid)
            self.assertEqual(app.screen.trainers[self.tid]["coins"], 40)

    def test_nama_tidak_valid(self):
        self.s.tambah_trainer("Kei")
        for nama, error in [("Kei", DuplicateDataError), ("  ", InvalidNameError)]:
            with self.assertRaises(error):
                self.s.ubah_trainer(self.tid, nama)
            tr = self.s.ambil_trainer(self.tid)
            self.assertEqual((tr.name, tr.coins), ("Evan", 40))
