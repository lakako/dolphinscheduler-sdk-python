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

"""DolphinScheduler User object."""

from __future__ import annotations

from pydolphinscheduler import configuration
from pydolphinscheduler.rest_gateway import gateway
from pydolphinscheduler.models import BaseSide, Tenant


class User(BaseSide):
    """DolphinScheduler User object."""

    _KEY_ATTR = {
        "name",
        "password",
        "email",
        "phone",
        "tenant",
        "queue",
        "status",
    }

    def __init__(
        self,
        name: str | None = None,
        password: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        tenant: str | None = None,
        queue: str | None = configuration.WORKFLOW_QUEUE,
        status: int | None = None,
    ):
        if any(x is None for x in [name, email, phone, tenant, status]):
            user_info = gateway.get_user_info()
        else:
            user_info = {}

        name = name or user_info.get("userName")
        super().__init__(name)
        self.user_id: int | None = None
        self.password = password or "dolphinscheduler123"
        self.email = email or user_info.get("email")
        self.phone = phone or user_info.get("phone")
        self.tenant = tenant or user_info.get("tenantCode")
        self.queue = queue
        self.status = status if status is not None else user_info.get("state", 1)

    def create_tenant_if_not_exists(self) -> None:
        """Create tenant object."""
        tenant = Tenant(name=self.tenant, queue=self.queue)
        tenant.create_if_not_exists(self.queue)

    def create_if_not_exists(self, **kwargs):
        """Create User if not exists."""
        # Should make sure queue already exists.
        self.create_tenant_if_not_exists()
        user = gateway.create_user(
            self.name,
            self.password,
            self.email,
            self.phone,
            self.tenant,
            self.queue,
            self.status,
        )
        self.user_id = user.get("id")
        # TODO recover result checker
        # gateway_result_checker(result, None)

    @classmethod
    def get_user(cls, user_id) -> User:
        """Get User."""
        user = gateway.query_user(user_id)
        if user is None:
            return cls("")
        user_id = user.get("id")
        user = cls(
            name=user.get("userName"),
            password=user.get("userPassword"),
            email=user.get("email"),
            phone=user.get("phone"),
            tenant=user.get("tenantCode"),
            queue=user.get("queueName"),
            status=user.get("state"),
        )
        user.user_id = user_id
        return user

    def update(
        self,
        password=None,
        email=None,
        phone=None,
        tenant=None,
        queue=None,
        status=None,
    ) -> None:
        """Update User."""
        user = gateway.update_user(
            self.name,
            password,
            email,
            phone,
            tenant,
            queue,
            status,
        )
        self.user_id = user.get("id")
        self.name = user.get("userName")
        self.password = user.get("userPassword")
        self.email = user.get("email")
        self.phone = user.get("phone")
        self.queue = user.get("queueName")
        self.status = user.get("state")

    def delete(self) -> None:
        """Delete User."""
        gateway.delete_user(self.name, self.user_id)
        self.delete_all()
