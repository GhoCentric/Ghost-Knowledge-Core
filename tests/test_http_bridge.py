import json

from integration.http_bridge import handle_command_bytes
from integration.reference_bridge import ReferenceBridge


def test_http_bridge_preserves_state_across_commands():
    bridge = ReferenceBridge()

    status, payload = handle_command_bytes(
        bridge,
        b'{"op":"fact","fact_id":"f1","subject":"s","predicate":"p","value":"v"}',
    )
    assert status == 200
    assert json.loads(payload)["ok"] is True

    status, payload = handle_command_bytes(
        bridge,
        b'{"op":"observe","actor":"a","fact_id":"f1","details":{"shirt":"blue"}}',
    )
    assert status == 200
    assert json.loads(payload)["result"]["record_id"] == "obs_000001"

    status, payload = handle_command_bytes(
        bridge,
        b'{"op":"records_for_fact","actor":"a","fact_id":"f1"}',
    )
    assert status == 200
    assert json.loads(payload)["result"]["records"][0]["details"] == {"shirt": "blue"}


def test_http_bridge_returns_structured_errors():
    bridge = ReferenceBridge()

    status, payload = handle_command_bytes(bridge, b"{bad")
    assert status == 400
    assert json.loads(payload)["ok"] is False

    status, payload = handle_command_bytes(bridge, b"\xff")
    assert status == 400
    assert json.loads(payload)["ok"] is False

    status, payload = handle_command_bytes(
        bridge,
        b'{"op":"records_for_fact","actor":"a","fact_id":"missing"}',
    )
    assert status == 400
    body = json.loads(payload)
    assert body["ok"] is False
    assert body["error"]["type"] == "BridgeError"


def test_http_handler_real_loopback_success_and_error_paths():
    import http.client
    from http.server import ThreadingHTTPServer
    import socket
    import threading

    from integration.http_bridge import make_handler

    bridge = ReferenceBridge()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bridge))
    host, port = server.server_address

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        connection = http.client.HTTPConnection(host, port, timeout=2)

        connection.request(
            "POST",
            "/command",
            body=b'{"op":"fact","fact_id":"f1","subject":"s","predicate":"p","value":"v"}',
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        assert response.status == 200
        assert json.loads(response.read())["ok"] is True

        connection.request(
            "POST",
            "/missing",
            body=b"{}",
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        assert response.status == 404
        response.read()
        connection.close()

        # Missing Content-Length -> 411.
        with socket.create_connection((host, port), timeout=2) as sock:
            sock.sendall(
                b"POST /command HTTP/1.1\r\n"
                + f"Host: {host}:{port}\r\n".encode()
                + b"Connection: close\r\n\r\n"
            )
            data = sock.recv(4096)
            assert b" 411 " in data

        # Invalid Content-Length -> 400.
        with socket.create_connection((host, port), timeout=2) as sock:
            sock.sendall(
                b"POST /command HTTP/1.1\r\n"
                + f"Host: {host}:{port}\r\n".encode()
                + b"Content-Length: nope\r\n"
                + b"Connection: close\r\n\r\n"
            )
            data = sock.recv(4096)
            assert b" 400 " in data
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_http_handler_log_message_is_intentionally_silent():
    from integration.http_bridge import make_handler

    handler_type = make_handler(ReferenceBridge())
    assert handler_type.log_message(None, "ignored %s", "value") is None


def test_http_bridge_serve_constructs_server_and_runs_forever(monkeypatch, capsys):
    import integration.http_bridge as module

    calls = {}

    class FakeServer:
        def __init__(self, address, handler):
            calls["address"] = address
            calls["handler"] = handler

        def serve_forever(self):
            calls["served"] = True

    monkeypatch.setattr(module, "ThreadingHTTPServer", FakeServer)

    module.serve("127.0.0.1", 9999)

    assert calls["address"] == ("127.0.0.1", 9999)
    assert calls["served"] is True
    assert "GHOST_HTTP_BRIDGE=http://127.0.0.1:9999/command" in capsys.readouterr().out


def test_http_bridge_direct_script_entry(monkeypatch, capsys):
    import http.server
    import runpy

    calls = {}

    class FakeServer:
        def __init__(self, address, handler):
            calls["address"] = address
            calls["handler"] = handler

        def serve_forever(self):
            calls["served"] = True

    monkeypatch.setattr(http.server, "ThreadingHTTPServer", FakeServer)

    runpy.run_path(
        str(
            __import__("pathlib").Path(__file__).resolve().parents[1]
            / "integration"
            / "http_bridge.py"
        ),
        run_name="__main__",
    )

    assert calls["address"] == ("127.0.0.1", 8765)
    assert calls["served"] is True
    assert "GHOST_HTTP_BRIDGE=http://127.0.0.1:8765/command" in capsys.readouterr().out
