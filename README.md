<p align="center">
  <a href="https://github.com/awesome-spectral-indices/xeo"><img src="docs/public/xeo-logo-2.png" alt="xeo"></a>
</p>
<p align="center">
    <em><a href="https://github.com/awesome-spectral-indices/awesome-earth-observation-instruments">Awesome Earth Observation Instruments</a> in Python</em>
</p>

<p align="center">
<a href="https://github.com/sindresorhus/awesome" target="_blank">
    <img src="https://cdn.rawgit.com/sindresorhus/awesome/d7305f38d29fed78fa85652e3a63e154dd8e8829/media/badge.svg" alt="Awesome">
</a>
<a href='https://pypi.python.org/pypi/xeo'>
    <img src='https://img.shields.io/pypi/v/xeo.svg' alt='PyPI' />
</a>
<a href='https://anaconda.org/conda-forge/xeo'>
    <img src='https://img.shields.io/conda/vn/conda-forge/xeo.svg' alt='conda-forge' />
</a>
<a href="https://arxiv.org/abs/2606.13923" target="_blank">
    <img src="https://img.shields.io/badge/arXiv-2606.13923-b31b1b.svg" alt="arXiv">
</a>
<a href="https://github.com/awesome-spectral-indices/xeo/actions/workflows/update_catalogue.yml" target="_blank">
    <img src="https://github.com/awesome-spectral-indices/xeo/actions/workflows/update_catalogue.yml/badge.svg" alt="Awesome Earth Observation Instruments">
</a>
<a href="https://github.com/awesome-spectral-indices/xeo/actions/workflows/tests.yml" target="_blank">
    <img src="https://github.com/awesome-spectral-indices/xeo/actions/workflows/tests.yml/badge.svg" alt="tests">
</a>
<a href="https://github.com/sponsors/davemlz" target="_blank">
    <img src="https://img.shields.io/badge/GitHub%20Sponsors-Donate-ff69b4.svg" alt="GitHub Sponsors">
</a>
<a href="https://www.buymeacoffee.com/davemlz" target="_blank">
    <img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-Donate-ff69b4.svg" alt="Buy me a coffee">
</a>
<a href="https://ko-fi.com/davemlz" target="_blank">
    <img src="https://img.shields.io/badge/kofi-Donate-ff69b4.svg" alt="Ko-fi">
</a>
<a href="https://twitter.com/dmlmont" target="_blank">
    <img src="https://img.shields.io/twitter/follow/dmlmont?style=social" alt="Twitter">
</a>
</p>

---

**Awesome Earth Observation Instruments Catalogue**: <a href="https://github.com/awesome-spectral-indices/awesome-earth-observation-instruments" target="_blank">https://github.com/awesome-spectral-indices/awesome-earth-observation-instruments</a>

**GitHub**: <a href="https://github.com/awesome-spectral-indices/xeo" target="_blank">https://github.com/awesome-spectral-indices/xeo</a>

---

# About xeo

