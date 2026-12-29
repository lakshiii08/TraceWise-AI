# TraceWise AI Dataset Catalog

**Audit date:** 2026-12-28  
**Scope:** Existing local dataset files, their readable structure, collection status, sources, integrity, labels, duplicates, and license notes. No model training or statistical preprocessing was performed. Raw source files were not changed. A new SMS CSV derivative was written separately because the existing conversion omits two messages.

## Project state

- The repository has `backend/`, `docs/`, and `notebooks/`. A root `README.md` is not present.
- The expected `frontend/` directory is not present in this workspace.
- `backend/download_dataset.py` previously downloaded PhiUSIIL to an incorrect flat path and always attempted collection. It now uses the project root, exposes one dataset operation at a time, skips existing destinations, and includes streaming/resume and integrity handling for the UCI SMS archive.
- `backend/datasets/` is ignored by Git. The machine-readable catalog is explicitly allow-listed at `backend/datasets/dataset_manifest.json`; raw data remain ignored. ZIP files, environment files, credentials, and model artifacts are ignored.
- `notebooks/01_dataset_collection.ipynb` contains the collection code. The other four notebook paths currently contain empty or invalid JSON files; they were not edited or executed as EDA notebooks.
- The D: volume had approximately 118.8 GB free at audit time. PhreshPhish's current full train and test payloads are documented at about 145 GB and 48 GB respectively, so a full local download is not practical on this volume.

## Local datasets verified

| Dataset | Local path and format | Records and labels | Audit result |
|---|---|---|---|
| PhiUSIIL Cleaned | `backend/datasets/url/phiusiil/` (Hugging Face Arrow, train split) | 235,370; `legitimate`: 134,850, `phishing`: 100,520 | Loads with `datasets.load_from_disk`; no exact repeated rows; no repeated `sha256` or URL strings. `timestamp` is missing for all 235,370 rows. The source's `label_int` mapping is 1=legitimate and 0=phishing. The feature fingerprint has 809 repeated rows across 425 groups; no fingerprint group has conflicting labels. The `_group_key`, `_is_duplicate_group`, `_keep_row`, `_dedup_reason`, `label_str`, and hashes are metadata, not safe model inputs. |
| PhreshPhish sample | `backend/datasets/url/phreshphish_sample.csv` (CSV) | 2,000; `benign`: 1,172, `phish`: 828 | Readable, no exact duplicate rows or repeated URLs in this sample. `target` is missing for the 1,172 benign rows and `lang` is missing for 46. The sample was obtained by taking the first 2,000 rows from the streamed train split; it is not a full corpus or a random sample. |
| ISCX-URL-2016 | `backend/datasets/url/iscx_url_2016.csv` (CSV) | 36,707 × 80. Defacement 7,930; benign 7,781; phishing 7,586; malware 6,712; spam 6,698. | Readable; 79 numeric input columns plus target `URL_Type_obf_Type`. It has 19,183 missing feature cells, 10 infinite values, 9,754 repeated full rows (26.57%), and no conflicting labels for identical feature groups. The current file came from a GitHub mirror referenced by the notebook; it was not checksum-matched against a fresh UNB/CIC download. |
| ScamShield | `backend/datasets/text/scamshield/` (Hugging Face Arrow: train, validation, test) | 85,680 total: train 69,286, validation 8,192, test 8,202. Overall `is_scam`: 31,082 (36.28%); benign 54,598 (63.72%). | All splits load; no missing cells, repeated IDs, or exact repeated message text within or across splits. Six `split_group` values cross split boundaries and should be reviewed before grouped evaluation. The dataset includes language, source, social-engineering annotations, scam-intent labels, and metadata; these may directly reveal the target or dataset source. |
| UCI SMS Spam Collection raw | `backend/datasets/text/sms_spam_raw/SMSSpamCollection` (tab-separated text) | 5,574; ham 4,827, spam 747. | Raw file parses as 5,574 two-field records. It contains 403 repeated message texts; no ham/spam label conflicts were found for repeated messages. |
| Existing SMS CSV | `backend/datasets/text/sms_spam_collection.csv` (CSV) | 5,572; ham 4,825, spam 747. | Readable, but it does **not** match the raw corpus. The original notebook's default quote handling treated quote characters in message text as CSV syntax and omitted two ham records. This file is preserved unchanged. |
| Verified SMS CSV derivative | `backend/datasets/text/sms_spam_collection_verified.csv` (CSV) | 5,574; ham 4,827, spam 747. | Created from the existing raw file with tab-delimited quote handling disabled, preserving all rows and duplicate messages. No missing cells. It has the same 403 repeated message texts and no conflicting repeated-message labels. |

### ScamShield source overlap

