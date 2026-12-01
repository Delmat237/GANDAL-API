from tests.conftest import auth_header


def test_un_enseignant_ne_publie_pas_seul(client, seed_users):
    """Le « status » du corps de la requete est IGNORE pour un enseignant.

    Ce test demandait « status: published » avec un jeton d enseignant et
    attendait de le retrouver sur la liste publique. Or `publications/service.py`
    reserve « published » au super admin et impose « draft » a tout le monde
    d autre : sans cela, n importe quel enseignant publierait seul sur le site
    public, en posant un champ JSON. Le test figeait donc le comportement MOINS
    sur que celui du service ; c est la politique qui est epinglee ici.
    """
    teacher_h = auth_header(client, "teacher")
    r = client.post(
        "/api/v1/publications",
        headers=teacher_h,
        json={
            "nom": "Guide",
            "status": "published",
            "user_id": seed_users["teacher"].id,
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "draft"

    r = client.get("/api/v1/publications/public")
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_public_list_without_auth(client, seed_users):
    """La liste publique s ouvre sans jeton -- et montre ce que le super admin publie."""
    admin_h = auth_header(client, "admin")
    r = client.post(
        "/api/v1/publications",
        headers=admin_h,
        json={
            "nom": "Guide",
            "status": "published",
            "user_id": seed_users["admin"].id,
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "published"

    r = client.get("/api/v1/publications/public")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_student_cannot_create_publication(client, seed_users):
    headers = auth_header(client, "student")
    r = client.post(
        "/api/v1/publications",
        headers=headers,
        json={
            "nom": "Hack",
            "user_id": seed_users["student"].id,
        },
    )
    assert r.status_code == 403
