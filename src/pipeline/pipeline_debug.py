import os
import sys  # Import the sys module
import pandas as pd  # Import pandas
import json
import plotly.graph_objects as go
import plotly.express as px

from datetime import datetime, timedelta
from utils.df_utils import *
from pipeline.pipeline_abc import *


class PipelineDebugger:
    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        output_dir: str,
    ):
        self.symbol_name = symbol_name
        self.config = config
        self.time_unit = time_unit
        self.odf = odf
        self.output_dir = output_dir

    def addSessionBackgroundShapes(
        self, fig: go.Figure, day_start_dt: pd.DatetimeTZDtype
    ):
        for session in self.config.AvailableSessions.values():
            fig.add_vrect(
                x0=day_start_dt + session.Range.OpenTimeDelta,
                x1=day_start_dt + session.Range.CloseTimeDelta,
                fillcolor=session.Color,
                layer="below",
                opacity=0.1,
                line_width=0,
            )

    def addLineCrossings(
        self,
        fig: go.Figure,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict,
    ):
        for timedelta, key in self.config.ReportSessionLineCrossings:
            lineValue = day_meta[f"line_{key}_cross_value"]
            lineIndex = day_meta[f"line_{key}_cross_index"]
            fig.add_shape(
                type="line",
                xref="x",
                yref="y",
                x0=lineIndex,
                x1=day_end_dt,
                y0=lineValue,
                y1=lineValue,
                line=dict(
                    color="black",
                    width=1,
                ),
            )

    def getSimpleFigureForDay(
        self, day_start_dt: pd.DatetimeTZDtype, day_end_dt: pd.DatetimeTZDtype
    ):
        df = self.odf.loc[day_start_dt:day_end_dt]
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
                    decreasing=dict(
                        line=dict(color="black", width=1), fillcolor="black"
                    ),
                )
            ]
        )
        fig.update_layout(autosize=False, xaxis_rangeslider_visible=False)
        return fig

    def debugPipelineDayProcessResult(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict,
        prev_day_meta: dict,
    ):
        fig = self.getSimpleFigureForDay(day_start_dt, day_end_dt)
        self.addSessionBackgroundShapes(fig, day_start_dt)
        self.addLineCrossings(fig, day_start_dt, day_end_dt, day_meta)
        fig.write_image(
            os.path.join(self.output_dir, f"{day_start_dt.isoformat()}.png")
        )
