import pandas as pd
import pytest

from src.watch_snapshot_change import build_watch_snapshot_change


def row(time, **changes):
    return dict(trade_date='2026-01-16', captured_at=f'2026-01-16 {time}',
                captured_time=time, sector_name='半导体', sector_type='行业资金流',
                main_net_inflow_billion=35, source='SAMPLE', data_mode='SAMPLE',
                provider='sample', **changes)


def test_previous_status_only():
    result = build_watch_snapshot_change(pd.DataFrame([row('10:00:00'), row('11:00:00')]),
                                         '半导体/芯片链', source_mode='SAMPLE')
    assert result['available']
    assert result['previous_time'] == '10:00:00'
    assert result['current_time'] == '11:00:00'
    assert result['current_state'] == '强流入'
    assert not any('delta' in key or 'value' in key for key in result)


@pytest.mark.parametrize('change', [dict(trade_date='2026-01-15'), dict(provider='other'),
    dict(sector_name='银行'), dict(source='other'), dict(captured_at='invalid')])
def test_incomparable_rejected(change):
    previous = {**row('10:00:00'), **change}
    assert not build_watch_snapshot_change(pd.DataFrame([previous, row('11:00:00')]),
                                           '半导体/芯片链', source_mode='SAMPLE')['available']


def test_real_unverified_and_single_point_rejected():
    frame = pd.DataFrame([row('10:00:00'), row('11:00:00')])
    assert not build_watch_snapshot_change(frame, '半导体/芯片链')['available']
    assert not build_watch_snapshot_change(frame.iloc[-1:], '半导体/芯片链', source_mode='SAMPLE')['available']


@pytest.mark.parametrize('stamp', ['2026-01-16 10:00:00+08:00', '2026-01-16T10:00:00Z',
                                  'bad', None, pd.Timestamp('2026-01-16', tz='UTC')])
def test_timezone_and_invalid_rejected(stamp):
    frame = pd.DataFrame([{**row('10:00:00'), 'captured_at': stamp}, row('11:00:00')])
    assert not build_watch_snapshot_change(frame, '半导体/芯片链', source_mode='SAMPLE')['available']


@pytest.mark.parametrize('column', ['captured_at', 'trade_date', 'sector_name', 'source'])
def test_missing_columns(column):
    frame = pd.DataFrame([row('10:00:00'), row('11:00:00')]).drop(columns=column)
    assert not build_watch_snapshot_change(frame, '半导体/芯片链', source_mode='SAMPLE')['available']


def test_duplicate_members_rejected():
    frame = pd.DataFrame([row('10:00:00'), row('11:00:00'), row('11:00:00')])
    assert not build_watch_snapshot_change(frame, '半导体/芯片链', source_mode='SAMPLE')['available']


def test_bundled_sample_comparison():
    from src.sample_data import load_sample_snapshot_by_date
    frame = load_sample_snapshot_by_date('2026-01-16')
    frame = frame[frame['sector_type'].eq('行业资金流')]
    assert build_watch_snapshot_change(frame, '半导体/芯片链', source_mode='SAMPLE')['available']


@pytest.mark.parametrize('fingerprint_valid', [True, False])
def test_real_contract_and_changed_state(fingerprint_valid):
    from src.provider_contracts import build_provider_contract_short_id
    from src.provider_registry import get_primary_provider_contract
    contract = get_primary_provider_contract()
    provenance = dict(data_mode='REAL', source='AKShare', provider='akshare',
                      provider_contract_id=build_provider_contract_short_id(contract),
                      provider_contract_resolution_state='explicit_verified',
                      provider_contract_fingerprint=contract.to_dict()['semantic_contract_id']
                      if fingerprint_valid else 'forged')
    frame = pd.DataFrame([{**row('10:00:00'), **provenance, 'main_net_inflow_billion': -35},
                          {**row('11:00:00'), **provenance}])
    result = build_watch_snapshot_change(frame, '半导体/芯片链')
    assert result['available'] == fingerprint_valid
    if fingerprint_valid:
        assert result['previous_state'] != result['current_state']
        assert result['current_state'] == '强流入'
