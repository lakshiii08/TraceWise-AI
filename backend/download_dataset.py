"""Collect selected TraceWise AI datasets without overwriting local data.

Run from any working directory, for example:
    python backend/download_dataset.py phiusiil
    python backend/download_dataset.py scamshield
    python backend/download_dataset.py phresh-sample --sample-size 2000
    python backend/download_dataset.py sms-verified

Large PhreshPhish HTML splits and the website screenshot archive are never
downloaded by this script. Existing destinations are left untouched.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Iterable

import requests


LOGGER = logging.getLogger("tracewise.datasets")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = PROJECT_ROOT / "backend" / "datasets"
URL_DIR = DATASET_ROOT / "url"
TEXT_DIR = DATASET_ROOT / "text"
SMS_SOURCE_URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
SMS_ARCHIVE = TEXT_DIR / "sms_spam_collection.zip"
SMS_RAW = TEXT_DIR / "sms_spam_raw" / "SMSSpamCollection"


def sha256_file(path: Path) -> str:
    """Return a file checksum using bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_resumable(url: str, destination: Path) -> bool:
    """Stream a file to a .part path and resume when the server supports Range."""
    if destination.exists():
        LOGGER.info("Already present; leaving unchanged: %s", destination)
        return False

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial_path = destination.with_name(destination.name + ".part")
    offset = partial_path.stat().st_size if partial_path.exists() else 0
    headers = {"Range": f"bytes={offset}-"} if offset else {}

    with requests.get(url, headers=headers, stream=True, timeout=(30, 180)) as response:
        response.raise_for_status()
        append_mode = offset > 0 and response.status_code == 206
        if offset and not append_mode:
            LOGGER.info("Server did not resume the partial file; restarting the .part download.")
        mode = "ab" if append_mode else "wb"
        received = offset if append_mode else 0
        with partial_path.open(mode) as output:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    output.write(chunk)
                    received += len(chunk)
                    if received % (32 * 1024 * 1024) < len(chunk):
                        LOGGER.info("Downloaded %.1f MiB", received / (1024 * 1024))

    # On Windows rename fails if the destination appeared during the download.
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing file: {destination}")
    os.rename(partial_path, destination)
    LOGGER.info("Saved %s (%d bytes; sha256=%s)", destination, destination.stat().st_size, sha256_file(destination))
    return True


