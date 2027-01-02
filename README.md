# Introduction

Open Subsurface Data Universe (OSDU) Wellbore-DDMS Worker is a python backend service used internally by the [OSDU Wellbore DDMS](https://community.opengroup.org/osdu/platform/domain-data-mgmt-services/wellbore/wellbore-domain-services).
It is a single, containerized service written in Python that provides an internal API for accessing wellbore bulk data.

## Runtime compatibility

Container images and CI use Python 3.15 with pandas 3.1, NumPy 2.5 and PyArrow 26.
The package retains its Python 3.12 minimum and supports pandas 2.3.2 or later
(`pandas>=2.3.2,<4`), so library consumers can stay on pandas 2. Pandas 3 infers
string columns as `str` instead of `object`, including dtype labels in curve
metadata. String filters and update-session type checks treat `object` and `str`
as the same kind, so data stored with pandas 2 stays compatible.

## JSON curve values

JSON ingestion converts date-like curves to datetime only when their values are
unambiguous. Date-like curves are those pandas recognizes by name: `date`,
`datetime`, `modified`, names starting with `timestamp` or ending with `_at` or
`_time` (case-insensitive). Such a curve becomes `datetime64[ns]`, keeping any
time zone, when all non-null values are ISO 8601 strings, or epoch numbers or
integer strings greater than 31536000 (unit inferred as s, ms, us or ns).
Other values are kept as supplied strings; for example, `"06/11/2023"` is not
guessed as either June 11 or November 6. The conversion is the same with
pandas 2 and pandas 3. Parquet ingestion preserves explicitly typed columns.

A reference curve must be numeric or datetime; otherwise the write is rejected
with 422. In `completion=update` sessions, a curve already stored as datetime
must be sent as ISO 8601 or epoch values: a curve kept as strings is rejected
with 422 as a heterogeneous data type.

# Install & run

Dependencies are managed with [uv](https://docs.astral.sh/uv/). `uv.lock`
(resolved from `pyproject.toml`) is the source of truth; the checked-in
`requirements.txt` / `requirements_dev.txt` are generated exports of that lock,
kept for `pip install -r` compatibility. The private OSDU package index is
configured in `pyproject.toml` (`[[tool.uv.index]]`), so no extra index URL has
to be set when using uv.

### Local installation

Create / refresh the `.venv` with the dev tooling installed:
> uv sync --extra dev

Then activate it:
> source .venv/bin/activate

(Plain pip still works if preferred:
`pip install -e ".[dev]" --extra-index-url https://community.opengroup.org/api/v4/projects/465/packages/pypi/simple`)

### Updating dependencies

Edit `pyproject.toml`, then refresh the lock and the exported requirements:
> ./scripts/regenerate-requirements.sh

The CI job `verify-uv-lock-and-requirements` enforces that `uv.lock` is current
(`uv lock --locked`) and that the committed `requirements*.txt` match the lock.

### Development packages

Trusted feature-branch pipelines publish development packages to the same OSDU
package registry as stable releases (project 465). The `deploylib-snapshot` job
increments the patch version and appends the pipeline IID and commit SHA, for
example `0.3.2.dev1234+abcdef12`. This version change exists only in the publishing
job; the committed project version and lockfile are unchanged.

The job artifacts contain `snapshot-version.txt` and the built distributions.
For temporary downstream testing, pin `osdu-wbddms-worker` to that exact version
and regenerate the downstream lockfile and requirements. Draft MRs can publish
through their trusted branch; ordinary branches and MR-event pipelines do not
publish development packages.

### Run it

Run service locally with auto reload:
> uv run uvicorn wdmsworker.app:app --port 8080 --reload

# Test & contribute

Install dependencies (dev tooling: `pytest`, `ruff`, `ty`, ...):
> uv sync --extra dev

Update dependencies after editing `pyproject.toml`:
> ./scripts/regenerate-requirements.sh


## Cloud provider code specific

### Code
Each provider needs to add its own implementation of:
- blob storage
- tenant resolution function from data partition id
- _(optional)_  logging message export and any other specific initialization.

Dedicated cloud provider code can be put under folder [wdmsworker/provider](./src/wdmsworker/provider).  
The code hook is done at the startup event of the FastAPI app and the switch is done inside function 
[`initialize_provider`](./src/wdmsworker/provider/__init__.py) based on the value of the environment variable
`CLOUD_PROVIDER`.  

see [implementation for Azure](./src/wdmsworker/provider/azure/__init__.py).

### Dependencies
Provider specific dependencies are expected to be listed as optional inside [pyproject.toml (line 59)](./pyproject.toml).  
Installation for a specific provider is then done this way:

````
pip install .[provider]
````

specifying extra index url directly in pip install command:

````
pip install .[provider] --extra-index-url https://community.opengroup.org/api/v4/projects/465/packages/pypi/simple
````

## Run tests


### Unit tests

> uv run pytest ./tests/unit

### Service tests
Service tests are testing the service edge, meaning the rest APIs. There are two mode.  
* Service run locally as in its own process _(default)_. This mode provides loose coupling testing.
* Service embedded in test process using FastAPI/Starlette [TestClient](https://fastapi.tiangolo.com/tutorial/testing/#testing).
This mode allows to debug the service while running the tests.

The mode can be changed using command line flag `--no-subprocess`:

#### Default mode
_service in dedicated process_
> pytest ./tests/service

#### Embedded mode:
_service run inside test process using `TestClient`_
> pytest --no-subprocess ./tests/service


### Security tests
These security tests ensure the wdms-worker service is not reachable from outside world and only by WDMS.   

Indeed, wdms-workers APIs require authentication with a Bearer token. However, records ACL are **verified ONLY at WDMS level**. That is why, incoming requests are restricted they can come from only from WDMS.  

See dedicated readme file [here](tests/security/readme.md).


## Code cleaning

It requires `dev` dependencies.

### Formatter and linter (ruff)

see [Ruff](https://docs.astral.sh/ruff/) documentation for more details.

Format the code:
> ruff format .

Lint the code (and auto-fix where possible):
> ruff check .
> ruff check --fix .

### Static type checking

see [ty](https://docs.astral.sh/ty/) documentation for more details. To check static typing, run command:
> ty check src

_Note: ty is configured in `[tool.ty]` in `pyproject.toml`. Imports from the optional cloud provider SDKs
(`az`, `gc`, `baremetal` extras) are allowed to be unresolved, since they are not part of the `dev` environment._

### Automate above tools with Git pre-commit hook
This setup needs to be done once.
> pre-commit install

It will setup git hook (`.git/hooks/pre-commit`) to use *.precommit-config.yaml* file.  
If needed, for example after *.precommit-config.yaml* modifications run
> pre-commit autoupdate  

## Packaging
In order to build `wdms-bulk-worker` as a package `setuptools`, `wheel`, `build` are needed. Either install then manually or
run the command:
> pip install -e ".[pkg]"

Create a package:
> python -m build


# Docker image
## Build image
> tag=0.0.1  
> docker build -t wdms-worker:$tag --rm . -f ./deployment/wdms-worker.DockerFile

## Run local & expose port
> mylocaldir=/home/user  
>docker run -p 8080:8080 -e USE_LOCALFS_BLOB_STORAGE_WITH_PATH=$mylocaldir wdms-worker:$tag
