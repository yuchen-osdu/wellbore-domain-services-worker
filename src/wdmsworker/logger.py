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

import logging
from typing import Dict
from fastapi import Request

from . import constants
from .http_middlewares import get_context
from .constants import SERVICE_INTERNAL_NAME


def get_logger():
    """Return enriched logger from current request's context if exist or default service logger"""

    current_request_ctx = get_context()
    if current_request_ctx and current_request_ctx.logger:
        return current_request_ctx.logger

    return logging.getLogger(SERVICE_INTERNAL_NAME)


class RequestContextAdapter(logging.LoggerAdapter):
    """Enrich logger with request context by appending attributes after message logged"""

    def process(self, msg, kwargs):
        if self.extra and (my_context := self.extra.get("request_context", None)):
            return "%s | %s" % (msg, my_context), kwargs
        return msg, kwargs


def get_logger_from_request(request: Request):
    """ " Return logger enriched with request attributes: correlation-id, request-id"""

    request_context: Dict[str, str] = {}
    if request.headers.get(constants.CORRELATION_ID_HEADER_NAME):
        request_context.setdefault("correlation-id", request.headers[constants.CORRELATION_ID_HEADER_NAME])

    if request.headers.get(constants.REQUEST_ID_HEADER_NAME):
        request_context.setdefault("request-id", request.headers[constants.REQUEST_ID_HEADER_NAME])

    if request.headers.get(constants.PARTITION_ID_HEADER_NAME):
        request_context.setdefault("data-partition-id", request.headers[constants.PARTITION_ID_HEADER_NAME])

    if len(request_context):
        extra = {"request_context": request_context}
    else:
        extra = {}
    return RequestContextAdapter(get_logger(), extra=extra)
