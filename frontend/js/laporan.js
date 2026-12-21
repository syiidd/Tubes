// 5e: laporan agregasi -> GET /api/laporan/bulanan?tahun=
import { api } from "./api.js";
import { angka, el, kolomIsian, rupiah, tabel } from "./util.js";

const namaBulan = (b, gaya) => new Intl.DateTimeFormat("id-ID", { month: gaya }).format(new Date(`${b}-01T00:00`));
const miliar = (n) => `${(n / 1e9).toLocaleString("id-ID", { maximumFractionDigits: 1 })} M`;

function grafik(data) {
  const maks = Math.max(...data.map((d) => d.total_pendapatan));
  return el("figure", { className: "grafik" },
    el("figcaption", {}, "Pendapatan lunas per bulan (miliar rupiah)"),
    el("div", { className: "batang-batang" }, ...data.map((d) => {
      const batang = el("div", { className: "batang" });
      batang.style.height = `${(d.total_pendapatan / maks) * 180}px`;
      return el("div", { className: "bulan", tabIndex: 0,
        ariaLabel: `${namaBulan(d.bulan, "long")}: ${rupiah(d.total_pendapatan)}` },
        el("span", { className: "tip" }, rupiah(d.total_pendapatan), el("br"), `${angka(d.jumlah_transaksi)} transaksi`),
        // Label angka hanya di bulan tertinggi; sisanya lewat sorotan mouse dan tabel di bawah.
        d.total_pendapatan === maks ? el("span", { className: "nilai" }, miliar(maks)) : null,
        batang, el("span", {}, namaBulan(d.bulan, "short")));
    })));
}

export function laporan(wadah) {
  const isi = el("div");
  const tahun = el("select", { onchange: muat }, ...[2026, 2025].map((t) => el("option", { value: t }, String(t))));
  let urutan = 0;

  async function muat() {
    const nomor = ++urutan;
    isi.replaceChildren(el("p", { role: "status" }, "Menghitung laporan…"));
    let anak;
    try {
      const r = await api("GET", `/api/laporan/bulanan?tahun=${tahun.value}`);
      const jumlah = (k) => r.per_bulan.reduce((a, b) => a + b[k], 0);
      anak = !r.per_bulan.length ? [el("p", {}, "Belum ada transaksi lunas di tahun ini.")] : [
        el("p", { className: "total" }, `Pendapatan ${r.tahun} `, el("strong", {}, rupiah(jumlah("total_pendapatan"))),
          ` dari ${angka(jumlah("jumlah_transaksi"))} transaksi lunas`),
        grafik(r.per_bulan),
        el("h2", {}, "Rincian per bulan"),
        tabel([
          { judul: "Bulan", isi: (b) => namaBulan(b.bulan, "long") },
          { judul: "Transaksi lunas", isi: (b) => angka(b.jumlah_transaksi), kanan: true },
          { judul: "Pendapatan", isi: (b) => rupiah(b.total_pendapatan), kanan: true },
        ], r.per_bulan),
        el("h2", {}, "10 layanan dengan pendapatan tertinggi"),
        tabel([
          { judul: "Layanan", isi: (l) => l.nama_layanan },
          { judul: "Transaksi lunas", isi: (l) => angka(l.jumlah_transaksi), kanan: true },
          { judul: "Pendapatan", isi: (l) => rupiah(l.total_pendapatan), kanan: true },
        ], r.top10_layanan)];
    } catch (e) {
      anak = [el("p", { className: "pesan", role: "alert" }, e.message)];
    }
    if (nomor === urutan) isi.replaceChildren(...anak);
  }
  wadah.replaceChildren(el("div", { className: "judul" }, el("h1", {}, "Laporan bulanan"), kolomIsian("Tahun", tahun)), isi);
  muat();
}
