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
class YesterMorningStrategyConfig:
    SearchWindow: StrategySearchWindow
    FibLevels: StrategyFibLevels
    MinDistancePip: int


class YesterMorningStrategy(PipelineStrategy):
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
        )

    @property
    def Name(self) -> str:
        return "Yester Morning"

    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        strategy: YesterMorningStrategyConfig,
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
                day_start_dt, day_end_dt, full_meta, prev_day_meta, ["y_morning"]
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
        yl_dis = abs(day_open - yl_value)
        yh_dis = abs(day_open - yh_value)
        pos_dir = 1 if yl_dis > yh_dis else -1
        target_line_height = yh_dis if yl_dis > yh_dis else yl_dis

        if (
            int(target_line_height * self.config.PipMultiplier)
            < self.strategy.MinDistancePip
        ):
            return

        pos_entry = (
            day_open + pos_dir * target_line_height * self.strategy.FibLevels.EntryLevel
        )
        pos_stop = (
            pos_entry - pos_dir * target_line_height * self.strategy.FibLevels.StopLevel
        )
        pos_target = (
            pos_entry
            + pos_dir * target_line_height * self.strategy.FibLevels.TargetLevel
        )
        result = getResolvedStrategyFromLevels(
            pos_entry,
            pos_stop,
            pos_target,
            self.config.PipMultiplier,
            day_start_dt + self.strategy.SearchWindow.Start,
            day_start_dt + self.strategy.SearchWindow.End,
            self.resolver,
            self.odf,
        )
        self.results.append(result)

        return dict(
            day_meta,
            **dict(
                {
                    f"y_morning_log": result,
                }
            ),
        )
