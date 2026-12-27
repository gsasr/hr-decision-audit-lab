"""Measure selection per application and per unique person."""
from pathlib import Path
import numpy as np
import pandas as pd
from fairlearn.metrics import MetricFrame, selection_rate


def per_person(apps):
    if apps[["application", "person", "group", "positive"]].isna().any().any():
        raise ValueError("Each application needs an ID, person, group and outcome.")
    if not apps["application"].is_unique or not apps["positive"].isin([0, 1]).all():
        raise ValueError("Expected unique applications and binary outcomes.")
    if apps.groupby("person")["group"].nunique().gt(1).any():
        raise ValueError("A person cannot belong to multiple groups in this example.")
    return apps.groupby(["group", "person"], as_index=False)["positive"].max()


def main():
    apps = pd.read_csv(Path(__file__).with_name("applications.csv"))
    people = per_person(apps)
    for unit, data, expected in [("Application", apps, (0.6, 0.6, 0.0)),
                                 ("Person", people, (0.6, 1.0, 0.4))]:
        # selection_rate ignores y_true. No ground truth is assumed here.
        frame = MetricFrame(metrics=selection_rate, y_true=[0] * len(data),
                            y_pred=data["positive"], sensitive_features=data["group"])
        a, b = frame.by_group.loc[["A", "B"]]
        gap = frame.difference()
        if not np.allclose([a, b, gap], expected, rtol=0, atol=1e-12):
            raise ValueError(f"Unexpected {unit} rates: {a}, {b}, {gap}")
        print(f"{unit} | n={len(data)} | A={a:.0%} | B={b:.0%} | difference()={gap:.2f}")


if __name__ == "__main__":
    main()
