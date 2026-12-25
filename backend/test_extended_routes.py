from fastapi.testclient import TestClient
import app.main as main_module
from app.main import app


def _profile(client):
    response = client.post('/api/profiles', json={
        'name': 'Extended Test', 'dob': '2007-06-08', 'birth_time': '16:08',
        'birth_time_exact': True, 'birthplace': 'Ambala, Haryana, India'
    })
    assert response.status_code == 201, response.text
    return response.json()['id']


def test_profile_tools_routes_use_saved_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module, 'DATABASE_PATH', tmp_path / 'astroagent-tools.db')
    with TestClient(app) as client:
        pid = _profile(client)
        numerology = client.get(f'/api/profiles/{pid}/numerology')
        tarot = client.post(f'/api/profiles/{pid}/tarot', json={'spread': 'three_card'})
        vargas = client.get(f'/api/profiles/{pid}/vargas')
        kp = client.get(f'/api/profiles/{pid}/kp')
    assert numerology.status_code == 200, numerology.text
    assert numerology.json()['birth_number'] == 8
    assert tarot.status_code == 200, tarot.text
    assert len(tarot.json()['cards']) == 3
    assert vargas.status_code == 200, vargas.text
    assert 'D9' in vargas.json()['charts']
    assert kp.status_code == 200, kp.text
    assert len(kp.json()['cusps']) == 12


def test_image_reading_is_disabled():
    with TestClient(app) as client:
        response = client.post('/api/readings/image', json={
            'reading_type': 'palm', 'image_base64': 'not valid base64' * 10,
            'mime_type': 'image/png', 'question': 'Read this palm'
        })
    assert response.status_code == 410
