// 5b: pencarian + filter + paginasi -> GET /api/transaksi
import { api } from "./api.js";
import { daftarBerhalaman, el, kolomIsian, query, rupiah, tabel, waktu } from "./util.js";

const KOLOM = [
  { judul: "ID", isi: (t) => String(t.id_transaksi) },
  { judul: "Tanggal", isi: (t) => waktu(t.tanggal_transaksi) },
  { judul: "Plat nomor", isi: (t) => t.plat_nomor },
  { judul: "Pelanggan", isi: (t) => t.nama_pelanggan },
  { judul: "Layanan", isi: (t) => t.nama_layanan },
  { judul: "Status", isi: (t) => t.status_pembayaran },
  { judul: "Total", isi: (t) => rupiah(t.total_bayar), kanan: true },
];

export function transaksi(wadah) {
  const form = el("form", { className: "saring" },
    kolomIsian("Awalan plat nomor", el("input", { name: "q", maxLength: 15, placeholder: "Contoh: AB 10" })),
    kolomIsian("Status", el("select", { name: "status" },
      el("option", { value: "" }, "Semua"),
      ...["Lunas", "Pending", "Batal"].map((s) => el("option", { value: s }, s)))),
    kolomIsian("Dari tanggal", el("input", { name: "dari", type: "date" })),
    kolomIsian("Sampai tanggal", el("input", { name: "sampai", type: "date" })),
    el("button", { type: "submit" }, "Cari"));

  let filter = {}; // filter dikunci saat tombol Cari ditekan, supaya paginasi tidak ikut berubah
  const daftar = daftarBerhalaman(
    (page) => api("GET", `/api/transaksi?${query({ ...filter, page })}`),
    (data) => tabel(KOLOM, data, "Tidak ada transaksi yang cocok. Coba ubah plat atau rentang tanggal."));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    filter = Object.fromEntries(new FormData(form));
    filter.q = filter.q.trim();
    daftar.buka(1);
  });
  wadah.replaceChildren(el("h1", {}, "Cari transaksi"), form, daftar.elemen);
  daftar.buka(1);
}
