"""Logika bisnis dan alur proses aplikasi Evomon."""

import random
from dataclasses import dataclass
from copy import deepcopy

from .exceptions import (
    FullHPError,
    InsufficientCoinsError,
    InvalidElementError,
    FaintedEvomonError,
    NoUsableEvomonError,
    RuleViolationError,
)
from .model import KELAS_ELEMEN, Battle, EvolveMixin, Evomon, Trainer, WildEncounter


@dataclass(frozen=True)
class KenaikanLevel:
    level: int
    tambahan_hp: int
    tambahan_attack: int
    max_hp: int


@dataclass
class HasilBattle:
    kiri: Trainer
    kanan: Trainer | Evomon
    menang: bool
    log: list
    hadiah: int
    saldo: int | None
    progres: list


class EvomonService:
    BIAYA_TAMBAH = 5
    BIAYA_PULIHKAN = 10
    HADIAH_LIAR = 20
    HADIAH_PVP = 30
    BIAYA_EVOLUSI = 30
    NAMA_LIAR = ("Wildo", "Rawrix", "Gloomy", "Zappi", "Mossy", "Blazey")

    def __init__(self, repo):
        self.repo = repo

    # ---------- trainer ----------
    def tambah_trainer(self, nama, coins=Trainer.MAX_COINS):
        return self.repo.tambah_trainer(Trainer(nama, coins))

    def daftar_trainer(self):
        return self.repo.semua_trainer()

    def ambil_trainer(self, trainer_id):
        return self.repo.ambil_trainer(trainer_id)

    def ubah_trainer(self, trainer_id, nama):
        trainer = self.repo.ambil_trainer(trainer_id)
        trainer.name = nama
        self.repo.ubah_nama_trainer(trainer.id, trainer.name)

    def hapus_trainer(self, trainer_id):
        self.repo.hapus_trainer(trainer_id)

    # ---------- evomon ----------
    @staticmethod
    def _kelas(elemen):
        if not Evomon.is_valid_element(elemen):
            raise InvalidElementError(elemen, Evomon.VALID_ELEMENTS)
        return KELAS_ELEMEN[elemen]

    def cek_tambah_evomon(self, trainer_id):
        trainer = self.repo.ambil_trainer(trainer_id)
        trainer.cek_kapasitas()
        if trainer.coins < self.BIAYA_TAMBAH:
            raise InsufficientCoinsError(trainer.name, trainer.coins, self.BIAYA_TAMBAH)

    def _simpan_baru(self, trainer_id, evomon):
        self.cek_tambah_evomon(trainer_id)
        return self.repo.tambah_evomon(evomon, trainer_id, self.BIAYA_TAMBAH)

    def tambah_evomon(self, trainer_id, nama, elemen, level=1, max_hp=33, attack=8):
        kelas = self._kelas(elemen)
        return self._simpan_baru(
            trainer_id, kelas(nama, level, max_hp, attack, kelas.DEFAULT_MOVES))

    def tambah_starter(self, trainer_id, nama, elemen):
        return self._simpan_baru(trainer_id, self._kelas(elemen).starter(nama))

    def daftar_evomon(self):
        return self.repo.daftar_evomon_detail()

    def ambil_evomon(self, evomon_id):
        return self.repo.ambil_evomon(evomon_id)

    def ubah_evomon(self, evomon_id, nama):
        evomon = self.repo.ambil_evomon(evomon_id)
        evomon.name = nama
        self.repo.simpan_perubahan(daftar_evomon=[evomon])

    def hapus_evomon(self, evomon_id):
        self.repo.hapus_evomon(evomon_id)

    def _siapkan_evolusi(self, evomon_id):
        """Validasi SEMUA syarat (belum evolusi, Lv>=16, coins cukup) sebelum apa pun berubah."""
        evomon = self.repo.ambil_evomon(evomon_id)
        trainer = self.repo.ambil_trainer(evomon.trainer_id)
        evomon.cek_syarat_evolusi()
        if trainer.coins < self.BIAYA_EVOLUSI:
            raise InsufficientCoinsError(trainer.name, trainer.coins, self.BIAYA_EVOLUSI)
        return evomon, trainer

    def pratinjau_evolusi(self, evomon_id):
        evomon, trainer = self._siapkan_evolusi(evomon_id)
        return {
            "evomon": evomon, "biaya": self.BIAYA_EVOLUSI,
            "hp_sebelum": evomon.max_hp, "hp_sesudah": evomon.max_hp + EvolveMixin.BONUS_HP,
            "atk_sebelum": evomon.attack, "atk_sesudah": evomon.attack + EvolveMixin.BONUS_ATTACK,
            "coins_sebelum": trainer.coins, "coins_sesudah": trainer.coins - self.BIAYA_EVOLUSI,
        }

    def evolusi(self, evomon_id):
        evomon, trainer = self._siapkan_evolusi(evomon_id)
        evomon.evolve()
        trainer.coins -= self.BIAYA_EVOLUSI       # hanya sekali, setelah evolve() berhasil
        self.repo.simpan_perubahan([evomon], [trainer])
        return evomon

    def _pulihkan(self, trainer, anggota, *, satu=False):
        """Potong biaya sekali dan simpan saldo serta HP dalam satu transaksi."""
        if not anggota:
            raise RuleViolationError("Tim masih kosong. Tambahkan Evomon dulu.")
        terluka = [e for e in anggota if e.hp < e.max_hp]
        if not terluka:
            raise FullHPError(anggota[0].name if satu else None)
        if trainer.coins < self.BIAYA_PULIHKAN:
            raise InsufficientCoinsError(trainer.name, trainer.coins, self.BIAYA_PULIHKAN)
        for evomon in terluka:
            evomon.pulihkan()
        trainer.coins -= self.BIAYA_PULIHKAN
        self.repo.simpan_perubahan(terluka, [trainer])
        return len(terluka)

    def pulihkan_evomon(self, evomon_id):
        evomon = self.repo.ambil_evomon(evomon_id)
        trainer = self.repo.ambil_trainer(evomon.trainer_id)
        return self._pulihkan(trainer, [evomon], satu=True)

    def pulihkan_tim(self, trainer_id):
        trainer = self.repo.ambil_trainer(trainer_id)
        return self._pulihkan(trainer, trainer.team)

    # ---------- battle ----------
    @staticmethod
    def _pastikan_siap(trainer):
        if trainer.first_alive() is None:
            raise NoUsableEvomonError(trainer.name)

    def _buat_liar(self, trainer):
        dasar = max(e.level for e in trainer.team)
        level = random.randint(dasar, min(Evomon.MAX_LEVEL, dasar + 2))
        kelas = random.choice(list(KELAS_ELEMEN.values()))
        return kelas(random.choice(self.NAMA_LIAR), level,
                     30 + level * 3, 7 + level, kelas.DEFAULT_MOVES)

    @staticmethod
    def _jalankan_battle(battle):
        """Kekalahan/pingsan = hasil normal; kesalahan tak terduga jadi RuleViolationError."""
        try:
            return battle.run()
        except FaintedEvomonError as e:
            raise RuleViolationError(f"Battle dihentikan: {e}") from e

    @staticmethod
    def _beri_hadiah(trainer, hadiah):
        """Tambah coins (maks MAX_COINS); kembalikan (hadiah diterima, total coins)."""
        total = min(Trainer.MAX_COINS, trainer.coins + hadiah)
        diterima = total - trainer.coins
        trainer.coins = total
        return diterima, total

    def susun_tim(self, tid, pilihan=None):
        """Buat tim sementara sesuai urutan pilihan, tanpa mengubah koleksi."""
        asal = self.ambil_trainer(tid)
        self._pastikan_siap(asal)
        siap = {e.id: e for e in asal.team if not e.is_fainted}
        ids = list(siap) if pilihan is None else list(pilihan)
        if not ids or len(set(ids)) != len(ids) or any(i not in siap for i in ids):
            raise RuleViolationError("Pilih anggota tim yang masih punya HP.")
        tim = Trainer(asal.name, asal.coins)
        tim.id = asal.id
        for eid in ids:
            tim.add_evomon(siap[eid])
        return tim

    def _simpan_hasil(self, jenis, pemenang, trainers, battle):
        statistik = [(t.id, jenis, t is pemenang) for t in trainers]
        peserta, progres = [], []
        for trainer in trainers:
            for e in trainer.team:
                if e.id not in battle.petarung:
                    continue
                awal, hp_awal, atk_awal = e.level, e.max_hp, e.attack
                bonus = e.terima_exp(random.randint(30, 40))
                naik = None
                if e.level > awal:
                    naik = KenaikanLevel(e.level, e.max_hp - hp_awal,
                                         e.attack - atk_awal, e.max_hp)
                progres.append((trainer.name, e.name, e.element, awal, naik, bonus))
                peserta.append(e)
        self.repo.simpan_perubahan(peserta, trainers, statistik)
        return progres

    def battle_pvp(self, id_a, id_b, pilihan_a=None, pilihan_b=None):
        if id_a == id_b:
            raise RuleViolationError("Pilih trainer lain sebagai lawan.")
        a = self.susun_tim(id_a, pilihan_a)
        b = self.susun_tim(id_b, pilihan_b)
        # Arena memakai salinan agar bonus level sementara tidak tersimpan.
        kiri, kanan = deepcopy((a, b))
        level_arena = max(e.level for e in a.team + b.team)
        for e in kiri.team + kanan.team:
            e.setarakan_arena(level_arena)
        awal = deepcopy((kiri, kanan))
        battle = Battle(kiri, kanan)
        pemenang = a if self._jalankan_battle(battle) is kiri else b
        for asli, arena in zip(a.team + b.team, kiri.team + kanan.team):
            if asli.id in battle.petarung:
                # Terapkan kerusakan relatif, tanpa menambah HP akibat pembulatan.
                sisa = (arena.hp * asli.max_hp + arena.max_hp - 1) // arena.max_hp
                asli.take_damage(max(0, asli.hp - sisa))
        hadiah, saldo = self._beri_hadiah(pemenang, self.HADIAH_PVP)
        progres = self._simpan_hasil("PvP", pemenang, [a, b], battle)
        return HasilBattle(*awal, pemenang is a, battle.log, hadiah, saldo, progres)

    def battle_liar(self, trainer_id, pilihan=None):
        trainer = self.susun_tim(trainer_id, pilihan)
        liar = self._buat_liar(trainer)
        awal = deepcopy((trainer, liar))
        battle = Battle(trainer, WildEncounter(liar))
        pemenang = self._jalankan_battle(battle)
        hadiah, saldo = 0, None
        if pemenang is trainer:
            hadiah, saldo = self._beri_hadiah(trainer, self.HADIAH_LIAR)
        progres = self._simpan_hasil("Liar", pemenang, [trainer], battle)
        return HasilBattle(*awal, pemenang is trainer, battle.log, hadiah, saldo, progres)

    def statistik(self, tid):
        data = {"Liar": (0, 0), "PvP": (0, 0)}
        for r in self.repo.statistik(tid):
            data[r["jenis"]] = (r["menang"], r["kalah"])
        menang = sum(m for m, _ in data.values())
        kalah = sum(k for _, k in data.values())
        total = menang + kalah
        return {"mode": data, "total": total, "menang": menang, "kalah": kalah,
                "persen": 100 * menang / total if total else 0}
