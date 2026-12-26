"""moto's S3 server on a free 127.0.0.1 port, standing in for R2 (LLD "10. Development environment",
DataPublisher; F05-T04).

The R2 adapter is boto3, so the tests run it against a real S3 API in the pytest process: moto's
`ThreadedMotoServer`, which checks the SigV4 and the XML boto3 really sends. Its recorder keeps one JSON line
per request, in order, which is how a test sees the order of the writes.

Production refuses an R2 endpoint that isn't `https`, so a production-mode command gets the server over TLS
(owner's decision, 2026-12-26): a self-signed certificate made once per test session in pytest's temporary
folder (`make_tls`, the `s3_tls` fixture), which the command trusts through `AWS_CA_BUNDLE`.

moto's backends and its recorder are process-wide: one server runs at a time in a test process, and each start
empties both.
"""

import atexit
import datetime
import ipaddress
import json
import logging
import os
import shutil
import ssl
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Any
from urllib.parse import urlsplit

import boto3
import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

# Any values: moto accepts every key pair, and the real ones never reach a test.
ACCESS_KEY_ID = "test-access-key-id"
SECRET_ACCESS_KEY = "test-secret-access-key"
# moto's `create_bucket` needs a real region; R2's clients use `auto`, which moto also serves.
BUCKET_REGION = "us-east-1"
LOOPBACK = "127.0.0.1"
FREE_PORT = 0
MOTO_API_TIMEOUT_S = 5.0
RECORDER_ENV = "MOTO_RECORDER_FILEPATH"
CA_BUNDLE_ENV = "AWS_CA_BUNDLE"  # botocore's variable for a certificate bundle to trust
CERT_DAYS = 1
CERT_FILE = "s3-cert.pem"
KEY_FILE = "s3-key.pem"


def _recording_path() -> None:
    """Points moto's recorder at a file of this process's own, before moto is imported: the recorder reads the
    variable once, when moto builds it."""
    if RECORDER_ENV in os.environ:
        return
    folder = Path(tempfile.mkdtemp(prefix="zorzo-moto-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    os.environ[RECORDER_ENV] = str(folder / "recording.jsonl")


@dataclass(frozen=True)
class S3Tls:
    """The TLS server's certificate (what a client trusts) and its context."""

    cert: Path
    context: ssl.SSLContext


def make_tls(folder: Path) -> S3Tls:
    """A self-signed certificate for 127.0.0.1 and its key, written to `folder`, and the server's context."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, LOOPBACK)])
    now = datetime.datetime.now(datetime.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(days=CERT_DAYS))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(LOOPBACK))]), False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    folder.mkdir(parents=True, exist_ok=True)
    cert_path, key_path = folder / CERT_FILE, folder / KEY_FILE
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_path, key_path)
    return S3Tls(cert_path, context)


@dataclass(frozen=True)
class Recorded:
    method: str
    path: str  # the URL's path, `/<bucket>/<key>`


class S3Server:
    """moto's S3 API with `buckets` created, started by `with`; `endpoint` is its URL. With `tls`, it serves
    `https` (`ca_bundle` is the certificate to trust). With `record`, moto's recorder keeps every request the
    code under test sends, for `requests()`."""

    def __init__(self, buckets: Iterable[str], tls: S3Tls | None = None, record: bool = False) -> None:
        self.buckets = list(buckets)
        self.ca_bundle = tls.cert if tls else None
        self._context = tls.context if tls else None
        self.record = record
        self._server: Any = None
        self.endpoint = ""

    def __enter__(self) -> "S3Server":
        _recording_path()
        logging.getLogger("werkzeug").setLevel(logging.WARNING)  # a line per request otherwise
        # After the recorder's path is set.
        from moto.moto_server.werkzeug_app import (
            DomainDispatcherApplication,
            MotoRequestHandler,
            create_backend_app,
        )
        from moto.server import ThreadedMotoServer
        from werkzeug.serving import make_server

        context = self._context

        class Server(ThreadedMotoServer):
            """`ThreadedMotoServer` with an optional TLS context, which it doesn't take."""

            def _server_entry(self) -> None:
                app = DomainDispatcherApplication(create_backend_app)
                self._server = make_server(
                    self._ip_address,
                    self._port,
                    app,
                    True,
                    request_handler=MotoRequestHandler,
                    ssl_context=context,
                )
                self._server_ready_event.set()
                self._server.serve_forever()

        self._server = Server(ip_address=LOOPBACK, port=FREE_PORT, verbose=False)
        self._server.start()
        host, port = self._server.get_host_and_port()
        self.endpoint = f"{'https' if context else 'http'}://{host}:{port}"
        self._moto_api("reset")  # the backends are process-wide: a previous test's buckets go
        creator = self.client(region=BUCKET_REGION)
        for bucket in self.buckets:
            creator.create_bucket(Bucket=bucket)
        if self.record:
            self._moto_api("recorder/reset-recording")
            self._moto_api("recorder/start-recording")  # only what the code under test sends
        return self

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        if self.record:
            self._moto_api("recorder/stop-recording")
        self._server.stop()

    def _verify(self) -> str | bool:
        return str(self.ca_bundle) if self.ca_bundle else True

    def _moto_api(self, action: str, method: str = "POST") -> str:
        verify = ssl.create_default_context(cafile=self.ca_bundle) if self.ca_bundle else True
        response = httpx.request(
            method, f"{self.endpoint}/moto-api/{action}", timeout=MOTO_API_TIMEOUT_S, verify=verify
        )
        response.raise_for_status()
        return response.text

    def client(self, region: str = "auto") -> Any:
        """A boto3 client on the server, for the test's own reads."""
        return boto3.client(
            "s3",
            endpoint_url=self.endpoint,
            region_name=region,
            aws_access_key_id=ACCESS_KEY_ID,
            aws_secret_access_key=SECRET_ACCESS_KEY,
            verify=self._verify(),
        )

    def requests(self) -> list[Recorded]:
        """Every request since the start, in order (with `record`)."""
        assert self.record, "start the server with record=True to read its requests"
        text = self._moto_api("recorder/download-recording", method="GET")
        entries = [json.loads(line) for line in text.splitlines() if line.strip()]
        return [Recorded(e["method"], urlsplit(e["url"]).path) for e in entries]

    def env(self, prefix: str) -> dict[str, str]:
        """The endpoint and an access key an app reads, the key's variables named from `prefix`
        (`R2_DATA_WRITER`, `R2_BACKUP_WRITER`), plus the certificate to trust over TLS."""
        return {
            "R2_ENDPOINT": self.endpoint,
            f"{prefix}_ACCESS_KEY_ID": ACCESS_KEY_ID,
            f"{prefix}_SECRET_ACCESS_KEY": SECRET_ACCESS_KEY,
            **({CA_BUNDLE_ENV: str(self.ca_bundle)} if self.ca_bundle else {}),
        }

    def get(self, bucket: str, key: str) -> tuple[bytes, str]:
        """An object's bytes and its stored `Content-Type`."""
        found = self.client().get_object(Bucket=bucket, Key=key)
        return found["Body"].read(), str(found["ContentType"])

    def keys(self, bucket: str) -> list[str]:
        listed = self.client().list_objects_v2(Bucket=bucket)
        return sorted(item["Key"] for item in listed.get("Contents", []))
