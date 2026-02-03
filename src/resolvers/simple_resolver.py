import pandas as pd

from pipeline.pipeline_abc import *
from pipeline.pipeline_helper import PipelineHelper

class SimpleEntryResolver(PipelineStrategyResolver):
    def __init__(self, helper: PipelineHelper,):
        super().__init__()
        self.helper = helper

    def resolveEntry(
        self,
        odf: pd.DataFrame,
        entry: StrategyEntry,
        day_start_dt: pd.DatetimeTZDtype,
    ) -> ResolvedStrategyEntry:
        entryDf = odf[entry.From : entry.To]
        result = StrategyResult.NoEntry
        enter_dt = None
        exit_dt = None
        stop_height = abs(entry.EntryValue - entry.StopLossValue)

        if stop_height == 0:
            print("WARNING - ZERO DETECTED")
            print(entry.EntryValue)
            print(entry.StopLossValue)
            print(entry)
            exit(1)

        position_r = entry.PositionRR
        result_r = None
        exit_value = None

        if not entryDf.empty:
            enter_df = entryDf[
                (entryDf["<LOW>"] < entry.EntryValue)
                & (entryDf["<HIGH>"] > entry.EntryValue)
            ]

            if len(enter_df) > 0:
                enter_dt = enter_df.iloc[0].name
                entryDf = entryDf[enter_dt : entry.To]

                stop_df = entryDf[
                    (entryDf["<LOW>"] < entry.StopLossValue)
                    & (entryDf["<HIGH>"] > entry.StopLossValue)
                ]
                target_df = entryDf[
                    (entryDf["<LOW>"] < entry.TargetProfitValue)
                    & (entryDf["<HIGH>"] > entry.TargetProfitValue)
                ]

                if stop_df.empty and target_df.empty:  ##
                    result = StrategyResult.ExitOnTime
                    exit_dt = entry.To
                    exit_value = entryDf.iloc[len(entryDf.index) - 1]["<OPEN>"]
                    exit_height = abs(entry.EntryValue - exit_value)
                    if entry.Mode == StrategyEntryMode.Long:
                        result_r_mul = -1 if exit_value < entry.EntryValue else 1
                    else:
                        result_r_mul = -1 if exit_value > entry.EntryValue else 1
                    result_r = result_r_mul * exit_height / stop_height
                elif stop_df.empty and not target_df.empty:
                    target_rec = target_df.iloc[0]
                    if (
                        target_rec.name
                        > enter_dt
                        # or (
                        #     entry.Mode == StrategyEntryMode.Short
                        #     and target_rec["<CLOSE>"] <= entry.TargetProfitValue
                        # )
                        # or (
                        #     entry.Mode == StrategyEntryMode.Long
                        #     and target_rec["<CLOSE>"] >= entry.TargetProfitValue
                        # )
                    ):
                        result = StrategyResult.Target
                        exit_dt = target_rec.name
                        result_r = position_r
                        exit_value = entry.TargetProfitValue
                    else:  # this target_rec is invalid
                        pass
                elif not stop_df.empty and target_df.empty:
                    result = StrategyResult.Stopped
                    exit_dt = stop_df.iloc[0].name
                    result_r = -1
                    exit_value = entry.StopLossValue
                else:
                    target_rec = target_df.iloc[0]
                    stop_rec = stop_df.iloc[0]
                    if stop_rec.name > target_rec.name:
                        result = StrategyResult.Target
                        exit_dt = target_rec.name
                        result_r = position_r
                        exit_value = entry.TargetProfitValue
                    else:
                        result = StrategyResult.Stopped
                        exit_dt = stop_rec.name
                        result_r = -1
                        exit_value = entry.StopLossValue

        enter_session = self.helper.getSessionNamesAtTimestamps(
            day_start_dt, [enter_dt, exit_dt]
        )

        return ResolvedStrategyEntry(
            entry,
            result,
            exit_value,
            result_r,
            enter_dt,
            exit_dt,
            enter_session[0],
            enter_session[1],
        )
