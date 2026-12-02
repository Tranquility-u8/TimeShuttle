"""One-command UE 5.6 AssetBridge sync entrypoint (headless or interactive).

Pass comma-separated asset.json paths via env var ASSET_BRIDGE_BUNDLES,
optional ASSET_BRIDGE_REPORT for JSON report output.
"""
import json
import os
from pathlib import Path
import unreal as u
import asset_bridge


def main():
    raw = os.environ.get("ASSET_BRIDGE_BUNDLES", "").strip()
    assert raw, "Set ASSET_BRIDGE_BUNDLES to one or more comma-separated asset.json paths"
    paths = [p.strip() for p in raw.split(";") if p.strip()]
    force_master = os.environ.get("ASSET_BRIDGE_REBUILD_MASTER", "0") == "1"

    reports = asset_bridge.import_bundles(paths, force_rebuild_master=force_master)
    out_file = os.environ.get("ASSET_BRIDGE_REPORT", "").strip()
    if out_file:
        p = Path(out_file)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("UE_SYNC_BUNDLES_DONE: " + json.dumps([r["asset_name"] for r in reports]))


if __name__ == "__main__":
    main()