The verified SMS CSV and ScamShield contain 4,979 exactly matching message strings. Under the mapping `ham → 0` and `spam → 1`, none of those shared messages had conflicting `is_scam` labels. This is expected partly because ScamShield lists UCI SMS as an upstream source. Do not combine these datasets and then use a random row split; the same text could otherwise appear in both train and test.

The 2,000-row PhreshPhish sample has no exact normalized URL-string overlap with PhiUSIIL's `phiusiil_url` or `phiusiil_url_norm` columns. This is only a comparison of that small sample, not evidence that the full datasets do not overlap. ISCX has no raw URL column in the local CSV, so URL-level overlap could not be checked there.

The two URL tables embedded in the Zenodo archive are not independent of each other: the 60,000-row merged table's URLs are all contained in the 94,209-row DNS table, with no label conflicts. Comparing their URLs with PhiUSIIL found 4,106 exact string overlaps for the larger table and 2,606 for the smaller table; none of these shared URL strings had conflicting labels. Treat those records as overlapping sources when defining evaluation splits.

## Website screenshot archive and bundled URL tables

The image collection is present in two different states and locations:

1. **Complete archive:** `notebooks/images/Phishing dataset V2.0.zip` is a readable 4,476,190,126-byte ZIP. Its CRC check passed for all 21,313 members. It contains 21,311 PNG screenshots and two semicolon-delimited URL feature CSVs.
2. **Extracted images:** `notebooks/images/zenodo_v2/legitimate/` has 12,241 PNGs and `notebooks/images/zenodo_v2/phishing/` has 9,070 PNGs. The extraction also retains the archive's `Phishing dataset/` subtree, so the image files exist in two extracted copies. Neither copy was deleted.
3. **Corrupt second copy:** `backend/datasets/images/Phishing dataset V2.0.zip` is 1,575,863,732 bytes but has no valid ZIP central directory and cannot be opened. It was left unchanged. Do not use this copy; do not replace it until the complete archive has been deliberately organized and the source license is confirmed.

The extracted 21,311-image class directories were checked one image at a time with Pillow and SHA-256. All files are readable PNGs at 1920×1080; 21,173 are RGB and 138 are RGBA. No image was smaller than 640×360 or larger than 8K. There are 609 exact-hash duplicate groups containing 7,377 extra copies. Class labels are evident from the directory and filename paths, so a model can learn path or filename artifacts if those values are used. The integrity scan did not establish whether screenshots are semantically suitable examples or whether duplicated hashes cross the two class folders.

The archive also includes these semicolon-delimited URL tables:

| Bundled table | Rows × columns | Labels | Missingness and overlap |
|---|---:|---|---|
| `Phishing dataset/url/dns_feature_94k.csv` | 94,209 × 7 | phishing 49,650; legitimate 44,559 | 171,055 missing cells, concentrated in five DNS columns (34,211 each); no repeated URL strings. |
| `Phishing dataset/url/merged_features_final.csv` | 60,000 × 20 | phishing 31,641; legitimate 28,359 | 10 missing cells, all in five DNS columns (2 each); no repeated URL strings. All 60,000 URL strings occur in the larger table, with no label conflicts. |

The Zenodo record is the source identified by the existing collection notebook (`https://zenodo.org/api/records/23477065`). Its license could not be independently verified from the record page during this audit, so the manifest marks it as unverified. Do not redistribute or use it in a product until the record's rights are confirmed.

## Sources and license notes

License values below reflect source pages, not legal advice. A dataset card's license may not settle rights for material inherited from upstream sources.

