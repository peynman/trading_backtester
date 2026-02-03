import os
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import random

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from utils.df_utils import *
from utils.strategy_utils import *
from pipeline.pipeline_abc import *
from pipeline.pipeline_strategy_debugger import PipelineStrategyDebugger
from pipeline.pipeline_helper import PipelineHelper
from pipeline.pipeline_forex import PipeLineForexSessionsIndex


@dataclass
class YesterReverseStrategyConfig:
    SearchWindow: StrategySearchWindow
    FibLevels: StrategyFibLevels
    MinDistancePip: int
    PositionsMode: StrategyEntryMode


class YesterReverseStrategy(PipelineStrategy):
    @property
    def ResolvedEntries(self) -> list:
        return self.results

    @property
    def ConfigString(self) -> str:
        return (
            f"SearchWindow:\n"
            f"\tStart: {self.strategy.SearchWindow.Start.seconds}\n"
            f"\tEnd: {self.strategy.SearchWindow.End.seconds}\n"
            f"Fib Levels:\n"
            f"\tEntry: {self.strategy.FibLevels.EntryLevel}\n"
            f"\tStop: {self.strategy.FibLevels.StopLevel}\n"
            f"\tTarget: {self.strategy.FibLevels.TargetLevel}\n"
            f"Min Distance Pips: {self.strategy.MinDistancePip}\n"
            f"Positions: {self.strategy.PositionsMode.value}/n"
        )

    @property
    def Name(self) -> str:
        return "Yester Reverse"

    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        strategy: YesterReverseStrategyConfig,
        resolver: PipelineStrategyResolver,
        debug_mode: StrategyDebugMode,
        debugger: PipelineStrategyDebugger,
        helper: PipelineHelper,
        output_dir: str,
    ):
        self.symbol_name = symbol_name
        self.config = config
        self.strategy = strategy
        self.time_unit = time_unit
        self.odf = odf
        self.output_dir = output_dir
        self.resolver = resolver
        self.debug_mode = debug_mode
        self.debugger = debugger
        self.helper = helper
        self.results = []

    def beforeProcessForDay(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        prev_day_meta: dict | None,
    ):
        if StrategyDebugMode.BeforeProcess in self.debug_mode:
            self.debugger.debugPipelineDayProcessResult(
                day_start_dt, day_end_dt, None, prev_day_meta, None
            )

    def processStrategyForDay(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict,
        prev_day_meta: dict | None,
    ):
        if prev_day_meta == None:
            return
        prev_meta_keys = prev_day_meta.keys()
        if (
            not "day_profile_high_value" in prev_day_meta
            or not "day_profile_low_value" in prev_meta_keys
        ):
            return
        yh_value = prev_day_meta["day_profile_high_value"]
        yl_value = prev_day_meta["day_profile_low_value"]
        full_meta = self.getStrategyMetadataForDay(
            day_start_dt, day_end_dt, day_meta, prev_day_meta, yl_value, yh_value
        )
        if StrategyDebugMode.AfterProcess in self.debug_mode:
            self.debugger.debugPipelineDayProcessResult(
                day_start_dt,
                day_end_dt,
                full_meta,
                prev_day_meta,
                ["yh_reverse", "yl_reverse"],
            )

    def getStrategyMetadataForDay(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict,
        prev_day_meta: dict | None,
        yl_value: float,
        yh_value: float,
    ):
        if day_meta == None:
            return
        day_meta_keys = day_meta.keys()
        if not "line_day_open_value" in day_meta_keys:
            return
        day_open = day_meta["line_day_open_value"]
        yh_height = abs(yh_value - day_open)
        yl_height = abs(yl_value - day_open)
        entries = dict()

        dayDf = self.odf[day_start_dt:day_end_dt]

        yh_crossings = dayDf[(dayDf["<HIGH>"] > yh_value) & (dayDf["<LOW>"] < yh_value)]
        yl_crossings = dayDf[(dayDf["<HIGH>"] > yl_value) & (dayDf["<LOW>"] < yl_value)]
        if (
            StrategyEntryMode.Short in self.strategy.PositionsMode
            and not yh_crossings.empty
            and (
                yl_crossings.empty
                or yl_crossings.iloc[0].name > yh_crossings.iloc[0].name
            )
            and int(yh_height * self.config.PipMultiplier)
            >= self.strategy.MinDistancePip
        ):
            acDf = dayDf[yh_crossings.iloc[0].name :]
            do_crossings = acDf[
                (acDf["<OPEN>"] < day_open) & (acDf["<CLOSE>"] > day_open)
            ]
            if not do_crossings.empty:
                pos_dir = -1
                pos_entry = (
                    day_open + pos_dir * yh_height * self.strategy.FibLevels.EntryLevel
                )
                pos_stop = (
                    pos_entry - pos_dir * yh_height * self.strategy.FibLevels.StopLevel
                )
                pos_target = (
                    pos_entry
                    + pos_dir * yh_height * self.strategy.FibLevels.TargetLevel
                )
                result = getResolvedStrategyFromLevels(
                    day_start_dt,
                    pos_entry,
                    pos_stop,
                    pos_target,
                    self.config.PipMultiplier,
                    do_crossings.iloc[0].name + self.time_unit,
                    day_start_dt + self.strategy.SearchWindow.End,
                    self.resolver,
                    self.odf,
                )
                self.results.append(result)
                entries["yh_reverse_log"] = result

        if (
            StrategyEntryMode.Long in self.strategy.PositionsMode
            and not yl_crossings.empty
            and (
                yh_crossings.empty
                or yh_crossings.iloc[0].name > yl_crossings.iloc[0].name
            )
            and int(yl_height * self.config.PipMultiplier)
            >= self.strategy.MinDistancePip
        ):
            acDf = dayDf[yl_crossings.iloc[0].name :]
            do_crossings = acDf[
                (acDf["<OPEN>"] > day_open) & (acDf["<CLOSE>"] < day_open)
            ]
            if not do_crossings.empty:
                pos_dir = 1
                pos_entry = (
                    day_open + pos_dir * yl_height * self.strategy.FibLevels.EntryLevel
                )
                pos_stop = (
                    pos_entry - pos_dir * yl_height * self.strategy.FibLevels.StopLevel
                )
                pos_target = (
                    pos_entry
                    + pos_dir * yl_height * self.strategy.FibLevels.TargetLevel
                )
                result = getResolvedStrategyFromLevels(
                    day_start_dt,
                    pos_entry,
                    pos_stop,
                    pos_target,
                    self.config.PipMultiplier,
                    do_crossings.iloc[0].name + self.time_unit,
                    day_start_dt + self.strategy.SearchWindow.End,
                    self.resolver,
                    self.odf,
                )
                self.results.append(result)
                entries["yl_reverse_log"] = result

        if len(entries.keys()) > 0:
            return dict(day_meta, **entries)

        return day_meta
