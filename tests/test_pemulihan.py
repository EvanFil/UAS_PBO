from unittest import TestCase

from evomon.database import Database
from evomon.exceptions import (DatabaseError, FullHPError, InsufficientCoinsError,
                               RuleViolationError)
from evomon.repository import Repository
from evomon.service import EvomonService


class PemulihanTest(TestCase):
    def setUp(self):
        db = Database(":memory:")
        self.addCleanup(db.tutup)
        self.db = db
        self.s = EvomonService(Repository(db.conn))
        self.siapkan_tim("Evan", 20)

    def siapkan_tim(self, nama, saldo):
        self.t = self.s.tambah_trainer(nama, saldo)
        self.a = self.s.tambah_evomon(self.t, "A", "Water")
        self.b = self.s.tambah_evomon(self.t, "B", "Fire")

    def luka(self, eid, damage):
        e = self.s.ambil_evomon(eid)
        e.take_damage(damage)
        self.s.repo.simpan_perubahan([e])
        return e.hp

    def saldo(self):
        return self.s.ambil_trainer(self.t).coins

    def test_penuh(self):
        with self.assertRaises(FullHPError):
            self.s.pulihkan_tim(self.t)
        self.luka(self.b, 3)
        with self.assertRaises(FullHPError):
            self.s.pulihkan_evomon(self.a)
        self.assertEqual(self.saldo(), 10)

    def test_satu(self):
        self.luka(self.a, 5)
        sisa = self.luka(self.b, 3)
        self.s.pulihkan_evomon(self.a)
        a = self.s.ambil_evomon(self.a)
        self.assertEqual(a.hp, a.max_hp)
        self.assertEqual(self.s.ambil_evomon(self.b).hp, sisa)
        self.assertEqual(self.saldo(), 0)
        with self.assertRaises(FullHPError):
            self.s.pulihkan_evomon(self.a)

    def test_tim(self):
        self.siapkan_tim("Tim", 25)
        self.luka(self.a, 999)
        self.luka(self.b, 1)
        self.s.tambah_evomon(self.t, "C", "Grass")
        self.assertEqual(self.s.pulihkan_tim(self.t), 2)
        self.assertEqual(self.saldo(), 0)
        self.assertTrue(all(e.hp == e.max_hp for e in self.s.ambil_trainer(self.t).team))

    def test_kurang(self):
        self.siapkan_tim("Kurang", 19)
        sisa = self.luka(self.a, 3)
        with self.assertRaises(InsufficientCoinsError):
            self.s.pulihkan_evomon(self.a)
        with self.assertRaises(InsufficientCoinsError):
            self.s.pulihkan_tim(self.t)
        self.assertEqual(self.s.ambil_evomon(self.a).hp, sisa)
        self.assertEqual(self.saldo(), 9)

    def test_kosong(self):
        t = self.s.tambah_trainer("Baru", 50)
        with self.assertRaises(RuleViolationError):
            self.s.pulihkan_tim(t)
        self.assertEqual(self.s.ambil_trainer(t).coins, 50)

    def test_rollback(self):
        sisa = self.luka(self.a, 3)
        with self.db.conn.begin() as c:
            c.exec_driver_sql("""CREATE TRIGGER gagalkan BEFORE UPDATE ON trainer
                                 BEGIN SELECT RAISE(ABORT, 'uji rollback'); END""")
        with self.assertRaises(DatabaseError):
            self.s.pulihkan_tim(self.t)
        self.assertEqual(self.s.ambil_evomon(self.a).hp, sisa)
        self.assertEqual(self.saldo(), 10)