| Dataset | Source and license evidence |
|---|---|
| PhiUSIIL Cleaned | [Hugging Face dataset card](https://huggingface.co/datasets/it4lia/PhiUSIIL_cleaned) declares CC BY 4.0. |
| ScamShield | [Hugging Face dataset card](https://huggingface.co/datasets/hindavipatil/scamshield-dataset) declares MIT. Its rows identify multiple source corpora; check upstream rights before redistributing rows. |
| UCI SMS Spam Collection | [UCI dataset page](https://archive.ics.uci.edu/dataset/228/sms%2Bspam%2Bcollection) declares CC BY 4.0 and lists 5,574 records. |
| PhreshPhish | [Hugging Face dataset card](https://huggingface.co/datasets/phreshphish/phreshphish) declares CC BY 4.0 and says use should be for anti-phishing research. |
| ISCX-URL-2016 | [UNB/CIC dataset page](https://www.unb.ca/cic/datasets/url-2016.html) describes the five URL classes and links the dataset. The [CIC FAQ](https://www.unb.ca/cic/datasets/) says use or redistribution requires citation; no SPDX license identifier was found on the dataset page. |
| Zenodo Websites V2 | [Zenodo record 23477065](https://zenodo.org/records/23477065), as referenced by the collection notebook. Record rights were not independently verified during this audit. |

## Collection gaps and capacity decision

- PhiUSIIL, ScamShield, UCI SMS, the PhreshPhish sample, and ISCX-URL-2016 have readable local copies. The two embedded URL tables are readable with `sep=";"`.
- A complete Zenodo archive and image extraction already exist under `notebooks/images/`. The separate backend ZIP is corrupt; this is a path/organization problem plus a corrupt duplicate, not evidence that the complete archive is absent.
- PhreshPhish currently publishes 498,255 train and 168,060 test samples. The repository estimates about 145 GB for train HTML and 48 GB for test HTML. With about 118.8 GB free at audit time, a full download was not attempted. The current 2,000-row streaming sample is appropriate for schema inspection only. A later experiment can stream selected columns, or download an official benchmark subset, without storing all HTML.
- The collection script now supports bounded, single-dataset operations. It does not automatically fetch the full PhreshPhish corpus, the multi-gigabyte image archive, or any newly recommended datasets.
- The local PhiUSIIL copy is verified and causes the script to skip collection. The current [Hugging Face repository file listing](https://huggingface.co/datasets/it4lia/PhiUSIIL_cleaned) advertises NumPy arrays and a metadata Parquet file rather than the older split layout used by `load_dataset`. A fresh PhiUSIIL collection was not attempted; verify or update that source adapter before using it on a clean checkout.

## Additional dataset recommendations

These are candidates, not local files. No candidate was downloaded during this audit.

| Dataset | Original source | Size and labels | Format and license | Value and limitations |
|---|---|---|---|---|
| Phishing Websites (UCI ID 327) | [UCI](https://archive.ics.uci.edu/dataset/327/phishing%2Bwebsites) | 11,055 websites; 6,157 legitimate and 4,898 phishing; about 987.5 KB. | ARFF; CC BY 4.0. | Small, reproducible tabular baseline with 30 hand-engineered URL/page indicators. It is an older 2012 feature set and does not provide contemporary raw pages or screenshots. Good low-cost addition if a classical benchmark is wanted. |
| Fishing for Smishing / IMC 2025 artifact | [Author repository](https://github.com/reportsmishing/Smishing-Dataset-IMC25) and [paper](https://doi.org/10.1145/3730567.3764431) | Paper reports 33,869 categorized messages; repository CSV is 9.02 MB. Categories include several scam types and spam. | CSV; repository says CC BY 4.0. | Adds public-report smishing language and campaign context beyond UCI's generic ham/spam labels. Reports can be false or miscategorized; paper documents language and forum-source bias. Confirm the artifact's exact row count and fields before use. |
| Phishing Website Dataset (Zenodo 8041387) | [Zenodo record](https://zenodo.org/records/8041387) | 10,395 websites: 5,244 legitimate and 5,151 phishing; 86 impersonated brands. Total published files about 38.5 GB. | ZIP archives plus CSV, screenshots, text/CSS/HTML; CC BY 4.0. | Adds page content and brand context to visual phishing work. It is large and overlaps the existing screenshot task; compare URLs and screenshot hashes before deciding whether it adds enough independent coverage. |

## Data quality, leakage, and recommended handling

- Keep all raw files unchanged. Use the new `sms_spam_collection_verified.csv` derivative when the 5,574-row corpus is intended; keep the older 5,572-row CSV only as a preserved historical artifact.
- Group UCI SMS duplicates and ScamShield shared messages before train/test splitting. For ScamShield, inspect the six `split_group` values that cross official splits.
- For image evaluation, deduplicate by file hash before splitting, and split by site/domain or collection campaign where possible. The current folders and filenames expose class labels and sometimes domain names.
- For PhiUSIIL, use only documented predictive fields. Exclude target copies, hashes, row IDs, duplicate-group flags, keep flags, and collection bookkeeping from model inputs. Handle its all-missing timestamp explicitly in a future EDA/training workflow.
- For PhreshPhish, keep the official train/test and benchmark boundaries. Avoid evaluating a sample from train as an independent test set.
- Keep missing-value patterns intact for EDA. The bundled DNS CSVs and ISCX contain missing values; do not silently fill them during collection.
- The collected datasets differ in source, time period, language, label definitions, and collection process. Report per-source metrics and test cross-dataset generalization rather than pooling everything into a single random split.

## Reproducibility and integrity

`backend/datasets/dataset_manifest.json` records paths, source links, formats, counts, status, license notes, and SHA-256 values for practical local files. `download_dataset.py` resolves paths from its own location, skips existing destinations, streams bounded PhreshPhish samples, uses a resumable `.part` download for the UCI archive, validates ZIP CRCs, extracts only the expected UCI member, and refuses to overwrite existing files. Existing partial files are retained for inspection rather than silently deleted.
