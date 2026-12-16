"""Minimal MQTT 3.1.1 client for Anycubic Cloud telemetry."""
from __future__ import annotations
import logging
from .storage import DATA_DIR
import base64, hashlib, json, os, socket, ssl, struct, threading

BROKER = "mqtt-universe.anycubic.com"
# Public AC Root CA served by the broker. Its RSA public key also encrypts the login.
_BROKER_CA = """-----BEGIN CERTIFICATE-----
MIIECDCCAvCgAwIBAgIBATANBgkqhkiG9w0BAQsFADCBmzELMAkGA1UEBhMCQ04x
EjAQBgNVBAgMCUd1YW5nZG9uZzERMA8GA1UEBwwIU2hlbnpoZW4xETAPBgNVBAoM
CEFueWN1YmljMREwDwYDVQQLDAhBbnljdWJpYzETMBEGA1UEAwwKQUMgUm9vdCBD
QTEqMCgGCSqGSIb3DQEJARYbYW55Y3ViaWNfY2xvdWRAYW55Y3ViaWMuY29tMCAX
DTIzMDcxMjA2NDgwNVoYDzIxMjMwNzEzMDY0ODA1WjCBmzELMAkGA1UEBhMCQ04x
EjAQBgNVBAgMCUd1YW5nZG9uZzERMA8GA1UEBwwIU2hlbnpoZW4xETAPBgNVBAoM
CEFueWN1YmljMREwDwYDVQQLDAhBbnljdWJpYzETMBEGA1UEAwwKQUMgUm9vdCBD
QTEqMCgGCSqGSIb3DQEJARYbYW55Y3ViaWNfY2xvdWRAYW55Y3ViaWMuY29tMIIB
IjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAn2Kpx1AzT2Df1kf1MImTdqCg
q5JDGdFTMw/Mx4TN6+oYUQyVUcSs8j+EPFlaCja7t9nXoNLrfS26PwdDzJEt+wVD
CdoWvNxuie+0w2Zk8lpRHn76z+waTONO3OLaneWe0xINNMtAqmuV0w2HSoNmvrLq
J7iO8moNeUO92fHUAnwkrNCtKeWpB80DLdVJBZRUeiL7KKH+7ud343KcfWLpC5cj
9RyZYVCEShwY9/tPN40Jg+jk43JiFbu5ruAMPuUWn5Iy/6ENnyBKk21uYxED3y/O
KNVJyl8+fZMgZriCzIP2YsU52O7nbr2iWytA1a1ZTIyiUPpGYQSYY8PSV7vwxwID
AQABo1MwUTAdBgNVHQ4EFgQUJZA6qRREX697ta0fYDWzSrYKxyIwHwYDVR0jBBgw
FoAUJZA6qRREX697ta0fYDWzSrYKxyIwDwYDVR0TAQH/BAUwAwEB/zANBgkqhkiG
9w0BAQsFAAOCAQEALPq1pVM6KjsJJx2Dk12JEN3AdYjj6oBKTBOYm1GvuuY+zN/a
ZTCuNADJQHg/UUypx5ZygJudIkDcLLmYPv99C+kNacbPIl6BqUQUEo4qNuxHqvCT
d48HMO6dngGY98pjBzHfHUH25LLAb0I/BqIx++XgZK/u7hea7xOkcBi11gpSplnj
Bzf3h7gl9iGr+FEAWmZAKVyNXZ9tMsf5AEJVgfaDG6UXyPKeMhO6zVC58quArL5r
LXVIJknBKbtnQ9n3qqExNyBWsvkQxgD+o07rZzdehnExZ5+LjeF6ktyP0e7BgFqW
mqBFWhzKUShFFw+6tjt9piDil2agec2b2JEEuA==
-----END CERTIFICATE-----"""
_BROKER_KEY = base64.b64decode(
    "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAn2Kpx1AzT2Df1kf1MImT"
    "dqCgq5JDGdFTMw/Mx4TN6+oYUQyVUcSs8j+EPFlaCja7t9nXoNLrfS26PwdDzJEt"
    "+wVDCdoWvNxuie+0w2Zk8lpRHn76z+waTONO3OLaneWe0xINNMtAqmuV0w2HSoNm"
    "vrLqJ7iO8moNeUO92fHUAnwkrNCtKeWpB80DLdVJBZRUeiL7KKH+7ud343KcfWLp"
    "C5cj9RyZYVCEShwY9/tPN40Jg+jk43JiFbu5ruAMPuUWn5Iy/6ENnyBKk21uYxED"
    "3y/OKNVJyl8+fZMgZriCzIP2YsU52O7nbr2iWytA1a1ZTIyiUPpGYQSYY8PSV7vw"
    "xwIDAQAB",
    validate=True,
)


