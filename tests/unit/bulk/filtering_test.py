# Copyright 2026 Equinor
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

import pandas as pd
import pytest

from wdmsworker.bulk.filtering import apply_bulk_filters, extract_bulk_filters
from wdmsworker.model.filtering_model import ValueFilters


@pytest.mark.parametrize(
    "bulk_filter, expected_codes",
    [
        ("code:eq:2", ["2"]),
        ("code:in:(1, 10)", ["1", "10"]),
        ("code:gt:1", ["2", "10"]),
        ("code:neq:abc", ["1", "2", "10"]),
    ],
)
@pytest.mark.parametrize("string_dtype", [object, None], ids=["object", "inferred"])
def test_filter_string_column_with_numeric_looking_values(bulk_filter, expected_codes, string_dtype):
    # inferred string dtype is `object` with pandas 2 and `str` with pandas 3
    df = pd.DataFrame({"MD": [0, 1, 2], "code": pd.Series(["1", "2", "10"], dtype=string_dtype)})

    filtered = apply_bulk_filters(df, ValueFilters(extract_bulk_filters([bulk_filter])))

    assert filtered["code"].tolist() == expected_codes
