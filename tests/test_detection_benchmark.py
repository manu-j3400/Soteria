"""
Regression benchmark for the evidence-based verdict (see tests/detection_samples.py).

Malicious code must be flagged with the line of the malicious flow; ordinary code
must not be called malicious, whatever the ML score says.
"""
from unittest.mock import patch

import numpy as np
import pytest

from tests.detection_samples import (BENIGN, BENIGN_PRECISION, BENIGN_TRICKY, BENIGN_V52, BENIGN_V53,
                                     MALICIOUS, MALICIOUS_EVASION, MALICIOUS_PRECISION, MALICIOUS_V52,
                                     MALICIOUS_V53, BENIGN_LIVE, MALICIOUS_LIVE)


def _scan(client, name, code, n):
    resp = client.post('/analyze', json={'code': code, 'filename': f'{name}.py'},
                       environ_overrides={'REMOTE_ADDR': f'10.77.{n}.1'})
    assert resp.status_code == 200
    return resp.get_json()


@pytest.mark.parametrize('name', sorted(MALICIOUS))
def test_malicious_samples_flagged(client, name):
    data = _scan(client, name, MALICIOUS[name], sorted(MALICIOUS).index(name))
    assert data['malicious'] is True
    assert data['risk_level'] == 'CRITICAL'
    assert data['metadata']['verdict_basis'] == 'dataflow'
    flows = [v for v in data['vulnerabilities'] if v.get('source') == 'dataflow']
    assert flows and all(v['line'] > 0 for v in flows)


@pytest.mark.parametrize('name', sorted(BENIGN))
def test_benign_samples_not_malicious(client, name):
    data = _scan(client, name, BENIGN[name], 100 + sorted(BENIGN).index(name))
    assert data['malicious'] is False
    assert data['risk_level'] != 'CRITICAL'


def test_ml_score_cannot_flip_verdict(client):
    """A near-certain ML score on benign code is reported, not obeyed."""
    from middleware import app as mw

    class _Confident:
        def predict_proba(self, X):
            return np.array([[0.001, 0.999]])

    with patch.object(mw, 'model', _Confident()), \
         patch.object(mw, 'load_model_if_updated', lambda: None):
        # unique suffix: /analyze caches results by code
        data = _scan(client, 'git_tool', BENIGN['git_tool'] + '\n# ml-override-check\n', 200)
    assert data['malicious'] is False
    assert data['metadata']['ml_probability'] == pytest.approx(0.999)


@pytest.mark.parametrize('name', sorted(MALICIOUS_EVASION))
def test_evasion_samples_flagged(client, name):
    """Shapes the v4 rules missed in the Datadog corpus: hidden payloads, escaped eval
    chains, request-catcher beacons, import-time fingerprinting, assembled commands."""
    data = _scan(client, name, MALICIOUS_EVASION[name], 300 + sorted(MALICIOUS_EVASION).index(name))
    assert data['malicious'] is True, data['reason']
    assert data['risk_level'] == 'CRITICAL'


@pytest.mark.parametrize('name', sorted(BENIGN_TRICKY))
def test_tricky_benign_not_malicious(client, name):
    """Benign shapes that triggered early versions of those rules on the PyPI week."""
    data = _scan(client, name, BENIGN_TRICKY[name], 400 + sorted(BENIGN_TRICKY).index(name))
    assert data['malicious'] is False, data['reason']


@pytest.mark.parametrize('name', sorted(BENIGN_PRECISION))
def test_precision_benign_not_malicious(client, name):
    """PyPI-week false positives of the v4 command / exfil rules (RESULTS.md v5.1)."""
    data = _scan(client, name, BENIGN_PRECISION[name], 500 + sorted(BENIGN_PRECISION).index(name))
    assert data['malicious'] is False, data['reason']


@pytest.mark.parametrize('name', sorted(MALICIOUS_PRECISION))
def test_precision_malicious_still_flagged(client, name):
    """Malware close to those benign shapes must stay flagged."""
    data = _scan(client, name, MALICIOUS_PRECISION[name], 600 + sorted(MALICIOUS_PRECISION).index(name))
    assert data['malicious'] is True, data['reason']


@pytest.mark.parametrize('name', sorted(MALICIOUS_V52))
def test_v52_malicious_flagged(client, name):
    """Aliased imports, raw sockets, cookie stealers, encrypted payloads (RESULTS.md v5.2)."""
    data = _scan(client, name, MALICIOUS_V52[name], 700 + sorted(MALICIOUS_V52).index(name))
    assert data['malicious'] is True, data['reason']


@pytest.mark.parametrize('name', sorted(BENIGN_V52))
def test_v52_benign_not_malicious(client, name):
    data = _scan(client, name, BENIGN_V52[name], 800 + sorted(BENIGN_V52).index(name))
    assert data['malicious'] is False, data['reason']


@pytest.mark.parametrize('name', sorted(MALICIOUS_V53))
def test_v53_malicious_flagged(client, name):
    """Wallet zip-and-upload, marshal chains, obfuscator output, multi-line commands (RESULTS.md v5.3)."""
    data = _scan(client, name, MALICIOUS_V53[name], 900 + sorted(MALICIOUS_V53).index(name))
    assert data['malicious'] is True, data['reason']


@pytest.mark.parametrize('name', sorted(BENIGN_V53))
def test_v53_benign_not_malicious(client, name):
    data = _scan(client, name, BENIGN_V53[name], 950 + sorted(BENIGN_V53).index(name))
    assert data['malicious'] is False, data['reason']


@pytest.mark.parametrize('name', sorted(MALICIOUS_LIVE))
def test_live_malicious_flagged(client, name):
    """Real shapes kept flagged after the held-out live precision fixes."""
    data = _scan(client, name, MALICIOUS_LIVE[name], 1000 + sorted(MALICIOUS_LIVE).index(name))
    assert data['malicious'] is True, data['reason']


@pytest.mark.parametrize('name', sorted(BENIGN_LIVE))
def test_live_benign_not_malicious(client, name):
    """False positives found on the held-out live PyPI run."""
    data = _scan(client, name, BENIGN_LIVE[name], 1050 + sorted(BENIGN_LIVE).index(name))
    assert data['malicious'] is False, data['reason']
