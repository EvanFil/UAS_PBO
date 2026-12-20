"""Aksi bersama untuk layar pembuka, beranda dan tim."""

from rich.text import Text
from textual import work
from .exceptions import EvomonError, RuleViolationError
from .model import KELAS_ELEMEN
from .komponen import FormModal, KUNING, KonfirmasiModal, PilihModal, REDUP, aman, lapor


class AksiMixin:
    """Operasi CRUD/aksi yang dipakai beranda maupun Tim/Deck.

    Kelas pemakai wajib punya `self.service`.
    """

    sibuk = False

    async def _dialog(self, layar):
        return await self.app.push_screen(layar, wait_for_dismiss=True)

    async def _form(self, judul, fields):
        return await self._dialog(FormModal(judul, fields))

    async def _ya(self, pesan, judul="Konfirmasi"):
        return await self._dialog(KonfirmasiModal(pesan, judul))

    async def _pilih_modal(self, judul, opsi):
        return await self._dialog(PilihModal(judul, opsi))

    # --- eksekusi aman (worker) ---
    @work(group="aksi")
    async def _jalankan(self, fn):
        try:
            await fn()
        except EvomonError as e:
            lapor(self.app, e)
        except Exception as e:  # noqa: BLE001
            lapor(self.app, e, "Aksi gagal")
        finally:
            self.sibuk = False

    def _mulai(self, fn):
        if self.sibuk:
            return
        self.sibuk = True
        self._jalankan(fn)

    # --- util ---
    def _ev(self, eid):
        r = next((e for e in self.service.daftar_evomon() if e["id"] == eid), None)
        if r is None:
            raise RuleViolationError("Evomon tidak ditemukan")
        return r

    async def pilih_evomon(self, tid, judul, indeks=0):
        tim = [e for e in self.service.daftar_evomon() if e["trainer_id"] == tid]
        if not tim:
            raise RuleViolationError("Trainer ini belum punya Evomon")
        tim = tim[indeks:] + tim[:indeks]
        opsi = [(f"{e['nama']} · {e['elemen']}  Lv{e['level']}  HP {e['hp']}/{e['max_hp']}", e["id"])
                for e in tim]
        return await self._pilih_modal(judul, opsi)

    # --- trainer ---
    async def do_tambah_trainer(self):
        h = await self._form("Tambah Trainer", [
            {"id": "nama", "label": "Nama trainer", "value": ""}])
        if h is None:
            return None
        tid = self.service.tambah_trainer(h["nama"])
        self.app.notify(f"Selamat datang, {aman(h['nama'])}! Ayo bentuk timmu.")
        return tid

    async def do_ubah_trainer(self, tid):
        lama = self.service.ambil_trainer(tid)
        h = await self._form("Ubah Nama Trainer", [
            {"id": "nama", "label": "Nama trainer", "value": lama.name}])
        if h is None:
            return False
        self.service.ubah_trainer(tid, h["nama"])
        self.app.notify("Nama trainer berhasil diubah!")
        return True

    async def do_hapus_trainer(self, tid):
        nama = self.service.ambil_trainer(tid).name
        if not await self._ya(f"Hapus trainer '{nama}'?\nSemua Evomon miliknya ikut terhapus."):
            return False
        self.service.hapus_trainer(tid)
        self.app.notify("Trainer telah meninggalkan arena.")
        return True

    async def do_pulihkan_tim(self, tid):
        n = self.service.pulihkan_tim(tid)
        self.app.notify(f"{n} Evomon kembali siap!  −{self.service.BIAYA_PULIHKAN} coins")
        return n

    # --- evomon ---
    async def do_tambah_evomon(self, tid):
        self.service.cek_tambah_evomon(tid)
        biaya = self.service.BIAYA_TAMBAH
        h = await self._form(f"Tambah Evomon (Lv. 1) · {biaya} coins", [
            {"id": "nama", "label": "Nama Evomon", "value": ""},
            {"id": "elemen", "label": "Elemen  ·  Tab lalu Enter untuk memilih", "value": "Fire",
             "pilihan": list(KELAS_ELEMEN)}])
        if h is None:
            return None
        eid = self.service.tambah_evomon(tid, h["nama"], h["elemen"])
        self.app.notify(f"{aman(h['nama'])} ({h['elemen']}) bergabung!  −{biaya} coins")
        return eid

    async def do_ubah_evomon(self, eid):
        r = self._ev(eid)
        h = await self._form(f"Ubah nama · {r['elemen']}", [
            {"id": "nama", "label": "Nama", "value": r["nama"]}])
        if h is None:
            return False
        self.service.ubah_evomon(eid, h["nama"])
        self.app.notify(f"{aman(r['nama'])} kini bernama {aman(h['nama'])}!")
        return True

    async def do_hapus_evomon(self, eid):
        r = self._ev(eid)
        if not await self._ya(f"Lepas {r['nama']} ({r['elemen']}) dari tim?"):
            return False
        self.service.hapus_evomon(eid)
        self.app.notify(f"{aman(r['nama'])} meninggalkan tim.")
        return True

    async def do_evolusi(self, eid):
        r = self._ev(eid)
        p = self.service.pratinjau_evolusi(eid)
        ringkas = Text()
        ringkas.append(f"{r['nama']} · {r['elemen']}  Lv{r['level']}\n\n", style=f"bold {KUNING}")
        ringkas.append(f"HP maks   {p['hp_sebelum']} ➜ {p['hp_sesudah']}"
                       f" (+{p['hp_sesudah'] - p['hp_sebelum']})\n")
        ringkas.append(f"Attack    {p['atk_sebelum']} ➜ {p['atk_sesudah']}"
                       f" (+{p['atk_sesudah'] - p['atk_sebelum']})\n")
        ringkas.append(f"Coins     {p['coins_sebelum']} ➜ {p['coins_sesudah']}"
                       f" (-{p['biaya']})\n\n")
        ringkas.append("Evolusi hanya bisa 1x seumur hidup.", style=REDUP)
        if not await self._ya(ringkas, "Pratinjau Evolusi"):
            return False
        e = self.service.evolusi(eid)
        self.app.notify(f"★ {aman(e.name)} berevolusi! HP maks {e.max_hp}, ATK {e.attack}."
                        f" Sisa coins: {p['coins_sesudah']}", title="Evolusi berhasil!")
        return True

    async def do_pulihkan_evomon(self, eid):
        r = self._ev(eid)
        self.service.pulihkan_evomon(eid)
        self.app.notify(f"{aman(r['nama'])} kembali siap!  −{self.service.BIAYA_PULIHKAN} coins")
        return True


# ───────────────────────── Tim / Deck ─────────────────────────
