# Cara menjalankan uji JMeter

Jalankan semua perintah di PowerShell. MySQL Laragon harus menyala.

## Satu perintah (disarankan)

    powershell -ExecutionPolicy Bypass -File C:\folder_std_latihan\jmeter\uji.ps1 -Pengguna 10

Skrip menyalakan backend di port 8010, menjalankan uji non-GUI selama 2 menit, mematikan backend,
lalu membuka dashboard. Ganti angka 10 untuk tahap lain (25, 50, 100, 200).

## Perintah non-GUI yang dijalankan skrip (untuk 10 pengguna)

    jmeter -n -t jmeter\rencana.jmx -Jport=8010 -Jbaca=7 -Jlaporan=2 -Jtulis=1 -Jdurasi=120 "-Jsummariser.ignore_transaction_controller_sample_result=false" "-Jjmeter.reportgenerator.overall_granularity=5000" -l jmeter\hasil\uji_10.jtl -e -o jmeter\hasil\uji_10_html -f

## Membuka JMeter (GUI) untuk uji coba kecil

Jendela 1, biarkan terbuka dan jangan tekan Ctrl+C:

    cd C:\folder_std_latihan; .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000

Jendela 2:

    & "C:\Users\ASUS\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat" -t C:\folder_std_latihan\jmeter\rencana.jmx -Jbaca=1 -Jlaporan=1 -Jtulis=1 -Jrampup=1 -Jdurasi=30

Klik kanan View Results Tree, Enable, lalu klik segitiga hijau. Setelah selesai, Disable lagi dan simpan.
