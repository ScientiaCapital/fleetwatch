"""The words and the style of the approval page: plain data, no logic.

Moved out of approve_page.py so that file is the page and its server only. `approve_page` re-exports these names.
Written by people, never the model; device, channel and event names are never put in here.
"""

# The six proposable tools in plain words: (name, what happens, how to undo it). Written by people, never the model.
TOOL_WORDS: dict[str, dict[str, tuple[str, str, str]]] = {
    "en": {
        "batch_recording": (
            "Start or stop a recording",
            "The channel below starts or stops recording, as the action says.",
            (
                "To undo a start, stop the recording. A stopped recording can't be continued; starting again makes "
                "a new file."
            ),
        ),
        "start_stream_endpoint": (
            "Start streaming to a destination",
            "The channel starts sending video to this destination, and viewers can see it.",
            "To undo it, stop the stream.",
        ),
        "stop_stream_endpoint": (
            "Stop streaming to a destination",
            "The live stream ends for viewers now.",
            "To undo it, start the stream again. Viewers may need to reload, and the gap stays.",
        ),
        "confirm_cms_event_on_device": (
            "Confirm a scheduled event on the unit",
            "The unit may start this event at its scheduled time.",
            "There's no undo here. To stop the event, change or cancel it in the CMS.",
        ),
        "batch_reboot": (
            "Restart the unit",
            "The unit restarts and is offline for a couple of minutes. Recording and streaming on it stop.",
            "There's no undo, but the unit comes back on its own.",
        ),
        "batch_firmware_update": (
            "Firmware update",
            "The unit reboots and is offline for a few minutes.",
            "There's no undo; the old firmware isn't kept.",
        ),
    },
    "es": {
        "batch_recording": (
            "Iniciar o detener una grabación",
            "El canal indicado abajo inicia o detiene la grabación, según la acción.",
            (
                "Para deshacer un inicio, detén la grabación. Una grabación detenida no se puede continuar; al "
                "iniciar de nuevo se crea otro archivo."
            ),
        ),
        "start_stream_endpoint": (
            "Iniciar una transmisión a un destino",
            "El canal empieza a enviar video a este destino, y el público puede verlo.",
            "Para deshacerlo, detén la transmisión.",
        ),
        "stop_stream_endpoint": (
            "Detener una transmisión a un destino",
            "La transmisión en vivo termina ahora para el público.",
            (
                "Para deshacerlo, vuelve a iniciar la transmisión. Es posible que el público tenga que recargar, y "
                "el corte queda."
            ),
        ),
        "confirm_cms_event_on_device": (
            "Confirmar un evento programado en el equipo",
            "El equipo podrá iniciar este evento a la hora programada.",
            "Aquí no se puede deshacer. Para detener el evento, cámbialo o cancélalo en el CMS.",
        ),
        "batch_reboot": (
            "Reiniciar el equipo",
            (
                "El equipo se reinicia y queda sin conexión un par de minutos. La grabación y la transmisión en él "
                "se detienen."
            ),
            "No se puede deshacer, pero el equipo vuelve a conectarse solo.",
        ),
        "batch_firmware_update": (
            "Actualización de firmware",
            "El equipo se reinicia y queda sin conexión unos minutos.",
            "No se puede deshacer; el firmware anterior no se guarda.",
        ),
    },
}

