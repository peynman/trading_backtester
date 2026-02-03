import sys
import pandas as pd

from datetime import timedelta
from enum import Flag
from pipeline.pipeline_abc import *

class PipelineHelper:
    def __init__(self, odf: pd.DataFrame, config: PipelineConfig):
        self.config = config
        self.odf = odf

    def getSessionDF(self, session: Flag, day_start_dt: pd.DatetimeTZDtype):
        sessionTimeRange = self.config.AvailableSessions.get(session).Range
        return self.odf[
            day_start_dt
            + sessionTimeRange.OpenTimeDelta : day_start_dt
            + sessionTimeRange.CloseTimeDelta
        ]

    def getAfterSessionDF(
        self,
        session: Flag,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
    ):
        sessionTimeRange = self.config.AvailableSessions.get(session).Range
        return self.odf[day_start_dt + sessionTimeRange.OpenTimeDelta : day_end_dt]

    def getSessionNamesAtTimestamps(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        timestamps: tuple[pd.DatetimeTZDtype],
        default=None,
    ):
        session_meta_pairs = [
            [
                day_start_dt + session.Range.OpenTimeDelta,
                day_start_dt + session.Range.CloseTimeDelta,
                session.Name,
            ]
            for session in self.config.AvailableSessions.values()
        ]
        timestamp_session_names = [default for i in range(len(timestamps))]
        for tIndex, timestamp in enumerate(timestamps):
            for i in range(len(session_meta_pairs)):
                if (
                    timestamp
                    and timestamp != -1
                    and timestamp >= session_meta_pairs[i][0]
                    and timestamp < session_meta_pairs[i][1]
                ):
                    timestamp_session_names[tIndex] = session_meta_pairs[i][2]
        return timestamp_session_names

    def getSweepingSessionIndexesForPriceList(
        self, search_df: pd.DataFrame, prices: tuple[float]
    ):
        indexes = [-1 for p in prices]
        for index, price in enumerate(prices):
            sweep_indexes = search_df.index[
                (search_df["<LOW>"] < price) & (search_df["<HIGH>"] > price)
            ].tolist()
            if len(sweep_indexes) > 0:
                indexes[index] = sweep_indexes[0]
        return indexes

    def getSessionSweepers(
        self,
        session: Flag,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
    ):
        sessionDf = self.getSessionDF(session, day_start_dt)

