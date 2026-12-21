# Lingkungan uji Tahap 4 (latihan)

Panduan Tahap 4 no.8 dan 8.5 C no.1. Dicatat 21 Desember 2026.

| Bagian | Nilai |
|---|---|
| CPU | Intel Core i9-13980HX, 24 core, 32 thread |
| RAM | 32 GB |
| Disk | SSD NVMe Micron 2400 2 TB |
| Sistem operasi | Windows 11 |
| MySQL | 8.4.3 (Laragon), `innodb_buffer_pool_size` 128 MB, `max_connections` 151 |
| JMeter | 5.6.3, Java Temurin 21.0.13 |
| Backend | FastAPI + uvicorn, 1 proses |
| Pool koneksi | 10, antre maksimal 30 detik |
| Data | sekitar 1.000.000 baris `transaksi_servis` |

JMeter, backend, dan MySQL berjalan di satu laptop, jadi ketiganya berebut CPU.
Panduan menyarankan mesin terpisah, tetapi tidak mewajibkannya.
