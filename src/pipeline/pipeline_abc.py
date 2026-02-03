import pandas as pd

from datetime import timedelta, datetime
from enum import Flag, auto
from abc import ABC, abstractmethod
from dataclasses import dataclass

class PipeLineForexSessionsIndex(Flag):
    Day_Open = 0
    Sydney = 1
    Asia = 2
    Before_London = 3
    London = 4
    Before_NY = 5
    NY_AM = 6
    London_Close = 7
    NY_PM = 8
    Day_Close = 9

class StrategyResult(Flag):
    Stopped = auto()
    Target = auto()
    ExitOnTime = auto()
    ExitOnReverse = auto()
    RiskFree = auto()
    NoEntry = auto()

class StrategyEntryMode(Flag):
    Long = auto()
    Short = auto()

class StrategyDebugMode(Flag):
    Never = auto()
    DebugMessages = auto()
    BeforeProcess = auto()
    AfterProcess = auto()
    DebugNoStrategy = auto()
    Full = BeforeProcess | AfterProcess | DebugMessages | DebugNoStrategy

@dataclass
class StrategyEntry:
    EntryValue: float
    StopLossValue: float
    TargetProfitValue: float
    PositionRR: float
    TargetPips: int
    LossPips: int
    Mode: StrategyEntryMode
    From: pd.DatetimeTZDtype | None
    To: pd.DatetimeTZDtype | None
    

@dataclass
class ResolvedStrategyEntry:
    Entry: StrategyEntry
    Result: StrategyResult
    ExitPrice: float
    ResultRR: float
    EntryTimestamp: pd.DatetimeTZDtype | None
    ExitTimestamp: pd.DatetimeTZDtype | None
    EntrySession: PipeLineForexSessionsIndex | None
    ExitSession: PipeLineForexSessionsIndex | None

@dataclass
class StrategySearchWindow:
    Start: timedelta
    End: timedelta

@dataclass
class StrategyFibLevels:
    TargetLevel: float
    EntryLevel: float
    StopLevel: float

@dataclass
class SessionRange:
    """
    Session time range in a day,
    defined with time delta from pipeline start_token timestamp
    """
    OpenTimeDelta: timedelta
    CloseTimeDelta: timedelta

@dataclass
class Session:
    """
    Define a session with start and end time range,
    defined with delta time from pipeline start_token timestamp
    """
    Name: str
    Color: str
    Range: SessionRange


class PipelineStrategyResolver(ABC):
    @abstractmethod
    def resolveEntry(
        self,
        odf: pd.DataFrame,
        entry: StrategyEntry,
        day_start_dt: pd.DatetimeTZDtype,
    ) -> ResolvedStrategyEntry:
        pass

class PipelineStrategy(ABC):
    @property
    @abstractmethod
    def ResolvedEntries(self) -> list:
        pass

    @property
    @abstractmethod
    def ConfigString(self) -> str:
        pass

    @property
    @abstractmethod
    def Name(self) -> str:
        pass

class PipelineConfig(ABC):
    """
    Abstract config class for configuring pipeline.
    """
    @property
    @abstractmethod
    def ReportDayProfileAggregateTimeDelta(self) -> timedelta:
        pass

    @property
    @abstractmethod
    def AvailableSessions(self) -> dict[Flag, Session]:
        pass

    @property
    @abstractmethod
    def ReportSessionLineCrossings(self) -> tuple[tuple[timedelta, str, str]]:
        pass

    @property
    @abstractmethod
    def ReportSessionSweeps(self) -> tuple[tuple[Flag, str]]:
        pass

    @property
    @abstractmethod
    def ReportSessionProfiles(self) -> tuple[tuple[Flag, timedelta, str]]:
        pass

    @property
    @abstractmethod
    def PipMultiplier(self) -> float:
        pass
