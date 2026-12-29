# TraceWise AI EDA Summary

This summary accompanies the three independent exploratory notebooks. The analyses preserve the source files and do not train models, remove duplicates, create splits, or fit transformations. Statistics below reflect the locally available dataset versions and inventory checks.

## URL datasets

- **PhiUSIIL:** 235,370 records. The label counts are 134,850 legitimate and 100,520 phishing. Its `timestamp` column is entirely missing. Repeated feature fingerprints exist, so future evaluation should preserve duplicate groups.
- **PhreshPhish:** the local 2,000 rows are the first records of a streamed training source, not a representative sample. Local counts are 1,172 benign and 828 phishing. Do not use this sample's prevalence as a population estimate.
- **ISCX-URL-2016:** 36,707 rows and 79 engineered feature columns plus target `URL_Type_obf_Type`. Class counts: defacement 7,930; benign 7,781; phishing 7,586; malware 6,712; spam 6,698. It has no raw URL column. The local file came from a GitHub mirror and was not checksum-verified against the original UNB/CIC source. It contains 19,183 missing feature cells, 10 infinite numeric cells, and 9,754 exact repeated rows; inspect repeated fingerprints and conflicting labels before evaluation.
- **Zenodo URL tables:** `dns_feature_94k.csv` has 94,209 rows (49,650 phishing, 44,559 legitimate) and substantial missingness in DNS fields. `merged_features_final.csv` has 60,000 rows (31,641 phishing, 28,359 legitimate) and 10 missing cells. Their URL sets overlap each other and PhiUSIIL, so source overlap can leak across random splits.

Use raw-URL and engineered-feature sources as separate baselines until a documented schema alignment is justified. Parse raw URL structure with a public-suffix-aware library if precise registered-domain/subdomain features are needed. Exclude IDs, hashes, bookkeeping columns, and target-derived fields from future predictors. Fit imputation, encoding, feature selection, and scaling inside training folds. Review missingness, infinities, IQR flags, class prevalence, source provenance, and duplicate groups before model evaluation.

## Text datasets

- **ScamShield:** 85,680 records across train, validation, and test Arrow splits. `is_scam` is 0 for 54,598 benign records and 1 for 31,082 scam records. The data includes English, Hindi, and Hinglish. Six `split_group` values cross the supplied split boundaries, so those boundaries are not safe leakage barriers for later comparisons.
- **Verified SMS Spam Collection:** 5,574 records: 4,827 ham and 747 spam. It contains 403 repeated message texts. Exact message strings overlap ScamShield; align labels and source groups before partitioning or reporting combined-source metrics.

Character length, token count, capitalization, digits, punctuation, contact details, currency symbols, and n-grams are useful descriptive signals. Regex detections are heuristic and language-dependent; urgency, finance, credential, and promotional words do not establish fraud individually. Preserve raw text. In future experiments compare word and character TF-IDF with a multilingual pretrained transformer, use group-aware/source-aware partitions, and report performance by language and source. Learn vectorizers and feature selection from training data only.

## Website screenshots

- **Zenodo Websites V2:** 12,241 legitimate and 9,070 phishing images (21,311 total). The inspected direct class-folder screenshots are PNG, readable, and 1920×1080.
- Exact hashing identified 609 duplicate groups and 7,377 extra copies. Cross-class exact duplicates should be reviewed because they can indicate conflicting labels or leakage. Near-duplicate checks in the notebook are sample-only and use a simple perceptual hash.
- The notebook renders deterministic real screenshot grids and samples image pixels for RGB means, brightness, contrast, and a sharpness proxy. These measurements cannot establish the presence of login fields, logos, or brand impersonation. Such claims require visual annotation or validated detectors.

Before vision evaluation, group identical and near-identical screenshots together and review cross-class duplicates. Keep original files intact. Candidate future approaches include a compact CNN baseline and a pretrained vision encoder; compare them using duplicate-aware evaluation. OCR or layout signals should be tested only with provenance checks and leakage-aware splits. Pixel statistics and perceptual hashes are limited diagnostics, not fraud classifiers.

## Cross-modal risks and limitations

All three modalities contain source-specific sampling and duplication concerns. Random row splits can place repeated or overlapping examples on both sides of evaluation. Use source/group-aware partitions and document the population represented by each source. Never use target values, post-collection bookkeeping, IDs, hashes, or metadata that directly encodes labels as model inputs. Resolve conflicts and choose preprocessing based on training data only. Notebook path discovery works from the repository root or notebook directory; image hashes are computed incrementally, and expensive pixel/near-duplicate work is bounded by reproducible samples.

## Suggested next modeling phase

Start with modality-specific baselines: engineered URL features and raw-URL lexical features separately; word/character TF-IDF for text; and transfer learning for screenshots. Establish grouped, source-aware validation before fitting. Compare calibrated modality-specific scores before considering multimodal fusion. Keep a held-out evaluation protocol that respects duplicate groups and report class, language, and source breakdowns. This summary is descriptive guidance, not evidence of model performance.
