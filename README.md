# Perbandingan KSWIN dan PCA-CD pada data Kraken

Repositori ini memuat kode dan data skripsi yang membandingkan KSWIN dan PCA-CD
pada perdagangan BTC/USD di Kraken. Validasi dan uji akhir dijalankan dengan
[commit `aeebc9b`](https://github.com/irmaliadk/skripsi-data-kraken/commit/aeebc9b95ff428f5a34fc2982ae92351e20f76d8).
Arsip hasil tersedia pada [rilis validasi](https://github.com/irmaliadk/skripsi-data-kraken/releases/tag/validasi-lokal-20261129-aeebc9b)
dan [rilis uji akhir](https://github.com/irmaliadk/skripsi-data-kraken/releases/tag/uji-akhir-lokal-20261130-aeebc9b).
Untuk mengulang eksperimen dengan versi kode yang sama, gunakan commit tersebut.

Eksperimen membaca `data/raw/btc_15m_study_20261125.csv`. Periode penelitian
memuat 5.737 candle yang dimulai dari 26 September 2026 pukul 22.45 UTC sampai
25 November 2026 pukul 16.45 UTC (23.45 WIB). Sesudah candle pertama dipakai
sebagai acuan harga, pembagiannya adalah 2.008 baris historis, 1.720 validasi,
dan 2.008 uji dari 5.736 baris fitur.

Pengumpulan otomatis untuk interval 1, 5, dan 15 menit telah dihentikan setelah
eksperimen selesai. Seluruh catatan yang terkumpul tersimpan di `data/collection/`.
Salinan penelitian 25 November berasal dari CSV 15 menit. Perintah
`python -m scripts.freeze_data` memeriksa periode dan pembagian data, menulis
salinan penelitian, serta menampilkan SHA-256. Salinan 11 November digunakan
sebagai acuan tes regresi.

## Kode untuk rancangan Bab 4

- `src/thesis/data.py`: baca CSV, bentuk fitur, periksa interval,
  bagi data berdasarkan waktu, dan bakukan fitur memakai data historis.
- `src/thesis/kswin.py`: statistik Kolmogorov–Smirnov dan KSWIN.
- `src/thesis/pca_cd.py`: PCA, CD-Area, dan Page–Hinkley.
- `src/thesis/injection.py`: empat jenis injeksi dan audit perubahan.
- `src/thesis/evaluation.py`: pasangan alarm dan ringkasan metrik.
- `src/thesis/protocol.py`: kandidat, titik injeksi, jendela awal,
  pemanggilan detektor, dan penulisan keluaran.
- `scripts/tune_detectors.py`: validasi dengan 50 titik injeksi per jenis.
  Kisi memuat 42 kandidat KSWIN, termasuk jendela 120 catatan dengan ukuran
  sampel 30 atau 60, dan 60 kandidat PCA-CD (6 ukuran jendela × 5 faktor ambang ×
  2 jadwal), termasuk jendela 40 catatan. Langkah jadwal 5% untuk jendela
  40 adalah 2 catatan. Keluaran berada di `reports/thesis_*.csv` dan
  `reports/thesis_selected_config.json`.
- `scripts/final_test.py`: memakai konfigurasi hasil validasi dan batas akhir
  data uji yang ditetapkan secara eksplisit. Perintah ini memerlukan
  `--confirm-final` agar tidak dijalankan tanpa sengaja. Berkas
  `reports/thesis_final_timestamps.csv` menampilkan waktu awal injeksi dan
  alarm dalam UTC serta WIB; urutan dan perhitungan tetap menggunakan UTC.

Untuk mengisi jendela awal, program mengambil catatan terakhir bagian
historis saat validasi dan catatan terakhir bagian validasi asli saat uji akhir.

Kolom `fp_before_onset` dan `fp_after_onset` memerinci FP pada salinan
berinjeksi; jumlah keduanya sama dengan `fp` yang dipakai dalam metrik utama.
Alarm pada aliran asli tetap dicatat tanpa TP, FP, atau FN. Dalam ringkasan
validasi, `total_seconds` memuat jumlah durasi semua salinan pada skenario itu,
sedangkan `control_seconds` menyimpan waktu aliran asli. Setiap salinan
diperiksa sekali untuk satu kandidat. Daftar alarm yang sama digunakan untuk
tenggat 24, 48, dan 96 catatan (6, 12, dan 24 jam).

Untuk tiap pasangan skenario dan tenggat, TP, FP, dan FN dari 50 salinan
dijumlahkan sebelum F1 dihitung. Satu konfigurasi per metode dipilih berdasarkan
rerata 12 F1 dari empat skenario dan tiga tenggat dengan bobot sama. Jika
skornya sama, urutannya adalah jumlah alarm pada aliran asli, rerata
keterlambatan alarm yang berpasangan pada tenggat 96 catatan, total waktu
seluruh aliran kandidat, lalu nama konfigurasi. Ringkasan validasi memuat
`f1` per skenario dan tenggat, `mean_f1_at_horizon` untuk rerata empat skenario
pada tiap tenggat, dan `selection_score`. Durasi satu skenario tercantum pada
setiap tenggat dan merujuk pada eksekusi yang sama.

Ringkasan uji akhir melaporkan ketiga tenggat dengan kolom `analysis`
bernilai `primary`. Tenggat 192 catatan (48 jam) dicatat sebagai
`supplementary` untuk melihat alarm yang baru muncul setelah satu hari.
Tenggat tambahan ini berada di luar skor pemilihan.

Susunan repositori: `data/collection/` berisi arsip CSV hasil pengumpulan;
`data/raw/` berisi masukan penelitian yang dibekukan; `src/thesis/`
berisi fungsi penelitian; `scripts/` berisi perintah; `tests/` berisi pemeriksaan;
`reports/` berisi catatan dan keluaran. Jalankan perintah dari akar repositori.

PCA-CD memakai histogram dan memeriksa skor pada tiap catatan atau pada
jarak 5% dari ukuran jendela. Berkas pilihan validasi mencatat jadwal dan
jarak aktual. Uji akhir membaca konfigurasi yang terpilih pada validasi.

### Dasar metode

- [Raab dkk., §4.1](https://arxiv.org/pdf/2007.05432) menjelaskan sampel lama
  dan terbaru serta ambang statistik KS. Kode menerapkan statistik tersebut
  per fitur dan mencatat satu alarm aliran jika ada fitur yang melewati ambang.
- [Qahtan dkk., §4.2–4.5](https://doi.org/10.1145/2783258.2783359)
  menjelaskan proyeksi PCA berdasarkan jendela acuan, CD-Area, skor maksimum
  antarkomponen, interval pemeriksaan, dan aturan kumulatif Page–Hinkley.
  Penelitian ini memakai varian histogram dan membandingkan dua jadwal.
- [Freedman dan Diaconis](https://doi.org/10.1007/BF01025868) menjadi acuan
  lebar kelas histogram. Kode menetapkan lebar dan titik awal kelas dari
  jendela acuan dan memakai batas kelas yang sama untuk jendela uji.

Penataan direktori mengikuti prinsip pemisahan data, kode, dan hasil
dari [Wilson dkk.](https://doi.org/10.1371/journal.pcbi.1005510).

Alur kerja pengumpulan memakai Python 3.11 dengan `requests==2.34.2` dan
`pandas==3.1.1`, sesuai versi yang terpasang pada eksekusi pengumpulan
`44295702322`. Alur kerja validasi dan pengujian memakai Python 3.12.

Satu pemeriksaan kode yang cepat dapat dijalankan dengan
`python -m scripts.tune_detectors --smoke`. Mode ini menggunakan satu titik
injeksi dan satu kandidat per metode, serta tidak menghasilkan konfigurasi
terpilih. GitHub Actions `protocol-smoke.yml` menjalankan uji kecil itu
apabila CSV penelitian sudah tersedia. Contoh hitung Bab 4 dan kesetaraan alarm
dengan kode lama dapat diperiksa dengan `python -m unittest discover -s tests`.

Validasi lengkap dapat dijalankan melalui alur kerja `tuning-sweep.yml` secara
manual. Pilihan konfigurasi disimpan dalam artefak
`thesis-detector-validation-three-deadlines-v1` beserta SHA-256 CSV penelitian,
SHA commit kode, daftar tenggat, dan versi aturan pemilihan. Setelah hasil validasi diperiksa, nomor eksekusi
validasi dimasukkan sebagai `validation_run_id` pada alur kerja
`final-detector-comparison.yml`. Alur kerja uji akhir membuka commit dari
eksekusi validasi dan mengambil konfigurasi terpilih dari artefaknya. Program
memeriksa SHA commit, hash data, aturan pemilihan, dan tiga nilai rerata F1
sebelum memakai konfigurasi tersebut.
Batas akhir uji
ditetapkan pada 25 November 2026 pukul 16.45 UTC. Uji akhir hanya dimulai
secara manual.

Fitur yang diubah oleh injeksi adalah log(1 + jumlah perdagangan), sesuai
contoh manualisasi. Skrip dan workflow eksperimen lama berada di `archive/`;
bagian itu merupakan arsip eksplorasi sebelumnya. Workflow pengumpulan utama
(`collect.yml`) dan pembanding (`collect-alternative-intervals.yml`) hanya
berjalan jika dipicu secara manual.

