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

"""Module java gateway, contain gateway behavior via REST API."""

from __future__ import annotations

import logging
from typing import Any

import requests
from requests.exceptions import RequestException

from pydolphinscheduler import __version__, configuration
from pydolphinscheduler.exceptions import PyDSRestGatewayException

logger = logging.getLogger(__name__)


def gateway_result_checker(
    result: Any,
    msg_check: str | None = None,
) -> Any:
    return result


class RestGateway:
    """Launch rest gateway to pydolphin scheduler."""

    def __init__(
        self,
        base_url: str | None = None,
        auth_token: str | None = None,
    ):
        self.base_url = base_url or configuration.API_BASE_URL
        self.auth_token = auth_token or configuration.API_AUTH_TOKEN

    def _request(self, method: str, endpoint: str, **kwargs) -> Any:
        url = f"{self.base_url}{endpoint}"
        headers = kwargs.pop("headers", {})
        if self.auth_token:
            headers["token"] = self.auth_token
        try:
            response = requests.request(method, url, headers=headers, **kwargs)
            
            # Print response for debugging
            logger.debug(f"{method} {url} returned {response.status_code}")
            
            response.raise_for_status()
            res = response.json()
            if res.get("code") != 0:
                raise PyDSRestGatewayException(f"API Request Error: {res.get('msg')} ({res.get('code')})")
            return res.get("data")
        except RequestException as e:
            raise PyDSRestGatewayException(f"Failed to connect to DolphinScheduler API: {e}")

    @property
    def gateway(self):
        return self

    @property
    def entry_point(self):
        return self

    def get_gateway_version(self):
        return __version__

    def get_user_info(self):
        if not hasattr(self, "_user_info"):
            self._user_info = self._request("GET", "/users/get-user-info")
        return self._user_info

    def get_datasource(self, name: str, type: str | None = None):
        res = self._request("GET", "/datasources/list")
        for item in res:
            if item.get("name") == name:
                if type and item.get("type") != type:
                    continue
                return item
        raise PyDSRestGatewayException(f"Datasource {name} not found.")

    def get_resources_file_info(self, program_type: str, main_package: str):
        res = self._request("GET", "/resources/query-by-type", params={"type": "FILE"})
        # Simplified resource matching
        for item in res:
            if item.get("fullName") == main_package or item.get("alias") == main_package:
                return item
        return None

    def create_or_update_resource(self, user_name: str, name: str, content: str):
        # Create resource by content
        data = {
            "type": "FILE",
            "fileName": name,
            "content": content,
            "userName": user_name
        }
        return self._request("POST", "/resources/online-create", data=data)

    def query_resources_file_info(self, user_name: str, name: str):
        return self.get_resources_file_info("FILE", name)

    def query_environment_info(self, name: str):
        res = self._request("GET", "/environment/query-environment-list")
        for env in res:
            if env.get("name") == name:
                return env
        return None

    def get_code_and_version(self, project_name: str, workflow_name: str, task_name: str):
        project = self.query_project_by_name(None, project_name)
        if not project:
            project = self.create_or_grant_project(None, project_name)

        if project:
            # Check if workflow exists and if task is already in it
            workflows = self._request("GET", f"/projects/{project['code']}/workflow-definition/list")
            workflow = next((w for w in workflows if w.get("name") == workflow_name), None)
            if workflow:
                tasks = self._request("GET", f"/projects/{project['code']}/workflow-definition/{workflow['code']}/tasks")
                for task in tasks:
                    if task.get("name") == task_name:
                        return {"code": task.get("code"), "version": task.get("version")}
            
            # If we reach here, either workflow or task is new. Generate a new code.
            generated = self._request("GET", f"/projects/{project['code']}/task-definition/gen-task-codes", params={"genNum": 1})
            if generated and len(generated) > 0:
                return {"code": generated[0], "version": 0}

        return None

    def create_or_grant_project(self, user: str, name: str, description: str | None = None):
        projects = self._request("GET", "/projects/list")
        for p in projects:
            if p.get("name") == name:
                return p
        data = {"projectName": name, "description": description or ""}
        return self._request("POST", "/projects", data=data)

    def query_project_by_name(self, user: str, name: str):
        projects = self._request("GET", "/projects/list")
        if not projects:
            return None
        for p in projects:
            if p.get("name") == name:
                return p
        return None

    def update_project(
        self, user: str, project_code: int, project_name: str, description: str
    ):
        data = {"projectName": project_name, "description": description}
        return self._request("PUT", f"/projects/{project_code}", data=data)

    def delete_project(self, user: str, code: int):
        return self._request("DELETE", f"/projects/{code}")

    def create_tenant(
        self, tenant_name: str, queue_name: str, description: str | None = None
    ):
        tenant = self.query_tenant(tenant_name)
        if tenant:
            return tenant
        
        data = {
            "tenantCode": tenant_name,
            "queueId": 1,  # Default queueId
            "description": description or ""
        }
        return self._request("POST", "/tenants", data=data)

    def query_tenant(self, tenant_code: str):
        tenants = self._request("GET", "/tenants/list")
        for t in tenants:
            if t.get("tenantCode") == tenant_code:
                return t
        return None

    def grant_tenant_to_user(self, user_name: str, tenant_code: str):
        # We might need to update user to grant tenant.
        pass

    def update_tenant(
        self,
        user: str,
        tenant_id: int,
        code: str,
        queue_id: int,
        description: str | None = None,
    ):
        data = {
            "tenantCode": code,
            "queueId": queue_id,
            "description": description or ""
        }
        return self._request("PUT", f"/tenants/{tenant_id}", data=data)

    def delete_tenant(self, user: str, tenant_id: int):
        return self._request("DELETE", f"/tenants/{tenant_id}")

    def create_user(
        self,
        name: str,
        password: str,
        email: str,
        phone: str,
        tenant: str,
        queue: str,
        status: int,
    ):
        users = self._request("GET", "/users/list-all")
        if users:
            existing_user = next((u for u in users if u.get("userName") == name), None)
            if existing_user:
                return existing_user

        data = {
            "userName": name,
            "userPassword": password,
            "email": email,
            "phone": phone,
            "tenantId": 1, # Simplified
            "queue": queue,
            "state": status
        }
        return self._request("POST", "/users/create", data=data)

    def query_user(self, user_id: int):
        users = self._request("GET", "/users/list-all")
        if not users:
            return None
        for u in users:
            if u.get("id") == user_id:
                return u
        return None

    def update_user(
        self,
        name: str,
        password: str,
        email: str,
        phone: str,
        tenant: str,
        queue: str,
        status: int,
    ):
        data = {
            "userName": name,
            "userPassword": password,
            "email": email,
            "phone": phone,
            "tenantId": 1,
            "queue": queue,
            "state": status
        }
        return self._request("POST", "/users/update", data=data)

    def delete_user(self, name: str, user_id: int):
        return self._request("POST", "/users/delete", data={"id": user_id})

    def get_dependent_info(
        self,
        project_name: str,
        workflow_name: str,
        task_name: str | None = None,
    ):
        # Usually requires lineages/query-dependent-tasks or similar
        return {}

    def get_workflow_info(self, user_name: str, project_name: str, workflow_name: str):
        project = self.query_project_by_name(user_name, project_name)
        if not project:
            return None
        
        # In dolphinscheduler 3.x, searching the paging endpoint is the most reliable way to get the definition
        res = self._request(
            "GET", 
            f"/projects/{project['code']}/workflow-definition", 
            params={"searchVal": workflow_name, "pageNo": 1, "pageSize": 10}
        )
        
        if res and "totalList" in res:
            for w in res["totalList"]:
                if w.get("name") == workflow_name or w.get("processDefinition", {}).get("name") == workflow_name:
                    return w.get("processDefinition", w)
                    
        return None

    def create_or_update_workflow(
        self,
        user_name: str,
        project_name: str,
        name: str,
        description: str,
        global_params: str,
        warning_type: str,
        warning_group_id: int,
        execution_type: str,
        timeout: int,
        worker_group: str,
        release_state: int,
        task_relation_json: str,
        task_definition_json: str,
        schedule: str | None = None,
        online_schedule: bool | None = None,
        other_params_json: str | None = None,
    ):
        project = self.query_project_by_name(user_name, project_name)
        if not project:
            project = self.create_or_grant_project(user_name, project_name)

        workflow = self.get_workflow_info(user_name, project_name, name)
        
        data = {
            "name": name,
            "description": description,
            "globalParams": global_params,
            "timeout": timeout,
            "taskRelationJson": task_relation_json,
            "taskDefinitionJson": task_definition_json,
            "executionType": execution_type,
        }

        if workflow:
            # Update
            # DolphinScheduler requires workflow to be OFFLINE before updating
            if workflow.get("releaseState") == "ONLINE":
                self._request(
                    "POST", 
                    f"/projects/{project['code']}/workflow-definition/{workflow['code']}/release",
                    data={"name": name, "releaseState": "OFFLINE"}
                )

            data["locations"] = "[]"
            res = self._request("PUT", f"/projects/{project['code']}/workflow-definition/{workflow['code']}", data=data)
            
            # Restore ONLINE state if requested
            if release_state == 1:
                self._request(
                    "POST", 
                    f"/projects/{project['code']}/workflow-definition/{workflow['code']}/release",
                    data={"name": name, "releaseState": "ONLINE"}
                )
            workflow_code = workflow['code']
        else:
            # Create
            res = self._request("POST", f"/projects/{project['code']}/workflow-definition", data=data)
            workflow_code = res.get("code")
            
            # Restore ONLINE state if requested for newly created workflows too
            if release_state == 1 and workflow_code:
                self._request(
                    "POST", 
                    f"/projects/{project['code']}/workflow-definition/{workflow_code}/release",
                    data={"name": name, "releaseState": "ONLINE"}
                )

        if schedule:
            self._create_or_update_schedule(
                project['code'],
                workflow_code,
                schedule,
                warning_type,
                warning_group_id,
                worker_group,
                online_schedule
            )

        return workflow_code

    def _create_or_update_schedule(
        self,
        project_code: int,
        workflow_code: int,
        schedule_json: str,
        warning_type: str,
        warning_group_id: int,
        worker_group: str,
        online_schedule: bool,
    ):
        schedules = self._request(
            "GET", 
            f"/projects/{project_code}/schedules", 
            params={"workflowDefinitionCode": workflow_code, "pageNo": 1, "pageSize": 10}
        )
        existing_schedule = None
        if schedules and "totalList" in schedules and len(schedules["totalList"]) > 0:
            existing_schedule = schedules["totalList"][0]

        data = {
            "schedule": schedule_json,
            "warningType": warning_type,
            "warningGroupId": warning_group_id,
            "workerGroup": worker_group,
            "failureStrategy": "CONTINUE",
        }

        if existing_schedule:
            if existing_schedule.get("releaseState") == "ONLINE":
                self._request("POST", f"/projects/{project_code}/schedules/{existing_schedule['id']}/offline")
            
            self._request("PUT", f"/projects/{project_code}/schedules/{existing_schedule['id']}", data=data)
            schedule_id = existing_schedule['id']
        else:
            data["workflowDefinitionCode"] = workflow_code
            res = self._request("POST", f"/projects/{project_code}/schedules", data=data)
            schedule_id = res.get("id") if res else None

        if online_schedule and schedule_id:
            self._request("POST", f"/projects/{project_code}/schedules/{schedule_id}/online")

    def exec_workflow_instance(
        self,
        user_name: str,
        project_name: str,
        workflow_name: str,
        worker_group: str,
        warning_type: str,
        warning_group_id: int,
    ):
        project = self.query_project_by_name(user_name, project_name)
        workflow = self.get_workflow_info(user_name, project_name, workflow_name)
        
        data = {
            "processDefinitionCode": workflow['code'],
            "workerGroup": worker_group,
            "warningType": warning_type,
            "warningGroupId": warning_group_id
        }
        return self._request("POST", f"/projects/{project['code']}/executors/start-workflow-instance", data=data)


gateway = RestGateway()
