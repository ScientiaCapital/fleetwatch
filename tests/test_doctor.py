"""`fleetwatch doctor`: every check runs offline here; network and service probes are injected."""

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from fleetwatch.config import Settings
from fleetwatch.doctor import FAIL, INFO, OK, WARN, exit_code, run_checks

ROOT = Path(__file__).resolve().parents[1]


def settings(tmp_path: Path, **kw) -> Settings:
    base = {
        "policy_file": ROOT / "policy.yaml",
        "tool_policy_file": ROOT / "tool_policy.yaml",
        "state_db": tmp_path / "state.db",
        "token_file": tmp_path / "epiphan-oauth.json",
        "sandbox_token_file": tmp_path / "epiphan-sandbox-oauth.json",
        "token_store": "file",  # never the real keychain from a test
        "slack_bot_token": None,
        "teams_webhook_url": None,
        "slack_app_token": None,
        "epiphan_token": None,
    }
    base.update(kw)
    return Settings(_env_file=None, **base)


def signed_in(tmp_path: Path, mode: int = 0o600) -> None:
    f = tmp_path / "epiphan-oauth.json"
    f.write_text(json.dumps({"tokens": {"access_token": "x", "token_type": "Bearer"}}))
    os.chmod(f, mode)


def run(s: Settings, reach: bool = True, service: tuple[str, str] = (OK, "running")):
    return run_checks(s, reach=lambda url: reach, service=lambda: service)


def by_name(checks):
    return {c.name: c for c in checks}


def test_healthy_setup_passes(tmp_path):
    signed_in(tmp_path)
    checks = run(settings(tmp_path))
    assert not [c for c in checks if c.status not in (OK, INFO)], [c for c in checks if c.status not in (OK, INFO)]
    assert exit_code(checks) == 0
    names = by_name(checks)
    for expected in ("Version", "Policy", "Read-only guard", "Redaction", "Sign-in", "Epiphan reachable", "Service"):
        assert expected in names


def test_token_readable_by_others_fails(tmp_path):
    signed_in(tmp_path, mode=0o644)
    c = by_name(run(settings(tmp_path)))["Sign-in"]
    assert c.status == FAIL and "chmod 600" in c.detail


def test_not_signed_in_is_a_warning(tmp_path):
    checks = run(settings(tmp_path))
    c = by_name(checks)["Sign-in"]
    assert c.status == WARN and "fleetwatch login" in c.detail
    assert exit_code(checks) == 0


def test_other_stores_report_where_the_token_is(tmp_path, monkeypatch):
    from fleetwatch import doctor

    class Store:
        where = "macOS Keychain (fleetwatch-epiphan)"

        def has_tokens(self):
            return True

    _sandbox_in_tmp(monkeypatch)
    monkeypatch.setattr(doctor, "make_token_store", lambda kind, path: Store())
    c = by_name(run(settings(tmp_path, token_store="keychain")))["Sign-in"]
    assert c.status == OK and "Keychain" in c.detail


def test_token_store_trouble_fails(tmp_path, monkeypatch):
    from fleetwatch import doctor
    from fleetwatch.epiphan.token_store import TokenStoreError

    def broken(kind, path):
        raise TokenStoreError("Keychain: the keychain is locked")

    _sandbox_in_tmp(monkeypatch)
    monkeypatch.setattr(doctor, "make_token_store", broken)
    c = by_name(run(settings(tmp_path, token_store="keychain")))["Sign-in"]
    assert c.status == FAIL and "locked" in c.detail


def test_static_token_counts_as_signed_in(tmp_path):
    assert by_name(run(settings(tmp_path, epiphan_token="t")))["Sign-in"].status == OK


def test_write_tool_on_the_read_list_fails(tmp_path):
    signed_in(tmp_path)
    bad = tmp_path / "tool_policy.yaml"
    bad.write_text("read:\n  - get_devices_in_my_team\n  - batch_reboot\nwrite: []\n")
    checks = run(settings(tmp_path, tool_policy_file=bad))
    c = by_name(checks)["Read-only guard"]
    assert c.status == FAIL and "batch_reboot" in c.detail
    assert exit_code(checks) == 1


def test_policy_that_asks_for_autonomy_fails(tmp_path):
    signed_in(tmp_path)
    p = tmp_path / "policy.yaml"
    p.write_text("autonomy: auto\n")
    assert by_name(run(settings(tmp_path, policy_file=p)))["Policy"].status == FAIL


