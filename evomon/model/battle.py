"""Model pertarungan: BattleSide, Trainer, WildEncounter, Battle."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..exceptions import InvalidCoinsError, TeamFullError
from .evomon import cek_nama


class BattleSide(ABC):
    """Pihak yang bertarung (Trainer atau Evomon liar)."""

    def __init__(self, name):
        self.name = name                  # lewat setter
        self.id = None                    # diisi repository

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = cek_nama(value)

    @abstractmethod
    def first_alive(self):
        pass


class Trainer(BattleSide):
    MAX_TEAM = 5
    MAX_COINS = 100

    def __init__(self, name, coins):
        super().__init__(name)
        self.coins = coins                # lewat setter
        self._team = []

    @property
    def coins(self):
        return self._coins

    @coins.setter
    def coins(self, value):
        if not isinstance(value, int) or isinstance(value, bool) \
                or not 0 <= value <= Trainer.MAX_COINS:
            raise InvalidCoinsError(value)
        self._coins = value

    @property
    def team(self):
        return list(self._team)

    def cek_kapasitas(self):
        if len(self._team) >= Trainer.MAX_TEAM:
            raise TeamFullError(self._name, Trainer.MAX_TEAM)

    def add_evomon(self, e):              # AGGREGATION
        self.cek_kapasitas()
        self._team.append(e)

    def first_alive(self):
        for e in self._team:
            if not e.is_fainted:
                return e
        return None

    def __str__(self):
        return f"Trainer {self._name} ({len(self._team)} Evomon, {self._coins} coins)"


class WildEncounter(BattleSide):
    def __init__(self, evomon):           # AGGREGATION: evomon dibuat di luar
        super().__init__("Evomon Liar")
        self._evomon = evomon

    def first_alive(self):
        if not self._evomon.is_fainted:
            return self._evomon
        return None


@dataclass(frozen=True)
class Serangan:
    sasaran: int  # 0 untuk pihak kiri, 1 untuk kanan
    jurus: str
    damage: int
    sisa_hp: int


class Battle:
    def __init__(self, side_a, side_b):   # ASSOCIATION
        self._side_a = side_a
        self._side_b = side_b
        self.log = []
        self.turns = 0
        self.petarung = set()

    def run(self):
        turn = 1
        while self._side_a.first_alive() is not None and self._side_b.first_alive() is not None:
            self.log.append(f"--- Turn {turn} ---")
            a = self._side_a.first_alive()
            b = self._side_b.first_alive()

            self.petarung.update(e.id for e in (a, b) if e.id is not None)
            move_a, dmg_a = a.attack_target(b, 0)
            self.log.append(Serangan(1, move_a.name, dmg_a, b.hp))
            if not b.is_fainted:
                move_b, dmg_b = b.attack_target(a, 0)
                self.log.append(Serangan(0, move_b.name, dmg_b, a.hp))
            turn += 1

        self.turns = turn - 1
        winner = self._side_a if self._side_a.first_alive() is not None else self._side_b
        self.log.append(f"Pemenang: {winner.name}")
        return winner
