import os
import pandas as pd
import plotly.graph_objects as go

from datetime import datetime, timedelta, timezone

from utils import df_utils, symbols
from markov.markov_expo import MarkovExpoAnalyzer

export_dir = "/data/export"
timeframe = "D"
process_symbols = ["EURUSD"] #,"EURGBP", "XAUUSD", "GBPUSD", "ERUCAD", "EURJPY"]
expo_max = 16

for symbol, info in symbols.RawSymbolSourcesInfo.items():
    if not symbol in process_symbols:
        continue

    data_start_year = info[timeframe]
    odf = df_utils.load_standard_dataframe(
        f"/data/sources/prep/{symbol}_{timeframe}_{data_start_year}.csv", None
    )
    print(odf)

    df = odf[
        datetime.now(timezone.utc) - timedelta(days=360) : datetime.now(timezone.utc)
    ]
    fig = go.Figure(
        data=[
            go.Candlestick(
                x=df.index,
                open=df["<OPEN>"],
                high=df["<HIGH>"],
                low=df["<LOW>"],
                close=df["<CLOSE>"],
                increasing_line_width=1,  # Set width to match pixel precision
                decreasing_line_width=1,  # Match increasing width
                increasing=dict(line=dict(color="red", width=1), fillcolor="red"),
                decreasing=dict(line=dict(color="black", width=1), fillcolor="black"),
            )
        ]
    )
    fig.update_layout(
        autosize=False,
        xaxis_rangeslider_visible=False,
        width=6000,
        height=1000,
        xaxis=dict(
            tickformat="%Y-%m-%d", dtick="D1", tickangle=45, tickfont=dict(size=10)
        ),
    )
    output_dir = os.path.join(export_dir, f"{symbol}_{timeframe}")
    os.makedirs(output_dir, exist_ok=True)
    fig.write_image(os.path.join(output_dir, f"markov_d.png"))

    markov = MarkovExpoAnalyzer(symbol, odf, output_dir, expo_max)

    markov.calculateMarkovLabels()
    markov.calculateMarkovTransformMatrix()
    markov.printOverallLabelsCount()