def test_offline_is_a_warning_not_a_failure(tmp_path):
    signed_in(tmp_path)
    checks = run(settings(tmp_path), reach=False)
    assert by_name(checks)["Epiphan reachable"].status == WARN
    assert exit_code(checks) == 0


def test_slack_is_checked_only_with_a_token(tmp_path):
    signed_in(tmp_path)
    assert "Slack reachable" not in by_name(run(settings(tmp_path)))
    assert by_name(run(settings(tmp_path, slack_bot_token="xoxb-test")))["Slack reachable"].status == OK


def test_teams_row_says_configured_without_showing_the_url_or_calling_it(tmp_path):
    reached = []
    url = "https://prod-00.example.com/workflows/x/triggers/manual/paths/invoke?sig=FAKESIG9"
    checks = run_checks(
        settings(tmp_path, teams_webhook_url=url), reach=lambda u: reached.append(u) or True, service=lambda: (OK, "")
    )
    teams = by_name(checks)["Teams"]
    assert teams.status == OK and teams.detail == "configured"
    assert url not in reached
    assert by_name(run(settings(tmp_path)))["Teams"].detail == "not configured"


def test_teams_webhook_must_be_https(tmp_path):
    teams = by_name(run(settings(tmp_path, teams_webhook_url="http://example.com/x?sig=FAKESIG9")))["Teams"]
    assert teams.status == WARN and "FAKESIG9" not in teams.detail


def test_service_not_installed_is_a_warning(tmp_path):
    signed_in(tmp_path)
    c = by_name(run(settings(tmp_path), service=(WARN, "not installed: run deploy/install.sh")))["Service"]
    assert c.status == WARN


def test_report_summary(tmp_path, capsys):
    from fleetwatch.doctor import print_report

    signed_in(tmp_path)
    print_report(run(settings(tmp_path)))
    assert capsys.readouterr().out.rstrip().endswith("All good.")
    print_report(run(settings(tmp_path), reach=False))
    assert "Nothing broken. 1 to look at." in capsys.readouterr().out


def test_slack_commands_off_without_an_app_token(tmp_path):
    c = by_name(run(settings(tmp_path)))["Slack commands"]
    assert c.status == OK and "off" in c.detail


def test_slack_commands_need_an_xapp_token(tmp_path):
    checks = run(settings(tmp_path, slack_app_token="xoxb-wrong-kind-of-token"))
    c = by_name(checks)["Slack commands"]
    assert c.status == FAIL and "xapp-" in c.detail and "wrong-kind" not in c.detail
    assert exit_code(checks) == 1


def test_slack_commands_with_nobody_allowed_is_a_warning(tmp_path):
    c = by_name(run(settings(tmp_path, slack_app_token="xapp-1-test")))["Slack commands"]
    assert c.status == WARN and "allowed_user_ids" in c.detail


def test_slack_commands_ready(tmp_path):
    p = tmp_path / "policy.yaml"
    p.write_text("slack:\n  allowed_user_ids: [U0TEST1]\n")
    c = by_name(run(settings(tmp_path, policy_file=p, slack_app_token="xapp-1-test")))["Slack commands"]
    assert c.status == OK and "1 user" in c.detail and "xapp-1-test" not in c.detail


def test_slack_usergroup_needs_the_bot_token(tmp_path):
    p = tmp_path / "policy.yaml"
    p.write_text("slack:\n  allowed_usergroup: S0GROUP\n")
    c = by_name(run(settings(tmp_path, policy_file=p, slack_app_token="xapp-1-test")))["Slack commands"]
    assert c.status == WARN and "FLEETWATCH_SLACK_BOT_TOKEN" in c.detail


def test_sign_in_can_write_warns_whenever_signed_in(tmp_path):
    # Epiphan Edge has no read-only OAuth scope, so the stored token can do what the account can.
    signed_in(tmp_path)
    row = by_name(run(settings(tmp_path)))["Sign-in can write"]
    assert row.status == INFO and "least-access" in row.detail


def test_sign_in_can_write_shows_the_granted_scope(tmp_path):
    f = tmp_path / "epiphan-oauth.json"
    f.write_text(
        json.dumps({"tokens": {"access_token": "x", "token_type": "Bearer", "scope": "devices offline_access"}})
    )
    os.chmod(f, 0o600)
    row = by_name(run(settings(tmp_path)))["Sign-in can write"]
    assert row.status == INFO and "granted scope: devices offline_access" in row.detail


