from datetime import timedelta
from enum import Flag, auto
from abc import ABC, abstractmethod
from pipeline.pipeline_abc import PipelineConfig, Session, SessionRange, PipeLineForexSessionsIndex

"""
Forex Sessions [EST) [+2UTC):
[17:00 -> 18:00) [23:00 -> 00:00) Day_Open
[18:00 -> 20:00) [00:00 -> 02:00) Sydney
[20:00 -> 00:00) [02:00 -> 06:00) Asia
[00:00 -> 02:00) [06:00 -> 08:00) Before_London
[02:00 -> 05:00) [08:00 -> 11:00) London
[05:00 -> 07:00) [11:00 -> 13:00) Before_NY
[07:00 -> 10:00) [13:00 -> 16:00) NY_AM
[10:00 -> 12:00) [16:00 -> 18:00) London_Close
[12:00 -> 16:00) [18:00 -> 22:00) NY_PM
[16:00 -> 17:00) [22:00 -> 23:00) Day_Close
"""

class PipeLineForexConfig(PipelineConfig):
    def __init__(self, symbol):
        super().__init__()
        self.symbol = symbol
        symbolDefaultPipMultiplier = 10000
        symbolPipDictionary = {
            "EURUSD": 10000,
            "USDJPY": 100,
            "EURJPY": 100,
            "GBPUSD": 10000,
            "GBPJPY": 100,
            "EURGBP": 10000,
            "XAUUSD": 100,
        }
        if self.symbol in symbolPipDictionary.keys():
            self.symbolPipMultiplier = symbolPipDictionary[self.symbol]
        else:
            self.symbolPipMultiplier = symbolDefaultPipMultiplier

    @property
    def AvailableSessions(self):
        return {
            PipeLineForexSessionsIndex.Day_Open: Session(
                "Day_Open", "grey", SessionRange(timedelta(hours=0), timedelta(hours=1))
            ),
            PipeLineForexSessionsIndex.Sydney: Session(
                "Sydney",
                "skyblue",
                SessionRange(timedelta(hours=1), timedelta(hours=3)),
            ),
            PipeLineForexSessionsIndex.Asia: Session(
                "Asia", "green", SessionRange(timedelta(hours=3), timedelta(hours=7))
            ),
            PipeLineForexSessionsIndex.Before_London: Session(
                "Before_London",
                "grey",
                SessionRange(timedelta(hours=7), timedelta(hours=9)),
            ),
            PipeLineForexSessionsIndex.London: Session(
                "London", "blue", SessionRange(timedelta(hours=9), timedelta(hours=12))
            ),
            PipeLineForexSessionsIndex.Before_NY: Session(
                "Before_NY",
                "grey",
                SessionRange(timedelta(hours=12), timedelta(hours=14)),
            ),
            PipeLineForexSessionsIndex.NY_AM: Session(
                "NY_AM",
                "yellow",
                SessionRange(timedelta(hours=14), timedelta(hours=17)),
            ),
            PipeLineForexSessionsIndex.London_Close: Session(
                "London_Close",
                "purple",
                SessionRange(timedelta(hours=17), timedelta(hours=19)),
            ),
            PipeLineForexSessionsIndex.NY_PM: Session(
                "NY_PM",
                "orange",
                SessionRange(timedelta(hours=19), timedelta(hours=23)),
            ),
            PipeLineForexSessionsIndex.Day_Close: Session(
                "Day_Close",
                "grey",
                SessionRange(timedelta(hours=23), timedelta(hours=24)),
            ),
        }

    @property
    def ReportSessionLineCrossings(self):
        return (
            (timedelta(hours=1), "day_open", "DO"),
            (timedelta(hours=7), "midnight_open", "MO"),
            (timedelta(hours=14), "ny_open", "NYO"),
        )

    @property
    def ReportSessionSweeps(self):
        return (
            (PipeLineForexSessionsIndex.Asia, "asia"),
            (PipeLineForexSessionsIndex.London, "london"),
            (PipeLineForexSessionsIndex.NY_AM, "ny_am"),
        )

    @property
    def ReportSessionProfiles(self):
        return (
            (PipeLineForexSessionsIndex.Sydney, timedelta(hours=1), "sydney"),
            (PipeLineForexSessionsIndex.Asia, timedelta(hours=2), "asia"),
            (PipeLineForexSessionsIndex.London, timedelta(hours=1), "london"),
            (PipeLineForexSessionsIndex.NY_AM, timedelta(hours=1), "ny_am"),
            (PipeLineForexSessionsIndex.NY_PM, timedelta(hours=1), "ny_pm"),
        )

    @property
    def ReportDayProfileAggregateTimeDelta(self) -> timedelta:
        return timedelta(hours=12)

    @property
    def PipMultiplier(self) -> float:
        return self.symbolPipMultiplier