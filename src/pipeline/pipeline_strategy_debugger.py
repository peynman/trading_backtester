import os
import sys
import pandas as pd
import json
import plotly.graph_objects as go
import plotly.express as px
import talib as ta

from plotly.subplots import make_subplots
from datetime import datetime, timedelta

from utils.df_utils import *
from pipeline.pipeline_abc import *


class PipelineStrategyDebugger:
    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        debug_mode: StrategyDebugMode,
        output_dir: str,
    ):
        self.symbol_name = symbol_name
        self.config = config
        self.time_unit = time_unit
        self.odf = odf
        self.debug_mode = debug_mode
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
        dayMetaKeys = day_meta.keys()
        for timedelta, key, abbr in self.config.ReportSessionLineCrossings:
            lineIndexKey = f"line_{key}_index"
            lineValueKey = f"line_{key}_value"
            if lineValueKey in dayMetaKeys and lineIndexKey in dayMetaKeys:
                lineValue = day_meta[lineValueKey]
                lineIndex = day_meta[lineIndexKey]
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
                fig.add_annotation(
                    x=1.02,
                    y=lineValue,
                    xref="paper",
                    text=abbr,
                    showarrow=False,
                    align="right",
                )

    def addPrevDayLines(
        self,
        fig: go.Figure,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        prev_day_meta: dict | None,
    ):
        if prev_day_meta == None:
            return

        high_index = prev_day_meta["day_profile_high_dt"]
        high_value = prev_day_meta["day_profile_high_value"]
        fig.add_shape(
            type="line",
            xref="x",
            yref="y",
            x0=day_start_dt,
            x1=day_end_dt,
            y0=high_value,
            y1=high_value,
            line=dict(
                color="black",
                width=1,
            ),
        )
        fig.add_annotation(
            x=1.02,
            xref="paper",
            y=high_value,
            text="YH",
            showarrow=False,
            align="right",
        )
        low_index = prev_day_meta["day_profile_low_dt"]
        low_value = prev_day_meta["day_profile_low_value"]
        fig.add_shape(
            type="line",
            xref="x",
            yref="y",
            x0=day_start_dt,
            x1=day_end_dt,
            y0=low_value,
            y1=low_value,
            line=dict(
                color="black",
                width=1,
            ),
        )
        fig.add_annotation(
            x=1.02,
            xref="paper",
            y=low_value,
            text="YL",
            showarrow=False,
            align="right",
        )

    def addStrategyLineDebug(
        self,
        fig: go.Figure,
        linePrefix: str,
        day_meta: dict,
        result: ResolvedStrategyEntry,
    ):
        target_mid_name = linePrefix.capitalize()
        target_title = linePrefix.upper()

        if isinstance(result, ResolvedStrategyEntry):
            fig.add_shape(
                type="line",
                xref="x",
                yref="y",
                x0=result.Entry.From,
                x1=result.Entry.To,
                y0=result.Entry.TargetProfitValue,
                y1=result.Entry.TargetProfitValue,
                line=dict(
                    color="green",
                    width=1,
                    dash="dot",
                ),
                label=dict(
                    text=f"{target_title} Target ({target_mid_name})",
                    textposition="middle",
                ),
            )
            fig.add_shape(
                type="line",
                xref="x",
                yref="y",
                x0=result.Entry.From,
                x1=result.Entry.To,
                y0=result.Entry.StopLossValue,
                y1=result.Entry.StopLossValue,
                line=dict(
                    color="red",
                    width=1,
                    dash="dot",
                ),
                label=dict(text=f"{target_title} StopLoss", textposition="middle"),
            )
            fig.add_shape(
                type="line",
                xref="x",
                yref="y",
                x0=result.Entry.From,
                x1=result.Entry.To,
                y0=result.Entry.EntryValue,
                y1=result.Entry.EntryValue,
                line=dict(
                    color="blue",
                    width=1,
                    dash="dot",
                ),
                label=dict(
                    text=f"{target_title} Entry ({result.Entry.PositionRR:.2f})",
                    textposition="middle",
                ),
            )
            fig.add_shape(
                type="line",
                xref="x",
                yref="paper",
                x0=result.Entry.From,
                x1=result.Entry.From,
                y0=1 if result.Entry.Mode == StrategyEntryMode.Short else 0,
                y1=0 if result.Entry.Mode == StrategyEntryMode.Short else 1,
                line=dict(
                    color="green",
                    width=2,
                    dash="dot",
                ),
                label=dict(text=f"{target_title} Search Start", textposition="middle"),
            )
            fig.add_shape(
                type="line",
                xref="x",
                yref="paper",
                x0=result.Entry.To,
                x1=result.Entry.To,
                y0=1 if result.Entry.Mode == StrategyEntryMode.Short else 0,
                y1=0 if result.Entry.Mode == StrategyEntryMode.Short else 1,
                line=dict(
                    color="green",
                    width=2,
                    dash="dot",
                ),
                label=dict(text=f"{target_title} Search End", textposition="middle"),
            )
            if result.Result != StrategyResult.NoEntry:
                fig.add_shape(
                    type="rect",
                    xref="x",
                    yref="y",
                    x0=result.EntryTimestamp,
                    x1=result.ExitTimestamp,
                    y0=result.Entry.TargetProfitValue,
                    y1=result.Entry.StopLossValue,
                    # line=dict(
                    #     color="RoyalBlue",
                    #     width=1,
                    # ),
                    opacity=0.1,
                    fillcolor="LightSkyBlue",
                )

    def addStrategySummary(
        self,
        fig: go.Figure,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict | None,
        prev_day_meta: dict | None,
        strategy_index: int,
        strategy_name: str,
        result: ResolvedStrategyEntry,
    ):
        fig.add_annotation(
            xref="paper",
            yref="paper",
            x=0 + strategy_index * 0.15,
            y=1.18,
            text=(
                f"Strategy: <b>{strategy_name}</b></br>"
                f"</br>"
                f"Data from <b>{day_start_dt.isoformat()}</b> to <b>{day_end_dt.isoformat()}</b></br>"
                f"Day of week: <b>{day_meta['day_of_week']} ({day_meta['day_of_week_int']})</b></br>"
                f"Total candles: <b>{day_meta['day_profile_candles']}</b></br>"
                f"Position: <b>{result.Entry.Mode.name}</b></br>"
                f"Result: <b>{result.Result.name}</b></br>"
                f"Result RR: <b>{result.ResultRR}</b></br>"
                f"Position RR: <b>{result.Entry.PositionRR}</b></br>"
                f"Target Pips: <b>{result.Entry.TargetPips}</b></br>"
                f"Loss Pips: <b>{result.Entry.LossPips}</b></br>"
                f"Entry Price: <b>{result.Entry.EntryValue:.4f}</b></br>"
                f"Target Price: <b>{result.Entry.TargetProfitValue:.4f}</b></br>"
                f"Stop Price: <b>{result.Entry.StopLossValue:.4f}</b></br>"
                f"Exit price: <b>{result.ExitPrice if result.ExitPrice else 'N.A.'}</b></br>"
                f"Entered at: <b>{result.EntryTimestamp.isoformat() if result.EntryTimestamp else 'N.A.'}</b></br>"
                f"Exited at: <b>{result.ExitTimestamp.isoformat() if result.ExitTimestamp else 'N.A.'}</b></br>"
            ),
            showarrow=False,
            align="left",
        )

    def addRSIFigureForDay(
        self,
        fig: go.Figure,
        df: pd.DataFrame,
    ):
        rsi = ta.KAMA(df["<OPEN>"], 21)
        fig.add_trace(go.Scatter(x=df.index, y=rsi), row=2, col=1)
        [macd, sig, hist] = ta.MACD(df["<OPEN>"], 12, 26, 9)
        fig.add_trace(go.Scatter(x=df.index, y=sig), row=3, col=1)


    def addFullFigureForDay(
        self,
        fig: go.Figure,
        df: pd.DataFrame,
    ):
        fig.add_trace(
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
            ),
            row=1,
            col=1,
        )
        fig.update_layout(
            autosize=False,
            xaxis_rangeslider_visible=False,
            width=4000,
            height=2000,
            margin=dict(t=300),
        )
        return fig

    def debugPipelineDayProcessResult(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict | None,
        prev_day_meta: dict | None,
        strategy_names: list | None,
    ):
        prev_day_st_dt = (
            prev_day_meta["start_dt"] if not prev_day_meta == None else day_start_dt
        )

        df = self.odf.loc[day_start_dt:day_end_dt]

        fig = make_subplots(rows=1, cols=1, vertical_spacing=0.01, shared_xaxes=True)
        self.addFullFigureForDay(fig, df)
        # self.addRSIFigureForDay(fig, df)

        self.addSessionBackgroundShapes(fig, day_start_dt)

        if prev_day_meta:
            self.addPrevDayLines(fig, day_start_dt, day_end_dt, prev_day_meta)
        if day_meta:
            self.addLineCrossings(fig, day_start_dt, day_end_dt, day_meta)
            day_meta_keys = day_meta.keys()
            no_strategy_found = True
            if strategy_names:
                for strategy_index, strategy_key in enumerate(strategy_names):
                    if f"{strategy_key}_log" in day_meta_keys:
                        no_strategy_found = False
                        strategy_result = day_meta[f"{strategy_key}_log"]
                        self.addStrategyLineDebug(
                            fig, strategy_key, day_meta, strategy_result
                        )
                        self.addStrategySummary(
                            fig,
                            day_start_dt,
                            day_end_dt,
                            day_meta,
                            prev_day_meta,
                            strategy_index,
                            strategy_key,
                            strategy_result,
                        )
            if (
                no_strategy_found
                and not StrategyDebugMode.DebugNoStrategy in self.debug_mode
            ):
                fig = None

        if fig:
            fig.write_image(
                os.path.join(self.output_dir, f"{day_start_dt.isoformat()}.png")
            )
