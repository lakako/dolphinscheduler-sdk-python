# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

"""Test pydolphinscheduler java gateway via REST API."""

import pytest
from unittest.mock import patch, MagicMock

from pydolphinscheduler.rest_gateway import RestGateway, PyDSRestGatewayException

@pytest.fixture
def gateway():
    return RestGateway(address="127.0.0.1", port=12345, auth_token="test_token")

@patch("pydolphinscheduler.rest_gateway.requests.request")
def test_get_datasource_success(mock_request, gateway):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "code": 0,
        "msg": "success",
        "data": [{"name": "test_db", "type": "MYSQL"}]
    }
    mock_request.return_value = mock_resp

    result = gateway.get_datasource("test_db")
    assert result["name"] == "test_db"
    assert result["type"] == "MYSQL"

@patch("pydolphinscheduler.rest_gateway.requests.request")
def test_get_datasource_not_found(mock_request, gateway):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "code": 0,
        "msg": "success",
        "data": [{"name": "other_db", "type": "MYSQL"}]
    }
    mock_request.return_value = mock_resp

    with pytest.raises(PyDSRestGatewayException, match="Datasource test_db not found"):
        gateway.get_datasource("test_db")

@patch("pydolphinscheduler.rest_gateway.requests.request")
def test_api_error_raised(mock_request, gateway):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "code": 1001,
        "msg": "invalid token",
        "data": None
    }
    mock_request.return_value = mock_resp

    with pytest.raises(PyDSRestGatewayException, match="API Request Error: invalid token"):
        gateway.query_project_by_name("user", "test_project")
