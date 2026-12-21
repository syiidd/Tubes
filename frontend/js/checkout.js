// 5d: transaksi servis baru -> POST /api/checkout
import { api } from "./api.js";
import { angka, el, kolomIsian, query, rupiah, tabel } from "./util.js";

// Kotak cari dengan daftar pilihan dari backend. saatPilih(baris) dipanggil ketika satu baris dipilih.
function kotakPilih(label, alamat, teks, saatPilih, kosongkan = false) {
  const daftar = el("div", { className: "pilihan", hidden: true });
  const input = el("input", { autocomplete: "off", placeholder: "Ketik awal nama" });
  let jeda, urutan = 0;

  async function cari() {
    const nomor = ++urutan;
    let anak;
    try {
      const { data } = await api("GET", `${alamat}?${query({ q: input.value.trim() })}`);
      anak = data.length
        ? data.slice(0, 8).map((b) => el("button", { type: "button", onclick: () => pilih(b) }, teks(b)))
        : [el("p", {}, "Tidak ditemukan")];
    } catch (e) {
      anak = [el("p", { className: "pesan" }, e.message)];
    }
    if (nomor !== urutan) return;
    daftar.replaceChildren(...anak);
    daftar.hidden = false;
  }
  function pilih(baris) {
    urutan++;
    input.value = kosongkan ? "" : teks(baris);
    daftar.hidden = true;
    input.focus();
    saatPilih(baris);
  }
  input.addEventListener("input", () => {
    if (!kosongkan) saatPilih(null); // teks diubah = pilihan lama batal
    clearTimeout(jeda);
    jeda = setTimeout(cari, 250); // tunggu berhenti mengetik, jangan kirim request per huruf
  });
  input.addEventListener("click", () => { if (daftar.hidden) cari(); });
  const kotak = el("div", { className: "kotak-pilih" }, kolomIsian(label, input), daftar);
  kotak.addEventListener("focusout", (e) => { if (!kotak.contains(e.relatedTarget)) { urutan++; daftar.hidden = true; } });
  kotak.addEventListener("keydown", (e) => { if (e.key === "Escape") daftar.hidden = true; });
  return kotak;
}

export function checkout(wadah) {
  let pelanggan = null, mekanik = null, layanan = null;
  const items = new Map(); // id_sparepart -> { part, qty }

  const plat = el("input", { required: true, maxLength: 15, placeholder: "Contoh: D 1234 ABC",
    pattern: " *[A-Za-z]{1,2} *[1-9][0-9]{0,3} *[A-Za-z]{1,3} *", title: "1-2 huruf, 1-4 angka, 1-3 huruf. Contoh: D 1234 ABC", autocomplete: "off" });
  const keranjang = el("div");
  const total = el("strong");
  const pesan = el("p", { className: "pesan", role: "alert" });
  const tombol = el("button", { type: "submit" }, "Simpan transaksi");

  function gambar() {
    keranjang.replaceChildren(tabel([
      { judul: "Sparepart", isi: ({ part }) => part.nama_sparepart },
      { judul: "Harga", isi: ({ part }) => rupiah(part.harga_satuan), kanan: true },
      { judul: "Jumlah", kanan: true, isi: (i) => el("input", {
          type: "number", min: "1", max: "100", step: "1", required: true, value: i.qty, className: "qty",
          ariaLabel: `Jumlah ${i.part.nama_sparepart}`,
          oninput: (e) => { i.qty = Number(e.target.value); hitung(); } }) },
      { judul: "Aksi", isi: ({ part }) => el("button", { type: "button", className: "polos",
          onclick: () => { items.delete(part.id_sparepart); gambar(); } }, "Keluarkan") },
    ], [...items.values()], "Belum ada sparepart. Tambahkan minimal satu."));
    hitung();
  }
  function hitung() {
    let t = layanan?.harga ?? 0;
    for (const { part, qty } of items.values()) t += part.harga_satuan * qty;
    total.textContent = rupiah(t);
  }

  const form = el("form", {},
    el("div", { className: "dua" },
      kotakPilih("Pelanggan", "/api/pelanggan", (p) => `${p.nama_pelanggan}, ${p.kota} (ID ${p.id_pelanggan})`, (p) => { pelanggan = p; }),
      kolomIsian("Plat nomor", plat),
      kotakPilih("Mekanik aktif", "/api/mekanik", (m) => `${m.nama_mekanik}, ${m.spesialisasi}`, (m) => { mekanik = m; }),
      kotakPilih("Layanan", "/api/layanan", (l) => `${l.nama_layanan}, ${rupiah(l.harga)}`, (l) => { layanan = l; hitung(); })),
    el("h2", {}, "Sparepart"),
    kotakPilih("Tambah sparepart", "/api/sparepart",
      (s) => `${s.nama_sparepart}, ${rupiah(s.harga_satuan)}, stok ${angka(s.stok)}`,
      (s) => {
        const ada = items.get(s.id_sparepart);
        if (ada) ada.qty += 1; else items.set(s.id_sparepart, { part: s, qty: 1 });
        gambar();
      }, true),
    keranjang,
    el("p", { className: "total" }, "Perkiraan total ", total),
    pesan, tombol);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const kurang = [!pelanggan && "pelanggan", !mekanik && "mekanik", !layanan && "layanan", !items.size && "sparepart"].filter(Boolean);
    if (kurang.length) { pesan.textContent = `Pilih dulu: ${kurang.join(", ")}.`; return; }
    tombol.disabled = true; // cegah klik dua kali = dua transaksi
    pesan.textContent = "";
    try {
      // Hanya ID dan jumlah yang dikirim. Harga dihitung backend, karena angka dari browser bisa dipalsukan.
      const r = await api("POST", "/api/checkout", {
        id_pelanggan: pelanggan.id_pelanggan, id_mekanik: mekanik.id_mekanik, id_layanan: layanan.id_layanan,
        plat_nomor: plat.value.trim(),
        items: [...items.values()].map(({ part, qty }) => ({ id_sparepart: part.id_sparepart, qty })),
      });
      wadah.replaceChildren(el("h1", {}, "Transaksi tersimpan"),
        el("p", {}, `ID transaksi ${r.id_transaksi}, ${r.jumlah_item} jenis sparepart.`),
        el("p", { className: "total" }, "Total dibayar ", el("strong", {}, rupiah(r.total_bayar))),
        el("button", { type: "button", onclick: () => checkout(wadah) }, "Buat transaksi lagi"));
    } catch (err) {
      pesan.textContent = err.status === 409 ? `${err.message}. Transaksi dibatalkan, tidak ada data yang berubah.` : err.message;
    } finally {
      tombol.disabled = false;
    }
  });
  wadah.replaceChildren(el("h1", {}, "Transaksi baru"), form);
  gambar();
}
