from __future__ import annotations

from typing import Any

import httpx

from memra.exceptions import _raise_for_status


class SyncResource:
    """Base class for synchronous API resources."""

    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def _get(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        resp = self._http.get(path, params=params)
        _raise_for_status(resp)
        return resp

    def _post(self, path: str, *, json: dict[str, Any] | None = None) -> httpx.Response:
        resp = self._http.post(path, json=json)
        _raise_for_status(resp)
        return resp

    def _patch(self, path: str, *, json: dict[str, Any] | None = None) -> httpx.Response:
        resp = self._http.patch(path, json=json)
        _raise_for_status(resp)
        return resp

    def _delete(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        resp = self._http.delete(path, params=params)
        _raise_for_status(resp)
        return resp


class AsyncResource:
    """Base class for asynchronous API resources."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def _get(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        resp = await self._http.get(path, params=params)
        _raise_for_status(resp)
        return resp

    async def _post(self, path: str, *, json: dict[str, Any] | None = None) -> httpx.Response:
        resp = await self._http.post(path, json=json)
        _raise_for_status(resp)
        return resp

    async def _patch(self, path: str, *, json: dict[str, Any] | None = None) -> httpx.Response:
        resp = await self._http.patch(path, json=json)
        _raise_for_status(resp)
        return resp

    async def _delete(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        resp = await self._http.delete(path, params=params)
        _raise_for_status(resp)
        return resp