def extract_sms_member(archive_path: Path, destination: Path) -> bool:
    """Extract only the expected UCI text file after ZIP and path validation."""
    if destination.exists():
        LOGGER.info("Raw SMS file already exists; leaving unchanged: %s", destination)
        return False
    if not zipfile.is_zipfile(archive_path):
        raise zipfile.BadZipFile(f"Existing archive is not a readable ZIP: {archive_path}")

    with zipfile.ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise zipfile.BadZipFile(f"CRC check failed for archive member: {bad_member}")
        candidates = [item for item in archive.infolist() if PurePosixPath(item.filename).name == "SMSSpamCollection"]
        if len(candidates) != 1:
            raise ValueError(f"Expected one SMSSpamCollection member, found {len(candidates)}")
        member = candidates[0]
        if PurePosixPath(member.filename).is_absolute() or ".." in PurePosixPath(member.filename).parts:
            raise ValueError(f"Unsafe archive member path: {member.filename}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        partial_path = destination.with_name(destination.name + ".part")
        if partial_path.exists():
            raise FileExistsError(f"Partial extraction already exists; inspect it first: {partial_path}")
        with archive.open(member) as source, partial_path.open("xb") as output:
            while block := source.read(1024 * 1024):
                output.write(block)

    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing file: {destination}")
    os.rename(partial_path, destination)
    LOGGER.info("Extracted %s (%d bytes)", destination, destination.stat().st_size)
    return True


def collect_huggingface(repo_id: str, destination: Path) -> None:
    """Save a Hugging Face dataset to an idempotent, project-relative path."""
    if destination.exists():
        LOGGER.info("Dataset directory already exists; leaving unchanged: %s", destination)
        return
    from datasets import load_dataset

    partial_path = destination.with_name(destination.name + ".download-in-progress")
    if partial_path.exists():
        raise FileExistsError(f"Incomplete destination exists; inspect it before retrying: {partial_path}")
    LOGGER.info("Loading Hugging Face dataset %s", repo_id)
    dataset = load_dataset(repo_id)
    dataset.save_to_disk(str(partial_path))
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing destination: {destination}")
    os.rename(partial_path, destination)
    LOGGER.info("Saved dataset to %s", destination)


def collect_phresh_sample(destination: Path, limit: int) -> None:
    """Stream only selected PhreshPhish columns and write at most ``limit`` rows."""
    if destination.exists():
        LOGGER.info("Sample already exists; leaving unchanged: %s", destination)
        return
    if limit < 1:
        raise ValueError("sample-size must be a positive integer")
    from datasets import load_dataset

    LOGGER.info("Streaming at most %d PhreshPhish training rows", limit)
    stream = load_dataset("phreshphish/phreshphish", split="train", streaming=True)
    selected_columns = ["sha256", "url", "label", "target", "date", "lang", "lang_score"]
    partial_path = destination.with_name(destination.name + ".part")
    if partial_path.exists():
        raise FileExistsError(f"Partial sample exists; inspect it before retrying: {partial_path}")
    count = 0
    try:
        with partial_path.open("x", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=selected_columns, extrasaction="ignore")
            writer.writeheader()
            for row in stream:
                writer.writerow({column: row.get(column) for column in selected_columns})
                count += 1
                if count % 1000 == 0:
                    LOGGER.info("Streamed %d rows", count)
                if count >= limit:
                    break
        if count == 0:
            raise ValueError("The streamed training split returned no rows")
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite existing file: {destination}")
        os.rename(partial_path, destination)
    except Exception:
        LOGGER.exception("PhreshPhish sample failed; partial file retained at %s", partial_path)
        raise
    LOGGER.info("Saved %d rows to %s", count, destination)


def prepare_verified_sms_csv(raw_path: Path, destination: Path) -> None:
    """Build a new CSV from the raw tab-separated UCI file without changing it."""
    if destination.exists():
        LOGGER.info("Verified derivative already exists; leaving unchanged: %s", destination)
        return
    if not raw_path.is_file():
        raise FileNotFoundError(f"UCI raw SMS text file is missing: {raw_path}")

    partial_path = destination.with_name(destination.name + ".part")
    if partial_path.exists():
        raise FileExistsError(f"Partial CSV exists; inspect it before retrying: {partial_path}")
    record_count = 0
    with raw_path.open("r", encoding="utf-8", newline="") as source, partial_path.open(
        "x", encoding="utf-8", newline=""
    ) as output:
        reader = csv.reader(source, delimiter="\t", quotechar=None, quoting=csv.QUOTE_NONE)
        writer = csv.writer(output)
        writer.writerow(["label", "message"])
        for line_number, row in enumerate(reader, start=1):
            if len(row) != 2 or row[0] not in {"ham", "spam"}:
                raise ValueError(f"Malformed UCI SMS row at line {line_number}: expected label and message")
            writer.writerow(row)
            record_count += 1

    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing file: {destination}")
    os.rename(partial_path, destination)
    LOGGER.info("Wrote %d records to %s (sha256=%s)", record_count, destination, sha256_file(destination))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        nargs="?",
        default="phiusiil",
        choices=("phiusiil", "scamshield", "phresh-sample", "sms", "sms-verified"),
        help="Collect one bounded dataset or prepare a verified SMS CSV (default: phiusiil).",
    )
    parser.add_argument("--sample-size", type=int, default=2000, help="Rows for phresh-sample (default: 2000).")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        if args.dataset == "phiusiil":
            collect_huggingface("it4lia/PhiUSIIL_cleaned", URL_DIR / "phiusiil")
        elif args.dataset == "scamshield":
            collect_huggingface("hindavipatil/scamshield-dataset", TEXT_DIR / "scamshield")
        elif args.dataset == "phresh-sample":
            collect_phresh_sample(URL_DIR / "phreshphish_sample.csv", args.sample_size)
        elif args.dataset == "sms":
            if not SMS_RAW.exists():
                download_resumable(SMS_SOURCE_URL, SMS_ARCHIVE)
                extract_sms_member(SMS_ARCHIVE, SMS_RAW)
            else:
                LOGGER.info("UCI raw SMS corpus already exists; leaving it unchanged.")
            legacy_csv = TEXT_DIR / "sms_spam_collection.csv"
            if legacy_csv.exists():
                LOGGER.info("Existing CSV left unchanged: %s; use sms-verified for a robust new derivative.", legacy_csv)
        elif args.dataset == "sms-verified":
            prepare_verified_sms_csv(SMS_RAW, TEXT_DIR / "sms_spam_collection_verified.csv")
        return 0
    except Exception:
        LOGGER.exception("Dataset operation failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
