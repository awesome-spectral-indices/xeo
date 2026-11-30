from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

from box import Box

from .utils import (
    CACHE_ENVIRONMENT_VARIABLE,
    CATALOGUE_URL,
    _is_newer,
    _load_catalogue,
    _validate_catalogue_json,
    _write_user_catalogue,
)

if TYPE_CHECKING:
    import pandas as pd


class Catalogue(object):
    """Awesome Earth Observation Instruments catalogue. 🐈

    Parameters
    ----------
    catalogue : dict
        Raw catalogue data.
    instruments : Instruments, optional
        Instrument objects created from the raw catalogue.

    Examples
    --------
    >>> import xeo
    >>> isinstance(xeo.catalogue, xeo.Catalogue)
    True
    >>> len(xeo.catalogue.instruments) > 0
    True
    """

    def __init__(
        self,
        catalogue: dict[str, Any],
        instruments: Instruments | None = None,
    ):
        self.data = catalogue
        """Raw, JSON-serializable catalogue data."""

        self.name = catalogue["name"]
        """Name of the catalogue."""

        self.version = catalogue["version"]
        """Version of the catalogue."""

        self.updated = catalogue.get("updated")
        """UTC time (ISO 8601) when the catalogue content last changed."""

        self.link = catalogue["link"]
        """URL of the catalogue."""

        self.href = catalogue["link"]
        """URL of the catalogue. Equivalent to :attr:`link`."""

        if instruments is None:
            instruments = Instruments(
                {
                    key: Instrument(value)
                    for key, value in catalogue["instruments"].items()
                },
                frozen_box=True,
            )
        self.instruments = instruments
        """Instruments available in the catalogue."""

    def __repr__(self) -> str:
        """Return a concise machine-readable representation."""

        return f"{self.name} (v{self.version})"

    def __str__(self) -> str:
        """Return a concise human-readable representation."""

        return f"{self.name} (v{self.version})"

    def _replace_data(self, catalogue: dict[str, Any]) -> None:
        """Refresh catalogue data while preserving shared object identities."""

        instrument_objects = {
            instrument_id: self.instruments.get(instrument_id)
            or Instrument(instrument_data)
            for instrument_id, instrument_data in catalogue["instruments"].items()
        }
        for instrument_id, instrument in instrument_objects.items():
            instrument._data = catalogue["instruments"][instrument_id]

        replacement = Instruments(instrument_objects, frozen_box=True)
        dict.clear(self.instruments)
        dict.update(self.instruments, replacement)
        object.__setattr__(
            self.instruments,
            "_box_config",
            replacement._box_config.copy(),
        )

        self.data = catalogue
        self.name = catalogue["name"]
        self.version = catalogue["version"]
        self.updated = catalogue.get("updated")
        self.link = catalogue["link"]
        self.href = catalogue["link"]

    def update(self) -> None:
        """Download the current upstream catalogue when it is newer.

        The complete catalogue is downloaded from the Awesome Earth Observation
        Instruments repository. When it changed after the local copy, it is
        saved in the per-user cache and the catalogue and instrument objects
        in the current Python session are refreshed. Later imports load the
        newest of the saved and the bundled catalogue, so installing a newer
        xeo release is never overridden by an older download.

        Notes
        -----
        This method requires an internet connection. The catalogue is saved
        as ``catalogue.json`` in the cache directory, which can be changed
        with the ``XEO_CACHE_DIR`` environment variable.

        Examples
        --------
        >>> import xeo
        >>> xeo.catalogue.update()  # doctest: +SKIP
        The catalogue is already up to date (last changed <timestamp>).
        """

        request = Request(CATALOGUE_URL, headers={"User-Agent": "xeo"})
        try:
            with urlopen(request, timeout=30) as response:
                contents = response.read()
        except Exception as error:
            raise RuntimeError(
                f"Unable to download the catalogue from {CATALOGUE_URL}."
            ) from error

        try:
            downloaded = _validate_catalogue_json(contents)
        except ValueError as error:
            raise RuntimeError(
                "The downloaded catalogue is invalid and the local catalogue "
                "has not been changed."
            ) from error

        if downloaded == self.data or not _is_newer(downloaded, self.data):
            print(
                "The catalogue is already up to date "
                f"(last changed {self.updated or 'unknown'})."
            )
            return

        try:
            _write_user_catalogue(contents)
        except OSError as error:
            raise RuntimeError(
                "Unable to save the downloaded catalogue. Set "
                f"{CACHE_ENVIRONMENT_VARIABLE} to a writable directory."
            ) from error

        self._replace_data(downloaded)
        print(
            f"The catalogue has been updated (version {self.version}, "
            f"last changed {self.updated})."
        )

    def search(self, **kwargs: Any) -> Instruments:
        """Search instruments using core metadata and spectral availability.

        Search values are matched exactly, except that ``start_date`` also
        accepts :class:`datetime.date` objects and inclusive intervals
        formatted as ``YYYY-MM-DD/YYYY-MM-DD``. Different properties are
        combined with AND. A list, tuple, or set supplied for one property
        uses OR, and list-valued instrument
        properties such as ``operator`` and ``platform`` match when any
        requested value is present.

        Parameters
        ----------
        **kwargs
            Required instrument properties to match. ``has_srf``,
            ``has_bands`` and ``has_radar`` are also accepted as boolean
            filters.

        Returns
        -------
        Instruments
            A frozen collection containing the matching instruments in
            catalogue order.

        Examples
        --------
        >>> import xeo
        >>> result = xeo.catalogue.search(operator=["ESA", "NASA"])
        >>> "MSI_S2A" in result and "OLI_L8" in result
        True
        >>> all(item.has_srf for item in xeo.catalogue.search(has_srf=True).values())
        True
        >>> "MODIS_AQUA" in xeo.catalogue.search(
        ...     start_date="2000-01-01/2003-01-01"
        ... )
        True
        """

        searchable_properties = (
            "id",
            "name",
            "acronym",
            "family",
            "type",
            "platform_type",
            "platform",
            "operator",
            "contributors",
            "start_date",
            "status",
            "availability",
            "references",
            "has_srf",
            "has_bands",
            "has_radar",
        )
        invalid_properties = set(kwargs).difference(searchable_properties)
        if invalid_properties:
            invalid = ", ".join(sorted(invalid_properties))
            allowed = ", ".join(searchable_properties)
            raise ValueError(
                f"unknown search properties: {invalid}. Allowed properties: {allowed}"
            )

        for property_name in ("has_srf", "has_bands", "has_radar"):
            if property_name in kwargs and not isinstance(kwargs[property_name], bool):
                raise TypeError(f"{property_name} must be a boolean")

        def parse_start_date_interval(value: Any) -> Any:
            if isinstance(value, datetime):
                value = value.date()
            if isinstance(value, date):
                return value.isoformat()
            if not isinstance(value, str) or "/" not in value:
                return value
            if value.count("/") != 1:
                raise ValueError(
                    "start_date intervals must use YYYY-MM-DD/YYYY-MM-DD"
                )

            start_text, end_text = value.split("/")
            try:
                start = date.fromisoformat(start_text)
                end = date.fromisoformat(end_text)
            except ValueError as error:
                raise ValueError(
                    "start_date intervals must use YYYY-MM-DD/YYYY-MM-DD"
                ) from error

            if start.isoformat() != start_text or end.isoformat() != end_text:
                raise ValueError(
                    "start_date intervals must use YYYY-MM-DD/YYYY-MM-DD"
                )
            if start > end:
                raise ValueError(
                    "start_date interval beginning must not be after its end"
                )
            return start, end

        requested_values = {
            property_name: (
                list(query)
                if isinstance(query, (list, tuple, set, frozenset))
                else [query]
            )
            for property_name, query in kwargs.items()
        }
        if "start_date" in requested_values:
            requested_values["start_date"] = [
                parse_start_date_interval(value)
                for value in requested_values["start_date"]
            ]

        def matches(
            instrument: Instrument,
            property_name: str,
            requested: list[Any],
        ) -> bool:
            instrument_value = getattr(instrument, property_name)

            if property_name == "start_date":
                instrument_date = date.fromisoformat(instrument_value)
                for value in requested:
                    if isinstance(value, tuple):
                        start, end = value
                        if start <= instrument_date <= end:
                            return True
                    elif instrument_value == value:
                        return True
                return False

            if isinstance(instrument_value, list):
                return any(value in instrument_value for value in requested)
            return instrument_value in requested

        results = {
            instrument_id: instrument
            for instrument_id, instrument in self.instruments.items()
            if all(
                matches(instrument, property_name, requested)
                for property_name, requested in requested_values.items()
            )
        }
        return Instruments(results, frozen_box=True)

    def to_dict(self) -> dict[str, Any]:
        """Return an independent dictionary containing the raw catalogue."""

        return deepcopy(self.data)


