// Satu-satunya pintu ke backend. Semua halaman memanggil api(), tidak pernah fetch() langsung.
const KUNCI = "token_bengkel";

// sessionStorage: token hilang saat tab ditutup (localStorage akan menyimpannya terus).
export const token = {
  ambil: () => sessionStorage.getItem(KUNCI),
  simpan: (t) => sessionStorage.setItem(KUNCI, t),
  hapus: () => sessionStorage.removeItem(KUNCI),
};

export class ApiError extends Error {
  constructor(status, pesan) {
    super(pesan);
    this.status = status;
  }
}

export async function api(metode, alamat, data) {
  const header = {};
  if (data !== undefined) header["Content-Type"] = "application/json";
  if (token.ambil()) header.Authorization = `Bearer ${token.ambil()}`;

  let respons;
  try {
    respons = await fetch(alamat, {
      method: metode,
      headers: header,
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch {
    throw new ApiError(0, "Server tidak bisa dihubungi. Pastikan backend sedang berjalan.");
  }

  if (respons.status === 204) return null; // DELETE berhasil: tidak ada isi
  const isi = await respons.json().catch(() => null);
  if (respons.ok) return isi;

  // Token ditolak di tengah pemakaian: beri tahu app.js supaya kembali ke login.
  if (respons.status === 401 && token.ambil()) {
    token.hapus();
    window.dispatchEvent(new Event("sesi-habis"));
  }
  // FastAPI: detail berupa teks (error kita) atau daftar (error validasi 422).
  const detail = isi?.detail;
  const pesan = Array.isArray(detail)
    ? detail.map((d) => d.type === "value_error" ? d.msg.replace("Value error, ", "") : `${d.loc.at(-1)}: ${d.msg}`).join("; ")
    : detail ?? `Terjadi kesalahan di server (${respons.status}).`;
  throw new ApiError(respons.status, pesan);
}
