"""Koneksi SQLite (SQLAlchemy 2.0) dan skema tabel."""

from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3

from sqlalchemy import (
    CheckConstraint, Column, ForeignKey, Integer, MetaData, Table, Text,
    UniqueConstraint, create_engine, event, inspect, text,
)
from sqlalchemy.exc import SQLAlchemyError

from .exceptions import DatabaseError

metadata = MetaData()

trainer_t = Table(
    "trainer", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("nama", Text, nullable=False, unique=True),
    Column("coins", Integer, nullable=False, server_default=text("0")),
    CheckConstraint("coins BETWEEN 0 AND 100"),
    sqlite_autoincrement=True,
)

evomon_t = Table(
    "evomon", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("nama", Text, nullable=False),
    Column("elemen", Text, nullable=False),
    Column("level", Integer, nullable=False),
    Column("exp", Integer, nullable=False, server_default=text("0")),
    CheckConstraint("exp >= 0 AND exp < 100 + (level - 1) * 10"),
    Column("max_hp", Integer, nullable=False),
    Column("hp", Integer, nullable=False),
    Column("attack", Integer, nullable=False),
    Column("sudah_evolusi", Integer, nullable=False, server_default=text("0")),
    Column("trainer_id", Integer,
           ForeignKey("trainer.id", ondelete="CASCADE"), nullable=False),
    CheckConstraint("elemen IN ('Fire', 'Water', 'Grass')"),
    CheckConstraint("level BETWEEN 1 AND 100"),
    CheckConstraint("max_hp >= 1"),
    CheckConstraint("hp >= 0 AND hp <= max_hp"),
    CheckConstraint("attack >= 1"),
    CheckConstraint("sudah_evolusi IN (0, 1)"),
    UniqueConstraint("trainer_id", "nama", "elemen"),
    sqlite_autoincrement=True,
)

statistik_t = Table(
    "statistik", metadata,
    Column("trainer_id", Integer, ForeignKey("trainer.id", ondelete="CASCADE"),
           primary_key=True),
    Column("jenis", Text, primary_key=True),
    Column("menang", Integer, nullable=False),
    Column("kalah", Integer, nullable=False),
    CheckConstraint("jenis IN ('PvP', 'Liar')"),
    CheckConstraint("menang >= 0 AND kalah >= 0"),
)


def _aktifkan_fk(dbapi_conn, _record):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")
    cur.close()


def _perlu_ubah_nama(c):
    """Baca indeks asli SQLite, termasuk autoindex dari UNIQUE lama."""
    aturan = set()
    for nama, in c.execute(text(
        """SELECT name FROM pragma_index_list('evomon') WHERE "unique" = 1"""
    )):
        bidang = c.execute(text("SELECT name FROM pragma_index_info(:idx)"),
                           {"idx": nama}).scalars()
        aturan.add(frozenset(bidang))
    return ({"trainer_id", "nama", "elemen"} not in aturan
            or {"trainer_id", "nama"} in aturan or {"nama"} in aturan)


def _cadangkan(c):
    lokasi = c.exec_driver_sql("PRAGMA database_list").first()[2]
    if not lokasi:
        return
    path = Path(lokasi)
    waktu = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    tujuan = path.with_name(f"{path.stem}-cadangan-{waktu}.db")
    with closing(sqlite3.connect(tujuan)) as salinan:
        c.connection.driver_connection.backup(salinan)
        if salinan.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise DatabaseError("Cadangan gagal diperiksa. Progres belum diubah.")


class Database:
    def __init__(self, path="evomon.db"):
        try:
            self.engine = create_engine(f"sqlite:///{path}")
            event.listen(self.engine, "connect", _aktifkan_fk)
            self._migrasi()
        except (SQLAlchemyError, sqlite3.Error, OSError) as e:
            raise DatabaseError("Progres gagal dibuka. Periksa file evomon.db dan izin aksesnya.") from e
        self.conn = self.engine  # diteruskan ke Repository(conn)

    def _migrasi(self):
        """Migrasi atomik. Tabel lama tetap tersedia sebagai arsip baca saja."""
        with self.engine.connect() as c:
            tabel = inspect(c).get_table_names()
            if "evomon" in tabel and (
                _perlu_ubah_nama(c) or "statistik" not in tabel
                or "exp" not in {x["name"] for x in inspect(c).get_columns("evomon")}
            ):
                _cadangkan(c)
        with self.engine.begin() as c:
            c.exec_driver_sql("BEGIN IMMEDIATE")
            lama = inspect(c).get_table_names()
            metadata.create_all(c)
            kolom = {x["name"] for x in inspect(c).get_columns("evomon")}
            if "exp" not in kolom:
                c.exec_driver_sql("ALTER TABLE evomon ADD COLUMN exp INTEGER NOT NULL "
                                  "DEFAULT 0 CHECK (exp >= 0 AND exp < 100 + (level - 1) * 10)")
            if "sudah_evolusi" not in kolom:
                c.exec_driver_sql("ALTER TABLE evomon ADD COLUMN sudah_evolusi "
                                  "INTEGER NOT NULL DEFAULT 0 CHECK (sudah_evolusi IN (0,1))")
            if _perlu_ubah_nama(c):
                # SQLite perlu tabel baru untuk mengganti UNIQUE bawaan.
                urutan = None
                if c.scalar(text("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'")):
                    urutan = c.scalar(text("SELECT seq FROM sqlite_sequence WHERE name='evomon'"))
                c.exec_driver_sql("ALTER TABLE evomon RENAME TO evomon_lama")
                evomon_t.create(c)
                bidang = ", ".join(evomon_t.c.keys())
                c.exec_driver_sql(f"INSERT INTO evomon ({bidang}) SELECT {bidang} FROM evomon_lama")
                c.exec_driver_sql("DROP TABLE evomon_lama")
                if urutan:
                    c.execute(text("UPDATE sqlite_sequence SET seq=max(seq,:n) "
                                   "WHERE name='evomon'"), {"n": urutan})
            if _perlu_ubah_nama(c):
                raise DatabaseError("Aturan nama gagal diperbarui. Perubahan dibatalkan.")
            if "riwayat_battle" in lama and "statistik" not in lama:
                # Gunakan nama saat battle agar pergantian nama trainer tetap aman.
                c.exec_driver_sql("""
                    INSERT INTO statistik (trainer_id, jenis, menang, kalah)
                    SELECT tid, jenis, SUM(menang), COUNT(*) - SUM(menang)
                    FROM (
                        SELECT trainer_a_id AS tid, jenis, pemenang = pihak_a AS menang
                        FROM riwayat_battle
                        UNION ALL
                        SELECT trainer_b_id, jenis, pemenang = pihak_b
                        FROM riwayat_battle WHERE jenis = 'PvP'
                    ) WHERE tid IN (SELECT id FROM trainer)
                    GROUP BY tid, jenis
                """)

    def tutup(self):
        self.engine.dispose()
