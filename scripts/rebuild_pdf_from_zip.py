"""
PDF-only sync: rebuild the KP Evidence PDF from an existing AI pack ZIP.

Does not rebuild the 90-day pack or alter natal/dasha/significators/RP thresholds.
Uses pack.generated_at and natal.dasha.locked_at as printed metadata.
"""
from __future__ import annotations

import argparse
import json
import zipfile
from datetime import date, datetime
from pathlib import Path


def _load_zip(zip_path: Path, extract_dir: Path) -> dict[str, Path]:
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    files = {p.name: p for p in extract_dir.glob("*.json")}
    need = ("natal_ref_", "90day_pack_", "kp_rules.json", "longterm_transits_")
    found = {}
    for name, path in files.items():
        if name.startswith("natal_ref_"):
            found["natal"] = path
        elif "90day_pack" in name:
            found["pack"] = path
        elif name == "kp_rules.json":
            found["rules"] = path
        elif name.startswith("longterm_transits_"):
            found["longterm"] = path
    missing = [k for k in ("natal", "pack", "rules", "longterm") if k not in found]
    if missing:
        raise SystemExit(f"ZIP missing {missing}; found {sorted(files)}")
    return found


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--reference-date", default="2026-11-24")
    ap.add_argument("--reference-time", default="09:00")
    ap.add_argument("--promotion-confirmed", action="store_true", default=True)
    args = ap.parse_args()

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    extract = out / "_extract"
    paths = _load_zip(args.zip, extract)

    natal = json.loads(paths["natal"].read_text(encoding="utf-8"))
    pack = json.loads(paths["pack"].read_text(encoding="utf-8"))
    rules = json.loads(paths["rules"].read_text(encoding="utf-8"))
    longterm = json.loads(paths["longterm"].read_text(encoding="utf-8"))

    pred = pack.get("prediction_location") or {}
    city = pred.get("city") or "Hyderabad"
    lat = float(pred["lat"])
    lng = float(pred["lng"])
    tz = pred.get("timezone") or "Asia/Kolkata"
    ref_date = date.fromisoformat(args.reference_date)
    ref_time = args.reference_time
    if len(ref_time.split(":")) == 2:
        ref_time_full = f"{ref_time}:00"
    else:
        ref_time_full = ref_time

    pack_gen = pack.get("generated_at")
    natal_lock = (natal.get("dasha") or {}).get("locked_at")
    assert pack_gen, "pack missing generated_at"
    assert natal_lock, "natal missing dasha.locked_at"
    assert pack.get("rp_trigger_windows", {}).get("topics"), "pack missing rp_trigger_windows"

    from analysis.context import build_prediction_context
    from reports.unified_pdf import build_unified_pdf
    from schemas.event_houses import ALL_TOPICS

    milestones = ["promotion_announced", "promotion_effective"] if args.promotion_confirmed else []
    natal_for_pdf = {
        **natal,
        "client_facts": {
            **(natal.get("client_facts") or {}),
            "confirmed_milestones": milestones,
        },
    }

    # Cover dasha/RP/transits for the declared reference snapshot only.
    # Timed Section B comes from the frozen pack — not recomputed.
    ctx = build_prediction_context(
        natal_for_pdf,
        ref_date,
        query_time_local=ref_time_full,
        query_mode="LONG_TERM",
        topics=list(ALL_TOPICS),
        query_location=city,
        query_lat=lat,
        query_lng=lng,
        query_tz=tz,
    )
    ctx = {
        **ctx,
        "client_facts": natal_for_pdf["client_facts"],
        "report_meta": {
            "generated_at": pack_gen,
            "source_pack_file": paths["pack"].name,
            "source_natal_file": paths["natal"].name,
            "source_rules_file": paths["rules"].name,
            "source_longterm_file": paths["longterm"].name,
            "source_pack_generated_at": pack_gen,
            "source_natal_locked_at": natal_lock,
            "reference_policy": "option_a_fixed_snapshot",
            "note": (
                "PDF synchronized to final ZIP. generated_at matches pack.generated_at; "
                "natal lock matches natal_ref.dasha.locked_at; Section B from pack "
                "rp_trigger_windows. Reference snapshot is independent metadata."
            ),
        },
    }

    buf = build_unified_pdf(
        natal_for_pdf,
        ctx,
        almanac_days=90,
        topics=list(ALL_TOPICS),
        query_lat=lat,
        query_lng=lng,
        query_tz=tz,
        query_city=city,
        confirmed_milestones=milestones,
        rp_trigger_windows=pack["rp_trigger_windows"],
    )

    safe = (natal.get("birth") or {}).get("name", "Chart").replace(" ", "_")
    pdf_name = f"KP_Report_{safe}_{args.reference_date}_synced.pdf"
    pdf_path = out / pdf_name
    pdf_path.write_bytes(buf.getvalue())

    # Bundle final ZIP = original four JSON + synced PDF
    zip_name = f"{safe}_AI_pack_Hyderabad_{args.reference_date}_with_PDF.zip"
    zip_path = out / zip_name
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for key in ("natal", "pack", "rules", "longterm"):
            zf.write(paths[key], arcname=paths[key].name)
        zf.write(pdf_path, arcname=pdf_name)
        manifest = {
            "sync": "pdf_only_from_final_zip",
            "source_zip": str(args.zip),
            "pack_generated_at": pack_gen,
            "natal_locked_at": natal_lock,
            "pdf_report_generated_at_printed": pack_gen,
            "reference_snapshot": {
                "date": args.reference_date,
                "time_local": ref_time,
                "timezone": tz,
                "city": city,
                "lat": lat,
                "lng": lng,
            },
            "section_b": "from pack.rp_trigger_windows (not recomputed)",
            "files": [paths[k].name for k in ("natal", "pack", "rules", "longterm")] + [pdf_name],
            "pack_schema": pack.get("schema_version"),
            "pack_engine": pack.get("calculation_engine"),
            "natal_fingerprint": pack.get("natal_reference"),
            "built_at_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        zf.writestr("SYNC_MANIFEST.json", json.dumps(manifest, indent=2))

    # Validation summary
    summary = {
        "pdf": str(pdf_path),
        "zip": str(zip_path),
        "pack_generated_at": pack_gen,
        "natal_locked_at": natal_lock,
        "reference": f"{args.reference_date} {ref_time} {tz}",
        "rp_topics": len(pack["rp_trigger_windows"]["topics"]),
        "section_b_attached": True,
        "promotion_confirmed": bool(milestones),
        "rules_generated_at": rules.get("generated_at"),
        "longterm_generated_at": longterm.get("generated_at"),
    }
    (out / "SYNC_VALIDATION.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
