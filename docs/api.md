---
outline: deep
---

## `xeo`

xeo - Earth observation instruments in Python.


**Classes:**

- [**Catalogue**](#xeo.Catalogue) – Awesome Earth Observation Instruments catalogue. 🐈
- [**Instrument**](#xeo.Instrument) – Earth observation instrument from the catalogue.
- [**Instruments**](#xeo.Instruments) – Collection of instruments in the catalogue.

**Functions:**

- [**plot_bands**](#xeo.plot_bands) – Plot instrument band ranges along the wavelength axis.
- [**plot_srf**](#xeo.plot_srf) – Plot spectral response functions for one or more instruments.

### `xeo.Catalogue` {#xeo.Catalogue}
```python
Catalogue(catalogue, instruments=None)
```

Bases: <code>[object](#object)</code>

Awesome Earth Observation Instruments catalogue. 🐈

**Parameters:**

- **catalogue** (<code>[dict](#dict)</code>) – Raw catalogue data.
- **instruments** (<code>[Instruments](#xeo.Instruments)</code>) – Instrument objects created from the raw catalogue.

**Examples:**

```pycon
>>> import xeo
>>> isinstance(xeo.catalogue, xeo.Catalogue)
True
>>> len(xeo.catalogue.instruments) > 0
True
```

**Functions:**

- [**search**](#xeo.Catalogue.search) – Search instruments using core metadata and spectral availability.
- [**to_dict**](#xeo.Catalogue.to_dict) – Return an independent dictionary containing the raw catalogue.
- [**update**](#xeo.Catalogue.update) – Download the current upstream catalogue when it is newer.

**Attributes:**

- [**data**](#xeo.Catalogue.data) – Raw, JSON-serializable catalogue data.
- [**href**](#xeo.Catalogue.href) – URL of the catalogue. Equivalent to :attr:`link`.
- [**instruments**](#xeo.Catalogue.instruments) – Instruments available in the catalogue.
- [**link**](#xeo.Catalogue.link) – URL of the catalogue.
- [**name**](#xeo.Catalogue.name) – Name of the catalogue.
- [**updated**](#xeo.Catalogue.updated) – UTC time (ISO 8601) when the catalogue content last changed.
- [**version**](#xeo.Catalogue.version) – Version of the catalogue.

#### `data` {#xeo.Catalogue.data}
```python
data = catalogue
```

Raw, JSON-serializable catalogue data.

#### `href` {#xeo.Catalogue.href}
```python
href = catalogue['link']
```

URL of the catalogue. Equivalent to :attr:`link`.

#### `instruments` {#xeo.Catalogue.instruments}
```python
instruments = instruments
```

Instruments available in the catalogue.

#### `link` {#xeo.Catalogue.link}
```python
link = catalogue['link']
```

URL of the catalogue.

#### `name` {#xeo.Catalogue.name}
```python
name = catalogue['name']
```

Name of the catalogue.

#### `search` {#xeo.Catalogue.search}
```python
search(**kwargs)
```

Search instruments using core metadata and spectral availability.

Search values are matched exactly, except that ``start_date`` also
accepts :class:`datetime.date` objects and inclusive intervals
formatted as ``YYYY-MM-DD/YYYY-MM-DD``. Different properties are
combined with AND. A list, tuple, or set supplied for one property
uses OR, and list-valued instrument
properties such as ``operator`` and ``platform`` match when any
requested value is present.

**Parameters:**

- ****kwargs** (<code>[Any](#typing.Any)</code>) – Required instrument properties to match. ``has_srf``,
``has_bands`` and ``has_radar`` are also accepted as boolean
filters.

**Returns:**

- <code>[Instruments](#xeo.Instruments)</code> – A frozen collection containing the matching instruments in
catalogue order.


**Examples:**

```pycon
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
```

#### `to_dict` {#xeo.Catalogue.to_dict}
```python
to_dict()
```

Return an independent dictionary containing the raw catalogue.

#### `update` {#xeo.Catalogue.update}
```python
update()
```

Download the current upstream catalogue when it is newer.

The complete catalogue is downloaded from the Awesome Earth Observation
Instruments repository. When it changed after the local copy, it is
saved in the per-user cache and the catalogue and instrument objects
in the current Python session are refreshed. Later imports load the
newest of the saved and the bundled catalogue, so installing a newer
xeo release is never overridden by an older download.

<details class="note" open markdown="1">
<summary>Notes</summary>

This method requires an internet connection. The catalogue is saved
as ``catalogue.json`` in the cache directory, which can be changed
with the ``XEO_CACHE_DIR`` environment variable.

</details>

**Examples:**

```pycon
>>> import xeo
>>> xeo.catalogue.update()
The catalogue is already up to date (last changed <timestamp>).
```

#### `updated` {#xeo.Catalogue.updated}
```python
updated = catalogue.get('updated')
```

UTC time (ISO 8601) when the catalogue content last changed.

#### `version` {#xeo.Catalogue.version}
```python
version = catalogue['version']
```

Version of the catalogue.

### `xeo.Instrument` {#xeo.Instrument}
```python
Instrument(instrument)
```

Bases: <code>[object](#object)</code>

Earth observation instrument from the catalogue.

Core metadata is available directly as attributes. The complete source record
remains available through :attr:`data`.

**Examples:**

```pycon
>>> import xeo
>>> xeo.instruments.MSI_S2A
Instrument(MSI_S2A: MultiSpectral Instrument)
>>> xeo.instruments.MSI_S2A.operator
['ESA', 'Copernicus']
>>> xeo.instruments.MSI_S2A.bands().shape
(13, 6)
```

**Functions:**

- [**bands**](#xeo.Instrument.bands) – Return spectral bands as a DataFrame, when available.
- [**frequencies**](#xeo.Instrument.frequencies) – Return radar frequencies as a DataFrame, when available.
- [**get_data_access**](#xeo.Instrument.get_data_access) – Return metadata for an available data access point.
- [**radar_modes**](#xeo.Instrument.radar_modes) – Return radar acquisition modes as a DataFrame, when available.
- [**srf**](#xeo.Instrument.srf) – Return the spectral response function as a DataFrame, when available. 🐱
- [**to_dict**](#xeo.Instrument.to_dict) – Return an independent dictionary containing the instrument record.

**Attributes:**

- [**acronym**](#xeo.Instrument.acronym) (<code>[str](#str)</code>) – Instrument acronym.
- [**availability**](#xeo.Instrument.availability) (<code>[str](#str)</code>) – Instrument data accessibility level.
- [**contributors**](#xeo.Instrument.contributors) (<code>[list](#list)[[str](#str)]</code>) – GitHub profile URLs for contributors to the instrument record.
- [**data**](#xeo.Instrument.data) (<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code>) – Complete instrument record from the catalogue.
- [**data_links**](#xeo.Instrument.data_links) (<code>[list](#list)[[str](#str)]</code>) – URLs where instrument data products can be accessed.
- [**end_date**](#xeo.Instrument.end_date) (<code>[str](#str) | None</code>) – End of instrument operation, when available.
- [**extension_names**](#xeo.Instrument.extension_names) (<code>[list](#list)[[str](#str)]</code>) – Names of the extensions available for this instrument.
- [**extensions**](#xeo.Instrument.extensions) (<code>[dict](#dict)[[str](#str), [Any](#typing.Any)]</code>) – Domain-specific instrument metadata extensions.
- [**family**](#xeo.Instrument.family) (<code>[str](#str)</code>) – Instrument family, e.g. ``"OLI"`` for both OLI and OLI2. 🐈‍⬛
- [**family_members**](#xeo.Instrument.family_members) (<code>[list](#list)[[str](#str)]</code>) – Identifiers of the other instruments in the same family.
- [**has_bands**](#xeo.Instrument.has_bands) (<code>[bool](#bool)</code>) – Whether materialized spectral band definitions are available.
- [**has_radar**](#xeo.Instrument.has_radar) (<code>[bool](#bool)</code>) – Whether radar characteristics (the radar extension) are available.
- [**has_srf**](#xeo.Instrument.has_srf) (<code>[bool](#bool)</code>) – Whether a spectral response function is available.
- [**id**](#xeo.Instrument.id) (<code>[str](#str)</code>) – Instrument identifier.
- [**name**](#xeo.Instrument.name) (<code>[str](#str)</code>) – Full instrument name.
- [**notes**](#xeo.Instrument.notes) (<code>[str](#str) | None</code>) – Additional notes, when available.
- [**operator**](#xeo.Instrument.operator) (<code>[list](#list)[[str](#str)]</code>) – Organizations operating the instrument.
- [**platform**](#xeo.Instrument.platform) (<code>[list](#list)[[str](#str)]</code>) – Platforms carrying the instrument.
- [**platform_companions**](#xeo.Instrument.platform_companions) (<code>[list](#list)[[str](#str)]</code>) – Identifiers of other instruments on the same platform.
- [**platform_type**](#xeo.Instrument.platform_type) (<code>[str](#str)</code>) – Class of platform carrying the instrument.
- [**references**](#xeo.Instrument.references) (<code>[list](#list)[[str](#str)]</code>) – Reference URLs for the instrument.
- [**start_date**](#xeo.Instrument.start_date) (<code>[str](#str)</code>) – Start of instrument operation.
- [**status**](#xeo.Instrument.status) (<code>[str](#str)</code>) – Instrument lifecycle status.
- [**type**](#xeo.Instrument.type) (<code>[str](#str)</code>) – Instrument sensing modality.

#### `acronym` {#xeo.Instrument.acronym}
```python
acronym: str
```

Instrument acronym.

#### `availability` {#xeo.Instrument.availability}
```python
availability: str
```

Instrument data accessibility level.

#### `bands` {#xeo.Instrument.bands}
```python
bands()
```

Return spectral bands as a DataFrame, when available.

The DataFrame is indexed by band identifier. ``None`` is returned when
the instrument has no materialized spectral band definitions.

#### `contributors` {#xeo.Instrument.contributors}
```python
contributors: list[str]
```

GitHub profile URLs for contributors to the instrument record.

#### `data` {#xeo.Instrument.data}
```python
data: dict[str, Any]
```

Complete instrument record from the catalogue.

#### `data_links` {#xeo.Instrument.data_links}
```python
data_links: list[str]
```

URLs where instrument data products can be accessed.

#### `end_date` {#xeo.Instrument.end_date}
```python
end_date: str | None
```

End of instrument operation, when available.

#### `extension_names` {#xeo.Instrument.extension_names}
```python
extension_names: list[str]
```

Names of the extensions available for this instrument.

#### `extensions` {#xeo.Instrument.extensions}
```python
extensions: dict[str, Any]
```

Domain-specific instrument metadata extensions.

#### `family` {#xeo.Instrument.family}
```python
family: str
```

Instrument family, e.g. ``"OLI"`` for both OLI and OLI2. 🐈‍⬛

#### `family_members` {#xeo.Instrument.family_members}
```python
family_members: list[str]
```

Identifiers of the other instruments in the same family.

#### `frequencies` {#xeo.Instrument.frequencies}
```python
frequencies()
```

Return radar frequencies as a DataFrame, when available.

The DataFrame is indexed by frequency identifier (for example ``"C"``).
Center frequencies are expressed in GHz and bandwidths in MHz. The
``polarizations`` column lists the polarization channels available at
each frequency. ``None`` is returned when the instrument has no radar
extension.

**Examples:**

```pycon
>>> import xeo
>>> list(xeo.instruments.CSAR_S1C.frequencies().index)
['C']
```

#### `get_data_access` {#xeo.Instrument.get_data_access}
```python
get_data_access(provider='ee', processing_level='primary')
```

Return metadata for an available data access point.

**Parameters:**

- **provider** (<code>[str](#str)</code>) – Data provider. One of ``ee``, ``planetary_computer``, ``cdse``, or
``eopf``.
- **processing_level** (<code>[str](#str)</code>) – Processing or product level. One of ``primary``, ``boa``, ``toa``,
``raw``, ``lst``, ``wst``, ``grd``, ``rtc``, or ``slc``.

**Returns:**

- <code>[dict](#dict) or None</code> – A dictionary containing ``stac_endpoint``, ``collection``, and
``docs``. Missing values, such as the Earth Engine STAC endpoint,
are represented by ``None``. ``None`` is returned when the provider
or processing level is valid but unavailable for this instrument.


**Examples:**

```pycon
>>> import xeo
>>> xeo.instruments.MSI_S2A.get_data_access()["collection"]
'COPERNICUS/S2_SR_HARMONIZED'
>>> xeo.instruments.MSI_S2A.get_data_access("cdse", "toa")["collection"]
'sentinel-2-l1c'
>>> xeo.instruments.MSI_S2A.get_data_access(processing_level="raw") is None
True
```

#### `has_bands` {#xeo.Instrument.has_bands}
```python
has_bands: bool
```

Whether materialized spectral band definitions are available.

#### `has_radar` {#xeo.Instrument.has_radar}
```python
has_radar: bool
```

Whether radar characteristics (the radar extension) are available.

#### `has_srf` {#xeo.Instrument.has_srf}
```python
has_srf: bool
```

Whether a spectral response function is available.

#### `id` {#xeo.Instrument.id}
```python
id: str
```

Instrument identifier.

#### `name` {#xeo.Instrument.name}
```python
name: str
```

Full instrument name.

#### `notes` {#xeo.Instrument.notes}
```python
notes: str | None
```

Additional notes, when available.

#### `operator` {#xeo.Instrument.operator}
```python
operator: list[str]
```

Organizations operating the instrument.

#### `platform` {#xeo.Instrument.platform}
```python
platform: list[str]
```

Platforms carrying the instrument.

#### `platform_companions` {#xeo.Instrument.platform_companions}
```python
platform_companions: list[str]
```

Identifiers of other instruments on the same platform.

#### `platform_type` {#xeo.Instrument.platform_type}
```python
platform_type: str
```

Class of platform carrying the instrument.

#### `radar_modes` {#xeo.Instrument.radar_modes}
```python
radar_modes()
```

Return radar acquisition modes as a DataFrame, when available.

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

**Examples:**

```pycon
>>> import xeo
>>> list(xeo.instruments.CSAR_S1C.radar_modes().index)
['SM', 'IW', 'EW', 'WV']
```

#### `references` {#xeo.Instrument.references}
```python
references: list[str]
```

Reference URLs for the instrument.

#### `srf` {#xeo.Instrument.srf}
```python
srf(*, refresh=False)
```

Return the spectral response function as a DataFrame, when available. 🐱

``None`` is returned when the instrument has no spectral response
function in the catalogue. URL-based SRFs are downloaded on first use
and stored in a per-user cache. Later calls reuse the cached CSV.
The cache is keyed by the checksum recorded in the catalogue, so
corrected SRFs are downloaded again after a catalogue update.

**Parameters:**

- **refresh** (<code>[bool](#bool)</code>) – Download the SRF again even when a cached copy is available.

#### `start_date` {#xeo.Instrument.start_date}
```python
start_date: str
```

Start of instrument operation.

#### `status` {#xeo.Instrument.status}
```python
status: str
```

Instrument lifecycle status.

#### `to_dict` {#xeo.Instrument.to_dict}
```python
to_dict()
```

Return an independent dictionary containing the instrument record.

#### `type` {#xeo.Instrument.type}
```python
type: str
```

Instrument sensing modality.

### `xeo.Instruments` {#xeo.Instruments}
Bases: <code>[Box](#box.Box)</code>

Collection of instruments in the catalogue.

Instruments support both mapping and attribute access. 😺

**Examples:**

```pycon
>>> import xeo
>>> xeo.instruments.MSI_S2A
Instrument(MSI_S2A: MultiSpectral Instrument)
>>> xeo.instruments["MSI_S2A"] is xeo.instruments.MSI_S2A
True
```

### `xeo.plot_bands` {#xeo.plot_bands}
```python
plot_bands(instruments, *, ax=None, figsize=None, title='Spectral bands', band_labels=True)
```

Plot instrument band ranges along the wavelength axis.

Overlapping bands are placed in compact sub-lanes within the instrument's
row. Non-overlapping bands reuse the same lane.

**Parameters:**

- **instruments** (<code>str, sequence, or dict</code>) – One instrument id, several ids, a dictionary mapping instrument ids to
selected bands, or a list of such dictionaries. A selection can be one
band id, a sequence of band ids, or styled bands such as
``{"MSI_S2A": [{"B4": {"color": "red", "linewidth": 2}}]}``.
A list of dictionaries can define different selections and styles for
each instrument. Style dictionaries accept Matplotlib ``barh`` keyword
arguments.
- **ax** (<code>[Axes](#matplotlib.axes.Axes)</code>) – Axes on which to draw. A new figure and axes are created by default.
- **figsize** (<code>tuple of float</code>) – Figure size in inches when creating new axes. It cannot be combined
with ``ax``.
- **title** (<code>[str](#str) or None</code>) – Axes title. Use ``None`` to leave the title unset.
- **band_labels** (<code>[bool](#bool)</code>) – Whether to place band ids on their wavelength ranges.

**Returns:**

- <code>[Axes](#matplotlib.axes.Axes)</code> – The axes containing the plot.


**Examples:**

```pycon
>>> import xeo
>>> ax = xeo.plot_bands({"MSI_S2A": ["B2", "B3", "B4"]})
```

### `xeo.plot_srf` {#xeo.plot_srf}
```python
plot_srf(instruments, *, ax=None, figsize=None, title='Spectral response functions', band_labels=True, legend=True)
```

Plot spectral response functions for one or more instruments.

Curves use one default color per instrument. Band ids are placed near their
response peaks and distributed across vertical label levels when nearby
peaks would otherwise collide.

**Parameters:**

- **instruments** (<code>str, sequence, or dict</code>) – One instrument id, several ids, a dictionary mapping instrument ids to
selected bands, or a list of such dictionaries. A selection can be one
band id, a sequence of band ids, or styled bands such as
``{"MSI_S2A": [{"B4": {"color": "red", "linestyle": "--"}}]}``.
A list of dictionaries can define different selections and styles for
each instrument. Style dictionaries accept Matplotlib ``plot`` keyword
arguments.
- **ax** (<code>[Axes](#matplotlib.axes.Axes)</code>) – Axes on which to draw. A new figure and axes are created by default.
- **figsize** (<code>tuple of float</code>) – Figure size in inches when creating new axes. It cannot be combined
with ``ax``.
- **title** (<code>[str](#str) or None</code>) – Axes title. Use ``None`` to leave the title unset.
- **band_labels** (<code>[bool](#bool)</code>) – Whether to place band ids near the response peaks.
- **legend** (<code>[bool](#bool)</code>) – Whether to add an instrument legend.

**Returns:**

- <code>[Axes](#matplotlib.axes.Axes)</code> – The axes containing the plot.


**Examples:**

```pycon
>>> import xeo
>>> ax = xeo.plot_srf({"MSI_S2A": ["B2", "B3", "B4"]})
```