def _broker_context():
    # Only the broker uses a SHA-1 signed chain. Trust its dedicated root,
    # require a matching hostname and restrict TLS 1.2 suites to ECDHE + AEAD.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_verify_locations(cadata=_BROKER_CA)
    ctx.set_ciphers("ECDHE+AESGCM:ECDHE+CHACHA20:@SECLEVEL=0")
    return ctx


_MODULUS_MARKER = b"\x02\x82\x01\x01\x00"

def _rsa_encrypt(message):
    # The embedded key is the public broker key; no private material is stored.
    marker = _BROKER_KEY.find(_MODULUS_MARKER)
    if marker < 0:
        raise ValueError("Invalid broker public key")
    n = int.from_bytes(_BROKER_KEY[marker + len(_MODULUS_MARKER):marker + len(_MODULUS_MARKER) + 256], "big")
    e = 65537
    ps_length = 256 - len(message) - 3
    if ps_length < 8:
        raise ValueError("MQTT credential payload is too large")
    block = b"\x00\x02"
    while len(block) < ps_length + 2:
        block += os.urandom(1).replace(b"\x00", b"\x01")
    encoded = block + b"\x00" + message
    return pow(int.from_bytes(encoded, "big"), e, n).to_bytes(256, "big")

def _s(value):
    raw = value.encode(); return struct.pack("!H", len(raw)) + raw

def _remaining(n):
    out = bytearray()
    while True:
        d, n = n % 128, n // 128
        out.append(d | (128 if n else 0))
        if not n: return bytes(out)

def _packet(sock, head=None):
    if head is None:
        head = sock.recv(1)
    if not head:
        raise ConnectionError("MQTT connection closed")
    multiplier = 1
    length = 0
    while True:
        raw = sock.recv(1)
        if not raw:
            raise ConnectionError("MQTT connection closed")
        byte = raw[0]
        length += (byte & 127) * multiplier
        if not byte & 128:
            break
        if multiplier >= 128 ** 3:
            raise ConnectionError("Invalid MQTT length")
        multiplier *= 128
    if length > 4 * 1024 * 1024:
        raise ConnectionError("Oversized MQTT packet")
    data = bytearray()
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            raise ConnectionError("MQTT connection closed")
        data += chunk
    return head[0] >> 4, bytes(data)

