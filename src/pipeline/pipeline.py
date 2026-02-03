import os
import pandas as pd  # Import pandas
import plotly.express as px

from datetime import datetime, timedelta
from enum import Flag, auto
from typing import Callable

from utils.df_utils import *
from pipeline.pipeline_abc import *
from pipeline.pipeline_helper import *


class Pipeline:
    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        helper: PipelineHelper,
        min_valid_candles: int,
        debug_mode: StrategyDebugMode,
    ):
        self.symbol_name = symbol_name
        self.config = config
        self.time_unit = time_unit
        self.odf = odf
        self.min_valid_candles = min_valid_candles
        self.helper = helper
        self.debug_mode = debug_mode

    def processDay(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        prev_day_meta: dict,
    ):
        if StrategyDebugMode.DebugMessages in self.debug_mode:
            print(f"Processing data from {day_start_dt} to {day_end_dt}")
        df = self.odf.loc[day_start_dt:day_end_dt]
        if df.empty or len(df.index) < self.min_valid_candles:
            if StrategyDebugMode.DebugMessages in self.debug_mode:
                print(
                    f"Skipping range {day_start_dt} to {day_end_dt}, not enough data points ({len(df.index)} < {self.min_valid_candles})."
                )
            return
        elif StrategyDebugMode.DebugMessages in self.debug_mode:
            print(f"Range has {len(df.index)} data points.")

        day_metadata = dict({})
        for delta, key, abbr in self.config.ReportSessionLineCrossings:
            crossing_sessions = self.helper.getSessionLineCrossingsAtTimeDelta(
                day_start_dt, delta, self.time_unit, day_end_dt
            )
            if crossing_sessions != None:
                day_metadata[f"line_{key}"] = crossing_sessions
                day_metadata[f"line_{key}_cross_count"] = len(
                    crossing_sessions["crossed"]
                )
                day_metadata[f"line_{key}_touch_count"] = len(
                    crossing_sessions["touches"]
                )

        for session, agg, key in self.config.ReportSessionProfiles:
            day_metadata[f"session_{key}_profile"] = self.helper.getSessionProfile(
                session, day_start_dt, agg
            )
        for session, key in self.config.ReportSessionSweeps:
            day_metadata[f"session_{key}_sweeps"] = self.helper.getSessionSweepers(
                session, day_start_dt, day_end_dt
            )
        day_metadata["day_profile"] = self.helper.getTimeRangeProfile(
            day_start_dt, day_end_dt, self.config.ReportDayProfileAggregateTimeDelta
        )


        return day_metadata

    def processRange(
        self,
        start_day_dt: pd.DatetimeTZDtype,
        next_day_dt: pd.DatetimeTZDtype,
        hard_stop: pd.DatetimeTZDtype,
        time_step: timedelta,
        afterCallback: (
            Callable[[pd.DatetimeTZDtype, pd.DatetimeTZDtype, dict, dict | None], None]
            | None
        ),
        beforeCallback: (
            Callable[[pd.DatetimeTZDtype, pd.DatetimeTZDtype, dict | None], None] | None
        ),
    ):
        current_token_start = start_day_dt
        current_token_end = next_day_dt
        self.processed_days = []
        prev_day_meta = None

        while current_token_start < hard_stop:
            if beforeCallback != None:
                beforeCallback(current_token_start, current_token_end, prev_day_meta)

            # Pass the DataFrame and time ranges to the processing function
            current_day_meta = self.processDay(
                current_token_start, current_token_end, prev_day_meta
            )
            if current_day_meta:
                current_day_meta = get_flatten_data(
                    dict(
                        current_day_meta,
                        **dict(
                            {
                                "start_timestamp": f"{current_token_start.isoformat()}",
                                "end_timestamp": f"{current_token_end.isoformat()}",
                                "day_of_week": current_token_start.day_name(),
                                "day_of_week_int": current_token_start.weekday(),
                                "start_dt": current_token_start,
                                "end_dt": current_token_end,
                                "symbol": self.symbol_name,
                                "topic": "daily_anal",
                            }
                        ),
                    )
                )
                self.processed_days.append(current_day_meta)

                if afterCallback:
                    afterCallback(
                        current_token_start,
                        current_token_end,
                        current_day_meta,
                        prev_day_meta,
                    )

                prev_day_meta = current_day_meta

            current_token_start += time_step  # Increment
            current_token_end += time_step  # Increment

    def exportStandardOLHC(self, output_filename: str, tz="US/Eastern"):
        odf = self.odf.copy()
        odf["<SYMBOL>"] = self.symbol_name
        odf["<MEASUREMENT>"] = "olhc"
        if tz:
            odf.index = odf.index.tz_convert(tz)
        odf.index = odf.index.map(lambda x: x.isoformat())
        odf.to_csv(
            output_filename,
            columns=[
                "<OPEN>",
                "<LOW>",
                "<HIGH>",
                "<CLOSE>",
                "<SYMBOL>",
                "<MEASUREMENT>",
            ],
        )

    def exportProcessedMetadata(self, output_filename: str):
        odf = pd.DataFrame(self.processed_days)
        odf.to_csv(output_filename)

    def exportStrategyEntryLogs(
        self, strategy: PipelineStrategy, file_path: str
    ):
        results = strategy.ResolvedEntries
        rdf = pd.DataFrame(
            [
                {
                    "enter_price": p.Entry.EntryValue,
                    "stop_price": p.Entry.StopLossValue,
                    "target_price": p.Entry.TargetProfitValue,
                    "position_rr": p.Entry.PositionRR,
                    "result_rr": p.ResultRR,
                    "exit_price": p.ExitPrice,
                    "pos_direction": p.Entry.Mode.name,
                    "result": p.Result.name,
                    "enter_dt": p.EntryTimestamp.isoformat() if p.EntryTimestamp else '',
                    "exit_dt": p.ExitTimestamp.isoformat() if p.ExitTimestamp else '',
                    "enter_session": p.EntrySession,
                    "exit_session": p.ExitSession,
                    "day_of_week": p.EntryTimestamp.day_name() if p.EntryTimestamp else '',
                    "month": p.EntryTimestamp.month_name() if p.EntryTimestamp else '',
                }
                for p in results
            ]
        )
        rdf.to_csv(file_path, float_format='%.4f')
        self.resultDf = rdf            
        return rdf

    def exportStrategyEntryLogAnalysis(self, strategy: PipelineStrategy, file_path: str):
        results = strategy.ResolvedEntries
        true_r = 0
        hard_r = 0
        no_timeout_r = 0
        acc_p_rr = 0
        acc_to_rr = 0
        acc_n_to_rr = 0
        acc_p_to_rr = 0
        p_count = 0
        to_count = 0
        max_draw_down = 0
        max_draw_up = 0
        curr_draw_down = 0
        curr_draw_up = 0
        neg_to_count = 0
        pos_to_count = 0
        total_short = 0
        total_long = 0
        for p in results:
            if p.Result != StrategyResult.NoEntry:
                true_r += p.ResultRR
                acc_p_rr += p.Entry.PositionRR
                p_count += 1
                if p.Entry.Mode == StrategyEntryMode.Short:
                    total_short += 1
                else:
                    total_long += 1
                if p.Result != StrategyResult.ExitOnTime:
                    no_timeout_r += p.ResultRR
                    hard_r += p.ResultRR
                    if p.Result == StrategyResult.Stopped:
                        curr_draw_down += 1
                        curr_draw_up = 0
                    elif p.Result == StrategyResult.Target:
                        curr_draw_up += 1
                        curr_draw_down = 0
                    max_draw_down = max(max_draw_down, curr_draw_down)
                    max_draw_up = max(max_draw_up, curr_draw_up)
                else:
                    acc_to_rr += p.ResultRR
                    hard_r -= 1
                    to_count += 1
                    if p.ResultRR > 0:
                        pos_to_count += 1
                        acc_p_to_rr += p.ResultRR
                        curr_draw_down = 0
                    else:
                        neg_to_count += 1
                        acc_n_to_rr += p.ResultRR
                        curr_draw_up = 0

        total_positions = len(self.resultDf[self.resultDf["result"] != StrategyResult.NoEntry].index)
        win_positions = len(self.resultDf[self.resultDf["result"] == StrategyResult.Target].index)
        lost_positions = len(self.resultDf[self.resultDf["result"] == StrategyResult.Stopped].index)
        timeout_positions = len(self.resultDf[self.resultDf["result"] == StrategyResult.ExitOnTime].index)
        no_entry_positions = len(self.resultDf[self.resultDf["result"] == StrategyResult.NoEntry].index)
        result_str = (
            f"=====\tStrategy\t=====\n"
            f"Name: {strategy.Name}\n"
            "=====\tStrategy Config\t=====\n"
            f"{strategy.ConfigString}\n"
            "=====\tSearch Config\t=====\t"
            f"Search symbol: {self.symbol_name}\n"
            f"Search unit timeframe: {self.time_unit.seconds} seconds\n"
            f"Search range: {self.processed_days[0]['start_timestamp']} to {self.processed_days[len(self.processed_days)-1]['start_timestamp']}\n"
            "=====\tStrategy Results\t=====\n"
            f"Total processed ranges: {len(self.processed_days)}\n"
            f"Total positions: {len(self.resultDf.index)}\n"
            f"Total entered positions: {total_positions} (Long: {total_long}, Short: {total_short})\n"
            f"Target: {win_positions}\n"
            f"Stopped: {lost_positions}\n"
            f"Timeout: {timeout_positions}\n"
            f"No Entry: {no_entry_positions}\n"
            f"Win Rate: {(win_positions / total_positions) * 100:.2f}%\n"
            f"Loss Rate: {(lost_positions / total_positions) * 100:.2f}%\n"
            f"Timeout Rate: {(timeout_positions / total_positions) * 100:.2f}%\n"
            f"Strategy Med-RR: {acc_p_rr / p_count:.2f}\n"
            f"Max DrawDown: {max_draw_down}\n"
            f"Max DrawUp: {max_draw_up}\n"
            f"Negative timeout Med-RR: {acc_n_to_rr / neg_to_count if neg_to_count != 0 else 0:.2f} (Count: {neg_to_count})\n"
            f"Position timeout Med-RR: {acc_p_to_rr / pos_to_count if pos_to_count != 0 else 0:.2f} (Count: {pos_to_count})\n"
            f"Timeout Med-RR: {acc_to_rr / to_count if to_count != 0 else 0:.2f}\n"
            f"NoTimeout R: {no_timeout_r:.2f}\n"
            f"Hard R: {hard_r:.2f}\n"
            f"Real R: {true_r:.2f}\n"
        )
        # Print to console
        print(result_str)
        # Write to file
        with open(file_path, "w") as f:
            f.write(result_str)

    def exportSessionAnalysisOnEntryLogs(self, file_path: str):
        df = self.resultDf[(self.resultDf['result'] != StrategyResult.NoEntry) & (self.resultDf['result'] != StrategyResult.ExitOnTime)]
        sessions_rdf = df.groupby(df["enter_session"])["result_rr"].agg(
            [
                ("stopped", lambda x: x[x < 0].count()),
                ("profited", lambda x: x[x > 0].count()),
            ]
        )
        fig = px.bar(
            sessions_rdf,
            title="Positions Stopped/Profited based on session",
            x=sessions_rdf.index,
            y=["stopped", "profited"],
            barmode="group",
            color_discrete_map={"stopped": "red", "profited": "green"},
        )
        fig.update_xaxes(title="Position entry session")
        fig.update_yaxes(title="Count")
        fig.write_image(file_path)
    
    def exportDayOfWeekAnalysisOnEntryLogs(self, file_path: str):
        df = self.resultDf[(self.resultDf['result'] != StrategyResult.NoEntry) & (self.resultDf['result'] != StrategyResult.ExitOnTime)]
        day_of_week_rdf = df.groupby(df["day_of_week"])["result_rr"].agg(
            [
                ("stopped", lambda x: x[x < 0].count()),
                ("profited", lambda x: x[x > 0].count()),
            ]
        )
        fig = px.bar(
            day_of_week_rdf,
            title="Positions Stopped/Profited based on day of week",
            x=day_of_week_rdf.index,
            y=["stopped", "profited"],
            barmode="group",
            color_discrete_map={"stopped": "red", "profited": "green"},
        )
        fig.update_xaxes(title="Position entry day of week")
        fig.update_yaxes(title="Count")
        fig.write_image(file_path)

    def exportMonthAnalysisOnEntryLogs(self, file_path: str):
        df = self.resultDf[(self.resultDf['result'] != StrategyResult.NoEntry) & (self.resultDf['result'] != StrategyResult.ExitOnTime)]
        day_of_week_rdf = df.groupby(df["month"])["result_rr"].agg(
            [
                ("stopped", lambda x: x[x < 0].count()),
                ("profited", lambda x: x[x > 0].count()),
            ]
        )
        fig = px.bar(
            day_of_week_rdf,
            title="Positions Stopped/Profited based on month",
            x=day_of_week_rdf.index,
            y=["stopped", "profited"],
            barmode="group",
            color_discrete_map={"stopped": "red", "profited": "green"},
        )
        fig.update_xaxes(title="Position entry month")
        fig.update_yaxes(title="Count")
        fig.write_image(file_path)

    def exportPositionDirectionAnalysisOnEntryLogs(self, file_path: str):
        df = self.resultDf[(self.resultDf['result'] != StrategyResult.NoEntry) & (self.resultDf['result'] != StrategyResult.ExitOnTime)]
        day_of_week_rdf = df.groupby(df["pos_direction"])["result_rr"].agg(
            [
                ("stopped", lambda x: x[x < 0].count()),
                ("profited", lambda x: x[x > 0].count()),
            ]
        )
        fig = px.bar(
            day_of_week_rdf,
            title="Positions Stopped/Profited based on direction",
            x=day_of_week_rdf.index,
            y=["stopped", "profited"],
            barmode="group",
            color_discrete_map={"stopped": "red", "profited": "green"},
        )
        fig.update_xaxes(title="Position entry direction")
        fig.update_yaxes(title="Count")
        fig.write_image(file_path)