class Instruments(Box):
    """Collection of instruments in the catalogue.

    Instruments support both mapping and attribute access. 😺

    Examples
    --------
    >>> import xeo
    >>> xeo.instruments.MSI_S2A
    Instrument(MSI_S2A: MultiSpectral Instrument)
    >>> xeo.instruments["MSI_S2A"] is xeo.instruments.MSI_S2A
    True
    """

    def __repr__(self) -> str:
        """Return the collection name and its instrument identifiers."""

        return f"Instruments({list(self.keys())})"

    def __str__(self) -> str:
        """Return the available instrument identifiers."""

        return f"{list(self.keys())}"


class Instrument(object):
    """Earth observation instrument from the catalogue.

    Core metadata is available directly as attributes. The complete source record
    remains available through :attr:`data`.

    Examples
    --------
    >>> import xeo
    >>> xeo.instruments.MSI_S2A
    Instrument(MSI_S2A: MultiSpectral Instrument)
    >>> xeo.instruments.MSI_S2A.operator
    ['ESA', 'Copernicus']
    >>> xeo.instruments.MSI_S2A.bands().shape
    (13, 6)
    """

    def __init__(self, instrument: dict[str, Any]):
        self._data = instrument

    @property
    def data(self) -> dict[str, Any]:
        """Complete instrument record from the catalogue."""

        return self._data

    @property
    def id(self) -> str:
        """Instrument identifier."""

        return self._data["id"]

    @property
    def name(self) -> str:
        """Full instrument name."""

        return self._data["name"]

    @property
    def acronym(self) -> str:
        """Instrument acronym."""

        return self._data["acronym"]

    @property
    def type(self) -> str:
        """Instrument sensing modality."""

        return self._data["type"]

    @property
    def platform_type(self) -> str:
        """Class of platform carrying the instrument."""

        return self._data["platform_type"]

    @property
    def platform(self) -> list[str]:
        """Platforms carrying the instrument."""

        return self._data["platform"]

    @property
    def operator(self) -> list[str]:
        """Organizations operating the instrument."""

        return self._data["operator"]

    @property
    def contributors(self) -> list[str]:
        """GitHub profile URLs for contributors to the instrument record."""

        return self._data["contributors"]

    @property
    def start_date(self) -> str:
        """Start of instrument operation."""

        return self._data["start_date"]

    @property
    def end_date(self) -> str | None:
        """End of instrument operation, when available."""

        return self._data.get("end_date")

    @property
    def status(self) -> str:
        """Instrument lifecycle status."""

        return self._data["status"]

    @property
    def availability(self) -> str:
        """Instrument data accessibility level."""

        return self._data["availability"]

    @property
    def references(self) -> list[str]:
        """Reference URLs for the instrument."""

        return self._data["references"]

    @property
    def data_links(self) -> list[str]:
        """URLs where instrument data products can be accessed."""

        return self._data.get("data_links", [])

    @property
    def notes(self) -> str | None:
        """Additional notes, when available."""

        return self._data.get("notes")

    @property
    def extensions(self) -> dict[str, Any]:
        """Domain-specific instrument metadata extensions."""

        return self._data.get("extensions", {})

    @property
    def extension_names(self) -> list[str]:
        """Names of the extensions available for this instrument."""

        return list(self.extensions)

    @property
    def family(self) -> str:
        """Instrument family, e.g. ``"OLI"`` for both OLI and OLI2. 🐈‍⬛"""

        return self._data.get("family", self.acronym)

    @property
    def family_members(self) -> list[str]:
        """Identifiers of the other instruments in the same family."""

        return self._data.get("family_members", [])

    @property
    def platform_companions(self) -> list[str]:
        """Identifiers of other instruments on the same platform."""

        return self._data.get("platform_companions", [])

    def get_data_access(
        self,
        provider: str = "ee",
        processing_level: str = "primary",
    ) -> dict[str, str | None] | None:
        """Return metadata for an available data access point.

        Parameters
        ----------
        provider : str, default="ee"
            Data provider. One of ``ee``, ``planetary_computer``, ``cdse``, or
            ``eopf``.
        processing_level : str, default="primary"
            Processing or product level. One of ``primary``, ``boa``, ``toa``,
            ``raw``, ``lst``, ``wst``, ``grd``, ``rtc``, or ``slc``.

        Returns
        -------
        dict or None
            A dictionary containing ``stac_endpoint``, ``collection``, and
            ``docs``. Missing values, such as the Earth Engine STAC endpoint,
            are represented by ``None``. ``None`` is returned when the provider
            or processing level is valid but unavailable for this instrument.

        Examples
        --------
        >>> import xeo
        >>> xeo.instruments.MSI_S2A.get_data_access()["collection"]
        'COPERNICUS/S2_SR_HARMONIZED'
        >>> xeo.instruments.MSI_S2A.get_data_access("cdse", "toa")["collection"]
        'sentinel-2-l1c'
        >>> xeo.instruments.MSI_S2A.get_data_access(processing_level="raw") is None
        True
        """

        providers = {
            "ee": "ee",
            "planetary_computer": "planetary_computer",
            "cdse": "cdse",
            "eopf": "eopf",
        }
        processing_levels = (
            "primary",
            "boa",
            "toa",
            "raw",
            "lst",
            "wst",
            "grd",
            "rtc",
            "slc",
        )

        if provider not in providers:
            choices = ", ".join(providers)
            raise ValueError(
                f"provider must be one of: {choices}; received {provider!r}"
            )
        if processing_level not in processing_levels:
            choices = ", ".join(processing_levels)
            raise ValueError(
                "processing_level must be one of: "
                f"{choices}; received {processing_level!r}"
            )

        data_access = self.extensions.get("data_access", {})
        provider_metadata = data_access.get(providers[provider])
        if not isinstance(provider_metadata, dict):
            return None

        access_metadata = provider_metadata.get(processing_level)
        if not isinstance(access_metadata, dict):
            return None

        return {
            "stac_endpoint": provider_metadata.get("stac_endpoint"),
            "collection": access_metadata.get("collection"),
            "docs": access_metadata.get("docs"),
        }

    @property
    def has_bands(self) -> bool:
        """Whether materialized spectral band definitions are available."""

        bands = self.extensions.get("spectral", {}).get("bands")
        return isinstance(bands, dict) and bool(bands)

    @property
    def has_srf(self) -> bool:
        """Whether a spectral response function is available."""

        srf = self.extensions.get("spectral", {}).get(
            "spectral_response_function"
        )
        if isinstance(srf, str):
            return bool(srf.strip())
        return isinstance(srf, dict) and bool(srf)

    def bands(self) -> pd.DataFrame | None:
        """Return spectral bands as a DataFrame, when available.

        The DataFrame is indexed by band identifier. ``None`` is returned when
        the instrument has no materialized spectral band definitions.
        """

        bands = self.extensions.get("spectral", {}).get("bands")
        if not isinstance(bands, dict) or not bands:
            return None

        import pandas as pd

        frame = pd.DataFrame.from_dict(bands, orient="index")
        frame.index.name = "band"
        return frame

    @property
    def has_radar(self) -> bool:
        """Whether radar characteristics (the radar extension) are available."""

        frequencies = self.extensions.get("radar", {}).get("frequencies")
        return isinstance(frequencies, dict) and bool(frequencies)

    def frequencies(self) -> pd.DataFrame | None:
        """Return radar frequencies as a DataFrame, when available.

        The DataFrame is indexed by frequency identifier (for example ``"C"``).
        Center frequencies are expressed in GHz and bandwidths in MHz. The
        ``polarizations`` column lists the polarization channels available at
        each frequency. ``None`` is returned when the instrument has no radar
        extension.

        Examples
        --------
        >>> import xeo
        >>> list(xeo.instruments.CSAR_S1C.frequencies().index)
        ['C']
        """

        frequencies = self.extensions.get("radar", {}).get("frequencies")
        if not isinstance(frequencies, dict) or not frequencies:
            return None

        import pandas as pd

        frame = pd.DataFrame.from_dict(frequencies, orient="index")
        frame.index.name = "frequency"
        return frame

    def radar_modes(self) -> pd.DataFrame | None:
        """Return radar acquisition modes as a DataFrame, when available.

        The DataFrame is indexed by mode identifier (for example ``"IW"``).
        Nested properties are flattened: ``resolution_range`` and
        ``resolution_azimuth`` (m) and ``incidence_angle_min`` and
        ``incidence_angle_max`` (degrees). Swath widths are expressed in km
        and NESZ in dB. For modes that alternate between separate incidence
        ranges, the columns give the overall minimum and maximum; the separate
        ranges remain available in ``instrument.extensions["radar"]``. The
        ``polarizations`` column lists the polarization combinations that can
        be acquired together. ``None`` is returned when the instrument has no
        acquisition modes.

        Examples
        --------
        >>> import xeo
        >>> list(xeo.instruments.CSAR_S1C.radar_modes().index)
        ['SM', 'IW', 'EW', 'WV']
        """

        modes = self.extensions.get("radar", {}).get("modes")
        if not isinstance(modes, dict) or not modes:
            return None

        import pandas as pd

        rows = {}
        for mode_id, mode in modes.items():
            row = {
                key: value
                for key, value in mode.items()
                if key not in ("resolution", "incidence_angle")
            }
            resolution = mode.get("resolution") or {}
            for axis in ("range", "azimuth"):
                if axis in resolution:
                    row[f"resolution_{axis}"] = resolution[axis]
            incidence = mode.get("incidence_angle")
            if incidence:
                intervals = incidence if isinstance(incidence, list) else [incidence]
                row["incidence_angle_min"] = min(item["min"] for item in intervals)
                row["incidence_angle_max"] = max(item["max"] for item in intervals)
            rows[mode_id] = row

        order = [
            "name",
            "description",
            "frequencies",
            "swath_width",
            "resolution_range",
            "resolution_azimuth",
            "incidence_angle_min",
            "incidence_angle_max",
            "sub_swaths",
            "polarizations",
            "nesz",
        ]
        frame = pd.DataFrame.from_dict(rows, orient="index")
        columns = [column for column in order if column in frame.columns]
        columns += [column for column in frame.columns if column not in columns]
        frame = frame[columns]
        if "sub_swaths" in frame.columns:
            frame["sub_swaths"] = frame["sub_swaths"].astype("Int64")
        frame.index.name = "mode"
        return frame

    def srf(self, *, refresh: bool = False) -> pd.DataFrame | None:
        """Return the spectral response function as a DataFrame, when available. 🐱

        ``None`` is returned when the instrument has no spectral response
        function in the catalogue. URL-based SRFs are downloaded on first use
        and stored in a per-user cache. Later calls reuse the cached CSV.
        The cache is keyed by the checksum recorded in the catalogue, so
        corrected SRFs are downloaded again after a catalogue update.

        Parameters
        ----------
        refresh : bool, default=False
            Download the SRF again even when a cached copy is available.
        """

        spectral = self.extensions.get("spectral", {})
        srf = spectral.get("spectral_response_function")
        if not isinstance(srf, (dict, str)) or not srf:
            return None

        import pandas as pd

        if isinstance(srf, dict):
            return pd.DataFrame.from_dict(srf, orient="columns")

        filename = spectral.get("spectral_response_function_file")
        if not isinstance(filename, str) or not filename:
            filename = unquote(urlparse(srf).path.rsplit("/", 1)[-1])

        bands = spectral.get("bands")
        expected_bands = list(bands) if isinstance(bands, dict) else None

        from ._srf import load_srf

        return load_srf(
            url=srf,
            filename=filename,
            catalogue_version=catalogue.version,
            instrument_id=self.id,
            expected_bands=expected_bands,
            sha256=spectral.get("spectral_response_function_sha256"),
            refresh=refresh,
        )

    def __repr__(self) -> str:
        """Return the instrument identifier and name."""

        return f"Instrument({self.id}: {self.name})"

    def __str__(self) -> str:
        """Return a concise human-readable representation."""

        return f"{self.id}: {self.name}"

    def to_dict(self) -> dict[str, Any]:
        """Return an independent dictionary containing the instrument record."""

        return deepcopy(self._data)


def _create_catalogue() -> tuple[Catalogue, Instruments]:
    """Create the catalogue and its shared instrument collection."""

    catalogue_data = _load_catalogue()
    instrument_objects = {
        key: Instrument(value)
        for key, value in catalogue_data["instruments"].items()
    }
    instrument_collection = Instruments(instrument_objects, frozen_box=True)

    return (
        Catalogue(catalogue_data, instruments=instrument_collection),
        instrument_collection,
    )


catalogue, instruments = _create_catalogue()
