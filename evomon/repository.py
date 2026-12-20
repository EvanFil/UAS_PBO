"""Semua query SQL (SQLAlchemy Core, parameterized) untuk Trainer, Evomon, dan Statistik."""

from collections import namedtuple

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from .database import evomon_t as E, statistik_t as S, trainer_t as T
from .exceptions import (DatabaseError, DataNotFoundError, DuplicateDataError,
                         InsufficientCoinsError, TeamFullError)
from .model import KELAS_ELEMEN, Trainer

_Hasil = namedtuple("_Hasil", "rowcount lastrowid")


class Repository:
    def __init__(self, conn):
        self.conn = conn  # SQLAlchemy Engine (Database.conn)

    # ---------- helper ----------
    @staticmethod
    def _terjemah(e):
        pesan = str(getattr(e, "orig", None) or e)
        if "UNIQUE" in pesan:
            return DuplicateDataError(pesan.split(": ")[-1])
        if "FOREIGN KEY" in pesan:
            return DataNotFoundError("Trainer", "foreign key")
        return DatabaseError(pesan)

    @staticmethod
    def _pastikan(cur, entitas, kunci):
        if cur.rowcount == 0:
            raise DataNotFoundError(entitas, kunci)

    def _tulis(self, stmt):
        try:
            with self.conn.begin() as c:
                r = c.execute(stmt)
                return _Hasil(r.rowcount, r.lastrowid)
        except SQLAlchemyError as e:
            raise self._terjemah(e) from e

    def _baca(self, stmt):
        try:
            with self.conn.connect() as c:
                return c.execute(stmt).mappings().all()
        except SQLAlchemyError as e:
            raise self._terjemah(e) from e

    def _satu(self, stmt):
        baris = self._baca(stmt)
        return baris[0] if baris else None

    @staticmethod
    def _bangun_evomon(row):
        kelas = KELAS_ELEMEN[row["elemen"]]
        e = kelas(row["nama"], row["level"], row["max_hp"], row["attack"],
                  kelas.DEFAULT_MOVES, hp=row["hp"],
                  sudah_evolusi=bool(row["sudah_evolusi"]), exp=row["exp"])
        e.id = row["id"]
        e.trainer_id = row["trainer_id"]
        return e

    # ---------- trainer ----------
    def tambah_trainer(self, trainer):
        cur = self._tulis(insert(T).values(nama=trainer.name, coins=trainer.coins))
        trainer.id = cur.lastrowid
        return trainer.id

    def ambil_trainer(self, trainer_id):
        row = self._satu(select(T).where(T.c.id == trainer_id))
        if row is None:
            raise DataNotFoundError("Trainer", trainer_id)
        trainer = Trainer(row["nama"], row["coins"])
        trainer.id = row["id"]
        for r in self._baca(select(E).where(E.c.trainer_id == trainer_id)
                            .order_by(E.c.id)):
            trainer.add_evomon(self._bangun_evomon(r))
        return trainer

    def semua_trainer(self):
        return self._baca(
            select(T.c.id, T.c.nama, T.c.coins,
                   func.count(E.c.id).label("jumlah_evomon"))
            .select_from(T.outerjoin(E, E.c.trainer_id == T.c.id))
            .group_by(T.c.id).order_by(T.c.id))

    def ubah_nama_trainer(self, trainer_id, nama):
        cur = self._tulis(update(T).where(T.c.id == trainer_id).values(nama=nama))
        self._pastikan(cur, "Trainer", trainer_id)

    def hapus_trainer(self, trainer_id):
        cur = self._tulis(delete(T).where(T.c.id == trainer_id))
        self._pastikan(cur, "Trainer", trainer_id)

    # ---------- evomon ----------
    def tambah_evomon(self, e, trainer_id, biaya):
        """Saldo dan anggota baru disimpan bersama atau keduanya dibatalkan."""
        try:
            with self.conn.begin() as c:
                # Cek saldo saat menulis agar dua sesi tidak memakai coins yang sama.
                debit = c.execute(update(T).where(
                    T.c.id == trainer_id, T.c.coins >= biaya
                ).values(coins=T.c.coins - biaya))
                if not debit.rowcount:
                    row = c.execute(select(T).where(T.c.id == trainer_id)).first()
                    if row is None:
                        raise DataNotFoundError("Trainer", trainer_id)
                    raise InsufficientCoinsError(row.nama, row.coins, biaya)
                jumlah = c.scalar(select(func.count()).select_from(E)
                                  .where(E.c.trainer_id == trainer_id))
                if jumlah >= Trainer.MAX_TEAM:
                    nama = c.scalar(select(T.c.nama).where(T.c.id == trainer_id))
                    raise TeamFullError(nama, Trainer.MAX_TEAM)
                cur = c.execute(insert(E).values(
                    nama=e.name, elemen=e.element, level=e.level, exp=e.exp, max_hp=e.max_hp,
                    hp=e.hp, attack=e.attack, sudah_evolusi=int(e.sudah_evolusi),
                    trainer_id=trainer_id))
        except SQLAlchemyError as exc:
            raise self._terjemah(exc) from exc
        e.id = cur.lastrowid
        e.trainer_id = trainer_id
        return e.id

    def ambil_evomon(self, evomon_id):
        row = self._satu(select(E).where(E.c.id == evomon_id))
        if row is None:
            raise DataNotFoundError("Evomon", evomon_id)
        return self._bangun_evomon(row)

    def daftar_evomon_detail(self):
        return self._baca(
            select(E, T.c.nama.label("trainer"))
            .select_from(E.join(T, T.c.id == E.c.trainer_id))
            .order_by(E.c.id))

    def hapus_evomon(self, evomon_id):
        cur = self._tulis(delete(E).where(E.c.id == evomon_id))
        self._pastikan(cur, "Evomon", evomon_id)

    def statistik(self, trainer_id):
        return self._baca(select(S).where(S.c.trainer_id == trainer_id))

    def simpan_perubahan(self, daftar_evomon=(), daftar_trainer=(), statistik=()):
        """Simpan HP, saldo dan statistik kedua pemain bersama-sama."""
        try:
            with self.conn.begin() as c:
                for e in daftar_evomon:
                    cur = c.execute(update(E).where(E.c.id == e.id).values(
                        nama=e.name, level=e.level, exp=e.exp, max_hp=e.max_hp, hp=e.hp,
                        attack=e.attack, sudah_evolusi=int(e.sudah_evolusi)))
                    self._pastikan(cur, "Evomon", e.id)
                for t in daftar_trainer:
                    cur = c.execute(update(T).where(T.c.id == t.id)
                                    .values(nama=t.name, coins=t.coins))
                    self._pastikan(cur, "Trainer", t.id)
                for tid, jenis, menang in statistik:
                    nilai = {"menang": int(menang), "kalah": int(not menang)}
                    stmt = sqlite_insert(S).values(trainer_id=tid, jenis=jenis, **nilai)
                    c.execute(stmt.on_conflict_do_update(
                        index_elements=[S.c.trainer_id, S.c.jenis],
                        set_={k: S.c[k] + v for k, v in nilai.items()}))
        except SQLAlchemyError as e:
            raise self._terjemah(e) from e
