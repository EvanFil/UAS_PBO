# Evomon - Game RPG Turn-Based (TUI + SQLite)

Proyek UAS Pemrograman Berorientasi Objek - kelas **IF23U1411-PAGI2-20261**

| No | Nama | NIM |
|----|------|-----|
| 1 | I Ketut Agus Budi Suryananta | 2501020051 |
| 2 | Evan Filbert | 2501020042 |
| 3 | Made Putra Sena Nugraha | 2501020054 |

---

## a. Deskripsi Aplikasi dan Studi Kasus

**Evomon** adalah game RPG turn-based berbasis teks. Pemain mengelola **Trainer** yang
memiliki tim **Evomon** (maksimal 5) bertipe Fire, Water, atau Grass. Evomon bisa dilatih,
dievolusi (min. Lv16), dipulihkan, lalu diadu lewat **Battle PvP** antar-Trainer atau melawan
**Evomon liar**. Hasil battle (HP, coins, riwayat) disimpan di SQLite sehingga data tetap ada
setelah aplikasi ditutup.

Aplikasi ini lanjutan dari tugas UTS/P9 (class domain + custom exception) yang dikembangkan
menjadi aplikasi TUI penuh dengan lapisan database, repository, dan service.

Aturan inti: keunggulan elemen Fire > Grass > Water > Fire (pengali 1.5x / 0.5x),
damage = `(power jurus + attack) x pengali`, latihan Rp 10 coins, kemenangan memberi coins
(PvP 30, liar 20).

## b. Daftar Class, Tanggung Jawab, dan Hubungan

| Layer | Class | Tanggung jawab |
|-------|-------|----------------|
| `model/` | `Move` | Data jurus (nama, power, elemen) |
| | `EvolveMixin` | Kemampuan `evolve()`, syarat `MIN_EVOLVE_LEVEL = 16` |
| | `Evomon` | Induk: nama, elemen, level (`@level.setter`), HP, attack, `attack_target`, `get_move` (EAFP + `raise ... from`) |
| | `FireEvomon`, `WaterEvomon`, `GrassEvomon` | Override `type_multiplier` (polymorphism) |
| | `BattleSide` (ABC) | Abstraksi pihak bertarung, `@abstractmethod first_alive` |
| | `Trainer` | Tim maks 5 (`MAX_TEAM`), coins (`@coins.setter`) |
| | `WildEncounter` | Pihak Evomon liar |
| | `Battle` | Menjalankan pertarungan bergiliran dan mencatat log |
| - | `Database` | Koneksi SQLite, `PRAGMA foreign_keys = ON`, `sqlite3.Row`, skema tabel |
| - | `Repository` | Seluruh SQL parameterized (`?`) untuk CRUD, transaksi `with self.conn:` |
| - | `EvomonService` | Logika bisnis: latih, evolusi, battle, pulihkan, laporan pandas/numpy |
| - | `Tampilan` | TUI `rich` (Table, Panel, Prompt, Layout) dan penanganan error |

**Hubungan antar-class**

```mermaid
classDiagram
    BattleSide <|-- Trainer
    BattleSide <|-- WildEncounter
    Evomon <|-- FireEvomon
    Evomon <|-- WaterEvomon
    Evomon <|-- GrassEvomon
    EvolveMixin <|-- FireEvomon
    EvolveMixin <|-- WaterEvomon
    EvolveMixin <|-- GrassEvomon
    Evomon *-- Move : composition
    Trainer o-- Evomon : aggregation
    WildEncounter o-- Evomon : aggregation
    Battle --> BattleSide : association
    Tampilan --> EvomonService
    EvomonService --> Repository
    Repository --> Database
```

- **Inheritance**: `FireEvomon/WaterEvomon/GrassEvomon` -> `Evomon`; `Trainer/WildEncounter` -> `BattleSide`.
- **Multiple inheritance (mixin)**: subclass Evomon + `EvolveMixin`.
- **Composition**: `Move` dibuat di dalam `Evomon`. **Aggregation**: `Trainer` dan `WildEncounter` menerima Evomon dari luar. **Association**: `Battle` memakai dua `BattleSide`.
- **Hierarki exception**:

```
EvomonError
 |- ValidationError: InvalidLevelError, InvalidCoinsError, InvalidElementError, InvalidNameError, InvalidStatError
 |- RuleViolationError: TeamFullError, FaintedEvomonError, EvolutionNotAllowedError,
 |                      MoveNotFoundError, InsufficientCoinsError, NoUsableEvomonError
 '- DatabaseError: DataNotFoundError, DuplicateDataError
```

## c. Struktur Tabel Basis Data

**trainer**

