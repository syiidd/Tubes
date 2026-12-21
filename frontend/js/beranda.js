// Hak akses per role, sama dengan butuh_role(...) di backend/app/main.py.
const HAK = [
  ["Mencari transaksi servis", ["admin", "operator", "manajer"]],
  ["Melihat pelanggan dan sparepart", ["admin", "operator", "manajer"]],
  ["Menambah dan mengubah pelanggan dan sparepart", ["admin", "operator"]],
  ["Menghapus pelanggan dan sparepart", ["admin"]],
  ["Membuat transaksi servis (checkout)", ["admin", "operator"]],
  ["Melihat laporan bulanan", ["admin", "manajer"]],
];

export function beranda(wadah, user) {
  wadah.innerHTML = `
    <h1>Hak akses kamu</h1>
    <div class="gulir"><table>
      <thead><tr><th>Fitur</th><th>Status</th></tr></thead>
      <tbody></tbody>
    </table></div>`; // teks tetap, tanpa data user, jadi innerHTML aman di sini
  const tbody = wadah.querySelector("tbody");
  for (const [fitur, role] of HAK) {
    const boleh = role.includes(user.role);
    const baris = tbody.insertRow();
    baris.insertCell().textContent = fitur;
    const status = baris.insertCell();
    status.textContent = boleh ? "Boleh" : "Tidak boleh";
    status.className = boleh ? "ya" : "tidak";
  }
}