TEXT: dict[str, dict[str, str]] = {
    "en": {
        "title": "Approve changes",
        "sub": "One change at a time. Nothing runs until you approve it, and Deny is always safe.",
        "secret_intro": "Type the page secret. It was shown where you started this page: in the console, or in the file the console names.",
        "secret_label": "Page secret",
        "secret_button": "Open",
        "secret_wrong": "That secret isn't right.",
        "locked": "Too many wrong entries. Wait a moment, then try again.",
        "nothing": "Nothing is waiting for approval.",
        "more": "{n} more waiting after this one.",
        "tool": "Tool",
        "proposal": "Proposal",
        "devices": "Devices",
        "id": "Device ID",
        "name": "Current name",
        "model": "Model",
        "online": "Online",
        "offline": "Offline",
        "recording": "Recording",
        "not_recording": "Not recording",
        "missing": "Not on the device list just read",
        "named": "Names just read",
        "channel": "Channel",
        "stream": "Stream destination",
        "host": "Host",
        "event": "Event",
        "starts": "Starts",
        "ends": "Ends",
        "none": "none set",
        "notfound": "Not found",
        "channel_unknown": "A channel isn't on the device just read, so this can't be approved.",
        "stream_unknown": "This stream destination isn't on the team's list just read, so this can't be approved.",
        "streams_unread": "Fleetwatch couldn't read the team's stream destinations just now, so this can't be "
        "approved. Reload to try again.",
        "event_unknown": "This event isn't the one the device reports as current or next, so this can't be approved.",
        "arguments": "Every argument",
        "what": "What happens",
        "undo": "How to undo it",
        "disruptive": "This change is disruptive. After Approve, you confirm it once more.",
        "blocked_recording": "{room} is recording, so this change would be blocked.",
        "blocked_live": "{room} has an event on now, so this change would be blocked.",
        "blocked_soon": "{room} has an event that starts in {n} minutes, so this change would be blocked.",
        "blocked_soon_one": "{room} has an event that starts in 1 minute, so this change would be blocked.",
        "no_schedule": "No event schedule came back for any device, so a room that is about to start can't be "
        "ruled out. Check the room before you approve.",
        "reason": "Written by the assistant, not checked",
        "deny": "Deny",
        "approve": "Approve",
        "cant_show": "This change can't be shown in full, so it can't be approved.",
        "cant_explain": "Fleetwatch can't describe this tool in plain words, so it can't be approved.",
        "not_rules": "These arguments don't match the tool's reviewed rules, so it can't be approved.",
        "read_failed": "Fleetwatch couldn't read the devices just now, so this can't be approved. Reload to try again.",
        "not_listed": "A device isn't on the device list just read, so this can't be approved.",
        "changed": "A device changed since this was proposed (online, recording or next event), so this can't be "
        "approved. Deny it and ask again.",
        "confirm_title": "Confirm: {tool} on {rooms}",
        "confirm_body": "This is a disruptive change. Select Confirm to run it on {rooms}. Deny stops it.",
        "confirm": "Confirm",
        "not_waiting": "This change isn't waiting for approval.",
        "cant_approve": "This change can't be approved: {why}",
        "denied": "Denied. Nothing ran.",
        "deny_all": "Deny all pending",
        "denied_all": "Denied {n} changes. Nothing ran.",
        "queue_full_pending": "Proposal queue full: {n} waiting. The assistant can't propose more until you approve or deny one.",
        "queue_full_hour": "Proposal queue full: {n} in the last hour. The assistant can't propose more until the hour passes.",
        "ok": "Done. {detail}",
        "error": "Epiphan reported a problem. {detail}",
        "unknown": "This change may or may not have run. {detail} Check the unit before you try anything again.",
        "refused": "Nothing ran. {detail}",
        "unused": "The approval couldn't be used, so nothing ran.",
        "lost": "The page lost track of the change after approval; it may or may not have run.",
        "fatigue": "You've approved {n} changes in this session. Read each card before you approve it.",
        "back": "Back to the next change",
        "ask_label": "Ask the assistant",
        "ask_button": "Ask",
        "ask_failed": "The assistant couldn't answer just now.",
        "footer": "Fleetwatch for Epiphan Edge · v0.2, in progress · not an officially supported Epiphan product",
    },
    "es": {
        "title": "Aprobar cambios",
        "sub": "Un cambio a la vez. Nada se ejecuta hasta que lo apruebes, y Rechazar siempre es seguro.",
        "secret_intro": "Escribe el secreto de la página. Se mostró donde iniciaste esta página: en la consola o en el archivo que indica la consola.",
        "secret_label": "Secreto de la página",
        "secret_button": "Abrir",
        "secret_wrong": "Ese secreto no es correcto.",
        "locked": "Demasiados intentos incorrectos. Espera un momento y vuelve a intentarlo.",
        "nothing": "No hay nada en espera de aprobación.",
        "more": "{n} más en espera después de este.",
        "tool": "Herramienta",
        "proposal": "Propuesta",
        "devices": "Equipos",
        "id": "ID del equipo",
        "name": "Nombre actual",
        "model": "Modelo",
        "online": "En línea",
        "offline": "Sin conexión",
        "recording": "Grabando",
        "not_recording": "Sin grabar",
        "missing": "No está en la lista de equipos recién leída",
        "named": "Nombres recién leídos",
        "channel": "Canal",
        "stream": "Destino de transmisión",
        "host": "Servidor",
        "event": "Evento",
        "starts": "Inicia",
        "ends": "Termina",
        "none": "sin definir",
        "notfound": "No encontrado",
        "channel_unknown": "Un canal no está en el equipo recién leído, así que no se puede aprobar.",
        "stream_unknown": "Este destino de transmisión no está en la lista del equipo recién leída, así que no se "
        "puede aprobar.",
        "streams_unread": "Fleetwatch no pudo leer los destinos de transmisión del equipo ahora, así que no se "
        "puede aprobar. Recarga para intentarlo de nuevo.",
        "event_unknown": "Este evento no es el que el equipo reporta como actual o siguiente, así que no se puede "
        "aprobar.",
        "arguments": "Todos los argumentos",
        "what": "Qué pasa",
        "undo": "Cómo deshacerlo",
        "disruptive": "Este cambio interrumpe el servicio. Después de Aprobar, lo confirmas una vez más.",
        "blocked_recording": "{room} está grabando, así que este cambio se bloquearía.",
        "blocked_live": "{room} tiene un evento en curso, así que este cambio se bloquearía.",
        "blocked_soon": "{room} tiene un evento que empieza en {n} minutos, así que este cambio se bloquearía.",
        "blocked_soon_one": "{room} tiene un evento que empieza en 1 minuto, así que este cambio se bloquearía.",
        "no_schedule": "Ningún horario de eventos llegó para ningún dispositivo, así que no se puede descartar que una "
        "sala esté por empezar. Revisa la sala antes de aprobar.",
        "reason": "Escrito por el asistente, sin verificar",
        "deny": "Rechazar",
        "approve": "Aprobar",
        "cant_show": "Este cambio no se puede mostrar completo, así que no se puede aprobar.",
        "cant_explain": "Fleetwatch no puede describir esta herramienta con palabras simples, así que no se puede "
        "aprobar.",
        "not_rules": "Estos argumentos no coinciden con las reglas revisadas de la herramienta, así que no se puede "
        "aprobar.",
        "read_failed": "Fleetwatch no pudo leer los equipos en este momento, así que no se puede aprobar. Recarga "
        "para volver a intentarlo.",
        "not_listed": "Un equipo no está en la lista recién leída, así que no se puede aprobar.",
        "changed": "Un equipo cambió desde la propuesta (conexión, grabación o próximo evento), así que no se puede "
        "aprobar. Recházalo y vuelve a preguntar.",
        "confirm_title": "Confirmar: {tool} en {rooms}",
        "confirm_body": "Este cambio interrumpe el servicio. Selecciona Confirmar para ejecutarlo en {rooms}. "
        "Rechazar lo detiene.",
        "confirm": "Confirmar",
        "not_waiting": "Este cambio no está en espera de aprobación.",
        "cant_approve": "Este cambio no se puede aprobar: {why}",
        "denied": "Rechazado. No se ejecutó nada.",
        "deny_all": "Rechazar todo lo pendiente",
        "denied_all": "Se rechazaron {n} cambios. No se ejecutó nada.",
        "queue_full_pending": "Cola de propuestas llena: {n} en espera. El asistente no puede proponer más hasta que apruebes o rechaces una.",
        "queue_full_hour": "Cola de propuestas llena: {n} en la última hora. El asistente no puede proponer más hasta que pase la hora.",
        "ok": "Listo. {detail}",
        "error": "Epiphan informó un problema. {detail}",
        "unknown": "Es posible que este cambio se haya ejecutado o no. {detail} Revisa el equipo antes de volver a "
        "intentar algo.",
        "refused": "No se ejecutó nada. {detail}",
        "unused": "La aprobación no se pudo usar, así que no se ejecutó nada.",
        "lost": "La página perdió el rastro del cambio después de aprobarlo; es posible que se haya ejecutado o no.",
        "fatigue": "Aprobaste {n} cambios en esta sesión. Lee cada tarjeta antes de aprobarla.",
        "back": "Volver al siguiente cambio",
        "ask_label": "Pregunta al asistente",
        "ask_button": "Preguntar",
        "ask_failed": "El asistente no pudo responder en este momento.",
        "footer": "Fleetwatch for Epiphan Edge · v0.2, en desarrollo · not an officially supported Epiphan product",
    },
}

