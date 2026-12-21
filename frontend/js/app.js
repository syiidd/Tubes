import { api, token } from "./api.js";
import { beranda } from "./beranda.js";
import { transaksi } from "./transaksi.js";
import { pelanggan, sparepart } from "./crud.js";
import { checkout } from "./checkout.js";
import { laporan } from "./laporan.js";

const $ = (id) => document.getElementById(id);

// Daftar halaman. Menu hanya menampilkan yang boleh untuk role user.
// Ini hanya KENYAMANAN tampilan; penjaga sebenarnya tetap butuh_role() di backend.
const HALAMAN = [
  { hash: "#/", judul: "Beranda", role: ["admin", "operator", "manajer"], tampil: beranda },
  { hash: "#/transaksi", judul: "Cari transaksi", role: ["admin", "operator", "manajer"], tampil: transaksi },
  { hash: "#/pelanggan", judul: "Pelanggan", role: ["admin", "operator", "manajer"], tampil: pelanggan },
  { hash: "#/sparepart", judul: "Sparepart", role: ["admin", "operator", "manajer"], tampil: sparepart },
  { hash: "#/checkout", judul: "Transaksi baru", role: ["admin", "operator"], tampil: checkout },
  { hash: "#/laporan", judul: "Laporan", role: ["admin", "manajer"], tampil: laporan },
];

let user = null;

function tampilkanLogin(pesan = "") {
  user = null;
  $("halaman-app").hidden = true;
  $("halaman-login").hidden = false;
  $("isi").replaceChildren();
  $("form-login").reset();
  $("pesan-login").textContent = pesan;
  $("username").focus();
}

function tampilkanHalaman() {
  if (!user) return;
  const boleh = HALAMAN.filter((h) => h.role.includes(user.role));
  const aktif = boleh.find((h) => h.hash === location.hash) ?? boleh[0];
  $("menu").replaceChildren(...boleh.map((h) => {
    const a = document.createElement("a");
    a.href = h.hash;
    a.textContent = h.judul;
    if (h === aktif) a.setAttribute("aria-current", "page");
    return a;
  }));
  aktif.tampil($("isi"), user);
}

async function mulai() {
  if (!token.ambil()) return tampilkanLogin();
  try {
    // Identitas & role ditanyakan ke server, bukan dibaca dari browser yang bisa diubah user.
    user = await api("GET", "/api/me");
  } catch (e) {
    return tampilkanLogin(e.message);
  }
  $("nama-user").textContent = user.username; // textContent, bukan innerHTML: mencegah XSS
  $("role-user").textContent = user.role;
  $("halaman-login").hidden = true;
  $("halaman-app").hidden = false;
  tampilkanHalaman();
}

$("form-login").addEventListener("submit", async (e) => {
  e.preventDefault(); // cegah browser memuat ulang halaman
  const tombol = e.submitter ?? e.target.querySelector("button");
  tombol.disabled = true;
  $("pesan-login").textContent = "";
  try {
    const hasil = await api("POST", "/api/login", {
      username: $("username").value.trim(),
      sandi: $("sandi").value,
    });
    token.simpan(hasil.token);
    await mulai();
  } catch (err) {
    $("pesan-login").textContent = err.message;
    $("sandi").select();
  } finally {
    tombol.disabled = false;
  }
});

$("tombol-keluar").addEventListener("click", () => {
  token.hapus();
  location.hash = "#/";
  tampilkanLogin();
});
window.addEventListener("hashchange", tampilkanHalaman);
window.addEventListener("sesi-habis", () => tampilkanLogin("Sesi berakhir. Silakan masuk lagi."));

mulai();
