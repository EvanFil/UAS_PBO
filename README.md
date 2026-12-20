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
memiliki tim **Evomon** (maksimal 5) bertipe Fire, Water, atau Grass. Evomon bisa naik level lewat battle,
dievolusi (min. Lv16), dipulihkan, lalu diadu lewat **Battle PvP** antar-Trainer atau melawan
**Evomon liar**. Hasil battle (HP, EXP, coins, statistik) disimpan di SQLite sehingga data tetap ada
setelah aplikasi ditutup.

Aplikasi ini lanjutan dari tugas UTS/P9 (class domain + custom exception) yang dikembangkan
menjadi aplikasi TUI penuh dengan lapisan database, repository, dan service.

Aturan inti: keunggulan elemen Fire > Grass > Water > Fire (pengali 1.5x / 0.5x),
damage = `(power jurus + attack) x pengali`, pemulihan manual seharga 10 coins, kemenangan memberi coins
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
| - | `Database` | Koneksi SQLite, `PRAGMA foreign_keys = ON`, SQLAlchemy Core, skema tabel |
| - | `Repository` | Seluruh SQL parameterized (`?`) untuk CRUD, transaksi `with self.conn.begin()` |
| - | `EvomonService` | Mengelola EXP, evolusi, battle dan pemulihan |
| | `PembukaScreen` | Memilih trainer tersimpan atau membuat trainer baru |
| | `FormasiModal` | Urutan petarung berdasarkan ID |
| | `Serangan`, `HasilBattle` | Detail serangan dan hasil sementara untuk animasi |
| - | `Tampilan` | TUI Textual dan Rich dan penanganan error |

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
 |                      MoveNotFoundError, FullHPError, InsufficientCoinsError, NoUsableEvomonError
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
| nama | TEXT NOT NULL | UNIQUE bersama `trainer_id` dan `elemen` |
| elemen | TEXT NOT NULL | CHECK Fire/Water/Grass |
| level | INTEGER NOT NULL | CHECK 1-100 |
| exp | INTEGER | Sisa EXP menuju level berikutnya |
| max_hp, hp, attack | INTEGER NOT NULL | CHECK `0 <= hp <= max_hp`, `attack >= 1` |
| trainer_id | INTEGER NOT NULL | FK -> `trainer.id` **ON DELETE CASCADE** |

**statistik**

| Kolom | Tipe | Keterangan |
|-------|------|------------|
| trainer_id | INTEGER | FK ke trainer.id, ON DELETE CASCADE |
| jenis | TEXT | PvP atau Liar |
| menang, kalah | INTEGER | Jumlah per mode, minimal 0 |

Kunci utama gabungan `trainer_id` dan `jenis`. Tiap trainer memiliki maksimal
dua baris statistik dan lima Evomon. Kolom `sudah_evolusi` pada tabel
`evomon` bernilai 0 atau 1.

## d. Daftar fitur dan tangkapan layar

Klik nama tampilan di kolom terakhir untuk membuka gambar ukuran penuh. Setiap contoh menggunakan data permainan tersendiri.

| No. | Fitur | Cara mencoba | Tangkapan layar |
|---|---|---|---|
| 1 | Menu dan karakter ASCII | Pilih trainer, lalu gunakan ← dan → untuk melihat anggota tim. | [Beranda](docs/screenshots/EvoMon-ASCII-Beranda.png) |
| 2 | Kelola trainer | Buat profil dari menu awal. Tekan **2** di beranda untuk memilih, mengganti nama, atau menghapus trainer. | [Buat profil](docs/screenshots/Nama-Trainer.png) · [Daftar trainer](docs/screenshots/Lanjutkan.png) · [Ubah nama](docs/screenshots/Ubah-Nama-Trainer.png) |
| 3 | Kelola Evomon | Tekan **1** untuk menambah anggota pertama atau membuka tim. Pilih anggota untuk melihat detail, mengganti nama, atau menghapusnya. | [Detail tim](docs/screenshots/EvoMon-ASCII-Tim.png) |
| 4 | Kenaikan level | Bertarung hingga EXP mencapai batas level. Max HP naik 3, Attack naik 1, dan HP kembali penuh. | [Hasil naik level](docs/screenshots/Naik-Level.png) |
| 5 | Evolusi | Pilih **Evolusi** untuk Evomon level 16 ke atas yang belum berevolusi. Periksa perubahan atribut dan biaya 30 koin sebelum menyetujui. | [Pratinjau evolusi](docs/screenshots/Evolusi.png) |
| 6 | Pemulihan HP | Pilih **Pulihkan** untuk seluruh tim atau tekan **H** di menu Tim untuk satu Evomon. Biayanya 10 koin per tindakan. | [Pemulihan berhasil](docs/screenshots/Pulihkan.png) |
| 7 | Pertarungan antarpemain | Pilih **Battle PvP**, tentukan trainer lawan, lalu susun kedua tim. Level disetarakan selama duel. | [Formasi](docs/screenshots/Formasi.png) · [Arena PvP](docs/screenshots/Battle-PvP.png) |
| 8 | Pertarungan melawan Evomon liar | Pilih **Battle liar** dan tentukan petarung. Kemenangan memberi hadiah 20 koin hingga batas saldo 100. | [Pertarungan liar](docs/screenshots/EvoMon-ASCII-Battle.png) |
| 9 | Statistik | Tekan **3** untuk melihat jumlah kemenangan, kekalahan, dan persentase kemenangan per mode. | [Statistik pemain](docs/screenshots/Statistik.png) |
| 10 | Penanganan kesalahan | Pilih **Pulihkan** saat HP seluruh tim sudah penuh. Aplikasi menampilkan peringatan dan saldo tetap. | [Peringatan HP penuh](docs/screenshots/HP-Penuh.png) |

