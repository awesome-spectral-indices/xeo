"""Download and cache spectral response function CSV files."""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import warnings
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import pandas as pd
from platformdirs import user_cache_path


_CACHE_ENVIRONMENT_VARIABLE = "XEO_CACHE_DIR"
_DOWNLOAD_TIMEOUT_SECONDS = 30


def _safe_path_component(value: str, label: str) -> str:
    """Return a trusted single path component."""

    if not value or value in {".", ".."} or Path(value).name != value:
        raise ValueError(f"invalid {label}: {value!r}")
    return value


def _cache_root() -> Path:
    """Return the configurable per-user cache root."""

    configured = os.environ.get(_CACHE_ENVIRONMENT_VARIABLE)
    if configured:
        return Path(configured).expanduser()
    return user_cache_path("xeo")


def _srf_cache_path(
    catalogue_version: str,
    instrument_id: str,
    filename: str,
    sha256: str | None = None,
) -> Path:
    """Return the cache path for one instrument SRF.

    SRFs are cached by content when the catalogue provides a checksum, so a
    corrected CSV is downloaded again even if the catalogue version did not
    change. Older catalogues without checksums fall back to the version.
    """

    instrument = _safe_path_component(instrument_id, "instrument id")
    safe_filename = _safe_path_component(filename, "SRF filename")
    if sha256 is not None:
        key = _safe_path_component(sha256, "SRF checksum")
    else:
        key = _safe_path_component(catalogue_version, "catalogue version")
    return _cache_root() / "srf" / key / instrument / safe_filename


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_srf(
    path: Path,
    expected_bands: list[str] | None,
) -> pd.DataFrame:
    """Read and validate an SRF CSV."""

    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError(f"SRF CSV is empty: {path}")
    if "wavelength" not in frame.columns:
        raise ValueError(f"SRF CSV has no wavelength column: {path}")

    if expected_bands is not None:
        response_columns = [
            column for column in frame.columns if column != "wavelength"
        ]
        if response_columns != expected_bands:
            raise ValueError(
                "SRF columns do not match the instrument bands. "
                f"Expected {expected_bands}, found {response_columns}."
            )
    return frame


def _download_srf(
    url: str,
    destination: Path,
    expected_bands: list[str] | None,
    sha256: str | None,
) -> pd.DataFrame:
    """Download, validate, and atomically cache an SRF CSV.

    When the downloaded file does not match the catalogue checksum, it is
    returned with a warning but not cached.
    """

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None

    try:
        request = Request(url, headers={"User-Agent": "xeo"})
        with urlopen(request, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=f".{destination.name}.",
                suffix=".part",
                dir=destination.parent,
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                shutil.copyfileobj(response, temporary)

        frame = _read_srf(temporary_path, expected_bands)
        if sha256 is not None and _sha256(temporary_path) != sha256:
            warnings.warn(
                f"The SRF at {url} differs from the version referenced by the "
                "local catalogue. It was used but not cached. Run "
                "xeo.catalogue.update() to get the current catalogue.",
                UserWarning,
                stacklevel=4,
            )
            return frame

        os.replace(temporary_path, destination)
        temporary_path = None
        return frame
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def load_srf(
    *,
    url: str,
    filename: str,
    catalogue_version: str,
    instrument_id: str,
    expected_bands: list[str] | None,
    sha256: str | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Return an SRF from the cache, downloading it when necessary."""

    parsed_url = urlparse(url)
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise ValueError(f"invalid SRF URL for {instrument_id}: {url!r}")

    cache_path = _srf_cache_path(
        catalogue_version,
        instrument_id,
        filename,
        sha256,
    )
    if cache_path.is_file() and not refresh:
        try:
            if sha256 is not None and _sha256(cache_path) != sha256:
                raise ValueError("cached SRF checksum mismatch")
            return _read_srf(cache_path, expected_bands)
        except (OSError, UnicodeError, ValueError):
            cache_path.unlink(missing_ok=True)

    try:
        return _download_srf(url, cache_path, expected_bands, sha256)
    except Exception as error:
        raise RuntimeError(
            f"Unable to download the SRF for {instrument_id} from {url}. "
            f"Check the network connection or set {_CACHE_ENVIRONMENT_VARIABLE} "
            "to a writable cache directory."
        ) from error
