"""Régressions sur les anomalies du module Users relevées dans le rapport de test.

- Matricule dupliqué : doit renvoyer 409 explicite et non 500 (exception non gérée).
- Champ ``role`` d'un enseignant : doit être validé (422) au lieu d'accepter
  n'importe quelle chaîne.
"""

from tests.conftest import auth_header


def _student_payload(**overrides) -> dict:
    payload = {
        "username": "alice",
        "email": "alice@example.com",
        "password": "changeme123",
        "matricule": "MAT-NEW-001",
        "level": "L1",
        "departement": "Computer Science",
    }
    payload.update(overrides)
    return payload


def test_duplicate_matricule_returns_409_not_500(client, seed_users):
    admin_headers = auth_header(client, "admin")

    r = client.post(
        "/api/v1/users/students", headers=admin_headers, json=_student_payload()
    )
    assert r.status_code == 201

    # Même matricule, username/email différents → conflit métier explicite.
    r = client.post(
        "/api/v1/users/students",
        headers=admin_headers,
        json=_student_payload(username="bob", email="bob@example.com"),
    )
    assert r.status_code == 409
    assert "matricule" in r.json()["detail"].lower()


def test_invalid_teacher_role_is_rejected(client, seed_users):
    admin_headers = auth_header(client, "admin")

    r = client.post(
        "/api/v1/users/teachers",
        headers=admin_headers,
        json={
            "username": "prof",
            "email": "prof@example.com",
            "password": "changeme123",
            "role": "n'importe quoi",
        },
    )
    assert r.status_code == 422


def test_le_role_du_corps_est_ignore(client, seed_users):
    """« POST /users/teachers » cree TOUJOURS un simple « Teacher ».

    Ce test demandait « role: Admin » et attendait de le retrouver. Or le
    routeur impose « data.role = "Teacher" » : sans cela, le corps de la requete
    serait un chemin d elevation de privilege -- il suffirait d un champ JSON
    pour se faire « Admin », voire « SuperAdmin », dont il n existe qu un seul,
    cree au demarrage par « /auth/register-admin ».
    Le test figeait donc le comportement MOINS sur que celui du routeur. Le
    role reste une valeur VALIDE du schema (« Admin » n est pas un 422, et
    « test_invalid_teacher_role_is_rejected » couvre ce refus-la) : il est
    accepte a l entree, puis ramene a « Teacher ».
    """
    admin_headers = auth_header(client, "admin")

    r = client.post(
        "/api/v1/users/teachers",
        headers=admin_headers,
        json={
            "username": "prof2",
            "email": "prof2@example.com",
            "password": "changeme123",
            "role": "Admin",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "Teacher"
