# Trading System

A simple back-testing for forex and commodity market trading with multiple strategy implementations.
Works with candlestick data exported with MetaTrader5.

## Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Features](#features)
4. [Strategies](#strategies)
5. [Installation](#installation)
6. [Usage](#usage)
7. [Configuration](#configuration)
8. [Data Processing Pipeline](#data-processing-pipeline)
9. [Debugging and Visualization](#debugging-and-visualization)
10. [Export and Results](#export-and-results)
11. [License](#license)

## Overview

This trading system is designed to execute automated trading strategies for financial markets, specifically focusing on forex and commodity instruments. It supports multiple strategies with different approaches to market analysis and entry/exit point determination.

## Project Structure

```
src/
├── main_asia_height.py          # Asia height strategy execution
├── main_markov.py               # Markov chain strategy execution
├── main_morning.py              # Morning strategy execution
├── main_reverse.py              # Reverse strategy execution
├── main_yester.py               # Yesterday strategy execution
├── pipeline/                    # Data processing pipeline components
├── strategy/                    # Trading strategies implementation
├── resolvers/                   # Entry resolution logic
├── utils/                       # Utility functions
├── markov/                      # Markov labeling components
└── notes/                       # Documentation and notes
```

## Features

- Multiple trading strategies for different market conditions
- Backtesting capabilities with detailed logging
- Interactive visualization for performance analysis
- Configurable risk management parameters
- Support for multiple financial instruments
- Automated entry/exit point determination
- Performance metrics export and analysis

## Strategies

### Asia Height Strategy
- Implements height-based trading logic
- Uses Fibonacci levels for target and stop calculation
- Processes data during Asia session hours
- Supports both long and short positions

### Markov Strategy
- Uses Markov chain modeling for market prediction
- Analyzes transition probabilities between market states
- Implements probabilistic entry/exit rules

### Morning Strategy
- Focuses on early market movements 
- Uses Fibonacci levels for position sizing
- Implements specific entry/exit conditions for morning sessions

### Reverse Strategy
- Implements reverse trading logic
- Calculates positions based on previous day's performance
- Uses specific Fibonacci ratios for risk management

### Yesterday Strategy
- Analyzes patterns from previous trading sessions
- Uses data from previous days to inform current trades
- Implements time-based entry rules

## Installation

This system requires Python 3.8+ with the following dependencies:

```
pandas
numpy
matplotlib
seaborn
scikit-learn
plotly
```

Install dependencies:
```bash
pip install pandas numpy matplotlib seaborn scikit-learn plotly
```

## Usage

Execute a specific strategy by running the corresponding main file:
```bash
python src/main_asia_height.py
python src/main_markov.py
python src/main_morning.py
python src/main_reverse.py
python src/main_yester.py
```

Each script can be customized by modifying its configuration variables at the top of the file.

## Configuration

Configuration variables vary by strategy but generally include:
- `export_dir`: Directory to export results
- `timeframe`: Data granularity (e.g., "M1")
- `process_symbols`: Instruments to process
- `fib_target`, `fib_entry`, `fib_stop`: Fibonacci levels for trade calculation
- `min_pip_distance`: Minimum distance requirements for trades
- `account_balance`: Account size for risk calculation
- `account_risc`: Risk percentage per trade
- `debug_mode`: Debugging flags for detailed logging

## Data Processing Pipeline

The system uses a modular pipeline for data processing:
1. Data preparation and normalization
2. Session identification and filtering
3. Candle data analysis
4. Strategy execution
5. Result logging and visualization

## Debugging and Visualization

The system supports multiple debugging modes:
- `StrategyDebugMode.Never`: No debugging output
- `StrategyDebugMode.AfterProcess`: Detailed output after processing
- `StrategyDebugMode.DebugNoStrategy`: Debug information without strategy execution
- `StrategyDebugMode.DebugMessages`: General debug messages
- `StrategyDebugMode.BeforeProcess`: Debug output before processing

Debugging information is saved in the `figs` subdirectory of each strategy's output directory.

## Export and Results

Results are exported in CSV format with:
- Entry points and exit points
- Trade durations
- Profit/loss calculations
- Risk/reward ratios
- Performance metrics

## License

This project is licensed under the MIT License. See the LICENSE file for details.