import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def main():
    from app.core.exceptions import SourceError
    from app.providers.hoyolab.browser_client import inspect_guest
    from app.providers.hoyolab.http_client import card
    from app.providers.hoyolab.parser import diagnose
    from app.providers.hoyolab.validators import profile_id

    uid = profile_id(sys.argv[1] if len(sys.argv) > 1 else "103047195")
    try:
        diagnose(await card(uid))
    except SourceError as e:
        print("HTTP", e.code)
    await inspect_guest(uid)


if __name__ == "__main__":
    asyncio.run(main())
