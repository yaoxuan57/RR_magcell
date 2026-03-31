# plot_individual_csv.py
# Plot a single extracted signal CSV (columns: time,<signal>) and save as PNG.
#
# Usage:
#   python plot_individual_csv.py nAppliedForce.csv
#   python plot_individual_csv.py nPressureAtWheel.csv --show
#   python plot_individual_csv.py nToolRpm.csv --out nToolRpm_plot.png

from pathlib import Path
import argparse
import pandas as pd
import matplotlib.pyplot as plt


def plot_signal_csv(csv_path: str | Path, out_path: str | Path | None = None, show: bool = False) -> Path:
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    df = pd.read_csv(csv_path, parse_dates=["time"])
    if "time" not in df.columns:
        raise ValueError("CSV must contain a 'time' column.")

    # Assume the signal is the only non-time column
    signal_cols = [c for c in df.columns if c != "time"]
    if len(signal_cols) != 1:
        raise ValueError(f"Expected exactly 1 signal column besides 'time', found: {signal_cols}")
    sig = signal_cols[0]

    df = df.dropna(subset=["time", sig]).sort_values("time")

    if out_path is None:
        out_path = csv_path.with_suffix(".png")
    else:
        out_path = Path(out_path)

    plt.figure()
    plt.plot(df["time"], df[sig])
    plt.xlabel("time")
    plt.ylabel(sig)
    plt.title(sig)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)

    if show:
        plt.show()
    else:
        plt.close()

    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", help="Path to CSV (columns: time,<signal>)")
    ap.add_argument("--out", default=None, help="Output PNG path (default: same name as CSV)")
    ap.add_argument("--show", action="store_true", help="Show interactive window")
    args = ap.parse_args()

    out = plot_signal_csv(args.csv, args.out, args.show)
    print(f"Saved plot: {out.resolve()}")


if __name__ == "__main__":
    main()
