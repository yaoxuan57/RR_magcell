# batch_extract_signals.py
# Batch extract signals from many .dat files.
#
# For each .dat file:
#   - Create per-signal folders alongside the .dat file (same directory):
#       <dat_dir>/nAppliedForce/
#       <dat_dir>/nPressureAtWheel/
#       <dat_dir>/nToolRpm/
#   - Write one CSV per signal into its folder, with filename:
#       <dat_stem>_<signal>.csv
#     Example:
#       IBS_6AXIS_LINISHING_MACHINE_1_KH56535_FBSG380464_370_20250909_nAppliedForce.csv
#
# Usage examples:
#   python batch_extract_signals.py /path/to/folder_with_dat_files
#   python batch_extract_signals.py /path/to/folder --recursive
#   python batch_extract_signals.py /path/to/folder --signals nAppliedForce nToolRpm

from __future__ import annotations

from pathlib import Path
import argparse
import pandas as pd


DEFAULT_SIGNALS = ["nAppliedForce", "nPressureAtWheel", "nToolRpm"]


def extract_one_dat(dat_path: Path, signals: list[str]) -> dict[str, Path]:
    if not dat_path.exists():
        raise FileNotFoundError(dat_path)

    dat_dir = dat_path.parent
    stem = dat_path.stem  # e.g., IBS_6AXIS_LINISHING_MACHINE_1_KH56535_FBSG380464_370_20250909

    # Read the .dat as 4-column TSV: time, tag, dtype, value
    df = pd.read_csv(
        dat_path,
        sep=r"\t+",
        engine="python",
        names=["time", "tag", "dtype", "value"],
        header=None,
        dtype={"time": "string", "tag": "string", "dtype": "string", "value": "string"},
    )
    df["time"] = pd.to_datetime(df["time"], errors="coerce")

    out_paths: dict[str, Path] = {}

    for sig in signals:
        out_folder = dat_dir / sig
        out_folder.mkdir(parents=True, exist_ok=True)

        sub = df.loc[df["tag"] == sig, ["time", "value"]].copy()
        sub[sig] = pd.to_numeric(sub["value"], errors="coerce")
        sub = (
            sub.drop(columns=["value"])
               .dropna(subset=["time"])
               .sort_values("time")
               .loc[:, ["time", sig]]
        )

        out_file = out_folder / f"{stem}_{sig}.csv"
        sub.to_csv(out_file, index=False)
        out_paths[sig] = out_file

    return out_paths


def iter_dat_files(root: Path, recursive: bool) -> list[Path]:
    if root.is_file() and root.suffix.lower() == ".dat":
        return [root]

    if not root.exists():
        raise FileNotFoundError(root)

    pattern = "**/*.dat" if recursive else "*.dat"
    return sorted(root.glob(pattern))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--input",
        help="A folder containing .dat files OR a single .dat file path",
    )
    ap.add_argument(
        "--recursive",
        action="store_true",
        help="Search for .dat files recursively under the input folder",
    )
    ap.add_argument(
        "--signals",
        nargs="+",
        default=DEFAULT_SIGNALS,
        help=f"Signals to extract (default: {', '.join(DEFAULT_SIGNALS)})",
    )
    args = ap.parse_args()

    root = Path(args.input)
    dat_files = iter_dat_files(root, args.recursive)

    if not dat_files:
        print(f"No .dat files found under: {root.resolve()}")
        return

    print(f"Found {len(dat_files)} .dat file(s). Extracting: {args.signals}")

    total_written = 0
    for dat_path in dat_files:
        try:
            out_paths = extract_one_dat(dat_path, args.signals)
            total_written += len(out_paths)
            print(f"[OK] {dat_path.name}")
            for sig, p in out_paths.items():
                print(f"   - {sig}: {p.name}  (in {p.parent})")
        except Exception as e:
            print(f"[FAIL] {dat_path}: {e}")

    print(f"\nDone. Wrote {total_written} CSV file(s).")


if __name__ == "__main__":
    main()
