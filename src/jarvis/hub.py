"""Resolve public GGUF files and verify downloads before installing them."""

import hashlib
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field, ValidationError

HUB = "https://huggingface.co"
REPO = re.compile(r"[\w-]+/[\w-][\w.-]{0,95}", re.ASCII)
CHUNK = 256 * 1024


class HubError(ValueError):
    """Safe, actionable text suitable for the Models page."""


class Blob(BaseModel):
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class Entry(BaseModel):
    rfilename: str
    size: int = Field(gt=8)
    lfs: Blob


class RepoInfo(BaseModel):
    sha: str = Field(pattern=r"^[a-f0-9]{40}$")
    siblings: list[dict]


@dataclass(frozen=True)
class ModelFile:
    repo: str
    revision: str
    path: str
    size: int
    digest: str

    @property
    def label(self) -> str:
        units = (
            f"{self.size / 1e9:.2f} GB"
            if self.size >= 10**9
            else f"{self.size / 1e6:.1f} MB"
        )
        return f"{self.path}   ·   {units}"

    @property
    def url(self) -> str:
        return f"{HUB}/{self.repo}/resolve/{self.revision}/{quote(self.path)}"

    @property
    def filename(self) -> str:
        # Never treat remote paths as local paths or Windows device names.
        stem = re.sub(r"[^a-zA-Z0-9_.-]", "_", self.path.split("/")[-1][:-5])[-88:]
        return f"hf-{stem}-{self.digest[:12]}.gguf"


def validate_url(request: httpx.Request) -> None:
    host = request.url.host
    if (
        request.url.scheme != "https"
        or request.url.port not in (None, 443)
        or not (
            host in {"huggingface.co", "hf.co"}
            or host.endswith((".huggingface.co", ".hf.co"))
        )
    ):
        raise HubError("Unexpected redirect. Only Hugging Face downloads are allowed.")


def client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(25, connect=10),
        follow_redirects=True,
        trust_env=False,
        event_hooks={"request": [validate_url]},
    )


def check_status(response: httpx.Response) -> None:
    if response.status_code in (401, 403):
        raise HubError(
            "Check the ID. Private or gated repositories need manual download into the Jarvis models folder."
        )
    if response.status_code == 404:
        raise HubError(
            "Repository or file not found. Check the ID and find files again."
        )
    if response.status_code == 429:
        raise HubError("Hugging Face rate limit reached. Try again later.")
    response.raise_for_status()


def lookup(repo: str, session: httpx.Client) -> list[ModelFile]:
    repo = repo.strip()
    if not REPO.fullmatch(repo) or ".." in repo or repo.endswith("."):
        raise HubError("Enter a Hugging Face ID such as Qwen/Qwen3-4B-GGUF.")
    response = session.get(f"{HUB}/api/models/{repo}", params={"blobs": "true"})
    check_status(response)
    try:
        data = RepoInfo.model_validate_json(response.content)
    except ValidationError as exc:
        raise HubError("Hugging Face returned incomplete model information.") from exc
    files = []
    for raw in data.siblings:
        try:
            entry = Entry.model_validate(raw)
        except ValidationError:
            continue
        name = entry.rfilename
        if (
            not name.lower().endswith(".gguf")
            or any(p in {"", ".", ".."} for p in name.split("/"))
            or "\\" in name
        ):
            continue
        if re.search(
            r"mmproj|projector|imatrix|tokenizer|ggml-vocab|-\d+-of-\d+\.gguf$|[\x00-\x1f]",
            name,
            re.IGNORECASE,
        ):
            continue
        files.append(ModelFile(repo, data.sha, name, entry.size, entry.lfs.sha256))
    if not files:
        raise HubError(
            "No single-file GGUF with a published SHA-256 found. Split models and projectors are excluded."
        )
    return sorted(files, key=lambda f: ("q4_k_m" not in f.path.lower(), f.size, f.path))


def install(
    item: ModelFile,
    folder: Path,
    session: httpx.Client,
    stopped: Callable[[], bool],
    progress: Callable[[int], None],
) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / item.filename
    if target.is_symlink():
        raise HubError("Choose a regular file in the local models folder.")
    if target.exists():
        with target.open("rb") as src:
            if src.read(4) == b"GGUF":
                src.seek(0)
                if hashlib.file_digest(src, "sha256").hexdigest() == item.digest:
                    return target
        raise HubError("A different local file has this name. Move it before retrying.")
    if shutil.disk_usage(folder).free < item.size + 64 * 1024**2:
        raise HubError("Not enough free space in the local models folder.")
    digest = hashlib.sha256()
    total = 0
    last = 0.0
    with NamedTemporaryFile(
        dir=folder, suffix=".partial", delete_on_close=False
    ) as out:
        with session.stream("GET", item.url) as response:
            check_status(response)
            for chunk in response.iter_bytes(CHUNK):
                if stopped():
                    raise HubError("Download cancelled.")
                if not total and chunk[:4] != b"GGUF":
                    raise HubError("Invalid GGUF header. No model was installed.")
                total += len(chunk)
                if total > item.size:
                    raise HubError("Download exceeded the expected size.")
                digest.update(chunk)
                out.write(chunk)
                if time.monotonic() - last >= 0.2:
                    progress(min(99, total * 100 // item.size))
                    last = time.monotonic()
        if total != item.size or digest.hexdigest() != item.digest:
            raise HubError("Size or SHA-256 verification failed. Please retry.")
        out.close()
        if stopped():
            raise HubError("Download cancelled.")
        # Windows rename fails if a file appeared while downloading.
        Path(out.name).rename(target)
    progress(100)
    return target


def local_models(folder: Path) -> list[Path]:
    return sorted(
        (f for f in folder.glob("*.gguf") if f.is_file() and not f.is_symlink()),
        key=lambda f: f.name.casefold(),
    )
