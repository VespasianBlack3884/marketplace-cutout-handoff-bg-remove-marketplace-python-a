"""Publish one marketplace image and its order handoff."""

from __future__ import annotations

import base64
import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc"
# Infrai capability used by this workflow: image.background_remove


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class ListingAsset:
    order_id: str
    seller_id: str
    filename: str
    image_base64: str


@dataclass(frozen=True)
class Handoff:
    order_id: str
    status: str
    object_key: str
    buyer_update: str


Transport = Callable[[str, str, dict[str, Any]], tuple[int, dict[str, Any], dict[str, str]]]


class InfraiClient:
    def __init__(self, api_key: str, transport: Transport | None = None) -> None:
        self.api_key = api_key
        self.transport = transport or self._request

    def _request(self, method: str, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any], dict[str, str]]:
        request = Request(
            BASE_URL + path,
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read()), dict(response.headers)
        except HTTPError as error:
            return error.code, json.loads(error.read()), dict(error.headers)
        except URLError as error:
            raise RuntimeError(f"Network request failed: {error.reason}") from error

    def call(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(4):
            status, envelope, headers = self.transport(method, path, body)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if status == 429 and attempt < 3:
                    delay = float(headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("Infrai request did not complete")

    def create_bucket(self, bucket: str) -> None:
        self.call("POST", "/v1/storage/bucket/create", {"name": bucket})

    def remove_background(self, image_base64: str) -> dict[str, Any]:
        return self.call("POST", "/v1/image/background_remove", {"image": image_base64, "format": "png"})

    def store_cutout(self, bucket: str, key: str, data_base64: str) -> None:
        bucket_segment = quote(bucket, safe="")
        key_segment = quote(key, safe="")
        self.call("PUT", f"/v1/storage/object/put/{bucket_segment}/{key_segment}", {"data_base64": data_base64})


def publish_listing_asset(client: InfraiClient, asset: ListingAsset, bucket: str) -> Handoff:
    client.create_bucket(bucket)
    result = client.remove_background(asset.image_base64)
    cutout = result.get("data", {}).get("image", asset.image_base64)
    object_key = f"{asset.order_id}/{asset.filename.rsplit('.', 1)[0]}.png"
    client.store_cutout(bucket, object_key, cutout)
    return Handoff(asset.order_id, "cutout_ready", object_key, "Your product image is ready for review.")


def main() -> int:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        print("Set INFRAI_API_KEY before running the example.", file=sys.stderr)
        return 2
    bucket = os.environ.get("INFRAI_BUCKET", "marketplace-cutouts")
    pixel = base64.b64encode(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cf00000004000101")).decode()
    asset = ListingAsset("order-1001", "seller-42", "blue-mug.jpg", pixel)
    handoff = publish_listing_asset(infrai := InfraiClient(api_key), asset, bucket)
    print(json.dumps({"buyer_update": handoff.buyer_update, "order_id": handoff.order_id, "status": handoff.status, "object_key": handoff.object_key}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
