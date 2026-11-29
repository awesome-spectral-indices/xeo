import json
import os
import tempfile

from importlib.resources import files
from pathlib import Path

from platformdirs import user_cache_path


CATALOGUE_URL = (
    "https://github.com/awesome-spectral-indices/"
    "awesome-earth-observation-instruments/raw/refs/heads/main/"
    "catalogue/catalogue.json"
)


def _validate_catalogue_json(contents: bytes) -> dict:
    """Decode catalogue bytes and validate the required top-level structure."""

    try:
        catalogue = json.loads(contents.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("the downloaded catalogue is not valid UTF-8 JSON") from error

    required_types = {
        "name": str,
        "version": str,
        "link": str,
        "instruments": dict,
    }
    if not isinstance(catalogue, dict):
        raise ValueError("the downloaded catalogue must be a JSON object")

    for property_name, expected_type in required_types.items():
        if not isinstance(catalogue.get(property_name), expected_type):
            raise ValueError(
                f"the downloaded catalogue has an invalid {property_name!r} property"
            )

    for instrument_id, instrument in catalogue["instruments"].items():
        if (
            not isinstance(instrument_id, str)
            or not isinstance(instrument, dict)
            or instrument.get("id") != instrument_id
        ):
            raise ValueError(
                f"the downloaded catalogue has an invalid instrument {instrument_id!r}"
            )
    return catalogue


CACHE_ENVIRONMENT_VARIABLE = "XEO_CACHE_DIR"


def _cache_root() -> Path:
    """Return the configurable per-user cache root."""

    configured = os.environ.get(CACHE_ENVIRONMENT_VARIABLE)
    if configured:
        return Path(configured).expanduser()
    return user_cache_path("xeo")


def _bundled_catalogue_path() -> Path:
    """Return the path of the catalogue shipped with the package."""

    return Path(files("xeo.data") / "catalogue.json")


def _user_catalogue_path() -> Path:
    """Return the path of the catalogue downloaded by ``Catalogue.update()``."""

    return _cache_root() / "catalogue.json"


def _is_newer(candidate: dict, reference: dict) -> bool:
    """Whether ``candidate`` changed after ``reference``.

    Catalogues record their last change in ``updated`` (UTC ISO 8601), which
    compares correctly as text. Catalogues without it count as oldest.
    """

    return str(candidate.get("updated") or "") > str(reference.get("updated") or "")


def _load_catalogue() -> dict:
    """Load the newest of the bundled and the downloaded catalogue."""

    with _bundled_catalogue_path().open("r", encoding="utf-8") as handle:
        bundled = json.load(handle)

    try:
        downloaded = _validate_catalogue_json(_user_catalogue_path().read_bytes())
    except (OSError, ValueError):
        return bundled
    return downloaded if _is_newer(downloaded, bundled) else bundled


def _write_user_catalogue(contents: bytes) -> Path:
    """Atomically write validated catalogue bytes to the per-user cache."""

    destination = _user_catalogue_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{destination.name}.",
            suffix=".tmp",
            dir=destination.parent,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(contents)
            temporary.flush()
            os.fsync(temporary.fileno())

        os.replace(temporary_path, destination)
        temporary_path = None
        return destination
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
