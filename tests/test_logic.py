"""Fast checks. Run python -m unittest discover -s tests -v after installing the dependencies."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2 as cv
import numpy as np

from src.analysis import metric_row
from src.imaging import combine_local, map_image, stages
from src.records import split
from src.validation import compare_reference, summaries, validate


class LogicTests(unittest.TestCase):
    def test_uneven_batches_cover_every_file_once(self):
        parts = split(list(range(11)), 4)
        self.assertEqual([len(a) for a in parts], [3, 3, 3, 2])
        self.assertEqual(sorted(x for subset in parts for x in subset), list(range(11)))

    def test_black_and_white_images(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for intensity in [0, 255]:
                cv.imwrite(str(root / "flat.png"), np.full((24, 24, 3), intensity, dtype=np.uint8))
                key, totals, row = map_image(("flat.png", 2), 16, 50, root)
                self.assertEqual(key, 2)
                self.assertEqual(totals, (1, 256, 256 * intensity, 0))
                self.assertEqual(len(row[-1]), 64)

    def test_strict_threshold_and_step_edge(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "step.png"
            img = np.zeros((32, 32, 3), dtype=np.uint8)
            img[:, 16:] = 255
            cv.imwrite(str(path), img)
            *_, edges, mask = stages(path, 32, 50)
            self.assertGreater(cv.countNonZero(mask), 0)
            self.assertEqual(cv.countNonZero(mask[:, :10]), 0)
            equal = stages(path, 32, int(edges.max()))[-1]
            self.assertEqual(cv.countNonZero(equal), 0)

    def test_combiner_matches_independent_grouping(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            items = [("a.png", 0), ("b.png", 1), ("c.png", 0)]
            for (name, _), value in zip(items, [100, 80, 250]):
                cv.imwrite(str(root / name), np.full((10, 10, 3), value, dtype=np.uint8))
            totals, records = combine_local(items, 2, 16, 50, root)
            validate(items, records, totals, 16)
            self.assertEqual(totals.tolist(), [[2, 512, 350 * 256, 0], [1, 256, 80 * 256, 0]])

    def test_weighted_mean_and_empty_class(self):
        totals = np.array([[1, 4, 0, 1], [3, 12, 1200, 3], [0, 0, 0, 0]], dtype=np.int64)
        result = summaries(["A", "B", "C"], totals)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[-1]["brightness"], 75)
        self.assertEqual(result[-1]["edge_percent"], 25)

    def test_bad_coverage_is_rejected(self):
        same = ("a", 0, 16, 20, 2, "0" * 64)
        with self.assertRaisesRegex(ValueError, "missing"):
            validate([("a", 0), ("b", 0)], [same, same], np.array([[2, 32, 40, 4]]), 4)

    def test_bad_reduction_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "MPI sums"):
            validate([("a", 0)], [("a", 0, 16, 20, 2, "0" * 64)], np.array([[1, 16, 20, 3]]), 4)

    def test_changed_output_is_rejected(self):
        with TemporaryDirectory() as tmp:
            ref = Path(tmp) / "ref.csv"
            compare_reference(ref, [("a", 0, 16, 1, 2, "0" * 64)], True)
            with self.assertRaises(ValueError):
                compare_reference(ref, [("a", 0, 16, 1, 2, "2" * 64)], False)

    def test_benchmark_math(self):
        r = metric_row(100, 4, [6, 4, 5], 12)
        self.assertEqual(r["median_s"], 5)
        self.assertEqual(r["speedup"], 2.4)
        self.assertEqual(r["efficiency_pct"], 60)
        self.assertEqual(r["images_per_s"], 20)

    def test_negative_time_rejected(self):
        with self.assertRaises(ValueError):
            metric_row(100, 1, [-1], 1)


if __name__ == "__main__":
    unittest.main()