def test_sign_in_can_write_also_covers_a_static_token(tmp_path):
    row = by_name(run(settings(tmp_path, epiphan_token="FAKESTATIC")))["Sign-in can write"]
    assert row.status == INFO and "FAKESTATIC" not in row.detail


def test_no_sign_in_no_write_warning(tmp_path):
    assert "Sign-in can write" not in by_name(run(settings(tmp_path)))


def _signed_in_with(tmp_path: Path, **meta) -> None:
    """A stored sign-in whose saved endpoints carry `meta`. Every value is invented."""
    f = tmp_path / "epiphan-oauth.json"
    base = {
        "issuer": "https://auth.example.invalid",
        "authorization_endpoint": "https://auth.example.invalid/authorize",
        "token_endpoint": "https://auth.example.invalid/token",
    }
    stored = {"tokens": {"access_token": "FAKEACCESS", "refresh_token": "FAKEREFRESH", "token_type": "Bearer"}}
    stored["oauth"] = {"metadata": {**base, **meta}, "auth_server_url": "https://auth.example.invalid"}
    f.write_text(json.dumps(stored))
    os.chmod(f, 0o600)


def test_sign_in_issuer_follows_sign_in_can_write(tmp_path):
    _signed_in_with(tmp_path, authorization_response_iss_parameter_supported=True)
    names = [c.name for c in run(settings(tmp_path))]
    assert names.index("Sign-in issuer") == names.index("Sign-in can write") + 1


def test_sign_in_issuer_shows_the_expected_issuer_and_that_epiphan_sends_it(tmp_path):
    _signed_in_with(tmp_path, authorization_response_iss_parameter_supported=True)
    row = by_name(run(settings(tmp_path)))["Sign-in issuer"]
    assert row.status == INFO
    assert row.detail == "expected https://auth.example.invalid; Epiphan says its redirect sends iss: yes"
    assert "FAKEACCESS" not in row.detail and "FAKEREFRESH" not in row.detail


def test_sign_in_issuer_when_epiphan_says_it_does_not_send_it(tmp_path):
    _signed_in_with(tmp_path, authorization_response_iss_parameter_supported=False)
    assert by_name(run(settings(tmp_path)))["Sign-in issuer"].detail.endswith("sends iss: no")


def test_sign_in_issuer_not_stated(tmp_path):
    _signed_in_with(tmp_path)  # the saved metadata leaves the field out
    row = by_name(run(settings(tmp_path)))["Sign-in issuer"]
    assert row.status == INFO and row.detail.endswith("sends iss: not stated")


def test_sign_in_issuer_before_the_endpoints_are_saved(tmp_path):
    signed_in(tmp_path)  # a token saved by an older version: no endpoints yet
    row = by_name(run(settings(tmp_path)))["Sign-in issuer"]
    assert row.status == INFO and "next fleetwatch login" in row.detail


def test_no_sign_in_no_issuer_row(tmp_path):
    assert "Sign-in issuer" not in by_name(run(settings(tmp_path)))
    assert "Sign-in issuer" not in by_name(run(settings(tmp_path, epiphan_token="FAKESTATIC")))


def _sandbox_in_tmp(monkeypatch) -> None:
    """With token_store="keychain", doctor's sandbox row would build a real Keychain store: keep it on the file."""
    from fleetwatch.epiphan import executor
    from fleetwatch.epiphan.token_store import FileTokenStorage

    monkeypatch.setattr(executor, "sandbox_store", lambda s: FileTokenStorage(s.sandbox_token_file))


def _keychain_store(tokens: bool):
    from fleetwatch.epiphan.token_store import KeychainTokenStorage

    class Store(KeychainTokenStorage):  # never touches the real keychain
        def has_tokens(self):
            return tokens

        def granted_scope(self):
            return None

        def oauth_metadata(self):
            return None

        def expires_at(self):
            return None

        def is_dead(self):
            return False

    return Store()


