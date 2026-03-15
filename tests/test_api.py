from fastapi.testclient import TestClient

def test_register_and_login(client: TestClient):
    r = client.post('/auth/register', json={'username': 'u1', 'password': 'p1'})
    assert r.status_code == 200
    data = r.json()
    assert 'access_token' in data
    token = data['access_token']

    r = client.post('/auth/login', json={'username': 'u1', 'password': 'p1'})
    assert r.status_code == 200
    assert r.json()['access_token']

    r = client.post('/auth/login', json={'username': 'u1', 'password': 'wrong'})
    assert r.status_code == 401

def test_register_duplicate_username(client: TestClient):
    client.post('/auth/register', json={'username': 'u1', 'password': 'p1'})
    r = client.post('/auth/register', json={'username': 'u1', 'password': 'p2'})
    assert r.status_code == 400

def test_shorten_creates_link(client: TestClient):
    r = client.post(
        '/links/shorten',
        json={'original_url': 'https://example.com'},
    )
    assert r.status_code == 200
    data = r.json()
    assert data['original_url'] == 'https://example.com'
    assert 'short_code' in data
    assert '/links/' in data['short_link']

def test_shorten_with_custom_alias(client: TestClient):
    r = client.post(
        '/links/shorten',
        json={'original_url': 'https://ya.ru', 'custom_alias': 'my'},
    )
    assert r.status_code == 200
    assert r.json()['short_code'] == 'my'

def test_shorten_alias_taken(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://a.com', 'custom_alias': 'x'})
    r = client.post('/links/shorten', json={'original_url': 'https://b.com', 'custom_alias': 'x'})
    assert r.status_code == 400

def test_redirect(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://target.com', 'custom_alias': 'r1'})
    r = client.get('/links/r1', follow_redirects=False)
    assert r.status_code == 302
    assert r.headers['location'] == 'https://target.com'

def test_redirect_not_found(client: TestClient):
    r = client.get('/links/nonexistent')
    assert r.status_code == 404

def test_stats(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://s.com', 'custom_alias': 's1'})
    r = client.get('/links/s1/stats')
    assert r.status_code == 200
    data = r.json()
    assert data['original_url'] == 'https://s.com'
    assert data['clicks'] == 0

    client.get('/links/s1', follow_redirects=False)
    r = client.get('/links/s1/stats')
    assert r.json()['clicks'] == 1

def test_stats_not_found(client: TestClient):
    r = client.get('/links/nonexistent/stats')
    assert r.status_code == 404

def test_search(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://q.com', 'custom_alias': 'q1'})
    client.post('/links/shorten', json={'original_url': 'https://q.com', 'custom_alias': 'q2'})
    r = client.get('/links/search', params={'original_url': 'https://q.com'})
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    codes = {x['short_code'] for x in items}
    assert codes == {'q1', 'q2'}

def test_delete_requires_auth(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://d.com', 'custom_alias': 'd1'})
    r = client.delete('/links/d1')
    assert r.status_code == 401

def test_delete_as_owner(client: TestClient):
    r = client.post('/auth/register', json={'username': 'owner', 'password': 'p'})
    token = r.json()['access_token']
    client.post(
        '/links/shorten',
        json={'original_url': 'https://del.com', 'custom_alias': 'del1'},
        headers={'Authorization': f'Bearer {token}'},
    )
    r = client.delete('/links/del1', headers={'Authorization': f'Bearer {token}'})
    assert r.status_code == 200
    assert client.get('/links/del1').status_code == 404

def test_put_requires_auth(client: TestClient):
    client.post('/links/shorten', json={'original_url': 'https://u.com', 'custom_alias': 'u1'})
    r = client.put('/links/u1', json={'original_url': 'https://new.com'})
    assert r.status_code == 401

def test_put_as_owner(client: TestClient):
    r = client.post('/auth/register', json={'username': 'pu', 'password': 'p'})
    token = r.json()['access_token']
    client.post(
        '/links/shorten',
        json={'original_url': 'https://old.com', 'custom_alias': 'pu1'},
        headers={'Authorization': f'Bearer {token}'},
    )
    r = client.put(
        '/links/pu1',
        json={'original_url': 'https://updated.com'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert r.status_code == 200
    assert client.get('/links/pu1/stats').json()['original_url'] == 'https://updated.com'

def test_put_and_delete_forbidden_for_non_owner(client: TestClient):
    r1 = client.post('/auth/register', json={'username': 'u1', 'password': 'p'})
    r2 = client.post('/auth/register', json={'username': 'u2', 'password': 'p'})
    token1 = r1.json()['access_token']
    token2 = r2.json()['access_token']
    client.post(
        '/links/shorten',
        json={'original_url': 'https://a.com', 'custom_alias': 'shared'},
        headers={'Authorization': f'Bearer {token1}'},
    )
    assert client.put('/links/shared', json={'original_url': 'https://b.com'}, headers={'Authorization': f'Bearer {token2}'}).status_code == 403
    assert client.delete('/links/shared', headers={'Authorization': f'Bearer {token2}'}).status_code == 403

def test_invalid_body_shorten(client: TestClient):
    r = client.post('/links/shorten', json={})
    assert r.status_code == 422

def test_invalid_body_register(client: TestClient):
    r = client.post('/auth/register', json={'username': 'x'})
    assert r.status_code == 422

def test_expired_link_redirect_404(client: TestClient):
    client.post(
        '/links/shorten',
        json={
            'original_url': 'https://exp.com',
            'custom_alias': 'exp1',
            'expires_at': '2000-01-01T00:00:00',
        },
    )
    r = client.get('/links/exp1')
    assert r.status_code == 404
    r = client.get('/links/exp1/stats')
    assert r.status_code == 404