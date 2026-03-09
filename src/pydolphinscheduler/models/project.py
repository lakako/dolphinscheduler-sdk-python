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

"""DolphinScheduler Project object."""

from __future__ import annotations

from pydolphinscheduler import configuration
from pydolphinscheduler.rest_gateway import gateway
from pydolphinscheduler.models import BaseSide


class Project(BaseSide):
    """DolphinScheduler Project object."""

    def __init__(
        self,
        name: str = configuration.WORKFLOW_PROJECT,
        description: str | None = None,
        code: int | None = None,
    ):
        super().__init__(name, description)
        self.code = code

    def create_if_not_exists(self, user=None) -> None:
        """Create Project if not exists."""
        user = user or gateway.get_user_info().get("userName")
        gateway.create_or_grant_project(user, self.name, self.description)
        # TODO recover result checker
        # gateway_result_checker(result, None)

    @classmethod
    def get_project_by_name(cls, user=None, name=None) -> Project:
        """Get Project by name."""
        user = user or gateway.get_user_info().get("userName")
        project = gateway.query_project_by_name(user, name)
        if project is None:
            return cls()
        return cls(
            name=project.get("name"),
            description=project.get("description"),
            code=project.get("code"),
        )

    def update(
        self,
        user=None,
        project_code=None,
        project_name=None,
        description=None,
    ) -> None:
        """Update Project."""
        user = user or gateway.get_user_info().get("userName")
        gateway.update_project(user, project_code, project_name, description)
        self.name = project_name
        self.description = description

    def delete(self, user=None) -> None:
        """Delete Project."""
        user = user or gateway.get_user_info().get("userName")
        gateway.delete_project(user, self.code)
        self.delete_all()