Skor kekuatan dihitung dengan rumus `1,5 × Attack + 0,5 × Max HP + 2 × level`.

### Contoh pertarungan dan perkembangan Evomon

| Arena PvP | Kenaikan level setelah pertarungan liar |
|---|---|
| ![Bara milik Boy melawan Tunas milik Sena](docs/screenshots/Battle-PvP.png) | ![Bara naik ke level 2 dan HP terisi penuh menjadi 36](docs/screenshots/Naik-Level.png) |

| Pratinjau evolusi | Pemulihan tim | Pemulihan dibatalkan |
|---|---|---|
| ![Perubahan HP, Attack, dan saldo sebelum evolusi](docs/screenshots/Evolusi.png) | ![HP kembali penuh dan saldo berkurang 10 koin](docs/screenshots/Pulihkan.png) | ![HP sudah penuh sehingga koin tidak dipotong](docs/screenshots/HP-Penuh.png) |

## e. Pembagian Tugas

| Anggota | Peran | Tanggung jawab |
|---|---|---|
| Evan Filbert (2501020042) | **TUI dan dokumentasi** | Menu dinamis, pengelolaan tim, tampilan battle, sprite ASCII, navigasi, notifikasi, README dan tangkapan layar. |
| Made Putra Sena Nugraha (2501020054) | **Model dan logika permainan** | Class Evomon dan Trainer, penerapan OOP, damage, battle, EXP, evolusi, pemulihan HP dan custom exception. |
| I Ketut Agus Budi Suryananta (Boy, 2501020051) | **Database dan repository** | Skema SQLite, CRUD, query berparameter, transaksi, penyimpanan progres dan statistik, serta konfigurasi dependensi. |

### Pembagian file dan branch

Nama file Python dan TCSS berikut berada di folder `evomon/`, kecuali jika jalurnya ditulis lengkap.

| PIC | Branch | File |
|---|---|---|
| Evan | `feature/tampilan` | `__main__.py`, `tampilan.py`, `komponen.py`, `aksi.py`, `tim.py`, `arena.py`, `sprites.py`, `style.tcss` |
| Evan | `docs/readme` | `README.md`, `PANDUAN_GIT.md`, `docs/screenshots/` |
| Sena | `feature/model-exceptions` | `__init__.py`, `model/`, `exceptions.py` |
| Sena | `feature/service` | `service.py` |
| Boy | `feature/database-repository` | `database.py`, `repository.py`, `requirements.txt`, `.gitignore` |

**Pengujian di folder `tests/`**

- Evan menguji tampilan dan navigasi melalui `test_compact.py`, `test_menu_dinamis.py`, `test_pembuka.py` dan `test_nama_trainer.py`.
- Sena menguji mekanik pemulihan melalui `test_pemulihan.py`.
- Boy menguji penyimpanan data melalui `test_tambah.py` dan `test_statistik.py`.

Setiap anggota menggunakan akun GitHub sendiri dan mengajukan pull request ke `main`. Lihat [panduan Git](PANDUAN_GIT.md) untuk urutan penggabungan.

## f. Instalasi dan cara menjalankan

Gunakan **Python 3.10 atau lebih baru** dan terminal minimal 80 kolom × 24 baris. Untuk tabel lebar, gunakan 120 × 32. Pilih salah satu cara mengambil proyek, lalu ikuti petunjuk untuk sistem operasi yang digunakan.

### 1. Ambil proyek

**Dengan Git**, jalankan dua perintah berikut di Terminal atau Command Prompt.

```bash
git clone https://github.com/EvanFil/UAS_PBO.git
cd UAS_PBO
```

