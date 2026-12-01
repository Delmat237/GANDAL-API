"""Un etudiant sans enseignant superviseur ne peut rien demander.

POURQUOI CE FICHIER EXISTE. Le seed de « tests/conftest.py » ne posait PAS
« supervisor_id » sur l etudiant : douze tests echouaient donc sur cette regle
au lieu d eprouver ce qu ils visaient, et le seed decrivait un etudiant inscrit
nulle part -- cas qui n arrive pas pour qui passe par l inscription normale,
ou le superviseur est choisi dans le formulaire.

Le seed a ete corrige. Le refus, lui, doit rester couvert EXPLICITEMENT, et
non dependre d un oubli dans un seed partage : c est ce que fait ce fichier.
"""
from tests.conftest import auth_header


def test_create_vm_refuse_sans_superviseur(client, seed_users, db_session):
    student = seed_users["student"]
    # On retire le superviseur pose par le seed : c est l etat d un compte
    # qui n a pas ete rattache a un enseignant.
    student.supervisor_id = None
    db_session.commit()

    headers = auth_header(client, "student")
    r = client.post(
        "/api/v1/requetes/create-vm",
        headers=headers,
        json={
            "object": "VM sans superviseur",
            "teacher_id": seed_users["teacher"].id,
            "size_rom": 20,
            "size_ram": 2,
            "os": "Ubuntu 22.04",
        },
    )
    assert r.status_code == 403, r.text
    # Le message doit NOMMER la cause : sinon l etudiant croit a un defaut de
    # droit et redemande la meme chose, au lieu de demander un rattachement.
    assert "superviseur" in r.text.lower()


def test_create_vm_accepte_avec_superviseur(client, seed_users):
    """Le contre-exemple qui tient la regle : le meme appel passe quand le
    rattachement existe. Sans lui, un 403 pose pour une tout autre raison
    ferait passer le test precedent."""
    headers = auth_header(client, "student")
    r = client.post(
        "/api/v1/requetes/create-vm",
        headers=headers,
        json={
            "object": "VM avec superviseur",
            "teacher_id": seed_users["teacher"].id,
            "size_rom": 20,
            "size_ram": 2,
            "os": "Ubuntu 22.04",
        },
    )
    assert r.status_code == 201, r.text
