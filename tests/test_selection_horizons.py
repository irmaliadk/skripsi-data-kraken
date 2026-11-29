"""Periksa tiga tenggat pemilihan dan pelaporan dengan alarm sintetis."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.final_test import (
    _catatan_injeksi,
    _ringkasan_metode,
    _simpan_hasil,
    baca_konfigurasi_terpilih,
)
from scripts.tune_detectors import (
    _jalankan_kandidat,
    _ringkas_kandidat,
    _tulis_hasil,
    kunci_pemilihan,
)
from src.thesis.data import HISTORICAL_ROWS, TEST_CUTOFF_UTC, VALIDATION_ROWS
from src.thesis.protocol import SCENARIOS, rincian_jadwal


class SelectionHorizonTests(unittest.TestCase):
    def test_satu_eksekusi_per_aliran_dan_rerata_dua_belas_f1(self):
        konfigurasi = ("KSWIN", 120, 30, 0.001)
        aliran = [None] * 300
        cases = [(scenario, 10, aliran) for scenario in SCENARIOS for _ in range(50)]
        pairs = [([10], []), ([35], [58]), ([106], [110]), ([202], [251])]
        alarms = [(a, 0.25) for pair in pairs for a in pair * 25]
        with patch(
            "scripts.tune_detectors.jalankan_detektor",
            side_effect=[([1, 2], 5.0), *alarms],
        ) as detector:
            control, seconds, rows, groups = _jalankan_kandidat(
                konfigurasi, [], aliran, cases
            )
        self.assertEqual(detector.call_count, 201)
        ringkasan, skor = _ringkas_kandidat(konfigurasi, control, seconds, rows, groups)
        self.assertEqual(len(ringkasan), 12)
        self.assertEqual({row["repetitions"] for row in ringkasan}, {50})
        self.assertEqual({row["selection_score"] for row in ringkasan}, {0.375})
        self.assertEqual(skor["selection_score"], 0.375)
        self.assertEqual(skor["tie_break_mean_delay"], 42.25)
        self.assertEqual(skor["total_seconds"], 55.0)
        self.assertEqual({row["total_seconds"] for row in ringkasan}, {12.5})
        self.assertEqual({row["control_seconds"] for row in ringkasan}, {5.0})
        for horizon, expected in {"24": 1 / 6, "48": 5 / 12, "96": 13 / 24}.items():
            self.assertAlmostEqual(skor["f1_by_horizon"][horizon], expected)
        pooled = next(row for row in ringkasan if row["scenario"] == "mean")
        self.assertEqual((pooled["tp"], pooled["fp"], pooled["fn"]), (25, 0, 25))
        self.assertAlmostEqual(pooled["f1"], 2 / 3)

    def test_kriteria_seri_mengikuti_urutan_sebelumnya(self):
        kandidat = {
            "config": "B",
            "selection_score": 0.375,
            "control_alarms": 2,
            "tie_break_mean_delay": 42.25,
            "total_seconds": 55.0,
        }
        for overrides in (
            {"selection_score": 0.376, "control_alarms": 3},
            {"control_alarms": 1, "tie_break_mean_delay": 100.0},
            {"tie_break_mean_delay": 42.24, "total_seconds": 56.0},
            {"total_seconds": 54.0, "config": "C"},
            {"config": "A"},
        ):
            with self.subTest(overrides=overrides):
                self.assertLess(
                    kunci_pemilihan({**kandidat, **overrides}),
                    kunci_pemilihan(kandidat),
                )
        self.assertGreater(
            kunci_pemilihan({**kandidat, "tie_break_mean_delay": None}),
            kunci_pemilihan(kandidat),
        )

    def test_tenggat_tambahan_diberi_penanda_dalam_ringkasan_uji(self):
        rows = [
            _catatan_injeksi("KSWIN", i, scenario, 10, [202], 0.5, 300)
            for i, scenario in enumerate(SCENARIOS)
        ]
        ringkasan = _ringkasan_metode("KSWIN", rows, [11, 12])
        self.assertEqual(len(ringkasan), 16)
        for row in ringkasan:
            tambahan = row["horizon_candles"] == 192
            self.assertEqual(row["analysis"], "supplementary" if tambahan else "primary")
            self.assertEqual(row["f1"], float(tambahan))
            self.assertEqual(row["total_seconds"], 0.5)
            self.assertEqual(row["original_alarm_count"], 2)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _simpan_hasil(
                root,
                rows,
                ringkasan,
                [{"scenario": "mean", "onset": 10}],
                [(TEST_CUTOFF_UTC, (0.0,))] * 300,
                {"KSWIN": ("KSWIN", 120, 30, 0.001)},
                [10],
                TEST_CUTOFF_UTC,
                "1" * 40,
            )
            path = root / "reports" / "thesis_final_summary.csv"
            with path.open(newline="", encoding="utf-8") as csv_file:
                self.assertEqual(len(list(csv.DictReader(csv_file))), 16)
            metadata = json.loads(
                (root / "reports" / "thesis_final_metadata.json").read_text("utf-8")
            )
            self.assertEqual(metadata["primary_horizons_candles"], [24, 48, 96])
            self.assertEqual(metadata["supplementary_horizon_candles"], 192)
            self.assertEqual(
                metadata["macro_f1_by_horizon"]["KSWIN"],
                {"24": 0.0, "48": 0.0, "96": 0.0},
            )

    def test_simpan_baca_dan_tolak_konfigurasi_aturan_lama(self):
        config_ks = ("KSWIN", 120, 60, 0.001)
        config_pca = ("PCA-CD", 40, 1, 0.005, "lima_persen")
        configs = {config[0]: config for config in (config_ks, config_pca)}
        selected = {
            method: {
                "parameters": list(config[1:]),
                **rincian_jadwal(config),
                "f1_by_horizon": {"24": 0.25, "48": 0.5, "96": 0.75},
                "selection_score": 0.5,
            }
            for method, config in configs.items()
        }
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "reports").mkdir()
            data = root / "data.csv"
            data.write_text("sintetis", encoding="utf-8")
            commit = "2" * 40
            _tulis_hasil(
                root,
                False,
                [{"scenario": "mean", "onset": 10}],
                [{"scenario": "mean", "horizon_candles": 24, "selection_score": 0.5}],
                [{"scenario": "mean", "onset": 10}],
                range(HISTORICAL_ROWS),
                range(VALIDATION_ROWS),
                [10],
                selected,
                data,
                commit,
            )
            path = root / "reports" / "thesis_selected_config.json"
            self.assertEqual(
                baca_konfigurasi_terpilih(path, data, code_commit=commit), configs
            )
            metadata = json.loads(path.read_text("utf-8"))
            self.assertEqual(metadata["selection_horizons_candles"], [24, 48, 96])
            self.assertEqual(metadata["tie_break_delay_horizon_candles"], 96)
            old_fields = {
                "selection_rule",
                "selection_horizons_candles",
                "tie_break_delay_horizon_candles",
            }
            old_metadata = {k: v for k, v in metadata.items() if k not in old_fields}
            path.write_text(json.dumps({**old_metadata, "main_horizon_candles": 96}), "utf-8")
            with self.assertRaisesRegex(ValueError, "Konfigurasi validasi"):
                baca_konfigurasi_terpilih(path, data, code_commit=commit)
            for replacement in (
                {"selection_horizons_candles": [24, 48, 192]},
                {"tie_break_delay_horizon_candles": 48},
            ):
                with self.subTest(replacement=replacement):
                    path.write_text(json.dumps({**metadata, **replacement}), "utf-8")
                    with self.assertRaisesRegex(ValueError, "Konfigurasi validasi"):
                        baca_konfigurasi_terpilih(path, data, code_commit=commit)
            metadata["selected"]["PCA-CD"]["selection_score"] = 0.9
            path.write_text(json.dumps(metadata), "utf-8")
            with self.assertRaisesRegex(ValueError, "skor"):
                baca_konfigurasi_terpilih(path, data, code_commit=commit)


if __name__ == "__main__":
    unittest.main()
