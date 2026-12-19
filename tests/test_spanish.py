"""One setting, `language: es`, puts what people read in Mexican Spanish. Stored values stay English."""

import string
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from fleetwatch.agents.readiness.rules import NOT_READY, NOTES, READY, check
from fleetwatch.agents.scanner.rules import scan
from fleetwatch.i18n import _VOCAB, LANGUAGES, MESSAGES, PRIORITY, VERDICT, VERDICT_NOW, say, t
from fleetwatch.model import Channel, Device, Event, Finding, Fleet, Priority, Readiness
from fleetwatch.notify.digest import render_digest, render_readiness
from fleetwatch.policy import VERTICALS, Policy, load_policy
from tests.conftest import NOW

ES = Policy(language="es")


def fields(template: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def test_every_message_says_the_same_things_in_both_languages():
    for key, by_lang in MESSAGES.items():
        assert set(by_lang) == set(LANGUAGES), key
        assert fields(by_lang["en"]) == fields(by_lang["es"]), f"{key}: the placeholders differ"
        assert by_lang["es"] != by_lang["en"], f"{key}: not translated"


def test_every_vertical_has_its_spanish_words():
    assert set(_VOCAB["es"]) == set(_VOCAB["en"]) == set(VERTICALS)
    for vertical, words in _VOCAB["es"].items():
        assert set(words) == set(_VOCAB["en"][vertical])


def test_english_words_match_the_policy_verticals():
    for vertical, (one, many) in VERTICALS.items():
        assert _VOCAB["en"][vertical]["event"] == one
        assert _VOCAB["en"][vertical]["Events"] == many.capitalize()


def test_priorities_and_verdicts_are_translated_but_the_stored_values_are_not():
    assert Priority.FIX_FIRST.value == "Fix first"
    assert [p.label("es") for p in Priority] == ["Arreglar primero", "Arreglar pronto", "Cuando convenga"]
    assert [p.label("en") for p in Priority] == [p.value for p in Priority]
    assert set(PRIORITY["es"]) == set(PRIORITY["en"]) and set(VERDICT["es"]) == set(VERDICT_NOW["es"])


def test_language_loads_from_policy_yaml(tmp_path):
    p = tmp_path / "policy.yaml"
    assert load_policy(p).language == "en"
    p.write_text("language: es\n")
    assert load_policy(p).language == "es"
    p.write_text("language: fr\n")
    with pytest.raises(ValueError, match="language must be one of en, es"):
        load_policy(p)


def test_a_fleet_scans_to_the_same_findings_in_either_language(fleet, policy):
    en, es = scan(fleet, policy), scan(fleet, replace(policy, language="es"))
    assert [(f.key, f.priority, f.device_id, f.fyi) for f in en] == [
        (f.key, f.priority, f.device_id, f.fyi) for f in es
    ]
    assert len(en) > 5, "the sample fleet has problems to translate"
    for f in es:
        assert f.what and "is offline" not in f.what and "FYI" not in f.what
        assert not f.impact.startswith(("Edge can't", "Streams may", "Works fine"))


def test_the_spanish_digest_has_no_english_labels(fleet, policy):
    es = replace(policy, language="es")
    text = render_digest(scan(fleet, es), [], [], lang="es")
    assert text and "*Requiere atención*" in text and "*Arreglar primero*" in text
    for english in ("Needs attention", "Fix first", "Fix soon", "When convenient", "is offline", "FYI"):
        assert english not in text, english


def test_the_other_digest_headings_in_spanish():
    done = Finding(
        key="d:offline", priority=Priority.FIX_FIRST, device_id="d", device_name="Sala 1", what="Sala 1 volvió"
    )
    text = render_digest([], [done], [done], lang="es")
    assert "*Sigue pendiente*" in text and "*De vuelta a la normalidad*" in text
    assert render_digest([], [], [], first_run=True, lang="es") == "Todo en orden. Nada requiere atención por ahora."
    assert "*Revisión de la flota*" in render_digest([done], [], [], first_run=True, lang="es")


def test_the_words_for_a_scheduled_recording_agree_in_gender_and_number():
    fleet = Fleet(taken_at=NOW, devices={"d": Device(id="d", name="Salón 3", model="Pearl-2", online=False)})
    impacts = {
        v: scan(fleet, replace(ES, vertical=v))[0].impact
        for v in ("events", "education", "business", "courts", "worship")
    }
    assert impacts["events"].startswith("Los eventos en esa sala")
    assert impacts["education"].startswith("Las clases en esa sala")
    assert impacts["business"].startswith("Las reuniones en esa sala")
    assert impacts["courts"].startswith("Las audiencias en esa sala")
    assert impacts["worship"].startswith("Los servicios en esa sala")
    assert say(replace(ES, vertical="education"), "ready.already_recording") == (
        "Ya está grabando; la clase programada puede iniciar un segundo archivo"
    )
    assert t("es", "scan.no_signal.impact", **_VOCAB["es"]["worship"]).startswith("El próximo servicio")


def _pearl(**kw) -> Device:
    return Device(
        id="1f000000001", name="Sala 204", model="Pearl Mini", channels={"1": Channel(id="1", name="Principal")}, **kw
    )


def test_readiness_verdicts_stay_english_and_the_notes_follow_the_language():
    event = Event(device_id="1f000000001", title="Clase 101", start=NOW + timedelta(minutes=20))
    blocked = check(_pearl(online=False), event, ES)
    assert blocked.verdict == NOT_READY and blocked.notes == (
        "La unidad está sin conexión, así que el evento no se grabará",
    )
    low_space = check(_pearl(warnings=["disk_space_error"]), event, ES)
    assert low_space.verdict == NOTES and low_space.notes[0].startswith("Queda poco espacio local")
    assert check(_pearl(), event, ES).verdict == READY


@pytest.fixture
def utc(monkeypatch):
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def _verdict(verdict: str, hour: int = 18) -> Readiness:
    start = datetime(2026, 10, 7, hour, 35, tzinfo=UTC)
    return Readiness(event=Event(device_id="d", title="LAW 210", start=start), device_name="Sala 1", verdict=verdict)


def test_the_before_event_line_in_spanish(utc):
    assert render_readiness(_verdict(NOT_READY), lang="es") == "*Sala 1* · LAW 210 a las 6:35 PM: *No está listo*"
    assert render_readiness(_verdict(READY), NOT_READY, "es") == (
        "*Sala 1* · LAW 210 a las 6:35 PM: *Ya está listo* (antes: No está listo)"
    )
    assert render_readiness(_verdict(NOTES), lang="es").endswith("*Listo, con notas*")
    assert render_readiness(_verdict(READY, hour=13), lang="es").startswith("*Sala 1* · LAW 210 a la 1:35 PM")


def test_the_before_event_line_in_english_is_unchanged(utc):
    assert render_readiness(_verdict(NOT_READY)) == "*Sala 1* · LAW 210 at 6:35 PM: *Not ready*"
    assert render_readiness(_verdict(READY), NOT_READY) == "*Sala 1* · LAW 210 at 6:35 PM: *Ready now* (was Not ready)"


def test_the_nightly_sweep_in_spanish_and_in_english():
    from fleetwatch.model import SweepResult
    from fleetwatch.sweep import render_sweep

    s = SweepResult(
        at=NOW,
        devices=5,
        online=3,
        offline=("Sala A", "Sala B"),
        behind=(("Sala C", "4.24.5", "4.24.6"),),
        newly_offline=("Sala B",),
        back_online=("Sala D",),
    )
    assert render_sweep(s, "es").splitlines() == [
        "*Revisión nocturna* · 5 dispositivos, 3 en línea",
        "• Sin conexión (2): Sala A, Sala B",
        "• Con firmware atrasado (1): Sala C (4.24.5; el más reciente 4.24.6)",
        "• Desde la última revisión, ahora sin conexión: Sala B; de vuelta en línea: Sala D",
    ]
    assert render_sweep(s).splitlines()[0] == "*Nightly sweep* · 5 devices, 3 online"
    calm = SweepResult(at=NOW, devices=1, online=1)
    assert render_sweep(calm, "es").endswith("Todo está en línea y con el mismo firmware.")


def test_notes_and_the_short_date_in_spanish():
    from fleetwatch.i18n import short_date
    from fleetwatch.notes import add_note, format_note, list_notes
    from fleetwatch.state import Note, State

    at = datetime(2026, 10, 7, 15, 0, tzinfo=UTC)
    assert short_date(at, "es") == "7 oct" and short_date(at, "en") == "Oct 7"
    note = Note(id=1, device_id="d", note="Se cambió el foco", author="ana", at=at)
    assert format_note(note, "es") == "“Se cambió el foco” (ana, 7 oct)"
    assert format_note(note) == "“Se cambió el foco” (ana, Oct 7)"
    state = State(":memory:")
    assert add_note(state, "Sala 1", "algo", "ana", at, "es") == (
        1,
        "Todavía no he visto la flota. Ejecuta un heartbeat primero.",
    )
    assert add_note(state, "Sala 1", "  ", "ana", at, "es") == (1, "Esa nota está vacía. No se guardó nada.")
    assert list_notes(state, lang="es") == "Todavía no hay notas."
    assert list_notes(state) == "No notes yet."


def test_history_in_spanish(tmp_path):
    from fleetwatch.state import State
    from fleetwatch.sweep import render_history

    state = State(":memory:")
    assert (
        render_history(state, NOW - timedelta(days=7), NOW, "es")
        == "Todavía no hay historial. Empieza con el primer heartbeat."
    )
    assert render_history(state, NOW - timedelta(days=7), NOW) == "No history yet. It starts with the first heartbeat."


@pytest.mark.parametrize(
    ("mins", "en", "es"),
    [
        (0, "Room 204 Pearl Mini restarted just now", "Room 204 Pearl Mini se reinició hace un momento"),
        (1, "Room 204 Pearl Mini restarted about 1 minute ago", "Room 204 Pearl Mini se reinició hace un minuto"),
        (2, "Room 204 Pearl Mini restarted about 2 minutes ago", "Room 204 Pearl Mini se reinició hace unos 2 minutos"),
    ],
)
def test_a_restart_says_minute_or_minutes(mins, en, es):
    """#126: the soak showed "restarted about 1 minutes ago"."""
    from fleetwatch.i18n import minutes_ago

    assert t("en", "scan.reboot.what", name="Room 204 Pearl Mini", ago=minutes_ago("en", mins)) == en
    assert t("es", "scan.reboot.what", name="Room 204 Pearl Mini", ago=minutes_ago("es", mins)) == es


def _status_out(tmp_path, monkeypatch, capsys, language: str) -> str:
    from fleetwatch import cli
    from fleetwatch.state import State

    db = tmp_path / "state.db"
    state = State(db)
    item = Finding(
        key="d:offline", priority=Priority.FIX_FIRST, device_id="d", device_name="Room 204", what="Room 204 is offline"
    )
    state.reconcile([item], NOW, timedelta(hours=4))
    state.audit("beat_failed", {"reason": "scan: KeyError: 'Uptime'"}, NOW)
    state.db.close()
    policy = tmp_path / "policy.yaml"
    policy.write_text(f"language: {language}\n")
    monkeypatch.setenv("FLEETWATCH_STATE_DB", str(db))
    monkeypatch.setenv("FLEETWATCH_POLICY_FILE", str(policy))
    monkeypatch.setenv("FLEETWATCH_TOKEN_STORE", "file")
    monkeypatch.setenv("FLEETWATCH_TOKEN_FILE", str(tmp_path / "t.json"))
    monkeypatch.delenv("FLEETWATCH_EPIPHAN_TOKEN", raising=False)
    monkeypatch.setattr("sys.argv", ["fleetwatch", "status"])
    cli.main()
    return capsys.readouterr().out


def test_status_in_english(tmp_path, monkeypatch, capsys):
    out = _status_out(tmp_path, monkeypatch, capsys, "en")
    assert "Signed in: no (run fleetwatch login)" in out and "Open items: 1  (" in out
    assert "  Fix first: Room 204 is offline" in out
    assert "Last heartbeat failed at " in out and "KeyError: 'Uptime'" in out


def test_status_in_spanish(tmp_path, monkeypatch, capsys):
    out = _status_out(tmp_path, monkeypatch, capsys, "es")
    assert "Sesión iniciada: no (ejecuta fleetwatch login)" in out and "Pendientes: 1  (" in out
    assert "  Arreglar primero: Room 204 is offline" in out, "the stored item text stays as it was saved"
    assert "El último heartbeat falló el " in out and "KeyError: 'Uptime'" in out
    for english in ("Signed in", "Open items", "Fix first", "Last heartbeat failed"):
        assert english not in out, english


def test_status_check_in_spanish():
    from fleetwatch.heartbeat import health
    from fleetwatch.state import State

    state = State(":memory:")
    assert health(state, 180, now=NOW, lang="es") == (
        False,
        "Todavía no hay ningún heartbeat (se espera uno cada 3 min)",
    )
    state.snapshot(NOW, devices=3, online=3)
    assert health(state, 180, now=NOW + timedelta(minutes=2), lang="es") == (True, "Último heartbeat hace 2 min")
    assert health(state, 180, now=NOW + timedelta(minutes=10), lang="es") == (
        False,
        "Último heartbeat hace 10 min; se espera uno cada 3 min",
    )


# --- stage 4: connect, login and logout follow the policy language -----------------------------------------------
def test_connect_in_spanish_keeps_commands_and_urls_as_typed(tmp_path, monkeypatch, capsys):
    import asyncio
    from types import SimpleNamespace

    from fleetwatch import cli, connect
    from fleetwatch.config import Settings

    na = connect.REGIONS["na"][1]

    async def login(settings, sandbox=False, lang="en"):
        return 12

    monkeypatch.setattr(cli, "_login", login)
    monkeypatch.setattr(cli, "_signed_in", lambda settings: False)
    env = tmp_path / ".env"
    env.write_text(f"FLEETWATCH_EPIPHAN_MCP_URL={na}\n")
    settings = Settings(_env_file=None, epiphan_mcp_url=na)
    asyncio.run(cli._connect(settings, None, ask=lambda _p="": "2", env_path=env, lang="es"))
    out = capsys.readouterr().out
    for want in (
        "Paso 1 de 3: Tu región",
        "1) Norteamérica",
        "2) Europa",
        "Paso 2 de 3: Inicia sesión",
        "Paso 3 de 3: Revisión",
        "Conectado. Tu team tiene 12 dispositivos.",
        "fleetwatch digest",
        "fleetwatch doctor",
        "deploy/install.sh",
        "docs/sign-in.md",
    ):
        assert want in out, want
    for english in ("Step 1", "Where is your", "Connected.", "Tip:", "Next:"):
        assert english not in out, english
    assert SimpleNamespace  # (kept import minimal)


def test_logout_in_spanish_for_every_outcome():
    from fleetwatch import cli
    from fleetwatch.epiphan import auth

    class Store:
        def clear(self):
            pass

    def run(outcome, reason=""):
        async def revoke(store):
            return auth.Revocation(outcome, reason)

        import unittest.mock as m

        with m.patch.object(auth, "revoke_tokens", revoke):
            return cli._logout_store(Store(), "es")

    assert run("revoked") == "Sesión cerrada. Epiphan revocó el token."
    assert "no ofrece revocar el token" in run("no_endpoint")
    assert "no confirmó la revocación (HTTP 503)" in run("failed", "HTTP 503")
    assert run("other") == "Sesión cerrada."


def test_issuer_line_in_spanish():
    from fleetwatch import cli

    assert cli._issuer_line(None, "es").startswith("Emisor del inicio de sesión: esta vez no hubo")
    assert cli._issuer_line(None, "en").startswith("Sign-in issuer: no browser")
