"""Data do calendário e pilar de conteúdo: o calendário e o pipeline leem a mesma coluna."""
from app.models.generation import PostSource
from app.models.source import Source


def test_patch_scheduled_at_null_limpa_a_data(client, post_criado):
    pid = post_criado["id"]
    r = client.patch(f"/posts/{pid}", json={"scheduled_at": "2030-11-02T14:00:00Z"})
    assert r.status_code == 200, r.text
    assert r.json()["scheduled_at"].startswith("2030-11-02T14:00")

    r = client.get("/posts/calendar", params={"month": "2030-11"})
    assert [p["id"] for p in r.json()] == [pid]

    r = client.patch(f"/posts/{pid}", json={"scheduled_at": None})
    assert r.status_code == 200, r.text
    assert r.json()["scheduled_at"] is None
    assert client.get(f"/posts/{pid}").json()["scheduled_at"] is None
    assert client.get("/posts/calendar", params={"month": "2030-11"}).json() == []


def test_patch_sem_scheduled_at_nao_mexe_na_data(client, post_criado):
    pid = post_criado["id"]
    client.patch(f"/posts/{pid}", json={"scheduled_at": "2026-11-02T14:00:00Z"})
    r = client.patch(f"/posts/{pid}", json={"hook": "Outro gancho"})
    assert r.json()["scheduled_at"].startswith("2026-11-02T14:00")


