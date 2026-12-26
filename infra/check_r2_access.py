"""The R2 access check (F05-T04 AC3): what each writer token may do in each of the three buckets.

Each token writes, reads and deletes a probe key in each bucket, and the script prints one line per token,
bucket and operation: `allowed`, `denied` (R2's AccessDenied) or the error's class. It never prints a key or a
secret. Expected: the data writer is allowed only in zorzo-data, the backup writer only in zorzo-backups, and
both are denied in zorzo-tfstate. It exits 0 when every result is the expected one, 1 otherwise.

Run on the VPS from /opt/zorzo-api, in the backup image (boto3 and the core's R2 client), with the env file's
values passed in by name, never on the command line (infra/AGENTS.md, "R2 access check"):

    set -a; . infra/.env; set +a
    docker compose -f infra/compose.production.yaml run --rm --no-deps -T \\
        -v "$PWD/infra/check_r2_access.py:/app/check_r2_access.py:ro" \\
        -e R2_DATA_WRITER_ACCESS_KEY_ID -e R2_DATA_WRITER_SECRET_ACCESS_KEY -e DATA_BUCKET \\
        --entrypoint python backup check_r2_access.py
"""

import os
import sys
import uuid
from collections.abc import Callable
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError
from rag_core.adapters.r2 import s3_client

STATE_BUCKET = "zorzo-tfstate"  # Terraform's state (infra/terraform/versions.tf)
PROBE_PREFIX = "access-check/"
PROBE_BODY = b"zorzo access check"
DENIED = "AccessDenied"
# Each token's variables, and the bucket variable it may write.
TOKENS = {
    "data writer": ("R2_DATA_WRITER_ACCESS_KEY_ID", "R2_DATA_WRITER_SECRET_ACCESS_KEY", "DATA_BUCKET"),
    "backup writer": (
        "R2_BACKUP_WRITER_ACCESS_KEY_ID",
        "R2_BACKUP_WRITER_SECRET_ACCESS_KEY",
        "BACKUP_BUCKET",
    ),
}
BUCKET_VARIABLES = ("DATA_BUCKET", "BACKUP_BUCKET")


def attempt(call: Callable[[], Any]) -> str:
    """`allowed`, `denied`, or the error's code or class: never its message, which may quote the request."""
    try:
        call()
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", type(exc).__name__))
        return "denied" if code == DENIED else code
    except BotoCoreError as exc:
        return type(exc).__name__
    return "allowed"


def probe(client: Any, bucket: str) -> dict[str, str]:
    """Write, read and delete one probe key; each operation's result."""
    key = f"{PROBE_PREFIX}{uuid.uuid4().hex}"
    return {
        "write": attempt(lambda: client.put_object(Bucket=bucket, Key=key, Body=PROBE_BODY)),
        "read": attempt(lambda: client.get_object(Bucket=bucket, Key=key)["Body"].read()),
        "delete": attempt(lambda: client.delete_object(Bucket=bucket, Key=key)),
    }


def main() -> int:
    names = ("R2_ENDPOINT", *BUCKET_VARIABLES, *(v for t in TOKENS.values() for v in t[:2]))
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        print(f"check_r2_access: set {', '.join(missing)} (infra/.env)", file=sys.stderr)
        return 1
    buckets = [os.environ[name] for name in BUCKET_VARIABLES] + [STATE_BUCKET]
    as_expected = True
    for token, (key_id, secret, own) in TOKENS.items():
        client = s3_client(os.environ["R2_ENDPOINT"], os.environ[key_id], os.environ[secret])
        for bucket in buckets:
            expected = "allowed" if bucket == os.environ[own] else "denied"
            for operation, result in probe(client, bucket).items():
                as_expected &= result == expected
                verdict = "" if result == expected else f"  (expected {expected})"
                print(f"{token:<14} {bucket:<16} {operation:<7} {result}{verdict}")
    print("access check: " + ("as expected" if as_expected else "NOT as expected"))
    return 0 if as_expected else 1


if __name__ == "__main__":
    sys.exit(main())
