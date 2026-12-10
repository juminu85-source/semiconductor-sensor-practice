"""Summarize supplied practice data and generate figures."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def analyze_process(path: Path, output: Path) -> None:
    frame = pd.read_csv(path)
    defect = pd.to_numeric(frame["defect_count"], errors="raise")
    summary = pd.DataFrame({
        "metric": ["rows", "equipment_count", "lot_count", "missing_values",
                   "rows_with_defects", "total_defects"],
        "value": [len(frame), frame["equipment_id"].nunique(), frame["lot_id"].nunique(),
                  int(frame.isna().sum().sum()), int((defect > 0).sum()), int(defect.sum())],
    })
    summary.to_csv(output / "process_summary.csv", index=False)
    counts = frame["status"].value_counts(dropna=False)
    counts.rename_axis("status").to_csv(output / "process_status_counts.csv", header=["rows"])
    fig, axis = plt.subplots(figsize=(7, 4))
    counts.plot.bar(ax=axis, color="#245a81", rot=0, logy=True)
    axis.bar_label(axis.containers[0], padding=3)
    axis.set(title="Equipment status in the practice dataset",
             ylabel="Rows (log scale)", ylim=(0.9, 40000))
    fig.tight_layout()
    fig.savefig(output / "process_status.png", dpi=150)
    plt.close(fig)


def audit_sensors(path: Path, output: Path) -> None:
    # Keep peak memory bounded for the full-size training CSV.
    rows = 0
    missing = pd.Series(dtype="int64")
    for chunk in pd.read_csv(path, chunksize=10_000, low_memory=False):
        rows += len(chunk)
        missing = missing.add(chunk.isna().sum(), fill_value=0)
    if not rows:
        raise ValueError("Sensor CSV has no data rows.")
    missing = missing.astype("int64").sort_values(ascending=False)
    table = pd.DataFrame({"missing": missing, "fraction": missing / rows})
    table["at_least_half_missing"] = table["fraction"] >= 0.5
    table.rename_axis("column").to_csv(output / "sensor_missingness.csv")


    candidates = table.loc[
        table.index.str.fullmatch(r"sensor_\d+") & ~table["at_least_half_missing"]
    ].sort_index().sort_values("missing", kind="stable")
    selected = candidates.head(4).index.tolist()
    if not selected:
        raise ValueError("No eligible sensor columns.")
    series = pd.read_csv(path, usecols=["timestamp", *selected])
    series["timestamp"] = pd.to_datetime(series["timestamp"], errors="raise")
    values = series.sort_values("timestamp", kind="stable")[selected]
    changes = values.diff().dropna().to_numpy()
    if not len(changes):
        raise ValueError("No complete adjacent observations for the selected sensors.")

    rng = np.random.default_rng(2026)
    samples = rng.integers(len(changes), size=(2_000, 30))
    paths = changes[samples].cumsum(axis=1)
    quantiles = np.quantile(paths[:, -1, :], [0.05, 0.5, 0.95], axis=0)
    result = pd.DataFrame(quantiles.T, columns=["p05", "median", "p95"], index=selected)
    result.index.name = "sensor"
    result["sampled_adjacent_changes"] = len(changes)
    result.to_csv(output / "sensor_bootstrap_30_step.csv")

    fig, axes = plt.subplots(len(selected), 1, figsize=(8, 2.1 * len(selected)), sharex=True)
    for position, axis in enumerate(np.atleast_1d(axes)):
        low, center, high = np.quantile(paths[:, :, position], [0.05, 0.5, 0.95], axis=0)
        steps = np.arange(1, 31)
        axis.fill_between(steps, low, high, color="#b5d4e8")
        axis.plot(steps, center, color="#245a81")
        axis.set_ylabel(selected[position])
    fig.suptitle("Resampled changes: 2,000 simulated paths per sensor")
    np.atleast_1d(axes)[-1].set_xlabel("Step")
    fig.tight_layout()
    fig.savefig(output / "sensor_bootstrap.png", dpi=150)
    plt.close(fig)


def demonstrate_monte_carlo(output: Path) -> None:
    # Synthetic random walk. It is deliberately independent of the course datasets.
    rng = np.random.default_rng(2026)
    increments = rng.normal(loc=0.0, scale=1.0, size=(2_000, 30))
    paths = np.column_stack([np.zeros(len(increments)), increments.cumsum(axis=1)])
    lower, median, upper = np.quantile(paths, [0.05, 0.5, 0.95], axis=0)
    steps = np.arange(paths.shape[1])
    pd.DataFrame({"step": steps, "p05": lower, "median": median, "p95": upper}).to_csv(
        output / "synthetic_monte_carlo_quantiles.csv", index=False
    )
    fig, axis = plt.subplots(figsize=(7, 4))
    axis.fill_between(steps, lower, upper, color="#9bc2dc", label="5th–95th percentiles")
    axis.plot(steps, median, color="#245a81", label="Median")
    axis.set(title="Synthetic Monte Carlo demonstration (2,000 paths)",
             xlabel="Step", ylabel="Synthetic value")
    axis.legend()
    fig.tight_layout()
    fig.savefig(output / "synthetic_monte_carlo.png", dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--process-input", type=Path, help="Original trackB_process_sensor.csv")
    parser.add_argument("--sensor-input", type=Path, help="Original sensor.csv")
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.process_input:
        analyze_process(args.process_input, args.output)
    if args.sensor_input:
        audit_sensors(args.sensor_input, args.output)
    demonstrate_monte_carlo(args.output)


if __name__ == "__main__":
    main()
