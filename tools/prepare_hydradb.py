"""Download only the pinned Linux/amd64 runtime. Never execute it here."""
import hashlib
import json
import platform
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

# ghcr.io/hydra-db/hydradb:0.6.0, Linux amd64 manifest
# sha256:c83ed38c3d3ea1c21f29cbcc4d9849dcb91d970d9903db5d80f917e8dd2fc069
SCOPE = "https://ghcr.io/token?service=ghcr.io&scope=repository:hydra-db/hydradb:pull"
BLOBS = "https://ghcr.io/v2/hydra-db/hydradb/blobs/sha256:"
FILES = [
    ("6e08cfb5aa426e7e1c6665f3a61aad7f89900a839c7bf4481184e4c141795665",
     "usr/lib/x86_64-linux-gnu/libgraphblas.so.7.4.0", "libgraphblas.so.7",
     "ec845172668f76e267d51401d313cba8bb99f06cf82e48ede37fa490f7ec820e"),
    ("e583985f3d68eeae244940bf9ec018f096d731ba43d4ffc700c205462a0b8ea6",
     "usr/local/bin/graph-node", "graph-node",
     "547bb2104a917be94db218c5e5bebd4b6e00f965b19202e1d058a69794936156"),
]


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path.name}")


def main():
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise SystemExit("This helper supports Linux x86-64 only.")
    dest = Path(__file__).resolve().parents[1] / ".hydra"
    if dest.exists():
        for _, _, name, digest in FILES:
            verify(dest / name, digest)
        print("Local HydraDB files already verified.")
        return
    with urlopen(SCOPE, timeout=30) as response:
        token = json.load(response)["token"]
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "runtime"
        folder.mkdir(mode=0o700)
        layer = Path(tmp) / "layer.tar.gz"
        for digest, member, name, file_hash in FILES:
            request = Request(BLOBS + digest)
            request.add_unredirected_header("Authorization", "Bearer " + token)
            with urlopen(request, timeout=150) as response, layer.open("wb") as out:
                shutil.copyfileobj(response, out)
            verify(layer, digest)
            with tarfile.open(layer) as archive:
                entry = archive.getmember(member)
                if not entry.isfile():
                    raise ValueError(f"Unexpected archive member {member}")
                with archive.extractfile(entry) as src, (folder / name).open("xb") as out:
                    shutil.copyfileobj(src, out)
            verify(folder / name, file_hash)
            print(f"{name} | verified SHA-256 {file_hash}")
        (folder / "graph-node").chmod(0o700)
        folder.rename(dest)


if __name__ == "__main__":
    main()
