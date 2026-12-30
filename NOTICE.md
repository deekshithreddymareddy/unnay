# Third-party parts and their licences

Unnay Astro is free software under the GNU Affero General Public License, version 3 or any
later version (AGPL-3.0-or-later). The full text is in [LICENSE](LICENSE). Copyright (C) 2026 the authors of
Unnay Astro.

It uses the parts below. Each one keeps its own licence. The packages are not copied into
this repository, except where a folder is named. `pip` installs them.

## Why the whole project is AGPL

**Swiss Ephemeris** calculates all positions. Copyright (C) 1997 to 2021 Astrodienst AG,
Switzerland. It is offered under the AGPL or under a paid professional licence. Unnay Astro uses
the AGPL option, so the whole project has to be under the AGPL as well.

| Part | Where | Licence |
|---|---|---|
| Swiss Ephemeris, https://www.astro.com/swisseph/ | inside the package `pysweph` | AGPL-3.0 |
| Its data files `sepl_18.se1` and `semo_18.se1` | `vama/ephe/`, unchanged, with the notice in `LICENSE-SwissEphemeris.txt` | AGPL-3.0 |
| pysweph 2.10.3.6, the Python connection, https://github.com/sailorfe/pysweph | package | AGPL-3.0 |

## Data, fonts and pictures in this repository

| Part | Where | Licence and credit |
|---|---|---|
| List of places | `vama_web/data/places.tsv`, made by `scripts/build_places.py` | Data from [GeoNames](https://www.geonames.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed: places were selected, shortened and merged. |
| Clocks before 1970 of 75 time zones | `vama/data/old_clocks.json`, made by `scripts/build_old_clocks.py` | From the [time zone database](https://www.iana.org/time-zones), in the public domain. |
| Large cities for the report about places | `vama/data/cities.json` | Selected from the same list, so GeoNames and CC BY 4.0 too. |
| Outline of the continents | `vama_web/data/land.json` | [Natural Earth](https://www.naturalearthdata.com/), 1:110m land, public domain. Changed: small islands and Antarctica were left out, and the points were rounded. |
| Eczar | `vama_web/static/fonts/`, `vama_web/exports/fonts/` | Copyright 2014 The Eczar Project Authors. SIL Open Font License 1.1, text in `OFL-Eczar.txt` in both folders. |
| Mukta | the same two folders | Copyright (c) 2014 Girish Dalvi, Ek Type. SIL Open Font License 1.1, text in `OFL-Mukta.txt` in both folders. |
| Changes to both fonts | `vama_web/static/fonts/` | Web versions with Latin letters only. The files `*-rupee.woff2` hold only the sign ₹. |
| Planets, zodiac signs, icons, logo | `vama_web/templates/_planets.svg`, `_zodiac.svg`, `_covers.svg`, `vama_web/static/icon.svg`, `cover-arch.svg`, `cover-step.svg` | Drawn as code for this project. AGPL, like the rest. The line of text in `cover-arch.svg` is set in Eczar (see above). |
| Picture files | `vama_web/static/*.png`, `favicon.ico`, `vama_web/exports/art/` | Made from those drawings by `scripts/build_images.py`. Nothing was taken from elsewhere. Only `exports/art/ganesh-line.png` and `exports/art/mantras/` are lines of text, set once in Eczar (see above). |
| JavaScript | `vama_web/static/*.js` | Written for this project. No library is used. |

## Python packages the website needs

| Package | Version | Licence |
|---|---|---|
| Flask | 3.1.3 | BSD-3-Clause |
| Werkzeug | 3.1.9 | BSD-3-Clause |
| Jinja2 | 3.1.6 | BSD-3-Clause |
| MarkupSafe | 3.0.4 | BSD-3-Clause |
| itsdangerous | 2.2.0 | BSD-3-Clause |
| click | 8.5.1 | BSD-3-Clause |
| colorama (Windows only) | 0.4.6 | BSD-3-Clause |
| blinker | 1.9.0 | MIT |
| waitress (the server of a public site, serve.py) | 3.0.2 | ZPL-2.1 |
| reportlab | 5.1.3 | BSD-3-Clause |
| rl_accel | 0.9.3 | BSD-3-Clause |
| charset-normalizer | 3.5.3 | MIT |
| pillow | 13.0.0 | MIT-CMU |
| tzdata | 2026.6 | Apache-2.0 |
| anthropic (only used if AI writing is switched on) | 2.17.0 | Apache-2.0 |

`anthropic` brings these with it:

| Package | Version | Licence |
|---|---|---|
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| docstring_parser | 0.18.0 | MIT |
| h11 | 0.16.0 | MIT |
| httpcore2 | 2.18.1 | BSD-3-Clause |
| httpx2 | 2.18.1 | BSD-3-Clause |
| idna | 3.21 | BSD-3-Clause |
| jiter | 0.19.0 | MIT |
| opentelemetry-api | 1.46.1 | Apache-2.0 |
| pydantic | 2.14.4 | MIT |
| pydantic_core | 2.50.5 | MIT |
| sniffio | 1.3.1 | MIT or Apache-2.0 |
| truststore | 0.10.5 | MIT |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |

## Only for the tests

| Package | Version | Licence |
|---|---|---|
| pytest | 9.2.0 | MIT |
| iniconfig | 2.3.1 | MIT |
| pluggy | 1.7.0 | MIT |
| Pygments | 2.21.0 | BSD-2-Clause |
| packaging | 26.4 | Apache-2.0 or BSD-2-Clause |
| pypdf | 7.3.0 | BSD-3-Clause |
| playwright (browser tests and pictures) | 1.65.3 | Apache-2.0 |
| greenlet | 3.5.6 | MIT and PSF-2.0 |

**PyJHora 5.0.6** by Sundar Sundaresan, AGPL-3.0-or-later, is the program our results are
compared with. It is installed in its own environment and is used only by the files
`tests/pyjhora/make_...py`. The website never loads it. Its answers for made-up charts and for
the sky are saved as JSON files in the same folder. It needs numpy (BSD-3-Clause and others),
requests (Apache-2.0), certifi (MPL-2.0), python-dateutil (BSD-3-Clause), pytz, geopy,
geographiclib, geocoder, ratelim, future, six, urllib3 and setuptools (all MIT), decorator
(BSD-2-Clause), and some of the packages above.

## How this list was made

The versions and licences come from the installed packages (`importlib.metadata`) in December
2026. `requirements.txt` fixes the versions of the packages it names; a package that these bring
with them can be a little newer on a new installation, under the same licence. Where a package gives no short licence name, its licence file was read. All of them can
be used together with the AGPL.