def test_keychain_token_says_same_user_programs_can_read_it(tmp_path, monkeypatch):
    # The Keychain items trust /usr/bin/security, so any program running as this macOS user can read them.
    from fleetwatch import doctor

    _sandbox_in_tmp(monkeypatch)
    monkeypatch.setattr(doctor, "make_token_store", lambda kind, path: _keychain_store(tokens=True))
    row = by_name(run(settings(tmp_path, token_store="keychain")))["Keychain access"]
    assert row.status == INFO and "same macOS user" in row.detail and "own user" in row.detail


def test_no_keychain_row_when_signed_out_or_on_another_store(tmp_path, monkeypatch):
    from fleetwatch import doctor

    signed_in(tmp_path)
    assert "Keychain access" not in by_name(run(settings(tmp_path)))
    _sandbox_in_tmp(monkeypatch)
    monkeypatch.setattr(doctor, "make_token_store", lambda kind, path: _keychain_store(tokens=False))
    assert "Keychain access" not in by_name(run(settings(tmp_path, token_store="keychain")))


def test_propose_mode_says_a_person_approves_every_change(tmp_path):
    signed_in(tmp_path)
    p = tmp_path / "policy.yaml"
    p.write_text("autonomy: propose\n")
    c = by_name(run(settings(tmp_path, policy_file=p)))["Policy"]
    assert c.status == OK and "propose" in c.detail and "approv" in c.detail
    assert "aren't built" not in c.detail


def test_doctor_never_prints_the_anthropic_key(tmp_path, capsys):
    from fleetwatch.doctor import print_report

    signed_in(tmp_path)
    print_report(run(settings(tmp_path, anthropic_api_key="sk-ant-api03-FAKEDOCTOR")))
    assert "FAKEDOCTOR" not in capsys.readouterr().out


def test_no_sandbox_sign_in_says_no_change_can_run(tmp_path):
    c = by_name(run(settings(tmp_path)))["Sandbox sign-in"]
    assert c.status == INFO and c.detail == "none, so no change can run"


def test_a_sandbox_sign_in_is_shown_without_the_token(tmp_path):
    f = tmp_path / "epiphan-sandbox-oauth.json"
    f.write_text(json.dumps({"tokens": {"access_token": "FAKESANDBOX", "token_type": "Bearer"}}))
    os.chmod(f, 0o600)
    c = by_name(run(settings(tmp_path)))["Sandbox sign-in"]
    assert c.status == INFO and "signed in" in c.detail and str(f) in c.detail
    assert "FAKESANDBOX" not in c.detail


def test_a_sandbox_slot_that_is_the_normal_file_fails(tmp_path):
    c = by_name(run(settings(tmp_path, sandbox_token_file=tmp_path / "epiphan-oauth.json")))["Sandbox sign-in"]
    assert c.status == FAIL and "different file" in c.detail


def test_assistant_off_without_a_key(tmp_path):
    c = by_name(run(settings(tmp_path, anthropic_api_key=None)))["Assistant"]
    assert c.status == INFO and c.detail == "off (no API key)"


def test_assistant_on_names_the_model_and_the_data_and_masks_the_key(tmp_path):
    key = "sk-ant-api03-abcdefghijklmnopqrstuvwxyz-WXYZ"
    c = by_name(run(settings(tmp_path, anthropic_api_key=key)))["Assistant"]
    assert c.status == INFO
    assert c.detail.startswith("on, model claude-haiku-5-5, sends redacted fleet data to the Anthropic API")
    assert key not in c.detail and "abcdefghij" not in c.detail
    assert "…WXYZ" in c.detail


def _propose_policy(tmp_path: Path) -> Path:
    f = tmp_path / "policy.yaml"
    f.write_text(re.sub(r"(?m)^autonomy:.*$", "autonomy: propose", (ROOT / "policy.yaml").read_text()))
    return f


def test_write_fence_is_not_needed_in_observe_mode(tmp_path):
    c = by_name(run(settings(tmp_path)))["Write fence"]
    assert c.status == INFO and "observe" in c.detail


def test_propose_mode_without_a_fence_fails(tmp_path):
    c = by_name(run(settings(tmp_path, policy_file=_propose_policy(tmp_path))))["Write fence"]
    assert c.status == FAIL and "FLEETWATCH_WRITE_DEVICE_IDS" in c.detail


def test_propose_mode_with_an_allowlist_passes_and_counts_the_devices(tmp_path):
    s = settings(tmp_path, policy_file=_propose_policy(tmp_path), write_device_ids="0a1b2c3d, 0e0f1a2b")
    c = by_name(run(s))["Write fence"]
    assert c.status == OK and "2 sandbox device" in c.detail


