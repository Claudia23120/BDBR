"""Print a new VAPID key pair for Web Push. Run once and put the values in the environment.

    python -m app.scripts.generate_vapid_keys
"""

import base64

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def main() -> None:
    vapid = Vapid()
    vapid.generate_keys()
    private = vapid.private_key.private_bytes(
        serialization.Encoding.DER,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public = vapid.public_key.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    print(f"VAPID_PUBLIC_KEY={_b64(public)}")
    print(f"VAPID_PRIVATE_KEY={_b64(private)}")
    print("VAPID_SUBJECT=mailto:<un correu de contacte>")


if __name__ == "__main__":
    main()
