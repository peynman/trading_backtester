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
class AsiaHeightStrategyConfig:
    SearchWindow: StrategySearchWindow
    FibLevels: StrategyFibLevels
    MinDistancePip: int
    PositionsMode: StrategyEntryMode


class AsiaHeightStrategy(PipelineStrategy):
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
        return "Asia Height"

    def __init__(
        self,
        symbol_name: str,
        time_unit: timedelta,
        odf: pd.DataFrame,
        config: PipelineConfig,
        strategy: AsiaHeightStrategyConfig,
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
        self.bins = []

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
                ["ah_low", "ah_high"],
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

        asiaDf = self.helper.getSessionDF(PipeLineForexSessionsIndex.Asia, day_start_dt)
        asiaH = asiaDf['<HIGH>'].max()
        asiaL = asiaDf['<LOW>'].min()

        yh = abs(yl_value - yh_value) * self.config.PipMultiplier
        ah = abs(asiaH - asiaL) * self.config.PipMultiplier

        asiaSweepers = self.helper.getSessionSweepers(PipeLineForexSessionsIndex.Asia, day_start_dt, day_end_dt)
        asiaLowS = asiaSweepers["low"]
        asiaHighS = asiaSweepers["high"]

        self.bins.append({
            "height": yh / ah,
            "low_sweep": asiaLowS,
            "high_sweep": asiaHighS,
            "day_name": asiaDf.iloc[0].name.day_name(),
        })

        if len(entries.keys()) > 0:
            return dict(day_meta, **entries)

        return day_meta
    
    def exportAsiaHeightBins(self, debug_dir):
        df = pd.DataFrame(self.bins)
        fig = px.bar(
            df,
            y="height",
        )
        fig.write_image(os.path.join(debug_dir, "bars_height.png"))

        fig = px.histogram(
            df,
            x="low_sweep",
        )
        fig.write_image(os.path.join(debug_dir, "low_sweep.png"))
        fig = px.histogram(
            df,
            x="high_sweep",
        )
        fig.write_image(os.path.join(debug_dir, "high_sweep.png"))

        lh = df[df['high_sweep'] == 'London']
        ll = df[df['low_sweep'] == 'London']
        
        fig = px.bar(
            lh,
            y="height",
        )
        fig.write_image(os.path.join(debug_dir, "london_high_sweep.png"))
        fig = px.bar(
            ll,
            y="height",
        )
        fig.write_image(os.path.join(debug_dir, "london_low_sweep.png"))

        fig = px.bar(
            df,
            y="height",
            x="day_name",
            barmode="group",
        )
        fig.write_image(os.path.join(debug_dir, "day_name.png"))

        df.to_csv(os.path.join(debug_dir, "data.csv"))
