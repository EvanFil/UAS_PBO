"""Model Evomon: Move, EvolveMixin, Evomon, dan turunannya."""

from ..exceptions import (
    EvolutionNotAllowedError,
    FaintedEvomonError,
    InvalidElementError,
    InvalidLevelError,
    InvalidNameError,
    InvalidStatError,
    MoveNotFoundError,
)


def cek_nama(nama):
    if not isinstance(nama, str) or not nama.strip():
        raise InvalidNameError(nama)
    return nama.strip()


class Move:
    """Jurus milik Evomon (dibuat di dalam Evomon -> COMPOSITION)."""

    def __init__(self, name, power, element):
        self._name = name
        self._power = power
        self._element = element

    @property
    def name(self):
        return self._name

    @property
    def power(self):
        return self._power

    @property
    def element(self):
        return self._element

    def __str__(self):
        return f"{self._name} (Power {self._power}, {self._element})"


class EvolveMixin:
    """Kemampuan evolusi, ditempel lewat multiple inheritance."""

    MIN_EVOLVE_LEVEL = 16
    BONUS_HP = 20
    BONUS_ATTACK = 10

    def cek_syarat_evolusi(self):
        """Validasi tanpa mengubah data: maksimal 1x seumur hidup dan level >= 16."""
        if self.sudah_evolusi:
            raise EvolutionNotAllowedError("Evomon sudah mencapai evolusi maksimal")
        if self.level < self.MIN_EVOLVE_LEVEL:
            raise EvolutionNotAllowedError(
                self.name, self.level, self.MIN_EVOLVE_LEVEL
            )

    def evolve(self):
        self.cek_syarat_evolusi()
        self._attack += self.BONUS_ATTACK
        self._max_hp += self.BONUS_HP
        self._hp = self._max_hp
        self._sudah_evolusi = True
        return True


