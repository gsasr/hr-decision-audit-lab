"""Start one disposable HydraDB 0.6.0 node, bound to loopback only."""
import http.client
import os
import secrets
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from tools.prepare_hydradb import FILES, verify

RUNTIME = Path(__file__).resolve().parents[2] / ".hydra"
HOST = "127.0.0.1"
BOLT, HTTP, ADMIN = 7687, 8443, 9090


def runtime_ready():
    return all((RUNTIME / name).is_file() for _, _, name, _ in FILES)


def startup_error(log, token):
    # Bound the diagnostic and strip the temporary authentication token.
    log.seek(max(0, log.seek(0, os.SEEK_END) - 8192))
    tail = log.read().decode("utf-8", "replace").replace(token, "[redacted]")
    return "\n".join(tail.splitlines()[-6:]) or "No process output. Check Linux runtime libraries."


def wait_for_node(proc):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"graph-node exited during startup ({proc.returncode}).")
        conn = http.client.HTTPConnection(HOST, ADMIN, timeout=0.5)
        try:
            conn.request("GET", "/readyz")
            if conn.getresponse().status == 200:
                with socket.create_connection((HOST, BOLT), timeout=0.5):
                    if proc.poll() is None:
                        return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(0.2)
    raise TimeoutError("HydraDB did not pass both /readyz and Bolt checks.")


@contextmanager
def local_node():
    if not runtime_ready():
        raise FileNotFoundError("First run python tools/prepare_hydradb.py on Linux x86-64.")
    for _, _, name, digest in FILES:
        verify(RUNTIME / name, digest)
    # On Linux, create_server tolerates TIME_WAIT but rejects an active listener.
    for port in (BOLT, HTTP, ADMIN):
        with socket.create_server((HOST, port)):
            pass
    with tempfile.TemporaryDirectory(prefix="hr-audit-") as tmp:
        root = Path(tmp)
        for directory in ("store", "cache"):
            (root / directory).mkdir()
        token = secrets.token_hex(24)
        secret = root / "token"
        secret.touch(mode=0o600)
        secret.write_text(token + "\n", encoding="ascii")
        env = dict(
            PATH=os.defpath,
            LD_LIBRARY_PATH=str(RUNTIME), CLOUD_PROVIDER="local", LOCAL_PATH=str(root / "store"),
            GRAPH_DATA_CACHE_DIR=str(root / "cache"), GRAPH_AUTH_TOKEN_FILE=str(secret),
            GRAPH_NAMESPACE="default", GRAPH_ID="default", GRAPH_NODE_ID="node-0",
            GRAPH_CELL_ID="cell-0", GRAPH_CELLS="cell-0", GRAPH_ALLOW_PLAINTEXT="true",
            GRAPH_BOLT_ADDR=f"{HOST}:{BOLT}", GRAPH_HTTP_ADDR=f"{HOST}:{HTTP}",
            GRAPH_ADMIN_ADDR=f"{HOST}:{ADMIN}", GRAPH_ADVERTISED_BOLT_ADDR=f"{HOST}:{BOLT}",
            GRAPH_BOLT_NODE_ADDRESSES=f"node-0={HOST}:{BOLT}", GRAPH_USAGE_REPORT_ENABLED="false",
            GRAPH_CYPHER_ENGINE="experimental", RUST_MIN_STACK="33554432",
        )
        with (root / "node.log").open("w+b") as log:
            proc = subprocess.Popen([RUNTIME / "graph-node"], env=env, cwd=tmp,
                                    stdout=log, stderr=subprocess.STDOUT)
            try:
                try:
                    wait_for_node(proc)
                except (RuntimeError, TimeoutError) as exc:
                    raise RuntimeError(f"{exc}\n{startup_error(log, token)}") from exc
                yield f"bolt://{HOST}:{BOLT}", ("neo4j", token)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