**Dengan ZIP**, pilih **Code → Download ZIP** di GitHub, ekstrak arsip, lalu buka terminal di folder hasil ekstraksi (biasanya `UAS_PBO-main`). Jika sudah punya salinan proyek, langsung buka folder tersebut.

Pastikan `requirements.txt` dan folder `evomon/` terlihat saat menjalankan `ls` di macOS/Linux atau `dir` di Windows.

### 2. Pasang dependensi dan jalankan

**macOS dan Linux** · Terminal

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m evomon
```

**Windows** · Command Prompt (CMD)

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m evomon
```

Menu awal akan muncul. Pilih **Mulai Permainan Baru**, masukkan nama trainer, lalu pilih **Tambah Evomon**. Tekan **Q** di menu awal atau beranda untuk keluar. SQLite membuat `evomon.db` secara otomatis di folder kerja. Jalankan game dari folder yang sama agar progres tetap terbaca.

### 3. Buka kembali atau jalankan pengujian

Pada sesi terminal baru, buka folder proyek dan aktifkan kembali lingkungan dengan `source .venv/bin/activate` (macOS/Linux) atau `.venv\Scripts\activate.bat` (CMD). Jalankan `python -m evomon` untuk bermain. Untuk menguji aplikasi, jalankan perintah berikut saat game ditutup.

```bash
python -m unittest discover -s tests
```

Pengujian menggunakan database sementara. Ketik `deactivate` untuk keluar dari lingkungan virtual.

## Panduan bermain

### Menu awal

![Menu tanpa trainer](docs/screenshots/Awal-Kosong.png)
![Formulir trainer](docs/screenshots/Nama-Trainer.png)

![Layar pembuka](docs/screenshots/Menu-Awal.png)

- **Mulai Permainan Baru** hanya meminta nama trainer. Setiap trainer baru otomatis mendapat 100 coins dan tim kosong. Progres trainer lain tetap tersimpan di database yang sama. Trainer tetap bisa saling bertanding di PvP.
- **Lanjutkan Permainan** menampilkan daftar trainer beserta jumlah Evomon dan saldo. Pilih trainer dengan panah dan tekan **Enter**. Pilihan ini hanya muncul jika ada trainer tersimpan. Setelah trainer terakhir dihapus, pilihan ini kembali disembunyikan.
- **Esc** dari beranda kembali ke menu awal. Di formulir atau pemilih trainer, **Esc** membatalkan pilihan.
- **Q** dari beranda atau menu awal menutup game. Setiap aksi yang berhasil otomatis disimpan.

![Lanjutkan permainan](docs/screenshots/Lanjutkan.png)

### Ubah nama trainer

Tekan **2** dari beranda, pilih **Ubah nama trainer**, lalu simpan nama baru.
Saldo, tim, dan statistik tetap terhubung ke ID trainer yang sama.
Pemain tidak bisa mengatur coins lewat formulir trainer.
 
![Formulir ubah nama](docs/screenshots/Ubah-Nama-Trainer.png)

### Menu dinamis

Beranda menyesuaikan pilihan dengan trainer aktif setiap kali data berubah.

| Kondisi | Pilihan di beranda |
|---|---|
| Belum ada trainer | Buat Trainer dan Keluar |
| Trainer aktif belum punya Evomon | Tambah Evomon, Trainer, Statistik, dan Keluar |
| Trainer aktif memiliki Evomon | Tim, Battle liar, Battle PvP, Evolusi, Pulihkan, Trainer, Statistik, dan Keluar |

Setelah membuat trainer, pilih **Tambah Evomon** di beranda untuk merekrut anggota pertama. Saat semua anggota pingsan, menu tetap lengkap
agar pemain bisa memulihkan tim. Setelah berganti trainer atau menghapus anggota
terakhir, beranda mengikuti kondisi terbaru.

![Belum ada trainer](docs/screenshots/Buat-Trainer.png)
![Tim kosong](docs/screenshots/Tambah-Evomon.png)
![Tim aktif](docs/screenshots/EvoMon-ASCII-Beranda.png)

### Pembaruan database

Gunakan Python 3.10 atau lebih baru. Sebelum memperbarui, tutup game dan buat
salinan cadangan `evomon.db`. Jalankan game dari folder yang berisi database lama.
Untuk database lama, game membuat salinan cadangan sebelum memperbarui aturan nama dan menghitung statistik
dari hasil battle lama yang masih tersimpan. Tabel lama dibiarkan sebagai arsip.
Game baru hanya menyimpan total menang dan kalah per mode.

### Formasi dan statistik

- **Battle liar** membuka pemilihan petarung. Untuk **PvP**, pilih lawan lalu susun tim masing-masing.
- Gunakan **↑ ↓** dan **Enter** untuk satu petarung. Untuk beberapa petarung,
  tekan **Spasi** sesuai urutan masuk arena. **A** memilih semua atau membatalkan semua tanda.
  **Enter** mengonfirmasi dan **Esc** membatalkan sebelum battle dimulai.
