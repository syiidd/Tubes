// 5c: CRUD pelanggan & sparepart. Alurnya sama, jadi satu kode dengan dua pengaturan.
import { api } from "./api.js";
import { angka, daftarBerhalaman, el, kolomIsian, query, rupiah, tabel } from "./util.js";

const PELANGGAN = {
  judul: "Pelanggan", satuan: "pelanggan", alamat: "/api/pelanggan", id: "id_pelanggan", nama: "nama_pelanggan",
  saring: [["q", "Awalan nama"], ["kota", "Kota"]],
  kolom: [
    { judul: "ID", isi: (p) => String(p.id_pelanggan) },
    { judul: "Nama", isi: (p) => p.nama_pelanggan },
    { judul: "Kota", isi: (p) => p.kota },
    { judul: "Telepon", isi: (p) => p.nomor_telepon },
    { judul: "Email", isi: (p) => p.email },
  ],
  isian: [
    { name: "nama_pelanggan", label: "Nama", minLength: 2, maxLength: 100 },
    { name: "kota", label: "Kota", minLength: 2, maxLength: 50 },
    { name: "alamat", label: "Alamat", minLength: 3, maxLength: 150 },
    { name: "nomor_telepon", label: "Nomor telepon", pattern: "08[0-9]{8,12}", title: "Diawali 08, total 10 sampai 14 angka", inputMode: "numeric" },
    { name: "nik", label: "NIK", pattern: "[0-9]{16}", title: "16 angka", inputMode: "numeric", rahasia: true },
    { name: "email", label: "Email", type: "email", maxLength: 120 },
  ],
};

const SPAREPART = {
  judul: "Sparepart", satuan: "sparepart", alamat: "/api/sparepart", id: "id_sparepart", nama: "nama_sparepart",
  saring: [["q", "Awalan nama"], ["merek", "Merek"]],
  kolom: [
    { judul: "Kode", isi: (s) => s.kode_part },
    { judul: "Nama", isi: (s) => s.nama_sparepart },
    { judul: "Merek", isi: (s) => s.merek },
    { judul: "Harga", isi: (s) => rupiah(s.harga_satuan), kanan: true },
    { judul: "Stok", isi: (s) => angka(s.stok), kanan: true },
  ],
  isian: [
    { name: "kode_part", label: "Kode part", minLength: 3, maxLength: 30 },
    { name: "nama_sparepart", label: "Nama", minLength: 2, maxLength: 120 },
    { name: "merek", label: "Merek", maxLength: 60 },
    { name: "harga_satuan", label: "Harga satuan (Rp)", type: "number", min: "1", step: "0.01" },
    { name: "stok", label: "Stok", type: "number", min: "0", step: "1" },
  ],
  // Ikut dikirim saat mengubah, supaya backend tahu stok berapa yang dilihat user (cegah lost update).
  tambahanUbah: (baris) => ({ stok_awal: baris.stok }),
};

function halamanCrud(cfg) {
  return (wadah, user) => {
    const bolehTulis = ["admin", "operator"].includes(user.role);
    const bolehHapus = user.role === "admin";
    const kabar = el("p", { className: "kabar", role: "status" });

    const aksi = (baris) => el("div", { className: "aksi" },
      bolehTulis ? el("button", { type: "button", className: "polos", onclick: () => bukaForm(baris) }, "Ubah") : null,
      bolehHapus ? el("button", { type: "button", className: "polos", onclick: () => bukaHapus(baris) }, "Hapus") : null);
    const kolom = bolehTulis ? [...cfg.kolom, { judul: "Aksi", isi: aksi }] : cfg.kolom;

    // ----- Read -----
    let filter = {};
    const daftar = daftarBerhalaman(
      (page) => api("GET", `${cfg.alamat}?${query({ ...filter, page })}`),
      (data) => tabel(kolom, data));
    const saring = el("form", { className: "saring" },
      ...cfg.saring.map(([name, label]) => kolomIsian(label, el("input", { name, maxLength: 50 }))),
      el("button", { type: "submit" }, "Cari"));
    saring.addEventListener("submit", (e) => {
      e.preventDefault();
      filter = Object.fromEntries([...new FormData(saring)].map(([k, v]) => [k, v.trim()]));
      daftar.buka(1);
    });

    // Jendela dialog: menjalankan kirim(), menutup bila berhasil, menampilkan pesan backend bila gagal.
    function dialog(judul, isi, teksTombol, kelas, kirim) {
      const pesan = el("p", { className: "pesan", role: "alert" });
      const tombol = el("button", { type: "submit", className: kelas }, teksTombol);
      const form = el("form", {}, el("h2", {}, judul), ...isi, pesan,
        el("div", { className: "aksi" }, tombol,
          el("button", { type: "button", className: "polos", onclick: () => d.close() }, "Batal")));
      const d = el("dialog", { onclose: () => d.remove() }, form);
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        tombol.disabled = true;
        pesan.textContent = "";
        try {
          kabar.textContent = await kirim(form);
          d.close();
          daftar.ulangi();
        } catch (err) {
          pesan.textContent = err.message;
          if (err.status === 409) daftar.ulangi(); // data di server berbeda: segarkan daftar di belakang form
        } finally {
          tombol.disabled = false;
        }
      });
      wadah.append(d);
      d.showModal();
    }

    // ----- Create & Update -----
    function bukaForm(baris) {
      const isian = cfg.isian.map(({ label, rahasia, ...atribut }) => {
        const kosongkan = baris && rahasia; // NIK tidak pernah dikirim backend, jadi tidak bisa diisi otomatis
        return kolomIsian(kosongkan ? `${label} (kosongkan bila tidak diubah)` : label,
          el("input", { required: !kosongkan, autocomplete: "off", ...atribut, value: baris && !rahasia ? baris[atribut.name] : "" }));
      });
      dialog(baris ? `Ubah ${cfg.satuan}` : `Tambah ${cfg.satuan}`, isian, "Simpan", "", async (form) => {
        const data = {};
        for (const input of form.querySelectorAll("input")) {
          const nilai = input.value.trim();
          if (nilai !== "") data[input.name] = input.type === "number" ? Number(nilai) : nilai;
        }
        const r = baris
          ? await api("PUT", `${cfg.alamat}/${baris[cfg.id]}`, { ...data, ...cfg.tambahanUbah?.(baris) })
          : await api("POST", cfg.alamat, data);
        return `${r[cfg.nama]} (ID ${r[cfg.id]}) tersimpan.`;
      });
    }

    // ----- Delete -----
    function bukaHapus(baris) {
      dialog(`Hapus ${cfg.satuan}?`,
        [el("p", {}, `${baris[cfg.nama]} (ID ${baris[cfg.id]}) akan dihapus permanen.`)],
        "Hapus", "", async () => {
          await api("DELETE", `${cfg.alamat}/${baris[cfg.id]}`);
          return `${baris[cfg.nama]} (ID ${baris[cfg.id]}) terhapus.`;
        });
    }

    wadah.replaceChildren(
      el("div", { className: "judul" }, el("h1", {}, cfg.judul),
        bolehTulis ? el("button", { type: "button", onclick: () => bukaForm(null) }, `Tambah ${cfg.satuan}`) : null),
      saring, kabar, daftar.elemen);
    daftar.buka(1);
  };
}

export const pelanggan = halamanCrud(PELANGGAN);
export const sparepart = halamanCrud(SPAREPART);
