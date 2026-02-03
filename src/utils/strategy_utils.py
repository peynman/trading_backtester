import pandas as pd

from pipeline.pipeline_abc import (
    StrategyEntryMode,
    StrategyEntry,
    PipelineStrategyResolver,
)


def getStrategyConstantsFromLevels(
    entry_price: float, stop_price: float, target_price: float, pips_mul: float
):
    pos_loss_pips = int(abs(entry_price - stop_price) * pips_mul)
    pos_target_pips = int(abs(entry_price - target_price) * pips_mul)
    pos_rr = abs(entry_price - target_price) / abs(entry_price - stop_price)
    return [
        pos_rr,
        pos_loss_pips,
        pos_target_pips,
        (
            StrategyEntryMode.Long
            if stop_price < target_price
            else StrategyEntryMode.Short
        ),
    ]


def getStrategyEntryFromLevels(
    entry_price: float,
    stop_price: float,
    target_price: float,
    pips_mul: float,
    s_from: pd.DatetimeTZDtype | None,
    s_to: pd.DatetimeTZDtype | None,
):

    [pos_rr, pos_loss_pips, pos_target_pips, pos_mode] = getStrategyConstantsFromLevels(
        entry_price, stop_price, target_price, pips_mul
    )
    return StrategyEntry(
        entry_price,
        stop_price,
        target_price,
        pos_rr,
        pos_target_pips,
        pos_loss_pips,
        pos_mode,
        s_from,
        s_to,
    )


def getResolvedStrategyFromLevels(
    day_start_dt: pd.DatetimeTZDtype,
    entry_price: float,
    stop_price: float,
    target_price: float,
    pips_mul: float,
    s_from: pd.DatetimeTZDtype | None,
    s_to: pd.DatetimeTZDtype | None,
    resolver: PipelineStrategyResolver,
    odf: pd.DataFrame,
):
    return resolver.resolveEntry(
        odf,
        getStrategyEntryFromLevels(
            entry_price, stop_price, target_price, pips_mul, s_from, s_to
        ),
        day_start_dt,
    )