def _publish_payload(head, data):
    """Decode a QoS 0 PUBLISH from our QoS 0 subscription."""
    if head >> 4 != 3 or head & 0x06:
        raise ConnectionError("Unexpected MQTT publish QoS")
    if len(data) < 2:
        raise ConnectionError("Truncated MQTT message")
    length = struct.unpack("!H", data[:2])[0]
    if not length or length > len(data) - 2:
        raise ConnectionError("Invalid MQTT topic length")
    try:
        topic = data[2:2 + length].decode("utf-8")
    except UnicodeError as exc:
        raise ConnectionError("Invalid MQTT topic encoding") from exc
    if any(char in topic for char in ("\x00", "+", "#")):
        raise ConnectionError("Invalid MQTT topic")
    try:
        payload = json.loads(data[2 + length:].decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    return payload if isinstance(payload, dict) else None


def _connect(client_id, user, password):
    body = _s("MQTT") + bytes([4, 0xC2]) + struct.pack("!H", 45) + _s(client_id) + _s(user) + _s(password)
    return b"\x10" + _remaining(len(body)) + body

class MqttTelemetry:
    def __init__(self, token, email, machine_type, printer_key, on_state):
        self.token, self.email = token, email
        self.machine_type, self.printer_key, self.on_state = machine_type, printer_key, on_state
        self.stop_event = threading.Event()
        self.thread = None
        self._socket = None
        self.state = "connecting"

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        sock = self._socket
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                logging.debug("MQTT socket already disconnected")

    def _run(self):
        delay = 5
        while not self.stop_event.is_set():
            sock = None
            has_cert = False
            try:
                raw = self.token.encode()
                try:
                    encrypted = base64.b64encode(_rsa_encrypt(raw)).decode()
                except ValueError:
                    self.state = "auth"
                    logging.warning("Invalid MQTT credential payload")
                    return
                client = "web_" + hashlib.md5(raw).hexdigest()
                user = "user|web|" + self.email + "|" + hashlib.md5((client + encrypted + client).encode()).hexdigest()
                ctx = _broker_context()
                ca = DATA_DIR / "mqtt-ca.pem"
                try:
                    cert = DATA_DIR / "mqtt-client.pem"
                    has_cert = cert.is_file()
                    if ca.is_file():
                        ctx.load_verify_locations(cafile=str(ca))
                    if has_cert:
                        key = DATA_DIR / "mqtt-client.key"
                        ctx.load_cert_chain(str(cert), keyfile=str(key) if key.is_file() else None, password=b"")
                except OSError:
                    self.state = "cert_load"
                    logging.warning("Cannot load MQTT certificate files")
                    self.stop_event.wait(30)
                    continue
                with socket.create_connection((BROKER, 8883), timeout=10) as tcp:
                    sock = ctx.wrap_socket(tcp, server_hostname=BROKER)
                self._socket = sock
                if self.stop_event.is_set():
                    return
                sock.sendall(_connect(client, user, encrypted))
                kind, connack = _packet(sock)
                if kind == 2 and len(connack) == 2 and connack[1] in (4, 5):
                    self.state = "auth"
                    return
                if kind != 2 or len(connack) < 2 or connack[1] != 0:
                    raise ConnectionError("MQTT broker rejected the connection")
                topic = f"anycubic/anycubicCloud/v1/+/public/{self.machine_type}/{self.printer_key}/#"
                body = struct.pack("!H", 1) + _s(topic) + b"\0"
                sock.sendall(b"\x82" + _remaining(len(body)) + body)
                kind, ack = _packet(sock)
                if kind != 9 or len(ack) < 3 or ack[2] == 128:
                    raise ConnectionError("MQTT subscription rejected")
                self.state = "subscribed"
                sock.settimeout(20)
                waiting = False
                while not self.stop_event.is_set():
                    try:
                        head = sock.recv(1)
                    except socket.timeout:
                        if waiting:
                            raise ConnectionError("MQTT keepalive timeout")
                        waiting = True
                        sock.sendall(b"\xc0\0")
                        continue
                    kind, data = _packet(sock, head)
                    waiting = False
                    delay = 5
                    if kind != 3:
                        continue
                    payload = _publish_payload(head[0], data)
                    if payload is None or self.stop_event.is_set():
                        continue
                    try:
                        self.on_state(payload)
                    except Exception as exc:
                        logging.warning("Invalid MQTT update (%s)", type(exc).__name__)
            except OSError as exc:
                if isinstance(exc, ssl.SSLCertVerificationError):
                    self.state = "verify"
                elif isinstance(exc, ssl.SSLError):
                    reason = getattr(exc, "reason", None)
                    if not has_cert and reason == "TLSV13_ALERT_CERTIFICATE_REQUIRED":
                        self.state = "no_cert"
                    elif reason == "SSLV3_ALERT_HANDSHAKE_FAILURE":
                        self.state = "handshake" if has_cert else "handshake_no_cert"
                    else:
                        self.state = "tls"
                else:
                    self.state = "retry"
                if not self.stop_event.is_set():
                    logging.warning("MQTT unavailable (%s), retry in %ss", self.state, delay)
            finally:
                self._socket = None
                if sock is not None:
                    sock.close()
            self.stop_event.wait(delay)
            delay = min(delay * 2, 120)
