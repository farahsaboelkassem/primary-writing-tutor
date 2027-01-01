"""Hash every existing PIN in one go. Run it from the project folder, AFTER running pin_setup.sql.

    python migrate_pins.py --dry-run   show how many accounts still have an unhashed PIN, change nothing
    python migrate_pins.py             hash every unhashed PIN (the old PIN is kept in pin_code as a backup)
    python migrate_pins.py --scrub     blank the old PIN in pin_code for every account that now has a hash

Why two steps: after the first step everyone can already sign in with their normal PIN using the safe copy,
and your old code would still work too if you had to roll back. Once you have signed in with a test account
and are happy, run --scrub so the readable PINs are gone for good.

Needs SUPABASE_URL and SUPABASE_SERVICE_KEY in the environment (and PIN_PEPPER too if you use one in your
Streamlit secrets; it must be exactly the same value). Nobody has to do anything: PINs are not changed.
"""
import argparse
import os
import sys

from supabase import create_client

import pin_security

PAGE = 500


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--scrub", action="store_true")
    args = parser.parse_args()

    db = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    pepper = os.environ.get("PIN_PEPPER", "").strip()
    table = db.table

    if args.scrub:
        remaining = table("student_profiles").select("student_id").is_("pin_hash", "null").limit(1).execute().data
        if remaining:
            print("Some accounts still have no hash. Run python migrate_pins.py first, then --scrub. Nothing changed.")
            return 1
        if args.dry_run:
            n = len(table("student_profiles").select("student_id").neq("pin_code", "").execute().data or [])
            print(f"{n} account(s) still hold a readable PIN. Would blank them.")
            return 0
        done = table("student_profiles").update({"pin_code": ""}).neq("pin_code", "").execute().data or []
        print(f"Blanked the old PIN on {len(done)} account(s).")
        return 0

    total = skipped = 0
    while True:
        rows = (
            table("student_profiles").select("student_id,pin_code").is_("pin_hash", "null")
            .limit(PAGE).execute().data or []
        )
        todo = [r for r in rows if str(r.get("pin_code") or "").strip()]
        skipped += len(rows) - len(todo)
        if args.dry_run:
            print(f"{len(todo)} account(s) in this batch have an unhashed PIN.")
            break
        if not todo:
            break
        for r in todo:
            pin = str(r["pin_code"]).strip()
            hashed = pin_security.hash_pin(pin, pepper)
            assert pin_security.verify_pin(pin, hashed, pepper)
            table("student_profiles").update({"pin_hash": hashed}).eq("student_id", r["student_id"]).execute()
            total += 1
        print(f"  hashed {total} so far...")
        if len(rows) < PAGE:
            break
    if not args.dry_run:
        print(f"Done. Hashed {total} PIN(s)." + (f" Skipped {skipped} account(s) with no PIN." if skipped else ""))
        print("Next: sign in with a test account, then run  python migrate_pins.py --scrub")
    return 0


if __name__ == "__main__":
    sys.exit(main())
