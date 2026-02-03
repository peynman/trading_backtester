# Data Preparation for Forex Backtesting Pipeline

## Overview

This document explains how raw MetaTrader5 data is prepared and processed for forex trading backtesting. The pipeline transforms raw OHLCV data into standardized formats that support session analysis, strategy execution, and reporting.

## Source Data Format

All source data comes directly from MetaTrader5 exports in the following format:
```
Time,Open,High,Low,Close,Volume
2023.01.01 00:00:00,1.12345,1.12356,1.12321,1.12345,12345
2023.01.01 00:01:00,1.12345,1.12360,1.12340,1.12355,23456
...
```

## Data Preparation Scripts

### Daily Data Preparation (`pipeline_prep_daily.py`)

**Purpose**: Process daily timeframe data for analysis

**Configuration**:
- Timeframe: D (Daily)
- Symbols processed: EURUSD, EURGBP, XAUUSD, GBPUSD, ERUCAD, EURJPY
- Output directory: `/data/sources/prep/`

**Process**:
1. Load raw CSV data from `/data/sources/raw/`
2. Parse timestamps in UTC timezone
3. Initialize `PipeLineForexConfig` with symbol configuration
4. Create `Pipeline` instance with time-aware data
5. Export standardized OHLC data with time metadata

### Intraday Data Preparation (`pipeline_prep_intraday.py`)

**Purpose**: Process minute timeframe data for detailed analysis

**Configuration**:
- Timeframe: M1 (Minute)
- Timezone: +03:00 
- Symbols processed: GBPUSD, EURGBP, USDJPY, XAUUSD, EURJPY, GBPJPY
- Output directory: `/data/sources/prep/`

**Process**:
1. Load raw CSV data from `/data/sources/raw/`
2. Apply timezone conversion (+03:00)
3. Initialize `PipeLineForexConfig` with symbol and timezone information
4. Create `PipelineHelper` for time-aware processing
5. Set up `Pipeline` with debugging disabled
6. Export standardized OHLC data with time metadata

## Pipeline Configuration

### `PipeLineForexConfig`

The configuration defines the forex market sessions in EST timezone (+2UTC):

1. **Day_Open** (00:00-01:00) - grey
2. **Sydney** (01:00-03:00) - skyblue  
3. **Asia** (03:00-07:00) - green
4. **Before_London** (07:00-09:00) - grey
5. **London** (09:00-12:00) - blue
6. **Before_NY** (12:00-14:00) - grey
7. **NY_AM** (14:00-17:00) - yellow
8. **London_Close** (17:00-19:00) - purple
9. **NY_PM** (19:00-23:00) - orange
10. **Day_Close** (23:00-24:00) - grey

### Pip Multipliers

Each symbol has a specific pip multiplier:
- **Standard pairs** (EURUSD, GBPUSD, EURGBP): 10,000
- **Exception pairs** (USDJPY, EURJPY, GBPJPY, XAUUSD): 100

## Processing Steps

### Step 1: Data Loading
Raw MT5 data is loaded using `load_unprepared_dataframe` or `load_unprepared_dataframe_daily` functions:
- Parses timestamp strings into datetime objects
- Converts timezone information for intraday data
- Validates data integrity and handles missing values

### Step 2: Pipeline Setup
Creates pipeline components:
- `PipeLineForexConfig` with symbol-specific settings
- `PipelineHelper` for time-aware operations
- `Pipeline` with configuration and data

### Step 3: Data Processing
The pipeline processes the data through:
- Time-aware session identification
- OHLC standardization
- Timezone-aware timestamps
- Session-based data aggregation

### Step 4: Data Export
Processed data is exported with:
- Standardized OHLC columns (Open, High, Low, Close)
- Timestamp with timezone information
- Session metadata for analysis
- Volume data preservation

## Timezone Handling

All pipeline processing respects timezone considerations:
- **Daily data**: UTC timezone processing with no conversion
- **Intraday data**: Explicit +03:00 timezone conversion to align with trading sessions
- Timestamps maintain timezone information for accurate session identification

## Output Format

Prepared data follows consistent formatting:
```
Time,Open,High,Low,Close,Volume,Session,TimeDelta
2023.01.01 00:00:00,1.12345,1.12356,1.12321,1.12345,12345,Day_Open,00:00:00
2023.01.01 00:01:00,1.12345,1.12360,1.12340,1.12355,23456,Sydney,00:01:00
...
```

## Usage

1. Run `pipeline_prep_daily.py` to prepare daily data
2. Run `pipeline_prep_intraday.py` to prepare intraday data  
3. Output files are ready for backtesting strategies
4. Processed data maintains temporal relationships for accurate analysis

## Dependencies

- pandas for data manipulation
- datetime for time handling
- Custom pipeline modules in `/src/pipeline/`
- Data utility functions in `/src/utils/`
