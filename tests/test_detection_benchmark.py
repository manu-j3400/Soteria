"""
Regression benchmark for the evidence-based verdict (see tests/detection_samples.py).

Malicious code must be flagged with the line of the malicious flow; ordinary code
must not be called malicious, whatever the ML score says.
"""
from unittest.mock import patch

import numpy as np
import pytest

from tests.detection_samples import BENIGN, MALICIOUS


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