def test_pilar_ida_e_volta(client):
    r = client.post("/posts/", json={"hook": "Passo a passo", "status": "draft", "pillar": "workflow"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["pillar"] == "workflow"

    r = client.patch(f"/posts/{pid}", json={"pillar": "proof", "scheduled_at": "2030-11-04T14:00:00Z"})
    assert r.json()["pillar"] == "proof"
    assert client.get(f"/posts/{pid}").json()["pillar"] == "proof"
    assert [p["pillar"] for p in client.get("/posts/").json()] == ["proof"]
    assert client.get("/posts/calendar", params={"month": "2030-11"}).json()[0]["pillar"] == "proof"

    r = client.patch(f"/posts/{pid}", json={"pillar": ""})
    assert r.json()["pillar"] is None


def test_pilar_invalido_retorna_422(client, post_criado):
    r = client.patch(f"/posts/{post_criado['id']}", json={"pillar": "meme"})
    assert r.status_code == 422


def test_listagem_traz_source_ids_de_cada_post(client, db):
    a = client.post("/posts/", json={"hook": "A"}).json()["id"]
    b = client.post("/posts/", json={"hook": "B"}).json()["id"]
    s1 = Source(title="S1", source_type="note", content="um")
    s2 = Source(title="S2", source_type="note", content="dois")
    db.add_all([s1, s2])
    db.flush()
    db.add_all([PostSource(post_id=a, source_id=s1.id), PostSource(post_id=a, source_id=s2.id)])
    db.commit()

    por_id = {p["id"]: p["source_ids"] for p in client.get("/posts/").json()}
    assert por_id == {a: [s1.id, s2.id], b: []}


def test_por_data_agenda_e_tirar_data_desagenda(client):
    pid = client.post("/posts/", json={"hook": "Rascunho", "status": "draft"}).json()["id"]
    assert client.get("/posts/calendar", params={"month": "2030-01"}).json() == []

    r = client.patch(f"/posts/{pid}", json={"scheduled_at": "2030-01-10T14:00:00Z"})
    assert r.json()["status"] == "scheduled"
    assert [p["id"] for p in client.get("/posts/calendar", params={"month": "2030-01"}).json()] == [pid]

    r = client.patch(f"/posts/{pid}", json={"scheduled_at": None, "status": "scheduled"})
    assert r.json()["status"] == "revised"
    assert client.get("/posts/calendar", params={"month": "2030-01"}).json() == []


def test_tirar_data_de_post_preso_ou_com_falha_desagenda(client, db):
    from app.models.post import Post

    for status in ("publishing", "failed"):
        pid = client.post("/posts/", json={"hook": status, "scheduled_at": "2030-01-10T14:00:00Z"}).json()["id"]
        db.get(Post, pid).status = status
        db.commit()
        r = client.patch(f"/posts/{pid}", json={"scheduled_at": None})
        assert r.json()["status"] == "revised", status
        assert client.get("/posts/calendar", params={"month": "2030-01"}).json() == []


def test_nova_data_futura_reagenda_post_com_falha(client, db):
    from app.models.post import Post

    pid = client.post("/posts/", json={"hook": "Falhou", "scheduled_at": "2030-01-10T14:00:00Z"}).json()["id"]
    db.get(Post, pid).status = "failed"
    db.commit()
    r = client.patch(f"/posts/{pid}", json={"scheduled_at": "2030-01-11T14:00:00Z"})
    assert r.json()["status"] == "scheduled"


def test_criar_com_data_futura_ja_agenda(client):
    r = client.post("/posts/", json={"hook": "Novo", "status": "draft", "scheduled_at": "2030-01-11T14:00:00Z"})
    assert r.json()["status"] == "scheduled"


def test_data_no_passado_nao_agenda_sozinha(client):
    pid = client.post("/posts/", json={"hook": "Antigo", "status": "draft"}).json()["id"]
    r = client.patch(f"/posts/{pid}", json={"scheduled_at": "2020-01-10T14:00:00Z"})
    assert r.json()["status"] == "draft"


def test_mover_de_coluna_tira_do_calendario_e_mantem_a_data(client):
    pid = client.post("/posts/", json={"hook": "X", "scheduled_at": "2030-01-12T14:00:00Z"}).json()["id"]
    r = client.patch(f"/posts/{pid}", json={"status": "draft"})
    assert r.json()["status"] == "draft"
    assert r.json()["scheduled_at"].startswith("2030-01-12")
    assert client.get("/posts/calendar", params={"month": "2030-01"}).json() == []


def test_post_ja_no_linkedin_continua_publicado_depois_de_salvar(client, db):
    from app.models.post import Post

    pid = client.post("/posts/", json={"hook": "Saiu", "scheduled_at": "2030-01-10T14:00:00Z"}).json()["id"]
    post = db.get(Post, pid)
    post.status, post.linkedin_post_urn = "published", "urn:li:share:1"
    db.commit()
    r = client.patch(f"/posts/{pid}", json={"status": "scheduled", "hook": "Saiu editado"})
    assert r.json()["status"] == "published"


def test_lista_e_calendario_trazem_resumo_das_imagens(client, db):
    from app.models.post_asset import PostAsset

    pid = client.post("/posts/", json={"hook": "Com imagem", "scheduled_at": "2030-02-10T14:00:00Z"}).json()["id"]
    db.add_all([
        PostAsset(post_id=pid, kind="image", position=0, file_path="a.png", mime_type="image/png",
                  alt_text="Um funil com quatro etapas", public_url="https://x/a.png"),
        PostAsset(post_id=pid, kind="image", position=1, file_path="b.png", mime_type="image/png",
                  alt_text="", public_url=None),
    ])
    db.commit()

    esperado = {"image_count": 2, "images_without_alt": 1, "images_not_in_bucket": 1}
    item = next(p for p in client.get("/posts/").json() if p["id"] == pid)
    assert {k: item[k] for k in esperado} == esperado
    cal = client.get("/posts/calendar", params={"month": "2030-02"}).json()[0]
    assert {k: cal[k] for k in esperado} == esperado


def test_pilares_novos_pesquisa_e_site_sao_aceitos_e_os_antigos_continuam(client):
    for pilar in ("pesquisa", "site", "pov", "workflow", "company_method"):
        r = client.post("/posts/", json={"hook": f"P {pilar}", "status": "draft", "pillar": pilar})
        assert r.status_code == 201 and r.json()["pillar"] == pilar
