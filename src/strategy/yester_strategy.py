import os
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from utils.df_utils import *
from pipeline.pipeline_abc import *
from pipeline.pipeline_strategy_debugger import PipelineStrategyDebugger
from pipeline.pipeline_helper import PipelineHelper
from pipeline.pipeline_forex import PipeLineForexSessionsIndex

@dataclass
class YesterSweeperStrategyConfig:
    SearchWindow: StrategySearchWindow
    FibLevels: StrategyFibLevels


class YesterSweeperStrategy(PipelineStrategy):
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
        )

    @property
    def Name(self) -> str:
        return "Yester Sweeper"

    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        strategy: YesterSweeperStrategyConfig,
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

        pass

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

        full_meta = self.getStrategyMetadataForDayAndLine(
            day_start_dt,
            day_end_dt,
            day_meta,
            prev_day_meta,
            yl_value,
            "yl",
            1,  ## 1 = long
        )
        full_meta = self.getStrategyMetadataForDayAndLine(
            day_start_dt,
            day_end_dt,
            full_meta,
            prev_day_meta,
            yh_value,
            "yh",
            -1,  ## -1 = Short
        )

        if StrategyDebugMode.AfterProcess in self.debug_mode:
            self.debugger.debugPipelineDayProcessResult(
                day_start_dt, day_end_dt, full_meta, prev_day_meta, ["yl", "yh"]
            )

    def getStrategyMetadataForDayAndLine(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        day_meta: dict,
        prev_day_meta: dict | None,
        line_value: float,
        line_prefix: str,
        buy_sell_mul: float,
    ):
        if day_meta == None:
            return day_meta
        day_meta_keys = day_meta.keys()
        if (
            not "line_day_open_value" in day_meta_keys
            or not "line_midnight_open_value" in day_meta_keys
        ):
            return day_meta

        do_value = day_meta["line_day_open_value"]
        mo_value = day_meta["line_midnight_open_value"]

        beforeSearchWindowDf = self.odf[
            day_start_dt : day_start_dt + self.strategy.SearchWindow.Start
        ]
        beforeSearchWindowTouchesDf = self.helper.getSortedPriceTouches(
            line_value, beforeSearchWindowDf
        )
        if len(beforeSearchWindowTouchesDf.index) == 0:
            target_line = "line_day_open_value" if abs(do_value - line_value) > abs(mo_value - line_value) else "line_midnight_open_value"
            target_value = (
                line_value
                + (
                    abs(day_meta[target_line] - line_value)
                    * self.strategy.FibLevels.TargetLevel
                )
                * buy_sell_mul
            )
            entry_value = (
                line_value
                + (
                    abs(day_meta[target_line] - line_value)
                    * self.strategy.FibLevels.EntryLevel
                )
                * buy_sell_mul
            )
            stop_value = (
                line_value
                - (
                    abs(day_meta[target_line] - line_value)
                    * self.strategy.FibLevels.StopLevel
                )
                * buy_sell_mul
            )

            entry = StrategyEntry(
                entry_value,
                stop_value,
                target_value,
                StrategyEntryMode.Long if buy_sell_mul > 0 else StrategyEntryMode.Short,
                day_start_dt + self.strategy.SearchWindow.Start,
                day_start_dt + self.strategy.SearchWindow.End,
            )
            result = self.resolver.resolveEntry(self.odf, entry)
            self.results.append(result)

            return dict(
                day_meta,
                **dict(
                    {
                        f"{line_prefix}_log": result,
                    }
                ),
            )

        return day_meta