def test_propose_mode_with_only_a_team_id_warns_and_suggests_the_allowlist(tmp_path):
    s = settings(tmp_path, policy_file=_propose_policy(tmp_path), write_team_id="team-sandbox")
    c = by_name(run(s))["Write fence"]
    assert c.status == WARN and "FLEETWATCH_WRITE_DEVICE_IDS" in c.detail


def test_an_invalid_allowlist_entry_fails_even_next_to_valid_ones(tmp_path):
    s = settings(tmp_path, policy_file=_propose_policy(tmp_path), write_device_ids="0a1b2c3d, 0a1b2c3d-1")
    c = by_name(run(s))["Write fence"]
    assert c.status == FAIL and "0a1b2c3d-1" in c.detail and "1 entry" in c.detail


def test_an_allowlist_of_only_invalid_entries_is_an_unset_fence(tmp_path):
    s = settings(tmp_path, policy_file=_propose_policy(tmp_path), write_device_ids="not-an-id")
    c = by_name(run(s))["Write fence"]
    assert c.status == FAIL


def test_audit_log_check_is_ok_when_the_chain_holds_and_names_only_the_row_when_it_breaks(tmp_path):
    from fleetwatch.state import State

    s = settings(tmp_path)
    assert by_name(run(s))["Audit log"].status == OK  # no database yet
    state = State(s.state_db)
    state.audit("note", {"secret": "do-not-print"})
    state.audit("note", {"n": 2})
    assert by_name(run(s))["Audit log"].status == OK
    state.db.execute("UPDATE audit SET detail='{\"x\":1}' WHERE id=1")
    state.db.commit()
    c = by_name(run(s))["Audit log"]
    assert c.status == FAIL and "row 1" in c.detail and "do-not-print" not in c.detail


def _fill_queue(tmp_path: Path, pending: int, expired: int = 0) -> None:
    from fleetwatch.state import State

    s = State(tmp_path / "state.db")
    for i in range(pending + expired):
        target = f"dev-{i}"
        fp = {target: {"online": True, "recording": False, "next_event_start": None}}
        s.add_proposal("batch_reboot", {"device_ids": [target]}, [target], fp, 1, "sandbox", per_hour=99)
        if i >= pending:
            s.db.execute("UPDATE proposals SET status='expired' WHERE id=(SELECT MAX(id) FROM proposals)")
            s.db.commit()


def test_proposal_queue_is_info_with_counts_when_there_is_room(tmp_path):
    signed_in(tmp_path)
    _fill_queue(tmp_path, pending=1)
    c = by_name(run(settings(tmp_path)))["Proposal queue"]
    assert c.status == INFO and "1 of 3 waiting" in c.detail and "1 of 10 in the last hour" in c.detail


def test_proposal_queue_is_info_with_no_history(tmp_path):
    signed_in(tmp_path)
    c = by_name(run(settings(tmp_path)))["Proposal queue"]
    assert c.status == INFO and "0 of 3 waiting" in c.detail
    assert not (tmp_path / "state.db").exists(), "doctor doesn't create the state file"


def test_proposal_queue_warns_when_pending_is_full(tmp_path):
    signed_in(tmp_path)
    _fill_queue(tmp_path, pending=3)
    c = by_name(run(settings(tmp_path)))["Proposal queue"]
    assert c.status == WARN and "full" in c.detail and "approve or deny" in c.detail


def test_proposal_queue_warns_when_the_hourly_cap_is_reached(tmp_path):
    signed_in(tmp_path)
    _fill_queue(tmp_path, pending=0, expired=10)
    c = by_name(run(settings(tmp_path)))["Proposal queue"]
    assert c.status == WARN and "full" in c.detail and "10 of 10 in the last hour" in c.detail


# --- language: es -------------------------------------------------------------------------------------------------
def _es_policy(tmp_path: Path, extra: str = "") -> Path:
    p = tmp_path / "policy.yaml"
    p.write_text("language: es\n" + extra)
    return p


