class EvomonError(Exception):
    """Base exception: semua kesalahan khusus aplikasi Evomon."""


# Data tidak valid
class ValidationError(EvomonError):
    """Data yang dimasukkan tidak valid."""


class InvalidLevelError(ValidationError):
    """Level di luar 1-100 atau bukan integer."""

    def __init__(self, value, min_level=1, max_level=100):
        self.value = value
        self.min_level = min_level
        self.max_level = max_level
        super().__init__(
            f"Level harus bilangan bulat {min_level}-{max_level}, diberikan: {value!r}"
        )


class InvalidCoinsError(ValidationError):
    """Coins negatif atau bukan integer."""

    def __init__(self, value, min_coins=0, max_coins=100):
        self.value = value
        self.min_coins = min_coins
        self.max_coins = max_coins
        super().__init__(
            f"Coins harus bilangan bulat {min_coins}-{max_coins}, diberikan: {value!r}"
        )


class InvalidElementError(ValidationError):
    """Elemen bukan Fire, Water, atau Grass."""

    def __init__(self, element, valid_elements=("Fire", "Water", "Grass")):
        self.element = element
        self.valid_elements = valid_elements
        super().__init__(
            f"Elemen '{element}' tidak valid. Pilihan elemen sah: {', '.join(valid_elements)}"
        )


class InvalidNameError(ValidationError):
    """Nama kosong atau bukan string."""

    def __init__(self, value):
        self.value = value
        super().__init__("Beri nama dulu sebelum lanjut.")


class InvalidStatError(ValidationError):
    """HP maksimum atau attack kurang dari 1."""

    def __init__(self, max_hp, attack):
        self.max_hp = max_hp
        self.attack = attack
        super().__init__(
            f"HP maksimum dan attack harus >= 1, diberikan HP {max_hp!r}, attack {attack!r}"
        )


# Aturan permainan dilanggar
class RuleViolationError(EvomonError):
    """Aturan permainan dilanggar."""


class TeamFullError(RuleViolationError):
    """Tim Trainer sudah penuh."""

    def __init__(self, trainer_name, max_team):
        self.trainer_name = trainer_name
        self.max_team = max_team
        super().__init__(
            f"Tim {trainer_name} sudah lengkap! Maksimal {max_team} Evomon."
        )


class FaintedEvomonError(RuleViolationError):
    """Evomon yang pingsan tidak boleh menyerang atau diserang."""

    def __init__(self, evomon_name, role="menyerang"):
        self.evomon_name = evomon_name
        self.role = role
        super().__init__(
            f"{evomon_name} pingsan! Pulihkan HP dulu sebelum {role}."
        )


class EvolutionNotAllowedError(RuleViolationError):
    """Syarat evolusi belum terpenuhi."""

    def __init__(self, evomon_name, current_level=None, required_level=16):
        if current_level is None:         # pesan bebas, mis. "sudah evolusi maksimal"
            super().__init__(evomon_name)
            return
        self.evomon_name = evomon_name
        self.current_level = current_level
        self.required_level = required_level
        self.missing_levels = required_level - current_level
        super().__init__(
            f"Tinggal {self.missing_levels} level lagi! {evomon_name} bisa berevolusi di Lv.{required_level}."
        )


class MoveNotFoundError(RuleViolationError):
    """Indeks jurus tidak tersedia pada Evomon."""

    def __init__(self, evomon_name, move_index, total_moves):
        self.evomon_name = evomon_name
        self.move_index = move_index
        self.total_moves = total_moves
        super().__init__(
            f"{evomon_name} tidak memiliki jurus pada indeks ke-{move_index} "
            f"(tersedia {total_moves} jurus)"
        )


class FullHPError(RuleViolationError):
    """Pemulihan hanya berlaku untuk Evomon yang kehilangan HP."""

    def __init__(self, nama=None):
        subjek = nama if nama is not None else "seluruh tim"
        super().__init__(f"HP {subjek} sudah penuh. Coins tidak dipotong.")


class InsufficientCoinsError(RuleViolationError):
    """Coins Trainer tidak cukup untuk suatu aksi."""

    def __init__(self, trainer_name, coins, needed):
        self.trainer_name = trainer_name
        self.coins = coins
        self.needed = needed
        super().__init__(
            f"Kamu punya {coins} coins. Butuh {needed} coins untuk aksi ini."
        )


class NoUsableEvomonError(RuleViolationError):
    """Trainer tidak punya Evomon yang siap bertarung."""

    def __init__(self, trainer_name):
        self.trainer_name = trainer_name
        super().__init__(
            f"Tim {trainer_name} belum siap. Pulihkan HP atau tambah Evomon dulu."
        )


# Database
class DatabaseError(EvomonError):
    """Kesalahan pada lapisan database."""


class DataNotFoundError(DatabaseError):
    """Data dengan kunci tertentu tidak ditemukan."""

    def __init__(self, entity, key):
        self.entity = entity
        self.key = key
        super().__init__(f"{entity} tidak ditemukan (kunci: {key})")


class DuplicateDataError(DatabaseError):
    """Data duplikat melanggar constraint UNIQUE."""

    def __init__(self, field):
        self.field = field
        super().__init__("Nama Evomon sudah ada." if "evomon." in field
                         else "Nama trainer sudah ada.")
