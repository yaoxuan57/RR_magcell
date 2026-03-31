# batch_plot_signal_csvs.py
# Plot ALL CSVs in the per-signal folders and save PNGs to per-signal plot folders.
#
# Expected CSV format: columns = ["time", "<signal>"]  (exactly one signal column besides time)
#
# Defaults are set to your paths. You can also override via CLI args.
#
# Run:
#   python batch_plot_signal_csvs.py
#   python batch_plot_signal_csvs.py --dpi 200 --recursive

from __future__ import annotations

from pathlib import Path
import argparse
import pandas as pd

# Use a non-interactive backend (important on servers/HPC)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_one_csv(csv_path: Path, out_png: Path, dpi: int = 150) -> None:
    df = pd.read_csv(csv_path, parse_dates=["time"])
    if "time" not in df.columns:
        raise ValueError("Missing 'time' column")

    sig_cols = [c for c in df.columns if c != "time"]
    if len(sig_cols) != 1:
        raise ValueError(f"Expected exactly 1 signal column besides 'time', found: {sig_cols}")
    sig = sig_cols[0]

    df = df.dropna(subset=["time", sig]).sort_values("time")

    plt.figure()
    plt.plot(df["time"], df[sig])
    plt.xlabel("time")
    plt.ylabel(sig)
    plt.title(f"{sig} — {csv_path.stem}")
    plt.tight_layout()
    plt.savefig(out_png, dpi=dpi)
    plt.close()


def iter_csv_files(folder: Path, recursive: bool) -> list[Path]:
    pattern = "**/*.csv" if recursive else "*.csv"
    return sorted(folder.glob(pattern))


def batch_plot(in_dir: Path, out_dir: Path, recursive: bool, dpi: int) -> tuple[int, int]:
    """
    Returns: (num_ok, num_fail)
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_files = iter_csv_files(in_dir, recursive)

    ok = 0
    fail = 0
    for csv_path in csv_files:
        try:
            out_png = out_dir / (csv_path.stem + ".png")
            plot_one_csv(csv_path, out_png, dpi=dpi)
            ok += 1
        except Exception as e:
            fail += 1
            print(f"[FAIL] {csv_path}: {e}")

    return ok, fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--base",
        default="/scratch/prj0000000262/RR_magcell/Dat Files",
        help="Base folder containing the *_data folders and *_plot output folders",
    )
    ap.add_argument("--recursive", action="store_true", help="Recurse into subfolders for CSVs")
    ap.add_argument("--dpi", type=int, default=150, help="PNG DPI")
    args = ap.parse_args()

    base = Path(args.base)

    # Input folders (as you described)
    in_applied = base / "nAppliedForce_data"
    in_press = base / "nPressureAtWheel_data"
    in_rpm = base / "nToolRpm_data"

    # Output folders (you requested 2; I also create AppliedForce plots for completeness)
    out_applied = base / "nAppliedForce_plot"
    out_press = base / "nPressureAtWheel_plot"
    out_rpm = base / "nToolRpm_plot"

    jobs = [
        ("nAppliedForce", in_applied, out_applied),
        ("nPressureAtWheel", in_press, out_press),
        ("nToolRpm", in_rpm, out_rpm),
    ]

    total_ok = 0
    total_fail = 0

    for name, in_dir, out_dir in jobs:
        if not in_dir.exists():
            print(f"[SKIP] {name}: input folder not found: {in_dir}")
            continue

        ok, fail = batch_plot(in_dir, out_dir, recursive=args.recursive, dpi=args.dpi)
        total_ok += ok
        total_fail += fail
        print(f"[DONE] {name}: {ok} plot(s) saved to {out_dir} ({fail} failed)")

    print(f"\nAll done. Total plots OK: {total_ok}, failed: {total_fail}")


if __name__ == "__main__":
    main()