| Kolom | Tipe | Keterangan |
|-------|------|------------|
| id | INTEGER PK AUTOINCREMENT | |
| nama | TEXT NOT NULL UNIQUE | |
| coins | INTEGER NOT NULL | CHECK 0-100 |

**evomon**

| Kolom | Tipe | Keterangan |
|-------|------|------------|
| id | INTEGER PK AUTOINCREMENT | |
| nama | TEXT NOT NULL | UNIQUE bersama `trainer_id` |
| elemen | TEXT NOT NULL | CHECK Fire/Water/Grass |
| level | INTEGER NOT NULL | CHECK 1-100 |
| max_hp, hp, attack | INTEGER NOT NULL | CHECK `0 <= hp <= max_hp`, `attack >= 1` |
| trainer_id | INTEGER NOT NULL | FK -> `trainer.id` **ON DELETE CASCADE** |

**riwayat_battle**

| Kolom | Tipe | Keterangan |
|-------|------|------------|
| id | INTEGER PK AUTOINCREMENT | |
| waktu | TEXT | default waktu lokal |
| jenis | TEXT | CHECK `PvP` / `Liar` |
| trainer_a_id, trainer_b_id | INTEGER | FK -> `trainer.id` **ON DELETE SET NULL** |
| pihak_a, pihak_b, pemenang | TEXT | snapshot nama saat battle |
| jumlah_turn | INTEGER | |
| log | TEXT | jalannya battle |
| catatan | TEXT | dapat diubah (operasi Update) |

Relasi: `trainer` 1 --- N `evomon`; `trainer` 1 --- N `riwayat_battle`.

## d. Daftar Fitur

| No | Fitur | Menu | Screenshot |
|----|-------|------|------------|
| 1 | Dashboard (Layout rich: header, tabel trainer, ringkasan) | otomatis | `docs/screenshots/01-dashboard.png` |
| 2 | CRUD Trainer (tambah, daftar, ubah, hapus + cascade) | 1-4 | `docs/screenshots/02-trainer.png` |
| 3 | CRUD Evomon (tambah starter Lv5, daftar, ubah nama, hapus) | 5-8 | `docs/screenshots/03-evomon.png` |
| 4 | Latih / naik level (biaya coins) | 9 | `docs/screenshots/04-latih.png` |
| 5 | Evolusi (min. Lv16) | 10 | `docs/screenshots/05-evolusi.png` |
| 6 | Pulihkan HP (satu Evomon / satu tim) | 11 | `docs/screenshots/06-pulihkan.png` |
| 7 | Battle PvP, HP dan riwayat tersimpan | 12 | `docs/screenshots/07-battle-pvp.png` |
| 8 | Battle melawan Evomon liar, hadiah coins | 13 | `docs/screenshots/08-battle-liar.png` |
| 9 | Riwayat battle: lihat, ubah catatan, hapus | 14-16 | `docs/screenshots/09-riwayat.png` |
| 10 | Laporan pandas/numpy (rekap elemen, power score, kemenangan) + ekspor CSV | 17 | `docs/screenshots/10-laporan.png` |
| 11 | Panel error `rich` untuk semua custom exception | semua | `docs/screenshots/11-error.png` |
| 12 | Data contoh untuk demo | 18 | - |

Power score = `1.5 x attack + 0.5 x max_hp + 2 x level` (dihitung vektor dengan numpy).
CSV hasil ekspor ada di folder `laporan/`.

Contoh penyisipan: `![Dashboard](docs/screenshots/01-dashboard.png)`

## e. Pembagian Tugas

| Anggota | Tanggung jawab |
|---------|----------------|
| I Ketut Agus Budi Suryananta (2501020051) | `model/` (semua class domain), `exceptions.py`, `service.py` |
| Evan Filbert (2501020042) | `database.py`, `repository.py`, `requirements.txt`, `.gitignore` |
| Made Putra Sena Nugraha (2501020054) | `tampilan.py`, `__main__.py`, `README.md`, dokumentasi dan screenshot |

> Sesuaikan tabel ini dengan kontribusi yang sebenarnya di riwayat commit GitHub.

## f. Instalasi dan Menjalankan

```bash
git clone <url-repo>
cd evomon-uas

python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS

pip install -r requirements.txt
python -m evomon
```

Database `evomon.db` dibuat otomatis di folder tempat aplikasi dijalankan.
Untuk demo cepat, pilih menu **18** (Isi Data Contoh).

## Struktur Proyek

```
evomon-uas/
|- evomon/
|  |- __main__.py     # titik masuk: python -m evomon
|  |- exceptions.py
|  |- database.py
|  |- repository.py
|  |- service.py
|  |- tampilan.py
|  '- model/ (evomon.py, battle.py)
|- docs/screenshots/
|- requirements.txt
|- .gitignore
'- README.md
```
