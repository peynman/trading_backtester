import os
import pandas as pd

from datetime import datetime, timedelta

from pipeline.pipeline_forex import PipeLineForexConfig, PipeLineForexSessionsIndex
from pipeline.pipeline import Pipeline
from utils.df_utils import load_standard_dataframe
from utils.symbols import RawSymbolSourcesInfo
from resolvers.simple_resolver import SimpleEntryResolver
from strategy.yester_morning import *

export_dir = "/data/export/yester_morning"
hard_stop = "2024-01-30 00:00:00"
day_start = "{}-01-01 17:00:00"
day_end = "{}-01-02 17:00:00"
force_start_date = "2024"
timeframe = "M1"
unit_timedelta = timedelta(minutes=1)
next_day_timedelta = timedelta(hours=24)
results_dir = "reverse-jack-u"
figs_dir = "figs"
result_csv_filename = "result.csv"
debug_mode = (
    StrategyDebugMode.Never
    | StrategyDebugMode.AfterProcess
    # | StrategyDebugMode.DebugNoStrategy
    # | StrategyDebugMode.DebugMessages 
    # | StrategyDebugMode.BeforeProcess
)
min_valid_candles = 1000
process_symbols = ["XAUUSD"]
fib_target = -0.5
fib_entry = 1.1
fib_stop = -0.5
min_pip_distance = 10
account_balance = 10000
account_risc = 0.01

for symbol, info in RawSymbolSourcesInfo.items():
    if not symbol in process_symbols:
        continue

    data_start_year = info[timeframe]
    odf = load_standard_dataframe(
        f"/data/sources/prep/{symbol}_{timeframe}_{data_start_year}.csv"
    )
    if StrategyDebugMode.DebugMessages in debug_mode:
        print(odf)

    output_dir = os.path.join(export_dir, f"{symbol}_{timeframe}")
    debug_dir = os.path.join(output_dir, results_dir)
    figs_dir = os.path.join(debug_dir, figs_dir)
    results_full_path = os.path.join(debug_dir, result_csv_filename)
    os.makedirs(figs_dir, exist_ok=True)

    pipeline_config = PipeLineForexConfig(symbol)
    strategy_resolver = SimpleEntryResolver()
    strategy_debugger = PipelineStrategyDebugger(
        symbol, unit_timedelta, odf, pipeline_config, debug_mode, figs_dir
    )
    pipeline_helper = PipelineHelper(odf, pipeline_config)
    pipeline = Pipeline(
        symbol,
        unit_timedelta,
        odf,
        pipeline_config,
        pipeline_helper,
        min_valid_candles,
        debug_mode,
    )
    strategy_config = YesterMorningStrategyConfig(
        StrategySearchWindow(
            timedelta(hours=1),
            pipeline_config.AvailableSessions[
                PipeLineForexSessionsIndex.NY_PM
            ].Range.CloseTimeDelta,
        ),
        StrategyFibLevels(fib_target, fib_entry, fib_stop),
        min_pip_distance,
    )
    strategy = YesterMorningStrategy(
        symbol,
        unit_timedelta,
        odf,
        pipeline_config,
        strategy_config,
        strategy_resolver,
        debug_mode,
        strategy_debugger,
        pipeline_helper,
        debug_dir,
    )

    day_start_dt = pd.to_datetime(
        day_start.format(data_start_year if not force_start_date else force_start_date),
        utc=False,
    ).tz_localize("US/EASTERN")
    day_end_dt = pd.to_datetime(
        day_end.format(data_start_year if not force_start_date else force_start_date),
        utc=False,
    ).tz_localize("US/EASTERN")
    hard_stop_dt = pd.to_datetime(hard_stop, utc=False).tz_localize("US/EASTERN")

    pipeline.processRange(
        day_start_dt,
        day_end_dt,
        hard_stop_dt,
        next_day_timedelta,
        strategy.processStrategyForDay,
        strategy.beforeProcessForDay,
    )
    pipeline.exportStrategyEntryLogs(
        account_balance,
        account_risc,
        strategy,
        os.path.join(debug_dir, results_full_path),
    )
