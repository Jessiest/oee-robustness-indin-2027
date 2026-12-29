"""Illustrative audit rules. These limits are not validated industrial standards."""
import numpy as np

COVERAGE_MIN = 0.90
COUNT_RATIO_MIN, COUNT_RATIO_MAX = 0.80, 1.25
OFF_STATE_MAX = 0.05
RANK_MIN_PP = 2.0
GAP_SECONDS = 3600


def coverage_flag(observed, expected):
    return 'unknown' if expected is None or expected <= 0 else ('flag' if observed/expected < COVERAGE_MIN else 'pass')


def count_flag(machining_seconds, positive_count, historical_p50):
    if positive_count <= 0 or historical_p50 is None or historical_p50 <= 0:
        return 'unknown'
    r = machining_seconds/positive_count/historical_p50
    return 'pass' if COUNT_RATIO_MIN <= r <= COUNT_RATIO_MAX else 'flag'


def state_flag(off_state_events, positive_count):
    return 'unknown' if positive_count <= 0 else ('flag' if off_state_events/positive_count > OFF_STATE_MAX else 'pass')


def gap_flag(max_original_interval):
    return 'unknown' if max_original_interval is None else ('flag' if max_original_interval>GAP_SECONDS else 'pass')


def metadata_flag(configured, documented):
    # A missing independent contract/dictionary/schedule cannot be verified from these logs alone.
    return 'unknown' if documented is None else ('pass' if configured == documented else 'flag')


def rank_flag(differences_pp):
    """Positive/negative margin invariant across baseline, week, gap and calendar variants."""
    x=np.asarray(differences_pp,dtype=float)
    if not len(x) or not np.isfinite(x).all(): return 'unknown'
    return 'pass' if (np.all(x>=RANK_MIN_PP) or np.all(x<=-RANK_MIN_PP)) else 'flag'
