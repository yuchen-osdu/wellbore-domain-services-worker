# Copyright 2023 Schlumberger
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

FROM cgr.dev/chainguard/wolfi-base AS builder

RUN apk add --no-cache python-3.15 py3.15-pip python-3.15-dev build-base libffi-dev
RUN python3 -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"
ENV PIP_EXTRA_INDEX_URL="https://community.opengroup.org/api/v4/projects/148/packages/pypi/simple https://community.opengroup.org/api/v4/projects/465/packages/pypi/simple"
WORKDIR /build

COPY pyproject.toml README.md LICENSE ./
COPY src/wdmsworker ./src/wdmsworker
RUN pip install --no-cache-dir '.[baremetal]' \
    && python -m pip uninstall -y pip

FROM cgr.dev/chainguard/wolfi-base

RUN apk add --no-cache python-3.15 tzdata \
    && rm -rf /usr/lib/python3.15/ensurepip
COPY --from=builder /opt/venv /opt/venv

ENV LANG=C.UTF-8
ENV PATH="/opt/venv/bin:$PATH"
ENV PIP_EXTRA_INDEX_URL="https://community.opengroup.org/api/v4/projects/148/packages/pypi/simple https://community.opengroup.org/api/v4/projects/465/packages/pypi/simple"
EXPOSE 8080
WORKDIR /
USER nonroot

CMD ["uvicorn", "wdmsworker.app:app", "--host", "0.0.0.0", "--port", "8080"]
