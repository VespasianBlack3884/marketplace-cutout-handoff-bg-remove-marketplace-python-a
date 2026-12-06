from src.cutout_handoff import InfraiClient, ListingAsset, publish_listing_asset


def test_successful_cutout_commits_buyer_update_and_order_handoff():
    calls = []

    def transport(method, path, body):
        calls.append((method, path, body))
        if path == "/v1/image/background_remove":
            return 200, {"ok": True, "data": {"image": "cutout-data"}}, {}
        return 200, {"ok": True, "data": {}}, {}

    client = InfraiClient("test-key", transport)
    handoff = publish_listing_asset(client, ListingAsset("o-7", "s-2", "shoe.jpg", "seller-data"), "cutouts")

    assert handoff.status == "cutout_ready"
    assert handoff.buyer_update == "Your product image is ready for review."
    assert handoff.object_key == "o-7/shoe.png"
    assert calls[0] == ("POST", "/v1/storage/bucket/create", {"name": "cutouts"})
    assert calls[1][0:2] == ("POST", "/v1/image/background_remove")
    assert calls[2][0:2] == ("PUT", "/v1/storage/object/put/cutouts/o-7%2Fshoe.png")