_STYLE = """
:root { --bg:#f6f8fa; --card:#fff; --fg:#1f2328; --muted:#57606a; --line:#d0d7de; --warn:#9a6700; --box:#fff8c5; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0d1117; --card:#161b22; --fg:#f0f6fc; --muted:#9198a1; --line:#30363d; --warn:#d29922;
    --box:#272115; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
  font: 17px/1.5 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 24px 16px 48px; }
h1 { font-size: 26px; margin: 0 0 4px; }
h2 { font-size: 21px; margin: 0 0 6px; }
h3 { font-size: 15px; color: var(--muted); margin: 18px 0 6px; font-weight: 600; }
p.sub, p.muted { color: var(--muted); margin: 0 0 16px; }
p.warn, p.note { color: var(--warn); font-weight: 600; }
section.card, section.outcome { background: var(--card); border: 1px solid var(--line); border-radius: 12px;
  padding: 16px 18px; margin-top: 16px; }
section.reason { background: var(--box); border: 1px dashed var(--line); border-radius: 10px; padding: 10px 14px;
  margin-top: 18px; }
section.reason h3 { margin-top: 0; }
table { border-collapse: collapse; width: 100%; font-size: 15px; }
th, td { text-align: left; border-bottom: 1px solid var(--line); padding: 6px 8px; vertical-align: top; }
td code, p code { font: 14px ui-monospace, SFMono-Regular, Menlo, monospace; word-break: break-all; }
pre { margin:0; white-space: pre-wrap; word-wrap: break-word; font: 15px/1.5 ui-monospace, Menlo, monospace; }
div.actions { display:flex; flex-wrap:wrap; gap:12px; margin-top: 20px; }
button { font: inherit; padding: 12px 18px; border-radius: 10px; border: 1px solid var(--line);
  background: var(--card); color: var(--fg); cursor: pointer; min-height: 48px; }
button.deny { border-width: 2px; font-weight: 600; }
input[type=text], input[type=password] { font: inherit; flex: 1 1 260px; padding: 12px 14px; border-radius: 10px;
  border: 1px solid var(--line); background: var(--card); color: var(--fg); min-height: 48px; }
form.row { display:flex; flex-wrap:wrap; gap:10px; margin: 0; }
footer { color: var(--muted); font-size: 14px; margin-top: 28px; }
"""
