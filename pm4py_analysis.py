"""Построение карты процесса по CSV из журнала Ники."""

import argparse
from pathlib import Path
from shutil import which

import pandas as pd
import pm4py


def analyze(csv_path, output_path):
    events = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str)
    required = {"case_id", "activity", "timestamp"}
    missing = required.difference(events.columns)
    if missing:
        raise ValueError("Отсутствуют столбцы: " + ", ".join(sorted(missing)))
    if events.empty or events[list(required)].isna().any().any():
        raise ValueError("Журнал пуст или в обязательных столбцах есть пропуски.")

    events["timestamp"] = pd.to_datetime(events["timestamp"], utc=True, format="ISO8601")
    log = pm4py.format_dataframe(
        events, case_id="case_id", activity_key="activity", timestamp_key="timestamp"
    )
    transitions, starts, ends = pm4py.discover_dfg(log)
    if which("dot") is None:
        raise ValueError("Для создания PNG установите Graphviz и добавьте dot в PATH.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pm4py.save_vis_dfg(transitions, starts, ends, str(output_path))

    print(f"Событий: {len(events)}. Обращений: {events['case_id'].nunique()}.")
    for (before, after), count in transitions.items():
        print(f"{before} → {after}: {count}")

    durations = []
    for _, case in events.groupby("case_id"):
        received = case.loc[case["activity"] == "получено", "timestamp"]
        completed = case.loc[case["activity"] == "обработано", "timestamp"]
        if len(received) == len(completed) == 1:
            seconds = (completed.iloc[0] - received.iloc[0]).total_seconds()
            if seconds >= 0:
                durations.append(seconds)
    print(f"Обращений с корректной парой временных отметок: {len(durations)}.")
    if durations:
        times = pd.Series(durations)
        print(f"Среднее: {times.mean():.3f} с. Медиана: {times.median():.3f} с.")
        print(f"Максимум: {times.max():.3f} с. Дольше 15 секунд: {(times > 15).sum()}.")
    print(f"Карта сохранена: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Путь к CSV, выгруженному из Ники")
    parser.add_argument("--output", type=Path, default=Path("nika_process.png"))
    args = parser.parse_args()
    try:
        analyze(args.csv, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")