def test_doctor_in_spanish(tmp_path, capsys):
    from fleetwatch.doctor import print_report

    _signed_in_with(tmp_path, authorization_response_iss_parameter_supported=False)
    s = settings(tmp_path, policy_file=_es_policy(tmp_path))
    checks = run_checks(s, reach=lambda url: False, service=lambda: (OK, "running"), lang="es")
    rows = by_name(checks)
    assert [c.status for c in checks] == [c.status for c in run(s, reach=False)], "the status words never change"
    assert rows["Política"].detail == "solo observa, heartbeat cada 180 s"
    assert rows["Protección de solo lectura"].detail.endswith("se rechaza toda herramienta de escritura")
    assert rows["Inicio de sesión"].detail.startswith("token en ") and "(modo 600)" in rows["Inicio de sesión"].detail
    assert rows["Emisor del inicio de sesión"].detail.endswith("su redirección envía iss: no")
    assert rows["Sesión del sandbox"].detail == "ninguna, así que ningún cambio puede ejecutarse"
    assert rows["Registro de auditoría"].detail == "todavía no hay historial"
    assert rows["Conexión con Epiphan"].status == WARN and rows["Conexión con Epiphan"].detail.startswith(
        "no se puede conectar con "
    )
    assert rows["Slack"].detail == "sin token: lo muestra en la consola" and rows["Teams"].detail == "sin configurar"
    assert rows["Asistente"].detail == "apagado (sin clave de API)"
    print_report(checks, lang="es")
    out = capsys.readouterr().out
    assert out.rstrip().endswith("Nada está roto. 1 por revisar.")
    for english in ("Read-only guard", "Sign-in", "not signed in", "observe-only", "every write tool", "can't reach"):
        assert english not in out, english
    for word in ("OK  ", "INFO", "WARN"):
        assert word in out


def test_doctor_in_spanish_keeps_commands_and_says_plurals(tmp_path):
    p = _es_policy(tmp_path, "autonomy: propose\nslack:\n  allowed_user_ids: [U0000000001, U0000000002]\n")
    signed_in(tmp_path, mode=0o644)
    s = settings(tmp_path, policy_file=p, write_device_ids="0a1b2c3d, 0a1b2c3d-1", slack_app_token="xapp-1-test")
    rows = by_name(run_checks(s, reach=lambda url: True, service=lambda: (OK, "running"), lang="es"))
    assert rows["Inicio de sesión"].status == FAIL and "ejecuta  chmod 600 " in rows["Inicio de sesión"].detail
    fence = rows["Límite de cambios"]
    assert fence.status == FAIL and fence.detail.startswith("1 entrada de FLEETWATCH_WRITE_DEVICE_IDS no es un ID")
    assert rows["Comandos de Slack"].detail == "encendido, responde a 2 usuarios"
    s = settings(tmp_path, policy_file=p, write_device_ids="0a1b2c3d, 0e0f1a2b")
    assert by_name(run_checks(s, reach=lambda url: True, service=lambda: (OK, "running"), lang="es"))[
        "Límite de cambios"
    ].detail == ("2 dispositivos del sandbox en la lista permitida")


def test_doctor_in_spanish_passes_errors_through_as_written(tmp_path):
    from fleetwatch.state import State

    s = settings(tmp_path, policy_file=_es_policy(tmp_path))
    state = State(s.state_db)
    state.audit("beat_failed", {"reason": "scan: KeyError: 'Uptime'"}, datetime(2026, 1, 5, 9, 0, tzinfo=UTC))
    state.db.close()
    row = by_name(run_checks(s, reach=lambda url: True, service=lambda: (OK, "running"), lang="es"))["Último heartbeat"]
    assert row.status == WARN and row.detail.startswith("falló el ") and row.detail.endswith("scan: KeyError: 'Uptime'")


def test_the_doctor_command_uses_the_policy_language_and_english_when_it_cannot_load(tmp_path, monkeypatch, capsys):
    from fleetwatch import cli, doctor

    seen = []
    monkeypatch.setattr(doctor, "run_checks", lambda s, lang="en": seen.append(lang) or [doctor.Check("x", OK, "")])
    monkeypatch.setenv("FLEETWATCH_POLICY_FILE", str(_es_policy(tmp_path)))
    monkeypatch.setattr("sys.argv", ["fleetwatch", "doctor"])
    with pytest.raises(SystemExit):
        cli.main()
    assert "Todo bien." in capsys.readouterr().out
    (tmp_path / "policy.yaml").write_text("language: fr\n")
    with pytest.raises(SystemExit):
        cli.main()
    assert seen == ["es", "en"] and "All good." in capsys.readouterr().out
