#!/usr/bin/env python3
import csv
import time
import requests
import sys
import os
import random

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
API_KEY = os.getenv("NCBI_API_KEY")  # optional; improves rate limits

def get_json(url, params=None, max_tries=5, base_delay=0.5, timeout=30):
    """
    GET JSON with retries. Retries on 429/5xx and network errors using
    exponential backoff + a tiny jitter. Returns None on permanent errors.
    """
    if params is None:
        params = {}
    if API_KEY:
        # NCBI supports 'api_key' param for higher rate limits
        params = {**params, "api_key": API_KEY}

    for attempt in range(1, max_tries + 1):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            transient = r.status_code in (429, 500, 502, 503, 504)
            if not transient:
                sys.stderr.write(f"[HTTP {r.status_code}] {r.url}\n")
                return None
            # transient -> fall through to backoff
        except requests.RequestException as e:
            # treat as transient unless we've exhausted attempts
            if attempt == max_tries:
                sys.stderr.write(f"Request error (final): {e}\n")
                return None

        if attempt < max_tries:
            sleep_for = min(30, base_delay * (2 ** (attempt - 1))) + random.uniform(0, 0.25)
            print(f"   transient error; retrying ({attempt}/{max_tries}) in {sleep_for:.2f}s", flush=True)
            time.sleep(sleep_for)

    return None

def cas_to_cid(cas):
    """Resolve CAS → first CID found, with fallback via name route."""
    # Primary: CAS Registry Number (xref/RN)
    url = f"{BASE}/compound/xref/RN/{cas}/cids/JSON"
    data = get_json(url)
    if data and "IdentifierList" in data and "CID" in data["IdentifierList"]:
        return data["IdentifierList"]["CID"][0]
    # Fallback: treat CAS as a name (occasionally works)
    url = f"{BASE}/compound/name/{cas}/cids/JSON"
    data = get_json(url)
    if data and "IdentifierList" in data and "CID" in data["IdentifierList"]:
        return data["IdentifierList"]["CID"][0]
    return None

def cid_to_synonyms(cid):
    """Get synonyms for a CID (retry once if empty to dodge flaky responses)."""
    url = f"{BASE}/compound/cid/{cid}/synonyms/JSON"

    for round_idx in (1, 2):  # do up to 2 tries if empty
        data = get_json(url)
        if not data:
            # get_json already retried; only continue if second try still allowed
            if round_idx == 1:
                print("   empty/failed synonyms response; retrying once…", flush=True)
                time.sleep(0.5)
                continue
            return []

        info_list = data.get("InformationList", {}).get("Information", [])
        syns = (info_list[0].get("Synonym", []) if info_list else []) or []
        if syns or round_idx == 2:
            return syns
        # first try returned empty; try once more after a brief pause
        print("   zero synonyms returned; retrying once…", flush=True)
        time.sleep(0.5)

    return []

def process_file(in_path, out_path, sleep_s=0.2):
    print(f"Loading input CSV: {in_path}", flush=True)
    with open(in_path, newline="", encoding="utf-8") as fin:
        reader_obj = csv.DictReader(fin, delimiter=';')
        raw_fieldnames = reader_obj.fieldnames or []
        fieldnames = [h.strip() for h in raw_fieldnames]
        rows = list(reader_obj)
        total = len(rows)

    print("CSV loaded successfully.", flush=True)
    print(f"Columns present: {', '.join(fieldnames) if fieldnames else '(none)'}", flush=True)
    print(f"Number of data rows: {total}", flush=True)

    # Validate required columns
    required = {"name", "CAS number"}
    missing = [c for c in required if c not in fieldnames]
    if missing:
        sys.stderr.write(f"ERROR: Missing required column(s): {', '.join(missing)}\n")
        sys.stderr.write(f"Found columns: {', '.join(fieldnames)}\n")
        sys.exit(1)

    print(f"Writing output to: {out_path}", flush=True)
    with open(out_path, "w", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=["name", "CAS number", "synonyms"], delimiter=';')
        writer.writeheader()

        for idx, row in enumerate(rows, start=1):
            name = (row.get("name") or "").strip()
            cas = (row.get("CAS number") or "").strip()
            synonyms = []

            if cas:
                cid = cas_to_cid(cas)
                if cid:
                    synonyms = cid_to_synonyms(cid)

            writer.writerow({
                "name": name,
                "CAS number": cas,
                "synonyms": "|".join(synonyms)
            })

            # Progress + preview
            print(f"[{idx}/{total}] {name or '(no name)'} — CAS {cas or '(missing)'} → {len(synonyms)} synonyms", flush=True)
            if synonyms:
                preview = ", ".join(synonyms[:10])
                if len(synonyms) > 10:
                    preview += " ..."
                print(f"   {preview}", flush=True)

            time.sleep(sleep_s)  # polite pacing

    print(f"\nDone. Wrote {out_path}", flush=True)

if __name__ == "__main__":
    # default file names (test variants you provided)
    default_in = "ecoinvent-311-cutoff_CAS_numbers.csv"
    default_out = "ecoinvent-311-cutoff_CAS_numbersANDsynonyms.csv"

    # allow override via command-line
    in_file = sys.argv[1] if len(sys.argv) > 1 else default_in
    out_file = sys.argv[2] if len(sys.argv) > 2 else default_out

    if not os.path.exists(in_file):
        sys.stderr.write(f"Input file not found: {in_file}\n")
        sys.exit(1)

    process_file(in_file, out_file)
