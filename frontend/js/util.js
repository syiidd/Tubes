// Alat bantu tampilan yang dipakai beberapa halaman.

// Membuat elemen HTML. Anak berupa teks selalu jadi TextNode, jadi data dari database
// tidak pernah dijalankan sebagai HTML (mencegah XSS).
export function el(tag, atribut = {}, ...anak) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(atribut)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && k !== "list") e[k] = v;
    else e.setAttribute(k, v);
  }
  e.append(...anak.filter((a) => a != null));
  return e;
}

const fRupiah = new Intl.NumberFormat("id-ID", { style: "currency", currency: "IDR", maximumFractionDigits: 0 });
const fAngka = new Intl.NumberFormat("id-ID");
const fWaktu = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeStyle: "short" });
export const rupiah = (n) => fRupiah.format(n);
export const angka = (n) => fAngka.format(n);
export const waktu = (t) => fWaktu.format(new Date(t));

// kolom: [{ judul, isi(baris) -> teks/elemen, kanan? }]
export function tabel(kolom, data, kosong = "Tidak ada data yang cocok.") {
  const kelas = (k) => (k.kanan ? "kanan" : "");
  return el("div", { className: "gulir" },
    el("table", {},
      el("thead", {}, el("tr", {}, ...kolom.map((k) => el("th", { className: kelas(k) }, k.judul)))),
      el("tbody", {}, ...(data.length
        ? data.map((b) => el("tr", {}, ...kolom.map((k) => el("td", { className: kelas(k) }, k.isi(b)))))
        : [el("tr", {}, el("td", { colSpan: kolom.length, className: "tidak" }, kosong))]))));
}

export function kolomIsian(label, input) {
  return el("label", { className: "isian" }, label, input);
}

// Daftar + paginasi. muat(page) mengembalikan { page, ada_berikutnya, data }.
export function daftarBerhalaman(muat, buatTabel) {
  const hasil = el("div");
  const info = el("span", { role: "status" });
  const sebelum = el("button", { type: "button", className: "polos", onclick: () => buka(page - 1) }, "Sebelumnya");
  const berikut = el("button", { type: "button", className: "polos", onclick: () => buka(page + 1) }, "Berikutnya");
  let page = 1;
  let urutan = 0;

  async function buka(tujuan) {
    const nomor = ++urutan; // jawaban lama yang datang terlambat diabaikan
    sebelum.disabled = berikut.disabled = true;
    info.textContent = "Memuat…";
    try {
      const r = await muat(tujuan);
      if (nomor !== urutan) return;
      page = r.page;
      hasil.replaceChildren(buatTabel(r.data));
      info.textContent = `Halaman ${angka(page)}`;
      sebelum.disabled = page <= 1;
      berikut.disabled = !r.ada_berikutnya || page >= 1000;
    } catch (e) {
      if (nomor !== urutan) return;
      hasil.replaceChildren(el("p", { className: "pesan", role: "alert" }, e.message));
      info.textContent = "";
    }
  }
  return { elemen: el("section", {}, hasil, el("div", { className: "halaman" }, sebelum, info, berikut)),
           buka, ulangi: () => buka(page) };
}

// { q: "AB", status: "" } -> "q=AB" (yang kosong tidak dikirim)
export const query = (o) => new URLSearchParams(
  Object.entries(o).filter(([, v]) => v !== "" && v != null)).toString();