`xeo` is the Python interface to the [Awesome Earth Observation Instruments](https://github.com/awesome-spectral-indices/awesome-earth-observation-instruments) catalogue. It turns the catalogue into a small, exploratory API for discovering instruments, inspecting their metadata, searching across the collection, and loading spectral bands and spectral response functions as pandas DataFrames when they are available.

A snapshot of the catalogue is bundled with each `xeo` release. This keeps catalogue exploration local and makes it straightforward to use instrument metadata in Python workflows.

## What is the Awesome Earth Observation Instruments catalogue?

Awesome Earth Observation Instruments is a community-driven, machine-readable catalogue of instruments used to observe Earth. It organizes spectral, spatial, temporal, operational, platform, and data-access metadata under a consistent schema so that instruments from different missions and operators can be discovered and compared.

The catalogue is the source of the instrument records; `xeo` is the Python interface to those records. Contributions to instrument metadata, bands, SRFs, or catalogue schemas belong in the [catalogue repository](https://github.com/awesome-spectral-indices/awesome-earth-observation-instruments), while contributions to the Python API and its documentation belong here.

# Installation

Install `xeo` from PyPI:

```bash
python -m pip install xeo
```

Plotting is optional. Install `xeo` with Matplotlib support when you need it:

```bash
python -m pip install "xeo[plot]"
```

Or install it from conda-forge:

```bash
conda install -c conda-forge xeo
```

To use the current development version:

```bash
git clone https://github.com/awesome-spectral-indices/xeo.git
cd xeo
python -m pip install --editable .
```

`xeo` requires Python 3.10 or newer.

# Getting started

## Explore the catalogue

Import `xeo` to access the bundled catalogue and its instrument collection:

```python
import xeo

print(xeo.catalogue)
print(f"Catalogue version: {xeo.catalogue.version}")
print(f"Number of instruments: {len(xeo.instruments)}")
print(list(xeo.instruments))
```

`xeo.instruments` is a frozen collection keyed by instrument identifier. Instruments support both attribute and mapping access:

```python
msi = xeo.instruments.MSI_S2A
assert msi is xeo.instruments["MSI_S2A"]

print(msi.name)
print(msi.platform)
print(msi.operator)
print(msi.contributors)
print(msi.status)
```

## Inspect instrument metadata

Required catalogue fields are exposed as attributes. Optional and domain-specific metadata can be discovered through extensions, while relationships connect an instrument to its family and platform companions:

```python
print(msi.extension_names)
print(msi.extensions["spectral"].keys())
print(msi.family)            # "MSI"; OLI and OLI2 share the family "OLI"
print(msi.family_members)    # other instruments in the same family
print(msi.platform_companions)
print(msi.references)
```

Use `msi.data` to inspect the original record, or `msi.to_dict()` when you need an independent copy that can be modified safely.

## Search for instruments

`Catalogue.search()` returns an `Instruments` collection containing every match. Different properties are combined with AND, while lists mean “match any of these values”:

```python
results = xeo.catalogue.search(
    operator=["ESA", "NASA"],
    platform_type="satellite",
    status="operational",
    has_bands=True,
)

print(list(results))
```

Use `has_bands` and `has_srf` to filter by spectral-data availability, and `has_radar` to find radar instruments. For `start_date`, an inclusive `YYYY-MM-DD/YYYY-MM-DD` interval avoids requiring an exact date:

```python
launched = xeo.catalogue.search(
    start_date="2000-01-01/2003-01-01"
)
```

## Load spectral bands

When band definitions are available, `bands()` returns a DataFrame indexed by band identifier:

```python
if msi.has_bands:
    bands = msi.bands()
    print(bands.loc[["B2", "B3", "B4"], ["center_wavelength", "bandwidth"]])
```

Wavelengths and bandwidths are expressed in nanometres, and band-level ground sampling distances are expressed in metres. Thermal bands may also include noise-equivalent temperature difference values in the `ne_delta_t` column.

## Load spectral response functions

When an SRF is available, `srf()` returns a DataFrame with a `wavelength` column and one response column per band:

```python
if msi.has_srf:
    srf = msi.srf()
    print(srf[["wavelength", "B2", "B3", "B4"]].head())
```

SRFs are external CSV resources. The first `srf()` call downloads the file into a per-user cache keyed by the checksum recorded in the catalogue; subsequent calls reuse that local file and work offline. Use `msi.srf(refresh=True)` to replace the cached file with the current resource. Set the `XEO_CACHE_DIR` environment variable when the cache should live in a custom writable location.

Both `bands()` and `srf()` return `None` when the requested data is not available. Checking `has_srf` reads catalogue metadata only and never downloads anything.

## Load radar characteristics

For radar instruments, `frequencies()` and `radar_modes()` return DataFrames indexed by frequency and acquisition mode identifiers:

```python
s1 = xeo.instruments.CSAR_S1C

if s1.has_radar:
    print(s1.frequencies())
    print(s1.radar_modes()[["name", "swath_width", "resolution_range", "resolution_azimuth"]])
```

Center frequencies are expressed in GHz, bandwidths in MHz, swath widths in kilometres, resolutions in metres, and incidence angles in degrees. Nested mode properties are flattened into `resolution_range`, `resolution_azimuth`, `incidence_angle_min`, and `incidence_angle_max`. Both methods return `None` for instruments without radar data, and `xeo.catalogue.search(has_radar=True)` lists the radar instruments.

## Plot bands and spectral response functions

Install the optional plotting extra, then pass one instrument id, a list of ids, a dictionary selecting bands, or a list of per-instrument dictionaries:

```python
bands_ax = xeo.plot_bands({"MSI_S2A": ["B2", "B3", "B4", "B8"]})
srf_ax = xeo.plot_srf(["MSI_S2A", "OLI_L8"], figsize=(10, 6))
```

Dictionary selections can attach native Matplotlib styles to individual bands:

```python
ax = xeo.plot_srf(
    [
        {
            "MSI_S2A": [
                {"B4": {"color": "red", "linestyle": "--", "linewidth": 2}}
            ]
        },
        {"OLI_L8": [{"B5": {"color": "blue", "linewidth": 2}}]},
    ],
    title="Selected red and near-infrared responses",
)
```

Both functions return a Matplotlib `Axes`, so the complete Matplotlib API remains available for further customization.

## Discover data access points

`get_data_access()` retrieves the catalogue entry for a provider and processing level. It defaults to the primary Google Earth Engine collection:

```python
earth_engine = msi.get_data_access()
planetary_computer = msi.get_data_access("planetary_computer", "boa")
cdse = msi.get_data_access("cdse", "toa")
```

Available providers are `ee`, `planetary_computer`, `cdse`, and `eopf`; supported processing and product levels are `primary`, `boa`, `toa`, `raw`, `lst`, `wst`, `grd`, `rtc`, and `slc`. An available entry is returned as a dictionary with `stac_endpoint`, `collection`, and `docs`. Valid combinations that are not available for an instrument return `None`.

## Work with raw catalogue data

The object API is intended for exploration, but the complete JSON-compatible catalogue is also available for custom workflows:

```python
raw_record = xeo.catalogue.data["instruments"]["MSI_S2A"]
catalogue_copy = xeo.catalogue.to_dict()
```

Treat `.data` as read-only. Use `.to_dict()` when downstream code needs to modify a catalogue or instrument dictionary.

## Update the local catalogue

Each `xeo` release includes a catalogue snapshot. To download the current catalogue from GitHub when it is newer, use:

```python
xeo.catalogue.update()
```

The method reports whether the catalogue was already up to date or was updated. A successful update refreshes `xeo.catalogue` and the shared `xeo.instruments` collection immediately and saves the catalogue in the per-user cache (`XEO_CACHE_DIR` when set). Later imports load the newest of the saved and the bundled catalogue, compared by `xeo.catalogue.updated`, so upgrading `xeo` is never overridden by an older download. It requires an internet connection.

# Tutorials

The tutorial notebooks provide complete, executable examples:

1. [Getting started](docs/notebooks/01_getting_started.ipynb)
2. [Exploring instruments](docs/notebooks/02_exploring_instruments.ipynb)
3. [Spectral bands](docs/notebooks/03_spectral_bands.ipynb)
4. [Spectral response functions](docs/notebooks/04_spectral_response_functions.ipynb)
5. [Raw data and DataFrame workflows](docs/notebooks/05_raw_data_and_dataframe_workflows.ipynb)
6. [Data access](docs/notebooks/06_data_access.ipynb)
7. [Advanced search](docs/notebooks/07_advanced_search.ipynb)
8. [Plotting spectral data](docs/notebooks/08_plotting.ipynb)
9. [Updating the catalogue](docs/notebooks/09_updating_the_catalogue.ipynb)

# Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, testing, documentation guidance, and where to propose catalogue-data changes.

# License

`xeo` is available under the [MIT License](LICENSE).

# Funding

The pilot of this project was funded by the Climate Change AI (CCAI) Innovation Grants program, hosted by CCAI with the support of the Global Methane Hub (GMH).

<p align="left">
  <img src="docs/public/ClimateChangeAI-Logo.png" alt="Climate Change AI" height="60">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/public/global-methane-hub-logo.png" alt="Global Methane Hub" height="60">
</p>
