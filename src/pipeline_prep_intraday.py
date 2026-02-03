import os

from datetime import timedelta

from pipeline.pipeline_forex import PipeLineForexConfig
from pipeline.pipeline import Pipeline, PipelineHelper, StrategyDebugMode
from utils.df_utils import load_unprepared_dataframe
from utils.symbols import RawSymbolSourcesInfo

export_dir = "/data/sources/prep"
timeframe = "M1"
timezone = '+03:00'
unit_timedelta = timedelta(minutes=1)
process_symbols = ["GBPUSD", "EURGBP", "USDJPY", "XAUUSD", "EURJPY", "GBPJPY"]

for symbol, info in RawSymbolSourcesInfo.items():
    if not symbol in process_symbols:
        continue

    data_start_year = info[timeframe]
    odf = load_unprepared_dataframe(
        f"/data/sources/raw/{symbol}_{timeframe}_{data_start_year}.csv",
        timezone
    )
    print(odf)

    os.makedirs(export_dir, exist_ok=True)

    pipeline_config = PipeLineForexConfig(symbol)
    pipeline_helper = PipelineHelper(odf, pipeline_config)
    pipeline = Pipeline(
        symbol,
        unit_timedelta,
        odf,
        pipeline_config,
        pipeline_helper,
        0,
        StrategyDebugMode.Never
    )

    export_time_aware_source = os.path.join(
        export_dir, f"{symbol}_{timeframe}_{data_start_year}.csv"
    )
    pipeline.exportStandardOLHC(export_time_aware_source)