- **3** menampilkan statistik trainer aktif. Persentase kemenangan dihitung dari jumlah
  menang dibagi total battle dikali 100. Kedua trainer mendapat pembaruan setelah PvP.

![Pilihan petarung](docs/screenshots/Formasi.png)
![Statistik pemain](docs/screenshots/Statistik.png)

### Menambah Evomon

Saat tim kosong, pilih **Tambah Evomon** (1). Untuk anggota berikutnya, buka **Tim** (1), lalu tekan **E**. Setiap Evomon baru, termasuk yang pertama,
berharga **5 coins**. Setelah mengetik nama, gunakan **Tab** lalu **Enter** untuk memilih elemen sebelum menyimpan. Satu trainer bisa memiliki maksimal **5 Evomon**.
Jika saldo kurang dari 5 coins atau tim sudah penuh, aplikasi menampilkan
peringatan. Membatalkan formulir atau memasukkan nama dan elemen yang sama tidak memotong saldo.
Nama sama boleh untuk elemen berbeda, termasuk saat mengganti nama.
Saldo dan anggota baru disimpan dalam satu transaksi SQLite.

### Kontrol Compact RPG

Gunakan terminal minimal 80 kolom × 24 baris. Untuk tabel lebar, gunakan 120 × 32.

- **↑ ↓** memilih menu, **Enter** membuka pilihan, **← →** mengganti pratinjau anggota tim.
  Pilihan ini juga menjadi pilihan awal saat membuka Tim atau Evolusi.
  Hanya anggota yang masih punya HP yang bisa dipilih untuk battle.
- **Pulihkan** memulihkan semua anggota yang kehilangan HP dengan biaya total **10 coins**.
- Di menu Tim, tekan **H** untuk memulihkan satu Evomon seharga **10 coins**.
  Evomon yang pingsan juga bisa dipulihkan. Jika HP target sudah penuh (`FullHPError`),
  tim kosong, atau saldo kurang dari 10 coins, HP dan saldo tidak berubah.
  Perubahan HP dan saldo disimpan dalam satu transaksi SQLite.
- **1** Tambah Evomon atau Tim, **2** Buat Trainer atau Trainer, **3** Statistik, **Q** keluar. Tombol **1** dan **3** aktif setelah ada trainer.
- Di Tim, **C** menampilkan jalur evolusi, **Enter** membuka aksi, dan **E** menambah Evomon.

## Alur kode saat bermain

1. `__main__.py` membuka database, membuat repository dan service, lalu menjalankan TUI.
2. `PembukaScreen` menampilkan pilihan awal. Setelah pemain memilih trainer, `UtamaScreen.segarkan()` membaca tim dan `_susun_menu()` menentukan menu yang tersedia.
3. Saat pemain memilih Battle liar, `_liar()` meminta formasi. `EvomonService.battle_liar()` menjalankan battle lalu menyimpan hasilnya. PvP memakai `battle_pvp()`.
4. Setiap petarung di bawah level 100 menerima 30–40 EXP hingga batas level. Di `model/evomon.py`, `target_exp()` menghitung kebutuhan EXP mulai dari 100 dan bertambah 10 tiap level. `terima_exp()` menyimpan sisanya, menaikkan Max HP sebesar 3 dan Attack sebesar 1, lalu mengisi HP sampai penuh saat naik level.
5. `layar_battle()` di `arena.py` menyiapkan ringkasan. Setelah animasi selesai, `BattleScreen` menampilkan hasilnya. Saat pemain menekan Enter, beranda membaca ulang data.
6. Jika aksi pemain memicu exception, `AksiMixin._jalankan()` menangkapnya. Fungsi `lapor()` di `komponen.py` memilih pesan yang tampil. Contohnya, `FullHPError` muncul saat pemain mencoba memulihkan HP yang sudah penuh.

## Struktur Proyek

```
UAS_PBO/
|- evomon/
|  |- __main__.py     # titik masuk: python -m evomon
|  |- exceptions.py
|  |- database.py
|  |- repository.py
|  |- service.py
|  |- tampilan.py     # menu awal, beranda dan navigasi
|  |- komponen.py     # dialog, panel dan notifikasi
|  |- aksi.py         # aksi bersama dan penanganan exception
|  |- tim.py          # pengelolaan anggota tim
|  |- arena.py        # formasi, animasi dan hasil battle
|  |- style.tcss      # tata letak dan warna
|  |- sprites.py      # karakter ASCII
|  '- model/ (evomon.py, battle.py)
|- tests/
|- PANDUAN_GIT.md
|- docs/screenshots/
|- requirements.txt
|- .gitignore
'- README.md
```
