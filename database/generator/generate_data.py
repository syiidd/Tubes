import csv
import datetime
import os
import random
import subprocess
import time

# Konfigurasi dari Environment Variable (fallback ke MySQL 8.4.3 Laragon lokal)
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "bengkel_latihan")
# Kunci AES tidak ditulis di kode (Tahap 6 no.7). Kalau kosong, berhenti di awal (fail-fast).
AES_ENCRYPTION_KEY = os.getenv("AES_ENCRYPTION_KEY", "").strip()
if not AES_ENCRYPTION_KEY:
    raise SystemExit("ERROR: AES_ENCRYPTION_KEY kosong. Isi di .env, lalu muat ke environment (lihat README.md).")
MYSQL_BIN = os.getenv("MYSQL_BIN", r"C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe")

# file ini ada di database/generator/, naik 3 level ke root proyek
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

N_MASTER = 3500
N_TRANSAKSI = 1_000_000
N_DETAIL = 10_000

random.seed(42)

NAMA_DEPAN = [
    "Budi", "Andi", "Siti", "Dewi", "Rizky", "Fajar", "Naufal", "Bramantyo",
    "Abdillah", "Agus", "Rina", "Putri", "Dian", "Hendra", "Wahyu", "Yudi",
    "Eka", "Ayu", "Taufik", "Rama", "Lestari", "Indra", "Bayu", "Surya"
]
NAMA_BELAKANG = [
    "Santoso", "Pratama", "Wijaya", "Kusuma", "Saputra", "Hidayat", "Nugroho",
    "Setiawan", "Wibowo", "Kurniawan", "Siregar", "Hakim", "Irawan", "Armasetya",
    "Utomo", "Permana", "Maulana", "Gunawan", "Susanto", "Rahman"
]


def to_mysql_path(path: str) -> str:
    return os.path.abspath(path).replace("\\", "/")


