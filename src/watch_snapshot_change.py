"""Bounded, same-day descriptive comparisons; never subtract cumulative flows."""
import pandas as pd

from src.analytical_eligibility import evaluate_observation_eligibility
from src.theme_observation_evidence import (
    build_theme_observation_evidence, build_theme_research_snapshot,
)


def _signature(frame, source_mode):
    # Bundled synthetic snapshots identify their provider through source=SAMPLE.
    if source_mode == 'SAMPLE' and 'provider' not in frame:
        if 'source' not in frame or not frame['source'].eq('SAMPLE').all():
            return None
        frame = frame.assign(provider='SAMPLE')
    columns = ['sector_type', 'sector_name', 'provider', 'source', 'data_mode', 'trade_date']
    if source_mode == 'REAL':
        columns += ['provider_contract_id', 'provider_contract_fingerprint',
                    'provider_contract_resolution_state']
    if any(c not in frame for c in columns):
        return None
    values = frame[columns]
    if values.isna().any().any() or values.astype(str).apply(lambda s: s.str.strip().eq('').any()).any():
        return None
    if not frame['data_mode'].eq(source_mode).all():
        return None
    if frame.duplicated(['sector_type', 'sector_name']).any():
        return None
    if source_mode == 'REAL' and not all(
        evaluate_observation_eligibility(r)['is_analytically_eligible']
        for r in frame.to_dict('records')
    ):
        return None
    return sorted(map(tuple, values.astype(str).to_numpy()))


def build_watch_snapshot_change(ticks_df, theme_name, taxonomy=None,
                                theme_mode='strict_representative', source_mode='REAL'):
    unavailable = {'available': False, 'reason': '没有同日且来源、成员可核验一致的更早快照。'}
    if source_mode not in {'REAL', 'SAMPLE'} or ticks_df.empty:
        return unavailable
    if not {'captured_at', 'captured_time', 'trade_date'}.issubset(ticks_df.columns):
        return unavailable
    # Parse individually so mixed offsets never produce an object-dtype .dt failure.
    try:
        parsed = [pd.Timestamp(value) for value in ticks_df['captured_at']]
        if any(pd.isna(value) or value.tzinfo is not None for value in parsed):
            return unavailable
        times = pd.Series(pd.to_datetime(parsed), index=ticks_df.index)
    except (ValueError, TypeError, OverflowError):
        return unavailable
    if times.isna().any():
        return unavailable
    if not times.dt.strftime('%Y-%m-%d').eq(ticks_df['trade_date']).all():
        return unavailable
    if not times.dt.strftime('%H:%M:%S').eq(ticks_df['captured_time']).all():
        return unavailable
    current_at = times.max()
    current = ticks_df.loc[times.eq(current_at)]
    signature = _signature(current, source_mode)
    if signature is None:
        return unavailable
    def observation(frame):
        evidence = build_theme_observation_evidence(
            frame, theme_name, taxonomy=taxonomy, theme_mode=theme_mode, source_mode=source_mode)
        return build_theme_research_snapshot(evidence)
    now = observation(current)
    if not now['research_snapshot_available']:
        return unavailable
    candidates = sorted(times[(times < current_at) & times.dt.date.eq(current_at.date())].unique(), reverse=True)[:32]
    for timestamp in candidates:
        previous = ticks_df.loc[times.eq(timestamp)]
        if _signature(previous, source_mode) != signature:
            continue
        before = observation(previous)
        if before['research_snapshot_available']:
            return {'available': True, 'previous_time': pd.Timestamp(timestamp).strftime('%H:%M:%S'),
                    'current_time': current_at.strftime('%H:%M:%S'),
                    'previous_state': before['observed_state'], 'current_state': now['observed_state']}
    return unavailable
