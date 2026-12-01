"""Periksa kombinasi jadwal tanpa menjalankan eksperimen penelitian."""

import unittest
from unittest.mock import patch

from src.thesis.pca_cd import deteksi_pca_cd, jarak_pemeriksaan
from src.thesis.kswin import deteksi_kswin
from src.thesis.protocol import (
    KSWIN_ALPHAS,
    PCA_THRESHOLDS,
    daftar_konfigurasi,
    nama_konfigurasi,
    rincian_jadwal,
)


class JadwalPcaCdTests(unittest.TestCase):
    def test_grid_dan_jarak(self):
        kandidat = [k for k in daftar_konfigurasi() if k[0] == "PCA-CD"]
        self.assertEqual(len(kandidat), 60)
        self.assertEqual(len({nama_konfigurasi(k) for k in kandidat}), 60)
        self.assertEqual(
            {k for k in kandidat if k[1] == 40},
            {
                ("PCA-CD", 40, xi, 0.005, jadwal)
                for xi in PCA_THRESHOLDS
                for jadwal in ("setiap_catatan", "lima_persen")
            },
        )
        for w, jarak in zip((40, 100, 150, 200, 250, 300), (2, 5, 8, 10, 12, 15)):
            self.assertEqual(jarak_pemeriksaan(w, "lima_persen"), jarak)
            self.assertEqual(jarak_pemeriksaan(w, "setiap_catatan"), 1)
        self.assertEqual(
            rincian_jadwal(("PCA-CD", 40, 0.5, 0.005, "lima_persen")),
            {"jadwal_pemeriksaan": "lima_persen", "jarak_pemeriksaan": 2},
        )

    def test_posisi_pemeriksaan_aktual(self):
        aliran = [(None, (i,)) for i in range(209)]
        for jadwal, akhir in (
            ("setiap_catatan", list(range(199, 209))),
            ("lima_persen", [199, 204]),
        ):
            with self.subTest(jadwal=jadwal):
                with (
                    patch(
                        "src.thesis.pca_cd._proyeksi_acuan",
                        return_value=([], [], []),
                    ),
                    patch(
                        "src.thesis.pca_cd.proyeksikan",
                        side_effect=lambda jendela, *_: jendela,
                    ) as proyeksi,
                    patch(
                        "src.thesis.pca_cd._skor_perubahan",
                        return_value=0.0,
                    ),
                ):
                    hasil = deteksi_pca_cd(aliran, w=100, jadwal=jadwal)
                self.assertEqual(
                    [p.args[0][-1][0] for p in proyeksi.call_args_list], akhir
                )
                self.assertEqual(hasil["checks"], len(akhir))

    def test_mulai_lagi_setelah_alarm(self):
        aliran = [(None, (i,)) for i in range(164)]
        for jadwal, posisi in (
            ("setiap_catatan", [79, 80, 160, 161]),
            ("lima_persen", [79, 81, 161, 163]),
        ):
            with (
                self.subTest(jadwal=jadwal),
                patch(
                    "src.thesis.pca_cd._proyeksi_acuan",
                    return_value=([], [], []),
                ),
                patch(
                    "src.thesis.pca_cd.proyeksikan",
                    side_effect=lambda jendela, *_: jendela,
                ) as proyeksi,
                patch(
                    "src.thesis.pca_cd._skor_perubahan",
                    side_effect=[0.1, 1.0, 0.1, 1.0],
                ),
            ):
                hasil = deteksi_pca_cd(aliran, w=40, xi=0.5, jadwal=jadwal)
                self.assertEqual(
                    [p.args[0][-1][0] for p in proyeksi.call_args_list], posisi
                )
                self.assertEqual([i for i, _ in hasil["alarms"]], posisi[1::2])


class JadwalKswinTests(unittest.TestCase):
    def test_grid_jendela_pendek(self):
        kandidat = [k for k in daftar_konfigurasi() if k[0] == "KSWIN"]
        self.assertEqual(len(kandidat), 42)
        self.assertEqual(len({nama_konfigurasi(k) for k in kandidat}), 42)
        self.assertTrue(all(n >= 2 * r for _, n, r, _ in kandidat))
        self.assertEqual(
            {k for k in kandidat if k[1] == 120},
            {("KSWIN", 120, r, alpha) for r in (30, 60) for alpha in KSWIN_ALPHAS},
        )

    def test_mulai_lagi_setelah_alarm(self):
        aliran = [(None, (0, 0, 0))] * 210
        for r, pengisian in ((30, 90), (60, 60)):
            with (
                self.subTest(r=r),
                patch("src.thesis.kswin.statistik_ks", return_value=1.0),
            ):
                hasil = deteksi_kswin(aliran, n=120, r=r)
                self.assertEqual([i for i, _ in hasil], [119, 119 + pengisian])