def generate_csv_files() -> float:
    t0 = time.time()

    # 1. pelanggan (3.500 baris, kota tidak seragam, email unik, NIK 16 digit)
    kota_list = ["Surabaya", "Jakarta", "Bandung", "Sidoarjo", "Malang", "Semarang", "Medan"]
    kota_weights = [30, 25, 15, 12, 8, 6, 4]
    base_daftar = datetime.date(2022, 1, 1)

    with open(os.path.join(DATA_DIR, "pelanggan.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nama_pelanggan", "kota", "alamat", "nomor_telepon", "nik_plain", "email", "tanggal_daftar"])
        for i in range(1, N_MASTER + 1):
            nama = f"{random.choice(NAMA_DEPAN)} {random.choice(NAMA_BELAKANG)}"
            kota = random.choices(kota_list, weights=kota_weights, k=1)[0]
            alamat = f"Jl. Merdeka No. {random.randint(1, 250)} Blok {chr(65 + (i % 10))}"
            telp = f"08{random.randint(11, 99)}{random.randint(10000000, 99999999)}"
            nik = f"3578{random.randint(100000000000, 999999999999)}"
            email = f"pelanggan{i}@bengkel-sbd.id"
            tgl = base_daftar + datetime.timedelta(days=random.randint(0, 1400))
            w.writerow([nama, kota, alamat, telp, nik, email, tgl.isoformat()])

    # 2. mekanik (3.500 baris, spesialisasi & status tidak seragam)
    spes_list = ["Mesin", "Tune Up", "Kaki-kaki", "Kelistrikan", "AC", "Body Repair"]
    spes_weights = [30, 25, 15, 12, 10, 8]
    status_mek = ["Aktif", "Cuti", "Nonaktif"]
    status_mek_w = [80, 15, 5]

    with open(os.path.join(DATA_DIR, "mekanik.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nama_mekanik", "spesialisasi", "pengalaman_tahun", "status_mekanik"])
        for i in range(1, N_MASTER + 1):
            nama = f"{random.choice(NAMA_DEPAN)} {random.choice(NAMA_BELAKANG)} #{i}"
            spes = random.choices(spes_list, weights=spes_weights, k=1)[0]
            exp = random.choices(range(1, 16), weights=[15 - abs(k - 5) for k in range(1, 16)], k=1)[0]
            st = random.choices(status_mek, weights=status_mek_w, k=1)[0]
            w.writerow([nama, spes, exp, st])

    # 3. layanan (3.500 baris, kategori sesuai ENUM & tidak seragam)
    kat_list = ["Perawatan Rutin", "Mekanis", "Kelistrikan", "AC", "Bodywork & Cat"]
    kat_weights = [35, 25, 18, 12, 10]
    layanan_harga = []

    with open(os.path.join(DATA_DIR, "layanan.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nama_layanan", "kategori", "harga", "durasi_menit"])
        for i in range(1, N_MASTER + 1):
            kat = random.choices(kat_list, weights=kat_weights, k=1)[0]
            nama = f"Paket {kat} #{i}"
            harga = random.randrange(75_000, 2_500_000, 5_000)
            durasi = random.choice([30, 45, 60, 90, 120, 180, 240])
            layanan_harga.append(harga)
            w.writerow([nama, kat, f"{harga:.2f}", durasi])

    # 4. sparepart (3.500 baris, kode_part unik, stok 50..500)
    merek_list = ["Toyota Genuine", "Honda Genuine", "Denso", "Bosch", "GS Astra", "KYB", "Bridgestone"]
    merek_weights = [25, 22, 18, 13, 10, 7, 5]
    part_harga = []

    with open(os.path.join(DATA_DIR, "sparepart.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["kode_part", "nama_sparepart", "merek", "harga_satuan", "stok"])
        for i in range(1, N_MASTER + 1):
            kode = f"PRT-{i:05d}"
            merek = random.choices(merek_list, weights=merek_weights, k=1)[0]
            nama = f"Sparepart {merek} Tipe-{i}"
            harga = random.randrange(25_000, 1_500_000, 5_000)
            stok = random.randint(50, 500)
            part_harga.append(harga)
            w.writerow([kode, nama, merek, f"{harga:.2f}", stok])

    # 5. transaksi_servis (1.000.000 baris — distribusi tidak seragam & super cepat)
    print(f"Generating {N_TRANSAKSI:,} rows for transaksi_servis.csv ...", flush=True)
    kode_plat = ["L", "B", "W", "N", "D", "AB", "H"]
    plat_pool = [
        f"{random.choices(kode_plat, weights=[30, 25, 15, 12, 8, 5, 5], k=1)[0]} "
        f"{random.randint(1000, 9999)} "
        f"{chr(random.randint(65, 90))}{chr(random.randint(65, 90))}"
        for _ in range(5000)
    ]
    # Pre-build status pool (75% Lunas, 15% Pending, 10% Batal) untuk kecepatan O(1)
    status_pool = ["Lunas"] * 75 + ["Pending"] * 15 + ["Batal"] * 10
    # Pre-build date pool 2 tahun terakhir (lebih ramai di 6 bulan terakhir)
    end_ts = int(datetime.datetime(2026, 12, 14, 23, 59, 59).timestamp())
    start_ts = int(datetime.datetime(2025, 1, 1, 8, 0, 0).timestamp())
    date_pool = [
        datetime.datetime.fromtimestamp(
            int(start_ts + (end_ts - start_ts) * (random.random() ** 0.75))
        ).strftime("%Y-%m-%d %H:%M:%S")
        for _ in range(20000)
    ]

    randint = random.randint
    choice = random.choice
    n_m = N_MASTER

    with open(os.path.join(DATA_DIR, "transaksi_servis.csv"), "w", newline="", encoding="utf-8", buffering=1024 * 1024) as f:
        lines = []
        f.write("id_pelanggan,id_mekanik,id_layanan,plat_nomor,tanggal_transaksi,total_bayar,status_pembayaran\n")
        for i in range(1, N_TRANSAKSI + 1):
            # Pelanggan & layanan populer punya frekuensi lebih tinggi (distribusi tidak seragam)
            id_p = randint(1, 700) if (i % 3 != 0) else randint(1, n_m)
            id_m = randint(1, n_m)
            id_l = randint(1, 500) if (i % 2 == 0) else randint(1, n_m)
            total = layanan_harga[id_l - 1] + (randint(0, 5) * 25_000)
            lines.append(
                f"{id_p},{id_m},{id_l},{choice(plat_pool)},{choice(date_pool)},{total:.2f},{choice(status_pool)}\n"
            )
            if len(lines) >= 50_000:
                f.writelines(lines)
                lines.clear()
        if lines:
            f.writelines(lines)

    # 6. detail_sparepart (10.000 baris, FK valid & UNIQUE(id_transaksi, id_sparepart))
    with open(os.path.join(DATA_DIR, "detail_sparepart.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id_transaksi", "id_sparepart", "qty", "subtotal"])
        for i in range(1, N_DETAIL + 1):
            id_sp = randint(1, N_MASTER)
            qty = random.choices([1, 2, 3, 4], weights=[55, 25, 12, 8], k=1)[0]
            subtotal = part_harga[id_sp - 1] * qty
            w.writerow([i, id_sp, qty, f"{subtotal:.2f}"])

    return time.time() - t0


def build_mysql_cmd():
    cmd = [
        MYSQL_BIN,
        f"--host={MYSQL_HOST}",
        f"--port={MYSQL_PORT}",
        f"--user={MYSQL_USER}",
        "--local-infile=1",
        MYSQL_DATABASE,
    ]
    if MYSQL_PASSWORD:
        cmd.append(f"--password={MYSQL_PASSWORD}")
    return cmd


def load_to_mysql() -> float:
    t0 = time.time()
    p_pel = to_mysql_path(os.path.join(DATA_DIR, "pelanggan.csv"))
    p_mek = to_mysql_path(os.path.join(DATA_DIR, "mekanik.csv"))
    p_lay = to_mysql_path(os.path.join(DATA_DIR, "layanan.csv"))
    p_sp  = to_mysql_path(os.path.join(DATA_DIR, "sparepart.csv"))
    p_trx = to_mysql_path(os.path.join(DATA_DIR, "transaksi_servis.csv"))
    p_det = to_mysql_path(os.path.join(DATA_DIR, "detail_sparepart.csv"))

    sql_script = f"""
SET autocommit = 0;
SET unique_checks = 0;
SET foreign_key_checks = 0;

TRUNCATE TABLE detail_sparepart;
TRUNCATE TABLE transaksi_servis;
TRUNCATE TABLE sparepart;
TRUNCATE TABLE layanan;
TRUNCATE TABLE mekanik;
TRUNCATE TABLE pelanggan;

LOAD DATA LOCAL INFILE '{p_pel}'
INTO TABLE pelanggan
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(nama_pelanggan, kota, alamat, nomor_telepon, @nik_plain, email, tanggal_daftar)
SET nik_encrypted = AES_ENCRYPT(@nik_plain, '{AES_ENCRYPTION_KEY}');

LOAD DATA LOCAL INFILE '{p_mek}'
INTO TABLE mekanik
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(nama_mekanik, spesialisasi, pengalaman_tahun, status_mekanik);

LOAD DATA LOCAL INFILE '{p_lay}'
INTO TABLE layanan
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(nama_layanan, kategori, harga, durasi_menit);

LOAD DATA LOCAL INFILE '{p_sp}'
INTO TABLE sparepart
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(kode_part, nama_sparepart, merek, harga_satuan, stok);

LOAD DATA LOCAL INFILE '{p_trx}'
INTO TABLE transaksi_servis
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(id_pelanggan, id_mekanik, id_layanan, plat_nomor, tanggal_transaksi, total_bayar, status_pembayaran);

LOAD DATA LOCAL INFILE '{p_det}'
INTO TABLE detail_sparepart
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 ROWS
(id_transaksi, id_sparepart, qty, subtotal);

COMMIT;
SET foreign_key_checks = 1;
SET unique_checks = 1;
SET autocommit = 1;
ANALYZE TABLE pelanggan, mekanik, layanan, sparepart, transaksi_servis, detail_sparepart;
"""
    # Lewat mysql-connector (bukan mysql.exe), supaya bisa jalan di Windows maupun di container.
    import mysql.connector
    conn = mysql.connector.connect(host=MYSQL_HOST, port=int(MYSQL_PORT), user=MYSQL_USER,
                                   password=MYSQL_PASSWORD, database=MYSQL_DATABASE, allow_local_infile=True)
    try:
        cur = conn.cursor()
        for perintah in filter(None, (p.strip() for p in sql_script.split(";\n"))):
            cur.execute(perintah)
            if cur.with_rows:
                cur.fetchall()
    finally:
        conn.close()
    return time.time() - t0


def print_verification():
    verify_sql = """
SELECT 'pelanggan' AS tabel, COUNT(*) AS jumlah_baris FROM pelanggan
UNION ALL SELECT 'mekanik', COUNT(*) FROM mekanik
UNION ALL SELECT 'layanan', COUNT(*) FROM layanan
UNION ALL SELECT 'sparepart', COUNT(*) FROM sparepart
UNION ALL SELECT 'transaksi_servis', COUNT(*) FROM transaksi_servis
UNION ALL SELECT 'detail_sparepart', COUNT(*) FROM detail_sparepart;

SELECT
    TABLE_NAME AS tabel,
    TABLE_ROWS AS estimasi_baris,
    ROUND(DATA_LENGTH / 1024 / 1024, 2) AS data_mb,
    ROUND(INDEX_LENGTH / 1024 / 1024, 2) AS index_mb,
    ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 2) AS total_mb
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'
ORDER BY (DATA_LENGTH + INDEX_LENGTH) DESC;
"""
    proc = subprocess.run(
        build_mysql_cmd() + ["--table"],
        input=verify_sql.encode("utf-8"),
        capture_output=True,
        check=True,
    )
    print(proc.stdout.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    print("=== TAHAP 2: GENERATE & BULK LOAD DATA BENGKEL SBD ===", flush=True)
    dt_csv = generate_csv_files()
    print(f"[OK] Generate CSV selesai dalam {dt_csv:.2f} detik.", flush=True)

    dt_load = load_to_mysql()
    print(f"[OK] Bulk Load ke MySQL 8.4 selesai dalam {dt_load:.2f} detik.", flush=True)
    print(f"[TOTAL] Waktu keseluruhan: {dt_csv + dt_load:.2f} detik.\n", flush=True)

    print_verification()
