import os

from datetime import timedelta

from pipeline.pipeline_forex import PipeLineForexConfig
from pipeline.pipeline import Pipeline
from utils.df_utils import load_unprepared_dataframe_daily
from utils.symbols import RawSymbolSourcesInfo

export_dir = "/data/sources/prep"
timeframe = "D"
unit_timedelta = timedelta(days=1)
process_symbols = ["EURUSD", "EURGBP", "XAUUSD", "GBPUSD", "ERUCAD", "EURJPY"]

for symbol, info in RawSymbolSourcesInfo.items():
    if not symbol in process_symbols:
        continue

    data_start_year = info[timeframe]
    odf = load_unprepared_dataframe_daily(
        f"/data/sources/raw/{symbol}_{timeframe}_{data_start_year}.csv"
    )
    print(odf)

    os.makedirs(export_dir, exist_ok=True)

    config = PipeLineForexConfig()
    pipeline = Pipeline(
        symbol,
        unit_timedelta,
        odf,
        config,
        1
    )

    export_time_aware_source = os.path.join(
        export_dir, f"{symbol}_{timeframe}_{data_start_year}.csv"
    )
    pipeline.exportStandardOLHC(export_time_aware_source, None)
