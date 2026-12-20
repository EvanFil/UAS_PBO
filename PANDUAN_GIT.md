# Panduan Git: Branch, Commit, dan Pull Request (3 Anggota)

Tujuan: setiap anggota punya riwayat kontribusi sendiri di GitHub. Kuncinya: **tiap orang commit dari akunnya sendiri, di branch sendiri, lalu digabung lewat PR.**

## 1. Persiapan (sekali saja)

1. Satu orang (mis. Boy) membuat repo `evomon-uas` di GitHub, lalu **Settings > Collaborators** menambahkan dua anggota lain.
2. Setiap anggota set identitas dengan nama dan email yang sama dengan akun GitHub-nya:
   ```bash
   git config --global user.name "Nama Anda"
   git config --global user.email "email-akun-github@contoh.com"
   ```
3. (Disarankan) **Settings > Branches > Add rule** untuk `main`: wajib Pull Request dan minimal 1 approval.
4. Untuk repo baru, Boy menyiapkan commit awal di `main` dengan `.gitignore`. Anggota lain melakukan `git clone`. Jika repo sudah ada, lanjutkan dari riwayat yang tersedia.

## 2. Pembagian Branch

| Branch | Pemilik | Isi |
|--------|---------|-----|
| `main` | semua | kode stabil, hanya lewat PR |
| `feature/model-exceptions` | Sena | `evomon/__init__.py`, `evomon/model/`, `evomon/exceptions.py` |
| `feature/database-repository` | Boy | `evomon/database.py`, `evomon/repository.py`, `requirements.txt`, `.gitignore` |
| `feature/service` | Sena | `evomon/service.py` |
| `feature/tampilan` | Evan | `evomon/__main__.py`, `evomon/tampilan.py`, `evomon/komponen.py`, `evomon/aksi.py`, `evomon/tim.py`, `evomon/arena.py`, `evomon/sprites.py`, `evomon/style.tcss` |
| `docs/readme` | Evan | `README.md`, `PANDUAN_GIT.md`, `docs/screenshots/` |

Pembagian file pengujian mengikuti [bagian e di README](README.md). Jika tes membutuhkan TUI, jalankan setelah integrasi tampilan.

## 3. Alur Kerja Tiap Anggota

```bash
git checkout main && git pull origin main      # selalu mulai dari main terbaru
git checkout -b feature/database-repository    # buat branch
# ... kerjakan, lalu commit kecil dan sering ...
git add evomon/database.py
git commit -m "feat(database): tambah koneksi SQLite dan skema tabel"
git push -u origin feature/database-repository
```

Lalu di GitHub: **Compare & pull request** -> base `main` -> isi deskripsi -> minta review anggota lain.

## 4. Aturan Commit

Format: `tipe(lingkup): deskripsi singkat`. Tipe: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`.

Contoh per anggota:
- Sena: `feat(model): tambah class Evomon dengan level setter`, `feat(model): override type_multiplier di tiga subclass`, `feat(service): hitung EXP setelah battle PvP`
- Boy: `feat(repository): tambah CRUD trainer`, `fix(repository): ubah IntegrityError jadi DuplicateDataError`, `chore: tambah requirements.txt dan .gitignore`
- Evan: `feat(tampilan): buat menu dinamis dengan Textual`, `feat(tampilan): tampilkan error lewat panel`, `docs: lengkapi README dan screenshot`

Pecah pekerjaan jadi **beberapa commit bermakna** (bukan satu commit raksasa), minimal 5-8 commit per orang.

## 5. Aturan Pull Request

1. Satu PR = satu fitur/branch, judul jelas, misal `Tambah layer repository (CRUD + transaksi)`.
2. **Review silang**: PR Sena di-review Boy, PR Boy di-review Evan, PR Evan di-review Sena. Minimal 1 komentar atau approval.
3. Gunakan **Merge pull request** (jangan force-push ke `main`) agar riwayat tiap orang tetap terlihat.
4. Setelah merge, hapus branch fitur dan semua anggota `git pull origin main`.

## 6. Urutan Merge yang Disarankan

1. `feature/model-exceptions` -> `main`
2. `feature/database-repository` -> `main`
3. `feature/service` -> `main`
4. `feature/tampilan` -> `main`
5. `docs/readme` -> `main` (setelah screenshot diambil)

## 7. Jika Terjadi Konflik

```bash
git checkout feature/tampilan
git pull origin main        # ambil perubahan terbaru
# selesaikan konflik di editor, lalu:
git add .
git commit -m "fix: selesaikan konflik dengan main"
git push
```

## 8. Checklist Sebelum Pengumpulan

- [ ] Setiap anggota punya commit dan minimal 1 PR yang di-merge atas namanya
- [ ] `python -m evomon` jalan dari clone bersih
- [ ] `.gitignore` aktif (tidak ada `evomon.db`, `venv/`, `__pycache__/` di repo)
- [ ] Screenshot sudah ada di `docs/screenshots/` dan terpasang di README
- [ ] Tabel pembagian tugas di README cocok dengan riwayat commit