#        if len(sessionDf.index) > 0:
        session_high = sessionDf["<HIGH>"].max()
        session_high_index = sessionDf["<HIGH>"].idxmax()
        session_low = sessionDf["<LOW>"].min()
        session_low_index = sessionDf["<LOW>"].idxmin()
        afterSessionDf = self.getAfterSessionDF(session, day_start_dt, day_end_dt)
        session_sweeps = self.getSweepingSessionIndexesForPriceList(
            afterSessionDf, [session_low, session_high]
        )
        session_sweep_names = self.getSessionNamesAtTimestamps(
            day_start_dt, session_sweeps, "Never"
        )
        return {
            "low": session_sweep_names[0],
            "high": session_sweep_names[1],
            "low_value": session_low,
            "high_value": session_high,
            "low_index": session_low_index,
            "high_index": session_high_index,
        }

    def getSessionCandle(self, session: Flag, day_start_dt: pd.DatetimeTZDtype):
        df = (
            self.getSessionDF(session, day_start_dt)
            .resample(timedelta(hours=24))
            .agg(
                {
                    "<OPEN>": "first",
                    "<HIGH>": "max",
                    "<LOW>": "min",
                    "<CLOSE>": "last",
                }
            )
            .dropna()
        )
        return df.values[0]

    def getSortedPriceCrossings(self, price: float, search_df: pd.DataFrame):
        do_bearish_cross_indexes = search_df[
            (search_df["<OPEN>"] < price) & (search_df["<CLOSE>"] > price)
        ]
        do_bullish_cross_indexes = search_df[
            (search_df["<OPEN>"] > price) & (search_df["<CLOSE>"] < price)
        ]
        return pd.concat(
            [do_bearish_cross_indexes, do_bullish_cross_indexes], sort=False
        ).sort_index()

    def getSortedPriceTouches(self, price: float, search_df: pd.DataFrame):
        return search_df[
            (search_df["<LOW>"] < price) & (search_df["<HIGH>"] > price)
        ]

    def getSessionLineCrossingsAtTimeDelta(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        timedelta: timedelta,
        unit_delta_time: timedelta,
        day_end_dt: pd.DatetimeTZDtype,
    ):
        timedeltaDf = self.odf[
            day_start_dt + timedelta : day_end_dt
        ]
        if not timedeltaDf.empty:
            firstCandleInDf = timedeltaDf.iloc[0]
            timedeltaOpenPrice = firstCandleInDf["<OPEN>"]
            afterTimeDf = self.odf[firstCandleInDf.name + unit_delta_time : day_end_dt]
            return {
                "crossed": self.getSessionNamesAtTimestamps(
                    day_start_dt,
                    self.getSortedPriceCrossings(timedeltaOpenPrice, afterTimeDf).index,
                ),
                "touches":  self.getSessionNamesAtTimestamps(
                    day_start_dt,
                    self.getSortedPriceTouches(timedeltaOpenPrice, afterTimeDf).index,
                ),
                "value": timedeltaOpenPrice,
                "index": firstCandleInDf.name,
            }

    def getSessionProfile(
        self, session: Flag, day_start_dt: pd.DatetimeTZDtype, agg_time_delta: timedelta
    ):
        df = (
            self.getSessionDF(session, day_start_dt)
            .resample(agg_time_delta)
            .agg(
                {
                    "<OPEN>": "first",
                    "<HIGH>": "max",
                    "<LOW>": "min",
                    "<CLOSE>": "last",
                }
            )
            .dropna()
        )
        if len(df.index) > 1:
            close0 = df.iloc[0]["<CLOSE>"]
            open0 = df.iloc[0]["<OPEN>"]
            close1 = df.iloc[1]["<CLOSE>"]
            open1 = df.iloc[1]["<OPEN>"]
            c0 = "bearish" if close0 < open0 else "bullish"
            c1 = "bearish" if close1 < open1 else "bullish"
            overall = "bearish" if close1 < open0 else "bullish"

            return {
                "first": c0,
                "second": c1,
                "trend": f"{c0}:{c1}",
                "overall": overall,
            }

    def getTimeRangeProfile(
        self,
        day_start_dt: pd.DatetimeTZDtype,
        day_end_dt: pd.DatetimeTZDtype,
        agg_time_delta: timedelta,
    ):
        df = self.odf[day_start_dt:day_end_dt]
        range_high_index = df["<HIGH>"].idxmax()
        range_low_index = df["<LOW>"].idxmin()
        range_high = df["<HIGH>"].max()
        range_low = df["<LOW>"].min()

        range_session_names = self.getSessionNamesAtTimestamps(
            day_start_dt, [range_high_index, range_low_index], "None"
        )

        df = (
            df.resample(agg_time_delta)
            .agg(
                {
                    "<OPEN>": "first",
                    "<HIGH>": "max",
                    "<LOW>": "min",
                    "<CLOSE>": "last",
                }
            )
            .dropna()
        )
        
        if len(df.index) > 1:
            close0 = df.iloc[0]["<CLOSE>"]
            open0 = df.iloc[0]["<OPEN>"]
            close1 = df.iloc[1]["<CLOSE>"]
            open1 = df.iloc[1]["<OPEN>"]
            c0 = "bearish" if close0 < open0 else "bullish"
            c1 = "bearish" if close1 < open1 else "bullish"
            overall = "bearish" if close1 < open0 else "bullish"

            return {
                "first": c0,
                "second": c1,
                "trend": f"{c0}:{c1}",
                "overall": overall,
                "high_session": range_session_names[0],
                "low_session": range_session_names[1],
                "high_dt": range_high_index,
                "low_dt": range_low_index,
                "high_value": range_high,
                "low_value": range_low,
                "candles": len(df.index)
            }
