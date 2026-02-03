import os
import sys  # Import the sys module
import pandas as pd  # Import pandas
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import numpy as np
from utils import df_utils, markov_utils

class MarkovExpoAnalyzer:
    def __init__(
        self,
        symbol_name: str,
        odf: pd.DataFrame,
        output_dir: str,
        max_expo: int,
    ):
        self.symbol_name = symbol_name
        self.odf = odf
        self.output_dir = output_dir
        self.max_expo = max_expo

    def calculateMarkovLabels(self):
        labels = []
        trends = []
        displacements = []
        weekday = []

        for index, row in self.odf.iterrows():
            open = row['<OPEN>']
            close = row['<CLOSE>']
            high = row['<HIGH>']
            low = row['<LOW>']
            om,cm = markov_utils.get_expo_values(open, close, high, low, self.max_expo)
            displace = abs(om - cm) * (1 if om < cm else -1)
            labels.append(f"{om:d},{cm:d}")
            displacements.append(displace)
            trends.append("Bull" if displace > 0 else ("Bear" if displace < 0 else "Same"))
            weekday.append(index.day_name())

        self.odf['<DAY>'] = weekday
        self.odf['<LABEL>'] = labels
        self.odf['<TREND>'] = trends
        self.odf['<DISPLACE>'] = displacements
        self.odf.to_csv(os.path.join(self.output_dir, f"markov_labels.csv"))

    def calculateMarkovTransformMatrix(self):
        columns = ["<LABEL>", "<TREND>", "<DISPLACE>", "<DAY>"]
        for label_column in columns:
            labels = self.odf[label_column].dropna().astype(str).tolist()
            states = sorted(set(labels))
            state_index = {state: i for i, state in enumerate(states)}
            n = len(states)
            transition_counts = np.zeros((n, n), dtype=int)
            for (prev, curr) in zip(labels[:-1], labels[1:]):
                i = state_index[prev]
                j = state_index[curr]
                transition_counts[i, j] += 1

            row_sums = transition_counts.sum(axis=1, keepdims=True)
            transition_probs = np.divide(transition_counts, row_sums, where=row_sums != 0)

            df = pd.DataFrame(transition_probs, index=states, columns=states).round(3)
            df.to_csv(os.path.join(self.output_dir, f"transform_matrix_{label_column}.csv"))

            markov_utils.csv_to_html_table(df, os.path.join(self.output_dir, f"transform_matrix_{label_column}.html"))

    def printOverallLabelsCount(self):
        columns = ["<LABEL>", "<TREND>", "<DISPLACE>", "<DAY>"]
        for col in columns:
            value_counts = self.odf[col].value_counts(dropna=False)
            print(f"Distinct values in column {col} and their counts:")
            for value, count in value_counts.items():
                print(f"{repr(value)}: {count}")
