# concat_nAppliedForce_csvs.py
# Concatenate all CSVs in nAppliedForce_data into one CSV and sort by time.
#
# Assumes each CSV has columns: time, nAppliedForce
#
# Run:
#   python concat_nAppliedForce_csvs.py
#   python concat_nAppliedForce_csvs.py --in_dir "/path/to/nAppliedForce_data" --out "/path/to/all_nAppliedForce.csv"
#   python concat_nAppliedForce_csvs.py --recursive

from __future__ import annotations

from pathlib import Path
import argparse
import pandas as pd


def iter_csv_files(folder: Path, recursive: bool) -> list[Path]:
    pattern = "**/*.csv" if recursive else "*.csv"
    return sorted(folder.glob(pattern))


def concat_and_sort(in_dir: Path, out_path: Path, recursive: bool = False) -> tuple[int, int]:
    csv_files = iter_csv_files(in_dir, recursive)
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {in_dir}")

    frames = []
    skipped = 0

    for p in csv_files:
        try:
            df = pd.read_csv(p, parse_dates=["time"])
            if "time" not in df.columns:
                raise ValueError("Missing 'time' column")

            sig_cols = [c for c in df.columns if c != "time"]
            if len(sig_cols) != 1:
                raise ValueError(f"Expected 1 signal column besides time, got: {sig_cols}")

            sig = sig_cols[0]

            # Keep only required columns; coerce numeric
            df = df[["time", sig]].copy()
            df[sig] = pd.to_numeric(df[sig], errors="coerce")
            df = df.dropna(subset=["time"])  # keep rows with valid timestamps

            frames.append(df)
        except Exception as e:
            skipped += 1
            print(f"[SKIP] {p.name}: {e}")

    if not frames:
        raise RuntimeError("No valid CSVs were loaded; nothing to concatenate.")

    out = pd.concat(frames, ignore_index=True)

    # Sort chronologically; optionally drop exact duplicates
    out = out.sort_values("time").reset_index(drop=True)
    out = out.drop_duplicates(subset=["time"] + [c for c in out.columns if c != "time"])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)

    return len(csv_files), skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--in_dir",
        default="/scratch/prj0000000262/RR_magcell/Dat Files/nToolRpm_data",
        help="Folder containing many nAppliedForce CSV files",
    )
    ap.add_argument(
        "--out",
        default="/scratch/prj0000000262/RR_magcell/Dat Files/nToolRpm_data/nToolRpm_all_sorted.csv",
        help="Output concatenated CSV path",
    )
    ap.add_argument("--recursive", action="store_true", help="Recurse into subfolders for CSVs")
    args = ap.parse_args()

    in_dir = Path(args.in_dir)
    out_path = Path(args.out)

    total, skipped = concat_and_sort(in_dir, out_path, recursive=args.recursive)

    print(f"[DONE] Scanned: {total} CSV(s), skipped: {skipped}")
    print(f"Saved concatenated, time-sorted file to: {out_path.resolve()}")


if __name__ == "__main__":
    main()
