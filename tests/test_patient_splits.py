import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_chexpert_data import LABEL_COLUMNS


class PatientSplitsTest(unittest.TestCase):
    def test_split_and_sanity_detect_distinct_images_of_same_patient(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for patient in range(20):
                for image in range(2):
                    row = {label: patient % 2 for label in LABEL_COLUMNS}
                    row["Path"] = (
                        f"CheXpert/valid/patient{patient:05d}/study1/image{image}.jpg"
                    )
                    rows.append(row)
            frame = pd.DataFrame(rows)
            frame.to_csv(root / "valid.csv", index=False)
            frame.iloc[:2].assign(
                Path="CheXpert/train/patient99999/study1/image.jpg"
            ).to_csv(root / "train.csv", index=False)
            out = root / "out"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/prepare_chexpert_data.py"),
                    "--chexpert-root",
                    str(root),
                    "--output-dir",
                    str(out),
                ],
                check=True,
            )
            val = pd.read_csv(out / "chexpert_val.csv")
            test = pd.read_csv(out / "chexpert_test.csv")
            ids = lambda df: set(df.Path.str.extract(r"(patient\d+)")[0])
            self.assertFalse(ids(val) & ids(test))
            self.assertEqual(len(val) + len(test), len(frame))
            # Introduce a different image of a patient already in validation.
            test.loc[0, "Path"] = (
                val.loc[0, "Path"]
                .replace("image0", "image99")
                .replace("image1", "image99")
            )
            test.to_csv(out / "chexpert_test.csv", index=False)
            cfg = {
                "project": {"output_dir": str(root)},
                "data": {
                    "patient_id_format": "chexpert",
                    "image_root": str(root),
                    **{
                        f"{name}_csv": str(out / f"chexpert_{name}.csv")
                        for name in ("train", "val", "test")
                    },
                },
                "labels": {"columns": LABEL_COLUMNS},
            }
            (root / "config.yaml").write_text(yaml.safe_dump(cfg))
            report = root / "report.json"
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/check_chest_data_sanity.py"),
                    "--config",
                    str(root / "config.yaml"),
                    "--output",
                    str(report),
                    "--skip-file-check",
                ],
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertTrue(
                any(
                    "overlapping patients" in e
                    for e in json.loads(report.read_text())["errors"]
                )
            )


if __name__ == "__main__":
    unittest.main()