class Evomon:
    MAX_LEVEL = 100
    total_evomon = 0                      # class attribute
    VALID_ELEMENTS = ("Fire", "Water", "Grass")

    def __init__(self, name, element, level, max_hp, attack, move_data, hp=None,
                 sudah_evolusi=False, exp=0):
        if not Evomon.is_valid_element(element):
            raise InvalidElementError(element, Evomon.VALID_ELEMENTS)
        if max_hp < 1 or attack < 1:
            raise InvalidStatError(max_hp, attack)
        self.name = name                  # lewat setter
        self._element = element
        self._max_hp = max_hp
        self._hp = max_hp if hp is None else max(0, min(hp, max_hp))
        self._attack = attack
        self._sudah_evolusi = bool(sudah_evolusi)
        self.level = level                # lewat setter
        self._exp = exp if level < self.MAX_LEVEL else 0
        self._moves = [Move(n, p, element) for (n, p) in move_data]
        self.id = None                    # diisi repository
        self.trainer_id = None            # diisi repository
        Evomon.total_evomon += 1

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = cek_nama(value)

    @property
    def element(self):
        return self._element

    @property
    def hp(self):
        return self._hp

    @property
    def max_hp(self):
        return self._max_hp

    @property
    def attack(self):
        return self._attack

    @property
    def sudah_evolusi(self):
        return self._sudah_evolusi

    @property
    def level(self):
        return self._level

    @level.setter
    def level(self, value):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1 or value > self.MAX_LEVEL:
            raise InvalidLevelError(value)
        self._level = value

    @property
    def is_fainted(self):
        return self._hp == 0

    @staticmethod
    def is_valid_element(e):
        return e in Evomon.VALID_ELEMENTS

    @classmethod
    def starter(cls, name):
        if cls is Evomon:
            raise TypeError("Pakai subclass: FireEvomon/WaterEvomon/GrassEvomon")
        return cls(name, 5, 45, 12, cls.DEFAULT_MOVES)

    def type_multiplier(self, target):
        return 1.0

    def get_move(self, move_index):
        """Gaya EAFP + Exception Chaining (raise ... from e)."""
        try:
            return self._moves[move_index]
        except IndexError as e:
            raise MoveNotFoundError(self._name, move_index, len(self._moves)) from e

    def attack_target(self, target, move_index=0):
        if self.is_fainted:
            raise FaintedEvomonError(self.name, role="menyerang")
        if target.is_fainted:
            raise FaintedEvomonError(target.name, role="diserang")
        move = self.get_move(move_index)
        damage = int((move.power + self._attack) * self.type_multiplier(target))
        target.take_damage(damage)
        return move, damage

    def take_damage(self, amount):
        if not isinstance(amount, int) or amount < 0:
            raise ValueError("Damage harus bilangan bulat >= 0")
        self._hp = max(0, self._hp - amount)

    @staticmethod
    def target_exp(level):
        return 100 + (level - 1) * 10

    @property
    def exp(self):
        return self._exp

    def terima_exp(self, jumlah):
        """Simpan sisa EXP. Pulihkan HP sepenuhnya setiap naik level."""
        if self.level == self.MAX_LEVEL:
            return 0
        diterima = 0
        while jumlah > 0 and self.level < self.MAX_LEVEL:
            target = self.target_exp(self.level)
            tambah = min(jumlah, target - self._exp)
            self._exp += tambah
            diterima += tambah
            jumlah -= tambah
            if self._exp == target:
                self._exp = 0
                self.level += 1
                self._max_hp += 3
                self._attack += 1
                self._hp = self._max_hp
        return diterima

    def setarakan_arena(self, level):
        """Hanya dipakai pada salinan PvP. Pertahankan proporsi HP saat ini."""
        selisih = level - self.level
        if selisih > 0:
            self.level = level
            maks = self.max_hp + 3 * selisih
            self._hp = (self.hp * maks + self.max_hp - 1) // self.max_hp
            self._max_hp = maks
            self._attack += selisih

    def pulihkan(self):
        self._hp = self._max_hp

    def __eq__(self, other):
        return (
            isinstance(other, Evomon)
            and (self._name, self._element, self._level)
            == (other._name, other._element, other._level)
        )

    def __hash__(self):
        return hash((self._name, self._element, self._level))

    def __str__(self):
        return f"{self._name} [{self._element}] Lv{self._level} HP {self._hp}/{self._max_hp}"


class FireEvomon(Evomon, EvolveMixin):
    DEFAULT_MOVES = [("Flame Burst", 20), ("Tackle", 10)]

    def __init__(self, name, level, max_hp, attack, move_data, hp=None,
                 sudah_evolusi=False, exp=0):
        super().__init__(name, "Fire", level, max_hp, attack, move_data, hp,
                         sudah_evolusi, exp)

    def type_multiplier(self, target):
        if target.element == "Grass":
            return 1.5
        if target.element == "Water":
            return 0.5
        return 1.0


class WaterEvomon(Evomon, EvolveMixin):
    DEFAULT_MOVES = [("Aqua Jet", 20), ("Tackle", 10)]

    def __init__(self, name, level, max_hp, attack, move_data, hp=None,
                 sudah_evolusi=False, exp=0):
        super().__init__(name, "Water", level, max_hp, attack, move_data, hp,
                         sudah_evolusi, exp)

    def type_multiplier(self, target):
        if target.element == "Fire":
            return 1.5
        if target.element == "Grass":
            return 0.5
        return 1.0


class GrassEvomon(Evomon, EvolveMixin):
    DEFAULT_MOVES = [("Leaf Storm", 20), ("Tackle", 10)]

    def __init__(self, name, level, max_hp, attack, move_data, hp=None,
                 sudah_evolusi=False, exp=0):
        super().__init__(name, "Grass", level, max_hp, attack, move_data, hp,
                         sudah_evolusi, exp)

    def type_multiplier(self, target):
        if target.element == "Water":
            return 1.5
        if target.element == "Fire":
            return 0.5
        return 1.0


KELAS_ELEMEN = {
    "Fire": FireEvomon,
    "Water": WaterEvomon,
    "Grass": GrassEvomon,
}
