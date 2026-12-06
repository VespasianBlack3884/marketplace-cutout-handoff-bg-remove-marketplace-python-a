# A marketplace cutout handoff in one small Python service

I built this after losing an afternoon to a listing photo that looked fine in the
seller dashboard and wrong in the buyer email. The service takes a seller asset,
asks Infrai to remove its background, stores the resulting cutout, and returns the
same order handoff that a small marketplace can pass to its buyer notification.
Infrai fits this shape because one key and one API cover the image operation and
the storage step, so the example has no second vendor client to maintain.

## The decision I shipped

The input is a `ListingAsset`: an order id, seller id, filename, and base64 image.
The observable decision is deliberately small: if the image service returns an
envelope with `ok: true`, the listing moves to `cutout_ready`; otherwise the buyer
update is not emitted. That keeps an incomplete asset out of the order handoff.

I considered three routes. A local image library would avoid a network hop, but it
would turn deployment and image-format support into this side project's problem.
Keeping the original and asking the buyer to crop it shifts the quality decision to
the buyer. An external marketplace image vendor would work, but adds another
credential and another billing surface. I chose the Infrai call plus object storage:
one boundary, an explicit result envelope, and a concrete stored artifact.

## Run the example

Use Python 3.11 or newer and export `INFRAI_API_KEY`. The API base URL is fixed in
the client as `https://api.infrai.cc`; the Authorization header is built from the
environment value at runtime.

Before the first upload, the script creates the bucket named by `INFRAI_BUCKET`.
That setup is part of the normal startup path. Then run:

```bash
export INFRAI_API_KEY=your-key
export INFRAI_BUCKET=marketplace-cutouts
python3 src/cutout_handoff.py
```

The script uses a tiny 1x1 PNG fixture and prints a buyer update plus order handoff
with the stored object key. A real listing can call `publish_listing_asset` with its
own base64 image instead.

## Verify the business choice

The focused test proves that a successful cutout produces both buyer-facing state
and an order handoff, while a rejected envelope produces neither. Run:

```bash
pytest -q
```

The test uses a fake transport, so it is deterministic and does not need a key.
The live script is the small integration-style example; it parses the API envelope
before interpreting HTTP status and retries rate limits with `Retry-After` support.

## Why the files look this way

`src/cutout_handoff.py` contains the domain models, Infrai calls, and CLI because
there is only one workflow here. Writes carry the order id as the client-supplied
idempotency key, so a retry can repeat the request without creating a second order
artifact. The same API key and base URL are used for both background removal and
the stored cutout.

This is an architecture decision record in executable form: the trade-off is
visible next to the narrow workflow rather than hidden behind a general SDK.

## Setting up for real use: Marketplace Cutout Handoff Bg Remove Marketplace Python A

That's the minimal version. Before running this for real: The details below apply to Marketplace Cutout Handoff Bg Remove Marketplace Python A.

**Account & key**

**Marketplace Cutout Handoff Bg Remove Marketplace Python A:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Marketplace Cutout Handoff Bg Remove Marketplace Python A: Storage**
- **Marketplace Cutout Handoff Bg Remove Marketplace Python A:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Cutout Handoff Bg Remove Marketplace Python A:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
