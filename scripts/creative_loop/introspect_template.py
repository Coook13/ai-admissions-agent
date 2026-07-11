"""Introspect a Canva template to discover element IDs.

Usage:
  python -m scripts.creative_loop.introspect_template <CANVA_TEMPLATE_ID>

Prints all elements in the template (text + image) with their IDs and types.
Paste the IDs into templates_registry.py under the matching slot's element_id.
"""

import asyncio
import json
import sys

from scripts.creative_loop.canva import get_design


async def _run(template_id: str) -> None:
    print(f"Fetching design {template_id}...")
    body = await get_design(template_id)
    design = body.get("design", {})
    elements = design.get("elements") or design.get("pages", [{}])[0].get("elements", [])

    if not elements:
        print("No elements found in API response. Raw response:")
        print(json.dumps(body, indent=2, ensure_ascii=False)[:2000])
        return

    print(f"\nFound {len(elements)} elements:\n")
    for el in elements:
        el_id = el.get("id")
        el_type = el.get("type")
        if el_type == "text":
            preview = (el.get("text") or "")[:50]
            print(f"  TEXT  {el_id}  -> '{preview}'")
        elif el_type == "image":
            asset = el.get("asset_id") or el.get("asset", {}).get("id", "?")
            print(f"  IMAGE {el_id}  -> asset {asset}")
        else:
            print(f"  {el_type:5} {el_id}")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.creative_loop.introspect_template <TEMPLATE_ID>")
        sys.exit(1)
    asyncio.run(_run(sys.argv[1]))


if __name__ == "__main__":
    main()
