import hashlib
import json
import time
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_DOWNLOAD = 64 * 1024 * 1024


def atomic_write(path: Path, body: bytes):
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(body)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class Cache:
    def __init__(self, directory: Path, *, offline=False, refresh=False):
        self.directory = directory
        self.offline = offline
        self.refresh = refresh
        self.last_request = {}

    def fetch(self, url: str):
        request = Request(url, headers={"User-Agent": "EcoSim environmental research ingest/1.0"})
        if request.type != "https" or not request.host or "@" in request.host:
            raise ValueError("Use an HTTPS source without credentials")
        key = hashlib.sha256(url.encode()).hexdigest()
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / key
        metadata = path.with_suffix(".json")
        cached = None
        if path.exists() and metadata.exists():
            cached = json.loads(metadata.read_bytes())
            body = path.read_bytes()
            if cached["sha256"] != hashlib.sha256(body).hexdigest():
                raise ValueError("Cached artifact checksum mismatch")
            if self.offline or not self.refresh:
                return body, date.fromisoformat(cached["retrieved"])
            for name, header in (("etag", "If-None-Match"), ("modified", "If-Modified-Since")):
                if cached.get(name):
                    request.add_header(header, cached[name])
        if self.offline:
            raise FileNotFoundError(f"No cached artifact for {url}")
        for attempt in range(4):
            time.sleep(max(0, 2 - (time.monotonic() - self.last_request.get(request.host, 0))))
            self.last_request[request.host] = time.monotonic()
            try:
                with urlopen(request, timeout=45) as response:
                    body = response.read(MAX_DOWNLOAD + 1)
                    if len(body) > MAX_DOWNLOAD:
                        raise ValueError("Download exceeds 64 MiB")
                    retrieved = date.today()
                    details = {"retrieved": retrieved.isoformat(), "sha256": hashlib.sha256(body).hexdigest(),
                               "etag": response.headers.get("ETag"), "modified": response.headers.get("Last-Modified")}
                atomic_write(path, body)
                atomic_write(metadata, json.dumps(details).encode())
                return body, retrieved
            except HTTPError as exc:
                if exc.code == 304 and cached:
                    return body, date.fromisoformat(cached["retrieved"])
                if exc.code not in {429, 500, 502, 503, 504} or attempt == 3:
                    raise
                retry = exc.headers.get("Retry-After")
                if retry:
                    wait = int(retry) if retry.isdecimal() else parsedate_to_datetime(retry).timestamp() - time.time()
                    if wait > 120:
                        raise RuntimeError("Source requested a delay above 120 seconds. Retry later.") from exc
                    time.sleep(max(0, wait))
                    continue
            except (URLError, TimeoutError):
                if attempt == 3:
                    raise
            time.sleep(2 ** attempt)
