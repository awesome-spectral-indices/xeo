import hashlib
import json
from copy import deepcopy
from importlib.resources import files
from io import BytesIO
from urllib.error import URLError

import pandas as pd
import pytest
import xeo


def _srf_csv_bytes(instrument):
    bands = list(instrument.bands().index)
    data = {"wavelength": [400, 500]}
    data.update({band: [0.0, 1.0] for band in bands})
    return pd.DataFrame(data).to_csv(index=False).encode()


@pytest.fixture
def mock_srf_download(monkeypatch, tmp_path):
    from xeo import _srf

    instrument = xeo.instruments.MSI_S2A
    payload = _srf_csv_bytes(instrument)
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, timeout))
        return BytesIO(payload)

    monkeypatch.setenv("XEO_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(_srf, "urlopen", fake_urlopen)
    # Make the synthetic CSV the version referenced by the catalogue.
    monkeypatch.setitem(
        instrument.extensions["spectral"],
        "spectral_response_function_sha256",
        hashlib.sha256(payload).hexdigest(),
    )
    return calls, fake_urlopen


def test_public_package_metadata():
    assert xeo.__all__ == [
        "Catalogue",
        "Instrument",
        "Instruments",
        "catalogue",
        "instruments",
        "plot_bands",
        "plot_srf",
    ]


def test_catalogue_uses_one_shared_instrument_collection():
    assert isinstance(xeo.catalogue, xeo.Catalogue)
    assert isinstance(xeo.instruments, xeo.Instruments)
    assert xeo.catalogue.instruments is xeo.instruments
    assert xeo.instruments["MSI_S2A"] is xeo.instruments.MSI_S2A


def test_catalogue_update_reports_when_local_copy_is_current(
    monkeypatch,
    capsys,
):
    from xeo import axioms

    data = xeo.catalogue.to_dict()
    catalogue = xeo.Catalogue(data)
    contents = json.dumps(data).encode()
    replacements = []
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(
            (request.full_url, timeout, request.get_header("User-agent"))
        )
        return BytesIO(contents)

    monkeypatch.setattr(
        axioms,
        "urlopen",
        fake_urlopen,
    )
    monkeypatch.setattr(
        axioms,
        "_replace_JSON",
        lambda downloaded: replacements.append(downloaded),
    )

    catalogue.update()

    assert capsys.readouterr().out == (
        f"The catalogue is already updated (version {data['version']}).\n"
    )
    assert replacements == []
    assert requests == [(axioms.CATALOGUE_URL, 30, "xeo")]


def test_catalogue_update_replaces_file_and_refreshes_shared_objects(
    monkeypatch,
    capsys,
):
    from xeo import axioms

    data = xeo.catalogue.to_dict()
    catalogue = xeo.Catalogue(data)
    instruments = catalogue.instruments
    msi = instruments.MSI_S2A
    updated = deepcopy(data)
    updated["version"] = "9.9.9"
    updated["instruments"]["MSI_S2A"]["name"] = "Updated MSI"
    contents = json.dumps(updated).encode()
    replacements = []

    monkeypatch.setattr(
        axioms,
        "urlopen",
        lambda request, timeout: BytesIO(contents),
    )
    monkeypatch.setattr(
        axioms,
        "_replace_JSON",
        lambda downloaded: replacements.append(downloaded),
    )

    catalogue.update()

    assert replacements == [contents]
    assert catalogue.version == "9.9.9"
    assert catalogue.instruments is instruments
    assert catalogue.instruments.MSI_S2A is msi
    assert msi.name == "Updated MSI"
    assert capsys.readouterr().out == (
        "The catalogue has been updated to version 9.9.9.\n"
    )


def test_catalogue_update_rejects_invalid_downloads(monkeypatch):
    from xeo import axioms

    catalogue = xeo.Catalogue(xeo.catalogue.to_dict())
    original = catalogue.to_dict()
    monkeypatch.setattr(
        axioms,
        "urlopen",
        lambda request, timeout: BytesIO(b"not json"),
    )

    with pytest.raises(RuntimeError, match="downloaded catalogue is invalid"):
        catalogue.update()

    assert catalogue.data == original


def test_catalogue_update_does_not_refresh_memory_when_file_write_fails(
    monkeypatch,
):
    from xeo import axioms

    data = xeo.catalogue.to_dict()
    catalogue = xeo.Catalogue(data)
    updated = deepcopy(data)
    updated["version"] = "9.9.9"
    contents = json.dumps(updated).encode()
    monkeypatch.setattr(
        axioms,
        "urlopen",
        lambda request, timeout: BytesIO(contents),
    )

    def fail_write(contents):
        raise PermissionError("read-only")

    monkeypatch.setattr(axioms, "_replace_JSON", fail_write)

    with pytest.raises(RuntimeError, match="xeo/data directory is writable"):
        catalogue.update()

    assert catalogue.version == data["version"]


def test_replace_json_atomically_writes_exact_downloaded_bytes(
    monkeypatch,
    tmp_path,
):
    from xeo import utils

    destination = tmp_path / "catalogue.json"
    destination.write_bytes(b"old")
    monkeypatch.setattr(
        utils,
        "_catalogue_path",
        lambda file="catalogue.json": destination,
    )

    utils._replace_JSON(b'{"version":"new"}')

    assert destination.read_bytes() == b'{"version":"new"}'
    assert not list(tmp_path.glob("*.tmp"))


def test_catalogue_search_returns_an_instruments_collection():
    results = xeo.catalogue.search(platform_type="uav")

    assert isinstance(results, xeo.Instruments)
    assert results
    assert all(instrument.platform_type == "uav" for instrument in results.values())
    assert results.ALTUMPT_MICASENSE is xeo.instruments.ALTUMPT_MICASENSE


def test_catalogue_search_uses_or_for_a_list_of_values():
    results = xeo.catalogue.search(operator=["ESA", "NASA"])

    assert "MSI_S2A" in results
    assert "OLI_L8" in results
    assert all(
        set(instrument.operator).intersection({"ESA", "NASA"})
        for instrument in results.values()
    )


def test_catalogue_search_supports_contributors():
    results = xeo.catalogue.search(contributors="https://github.com/davemlz")

    assert results
    assert all(
        "https://github.com/davemlz" in instrument.contributors
        for instrument in results.values()
    )


def test_catalogue_search_combines_different_properties_with_and():
    results = xeo.catalogue.search(
        operator=["ESA", "NASA"],
        platform_type="satellite",
        status="operational",
        has_srf=True,
    )

    assert results
    assert all(
        instrument.platform_type == "satellite"
        for instrument in results.values()
    )
    assert all(instrument.status == "operational" for instrument in results.values())
    assert all(instrument.has_srf for instrument in results.values())


def test_catalogue_search_supports_boolean_availability_filters():
    with_srf = xeo.catalogue.search(has_srf=True)
    without_srf = xeo.catalogue.search(has_srf=False)
    with_bands = xeo.catalogue.search(has_bands=True)
    without_bands = xeo.catalogue.search(has_bands=False)

    assert all(instrument.has_srf for instrument in with_srf.values())
    assert all(not instrument.has_srf for instrument in without_srf.values())
    assert set(with_srf).isdisjoint(without_srf)
    assert set(with_srf).union(without_srf) == set(xeo.instruments)
    assert all(instrument.has_bands for instrument in with_bands.values())
    assert all(not instrument.has_bands for instrument in without_bands.values())
    assert set(with_bands).isdisjoint(without_bands)
    assert set(with_bands).union(without_bands) == set(xeo.instruments)


@pytest.mark.parametrize("container", [list, tuple, set])
def test_catalogue_search_supports_collections_for_scalar_properties(container):
    results = xeo.catalogue.search(id=container(["MSI_S2A", "OLI_L8"]))

    assert list(results) == ["MSI_S2A", "OLI_L8"]


def test_catalogue_search_accepts_date_objects():
    from datetime import date, datetime

    expected = list(xeo.catalogue.search(start_date="2002-05-04"))

    assert list(xeo.catalogue.search(start_date=date(2002, 5, 4))) == expected
    assert list(xeo.catalogue.search(start_date=datetime(2002, 5, 4, 12))) == expected


def test_catalogue_search_supports_inclusive_start_date_intervals():
    results = xeo.catalogue.search(start_date="2000-01-01/2003-01-01")
    boundary = xeo.catalogue.search(start_date="2002-05-04/2002-05-04")

    assert "MODIS_AQUA" in results
    assert all(
        "2000-01-01" <= instrument.start_date <= "2003-01-01"
        for instrument in results.values()
    )
    assert "MODIS_AQUA" in boundary
    assert all(
        instrument.start_date == "2002-05-04"
        for instrument in boundary.values()
    )


def test_catalogue_search_supports_exact_dates_and_lists_of_date_queries():
    exact = xeo.catalogue.search(start_date="2002-05-04")
    multiple = xeo.catalogue.search(
        start_date=["1999-04-15/1999-12-18", "2002-05-04"]
    )

    assert "MODIS_AQUA" in exact
    assert all(
        instrument.start_date == "2002-05-04"
        for instrument in exact.values()
    )
    assert {"ASTER", "ETM_L7", "MODIS_AQUA", "MODIS_TERRA"}.issubset(
        multiple
    )
    assert all(
        "1999-04-15" <= instrument.start_date <= "1999-12-18"
        or instrument.start_date == "2002-05-04"
        for instrument in multiple.values()
    )


@pytest.mark.parametrize(
    "interval",
    [
        "2000-01-01/",
        "/2003-01-01",
        "2000/2003",
        "2000-01-01/2003-01-01/2004-01-01",
        "2003-01-01/2000-01-01",
    ],
)
def test_catalogue_search_rejects_invalid_start_date_intervals(interval):
    with pytest.raises(ValueError, match="start_date interval"):
        xeo.catalogue.search(start_date=interval)


def test_catalogue_search_without_filters_returns_all_instruments():
    results = xeo.catalogue.search()

    assert isinstance(results, xeo.Instruments)
    assert list(results) == list(xeo.instruments)


def test_catalogue_search_rejects_invalid_filters():
    with pytest.raises(ValueError, match="unknown search properties"):
        xeo.catalogue.search(notes="example")
    with pytest.raises(TypeError, match="has_srf must be a boolean"):
        xeo.catalogue.search(has_srf="yes")


def test_instrument_metadata_is_available_as_attributes():
    instrument = xeo.instruments.MSI_S2A

    assert isinstance(instrument, xeo.Instrument)
    assert instrument.id == "MSI_S2A"
    assert instrument.name == "MultiSpectral Instrument"
    assert instrument.acronym == "MSI"
    assert instrument.operator == ["ESA", "Copernicus"]
    assert instrument.contributors == ["https://github.com/davemlz"]
    assert instrument.platform == ["Sentinel-2A"]
    assert instrument.platform_type == "satellite"
    assert instrument.status == "operational"
    assert "spectral" in instrument.extension_names
    assert instrument.extensions == instrument.data["extensions"]


def test_raw_catalogue_data_remains_json_serializable():
    raw_instrument = xeo.catalogue.data["instruments"]["MSI_S2A"]

    assert isinstance(raw_instrument, dict)
    assert json.loads(json.dumps(xeo.catalogue.data))["name"] == xeo.catalogue.name


def test_to_dict_returns_independent_data():
    instrument = xeo.instruments.MSI_S2A
    instrument_data = instrument.to_dict()
    catalogue_data = xeo.catalogue.to_dict()

    instrument_data["status"] = "changed"
    catalogue_data["name"] = "changed"

    assert instrument.status == "operational"
    assert xeo.catalogue.name == "Awesome Earth Observation Instruments"


def test_representations_are_concise():
    instrument = xeo.instruments.MSI_S2A

    assert repr(instrument) == "Instrument(MSI_S2A: MultiSpectral Instrument)"
    assert str(instrument) == "MSI_S2A: MultiSpectral Instrument"
    assert repr(xeo.instruments).startswith("Instruments(['ALTUMAL04_lte_MICASENSE'")
    assert "spectral_response_function" not in repr(instrument)
    assert len(repr(xeo.instruments)) < 2_000


def test_bands_returns_an_indexed_dataframe():
    instrument = xeo.instruments.MSI_S2A
    bands = instrument.bands()

    assert instrument.has_bands
    assert isinstance(bands, pd.DataFrame)
    assert bands.index.name == "band"
    assert list(bands.index) == list(instrument.extensions["spectral"]["bands"])
    assert {"center_wavelength", "bandwidth"}.issubset(bands.columns)


def test_bands_preserves_noise_equivalent_temperature_difference():
    bands = xeo.instruments.ASTER.bands()

    assert "ne_delta_t" in bands.columns
    assert bands["ne_delta_t"].notna().any()


def test_srf_downloads_once_and_reuses_the_cache(
    monkeypatch,
    mock_srf_download,
):
    from xeo import _srf

    instrument = xeo.instruments.MSI_S2A
    calls, fake_urlopen = mock_srf_download

    srf = instrument.srf()
    cached = instrument.srf()

    assert instrument.has_srf
    assert isinstance(srf, pd.DataFrame)
    assert "wavelength" in srf.columns
    assert set(instrument.bands().index).issubset(srf.columns)
    pd.testing.assert_frame_equal(cached, srf)
    assert len(calls) == 1

    spectral = instrument.extensions["spectral"]
    cache_path = _srf._srf_cache_path(
        xeo.catalogue.version,
        instrument.id,
        spectral["spectral_response_function_file"],
        spectral["spectral_response_function_sha256"],
    )
    assert cache_path.is_file()

    def fail_if_downloaded(*args, **kwargs):
        raise AssertionError("the cached SRF should be used")

    monkeypatch.setattr(_srf, "urlopen", fail_if_downloaded)
    pd.testing.assert_frame_equal(instrument.srf(), srf)

    with pytest.raises(RuntimeError, match="Unable to download the SRF"):
        instrument.srf(refresh=True)
    pd.testing.assert_frame_equal(instrument.srf(), srf)

    monkeypatch.setattr(_srf, "urlopen", fake_urlopen)
    refreshed = instrument.srf(refresh=True)
    pd.testing.assert_frame_equal(refreshed, srf)
    assert len(calls) == 2


def test_srf_that_differs_from_the_catalogue_warns_and_is_not_cached(
    monkeypatch,
    mock_srf_download,
):
    instrument = xeo.instruments.MSI_S2A
    calls, _ = mock_srf_download
    monkeypatch.setitem(
        instrument.extensions["spectral"],
        "spectral_response_function_sha256",
        "0" * 64,
    )

    with pytest.warns(UserWarning, match="xeo.catalogue.update"):
        first = instrument.srf()
    with pytest.warns(UserWarning):
        instrument.srf()

    assert "wavelength" in first.columns
    assert len(calls) == 2


def test_invalid_download_is_not_cached(monkeypatch, tmp_path):
    from xeo import _srf

    instrument = xeo.instruments.MSI_S2A
    monkeypatch.setenv("XEO_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(
        _srf,
        "urlopen",
        lambda *args, **kwargs: BytesIO(b"not_wavelength\n1\n"),
    )

    with pytest.raises(RuntimeError, match="Unable to download the SRF"):
        instrument.srf()

    assert not list(tmp_path.rglob("*.csv"))
    assert not list(tmp_path.rglob("*.part"))


def test_srf_download_failure_has_a_clear_error(monkeypatch, tmp_path):
    from xeo import _srf

    instrument = xeo.instruments.MSI_S2A
    monkeypatch.setenv("XEO_CACHE_DIR", str(tmp_path))

    def fail_download(*args, **kwargs):
        raise URLError("offline")

    monkeypatch.setattr(_srf, "urlopen", fail_download)

    with pytest.raises(
        RuntimeError,
        match=r"MSI_S2A.*XEO_CACHE_DIR",
    ):
        instrument.srf()


def test_srf_returns_none_when_unavailable():
    instrument = xeo.instruments.EMIT

    assert not instrument.has_srf
    assert instrument.srf() is None


def test_get_data_access_uses_earth_engine_primary_by_default():
    result = xeo.instruments.MSI_S2A.get_data_access()

    assert result == {
        "stac_endpoint": None,
        "collection": "COPERNICUS/S2_SR_HARMONIZED",
        "docs": (
            "https://developers.google.com/earth-engine/datasets/catalog/"
            "COPERNICUS_S2_SR_HARMONIZED"
        ),
    }


def test_get_data_access_supports_provider_and_processing_level():
    planetary_computer = xeo.instruments.MSI_S2A.get_data_access(
        "planetary_computer", "boa"
    )
    cdse = xeo.instruments.MSI_S2A.get_data_access("cdse", "toa")

    assert planetary_computer == {
        "stac_endpoint": "https://planetarycomputer.microsoft.com/api/stac/v1",
        "collection": "sentinel-2-l2a",
        "docs": "https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a",
    }
    assert cdse["collection"] == "sentinel-2-l1c"
    assert cdse["stac_endpoint"] == "https://stac.dataspace.copernicus.eu/v1"


def test_get_data_access_supports_new_product_levels():
    instrument = xeo.instruments.SLSTR_S3A

    lst = instrument.get_data_access("planetary_computer", "lst")
    wst = instrument.get_data_access("cdse", "wst")

    assert lst["collection"] == "sentinel-3-slstr-lst-l2-netcdf"
    assert wst["collection"] == "sentinel-3-sl-2-wst-ntc"


def test_get_data_access_returns_none_when_valid_access_point_is_unavailable():
    assert xeo.instruments.MSI_S2A.get_data_access(processing_level="raw") is None
    assert xeo.instruments.ASTER.get_data_access(provider="eopf") is None
    assert xeo.instruments.ALTUMPT_MICASENSE.get_data_access() is None


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"provider": "planetary"}, "provider must be one of"),
        ({"processing_level": "l2a"}, "processing_level must be one of"),
    ],
)
def test_get_data_access_rejects_unknown_options(kwargs, message):
    with pytest.raises(ValueError, match=message):
        xeo.instruments.MSI_S2A.get_data_access(**kwargs)


def test_catalogue_is_packaged_under_xeo():
    catalogue_path = files("xeo.data") / "catalogue.json"

    assert catalogue_path.is_file()
