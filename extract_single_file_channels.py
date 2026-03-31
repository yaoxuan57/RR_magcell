# extract_signals_to_csv.py
# Extract nAppliedForce, nPressureAtWheel, nToolRpm from the .dat log into 3 CSV files.
# Each CSV has: time,<signal>

from pathlib import Path
import pandas as pd


def extract_signals(dat_path: str | Path, out_dir: str | Path | None = None) -> dict[str, Path]:
    dat_path = Path(dat_path)
    if not dat_path.exists():
        raise FileNotFoundError(f"Input file not found: {dat_path}")

    out_dir = Path(out_dir) if out_dir is not None else dat_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # The file is tab-separated with 4 fields:
    # time<TAB>tag<TAB>dtype<TAB>value
    df = pd.read_csv(
        dat_path,
        sep=r"\t+",
        engine="python",
        names=["time", "tag", "dtype", "value"],
        header=None,
        dtype={"time": "string", "tag": "string", "dtype": "string", "value": "string"},
    )

    # Parse timestamps
    df["time"] = pd.to_datetime(df["time"], errors="coerce")

    signals = ["nAppliedForce", "nPressureAtWheel", "nToolRpm"]
    out_paths: dict[str, Path] = {}

    for sig in signals:
        sub = df.loc[df["tag"] == sig, ["time", "value"]].copy()
        sub[sig] = pd.to_numeric(sub["value"], errors="coerce")
        sub = (
            sub.drop(columns=["value"])
               .dropna(subset=["time"])  # keep only rows with valid timestamp
               .sort_values("time")
               .loc[:, ["time", sig]]
        )

        out_file = out_dir / f"{sig}.csv"
        sub.to_csv(out_file, index=False)
        out_paths[sig] = out_file

    return out_paths


if __name__ == "__main__":
    # Change this to your input file path
    DAT_FILE = "/scratch/prj0000000262/RR_ngyx/Dat Files/IBS_6AXIS_LINISHING_MACHINE_1_KH56535_FBSG380464_370_20250909.dat"
    # Optional: set output directory (default = same folder as DAT_FILE)
    OUT_DIR = None  # e.g. "./outputs"

    paths = extract_signals(DAT_FILE, OUT_DIR)
    for k, v in paths.items():
        print(f"Wrote {k}: {v.resolve()}")
