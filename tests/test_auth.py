"""
Tests for authentication endpoints:
  POST /api/auth/signup
  POST /api/auth/login
  POST /api/auth/logout
  GET  /api/auth/me
"""
import json
import uuid


def _email():
    """Generate a unique email per test to avoid DB conflicts."""
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


class TestSignup:
    def test_success(self, client):
        resp = client.post('/api/auth/signup', json={
            'name': 'Test User',
            'email': _email(),
            'password': 'securepassword123',
        })
        assert resp.status_code == 201 or resp.status_code == 200
        data = resp.get_json()
        assert 'token' in data
        assert 'user' in data
        assert data['user']['name'] == 'Test User'

    def test_missing_fields(self, client):
        resp = client.post('/api/auth/signup', json={'name': 'No Email'})
        assert resp.status_code == 400
        assert 'error' in resp.get_json()

    def test_short_password(self, client):
        resp = client.post('/api/auth/signup', json={
            'name': 'Short Pass',
            'email': _email(),
            'password': 'abc',
        })
        assert resp.status_code == 400

    def test_duplicate_email(self, client):
        email = _email()
        client.post('/api/auth/signup', json={
            'name': 'First', 'email': email, 'password': 'password123',
        })
        resp = client.post('/api/auth/signup', json={
            'name': 'Second', 'email': email, 'password': 'password456',
        })
        assert resp.status_code == 409


class TestLogin:
    def test_success(self, client):
        email = _email()
        client.post('/api/auth/signup', json={
            'name': 'Login User', 'email': email, 'password': 'loginpass123',
        })
        resp = client.post('/api/auth/login', json={
            'email': email, 'password': 'loginpass123',
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert 'token' in data

    def test_wrong_password(self, client):
        email = _email()
        client.post('/api/auth/signup', json={
            'name': 'User', 'email': email, 'password': 'correctpass123',
        })
        resp = client.post('/api/auth/login', json={
            'email': email, 'password': 'wrongpassword',
        })
        assert resp.status_code == 401

    def test_unknown_email(self, client):
        resp = client.post('/api/auth/login', json={
            'email': 'nobody@nowhere.invalid', 'password': 'whatever',
        })
        assert resp.status_code == 401

    def test_missing_fields(self, client):
        resp = client.post('/api/auth/login', json={'email': 'a@b.com'})
        assert resp.status_code == 400


class TestAuthMe:
    def _register_and_token(self, client):
        email = _email()
        r = client.post('/api/auth/signup', json={
            'name': 'Me User', 'email': email, 'password': 'mepassword123',
        })
        return r.get_json()['token']

    def test_me_authenticated(self, client):
        token = self._register_and_token(client)
        resp = client.get('/api/auth/me',
                          headers={'Authorization': f'Bearer {token}'})
        assert resp.status_code == 200
        data = resp.get_json()
        assert 'user' in data or 'email' in data or 'id' in data

    def test_me_unauthenticated(self, client):
        resp = client.get('/api/auth/me')
        assert resp.status_code == 401


class TestLogout:
    def test_logout_success(self, client):
        email = _email()
        r = client.post('/api/auth/signup', json={
            'name': 'Logout User', 'email': email, 'password': 'logoutpass123',
        })
        token = r.get_json()['token']
        resp = client.post('/api/auth/logout',
                           headers={'Authorization': f'Bearer {token}'})
        assert resp.status_code == 200

    def test_logout_without_token(self, client):
        resp = client.post('/api/auth/logout')
        assert resp.status_code == 401

    def test_logout_revokes_token(self, client):
        """Regression: logout must update the in-memory revocation set and reject the token."""
        import jwt as pyjwt
        from middleware import app as mw

        r = client.post('/api/auth/signup', json={
            'name': 'Revoke User', 'email': _email(), 'password': 'revokepass123',
        })
        token = r.get_json()['token']
        payload = pyjwt.decode(token, mw.JWT_SECRET, algorithms=['HS256'])
        headers = {'Authorization': f'Bearer {token}'}

        assert client.post('/api/auth/logout', headers=headers).status_code == 200
        assert (payload['jti'], payload['exp']) in mw._TOKEN_REVOCATION_SET
        assert client.get('/api/auth/me', headers=headers).status_code == 401


class TestSupabaseTokens:
    """The website signs in through Supabase (incl. Google); the API must accept those tokens."""
    SECRET = 'supabase-test-secret-supabase-test-secret'

    def _token(self, email, verified=True, secret=None, aud='authenticated'):
        import time
        import jwt as pyjwt
        return pyjwt.encode({
            'sub': uuid.uuid4().hex, 'email': email, 'aud': aud, 'role': 'authenticated',
            'iat': int(time.time()), 'exp': int(time.time()) + 3600,
            'user_metadata': {'email_verified': verified, 'name': 'Google User'},
        }, secret or self.SECRET, algorithm='HS256')

    def _me(self, client, token):
        return client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})

    def test_verified_token_accepted_and_user_created(self, client, monkeypatch):
        from middleware import app as mw
        monkeypatch.setattr(mw, 'SUPABASE_JWT_SECRET', self.SECRET)
        email = _email()
        resp = self._me(client, self._token(email))
        assert resp.status_code == 200
        assert resp.get_json()['user']['email'] == email

    def test_unverified_email_rejected(self, client, monkeypatch):
        from middleware import app as mw
        monkeypatch.setattr(mw, 'SUPABASE_JWT_SECRET', self.SECRET)
        assert self._me(client, self._token(_email(), verified=False)).status_code == 401

    def test_wrong_secret_or_audience_rejected(self, client, monkeypatch):
        from middleware import app as mw
        monkeypatch.setattr(mw, 'SUPABASE_JWT_SECRET', self.SECRET)
        assert self._me(client, self._token(_email(), secret='x' * 40)).status_code == 401
        assert self._me(client, self._token(_email(), aud='anon')).status_code == 401

    def test_disabled_when_not_configured(self, client, monkeypatch):
        from middleware import app as mw
        monkeypatch.setattr(mw, 'SUPABASE_JWT_SECRET', '')
        monkeypatch.setattr(mw, 'SUPABASE_URL', '')
        assert self._me(client, self._token(_email())).status_code == 401
