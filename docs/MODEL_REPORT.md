# TraceWise AI model report

## Status and scope

This report records the executed local CPU experiments in the three model-training notebooks. It describes source-dataset results, not calibrated real-world fraud probabilities. Each final test partition was kept out of model selection. Preprocessors were fit on training data; text preprocessing was fit on the initial text-training partition and the selected estimator was refit on training plus validation after model selection.

| Modality | Dataset and target | Held-out rows | Accuracy | Balanced accuracy | Macro F1 | Average precision | ROC AUC |
|---|---|---:|---:|---:|---:|---:|---:|
| URL | PhiUSIIL Cleaned; `legitimate` vs `phishing` | 47,074 | 0.9980 | 0.9977 | 0.9980 | 0.9993 | 0.9991 |
| Text | ScamShield plus verified UCI SMS; `benign` vs `scam` | 765 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Screenshot | Zenodo Websites V2; `legitimate` vs `phishing` | 755 | 0.5762 | 0.6062 | 0.5715 | 0.7348 | 0.7680 |

Metrics above are computed from each saved report. The screenshot and text experiments have small final test sets and source limitations described below. The exceptionally high URL and text scores should not be interpreted as evidence of equivalent performance on new sources.

## URL pipeline

**Data and target.** The local PhiUSIIL split contains 235,370 rows: 134,850 `legitimate` and 100,520 `phishing`. The target is the original `label_str`, mapped as legitimate=0 and phishing=1. Rows with missing predictors, labels, or fingerprint are excluded; the report retains the resulting row count.

**Predictors and preprocessing.** The persisted scikit-learn pipeline combines character TF-IDF (3–5 character n-grams, fitted inside the pipeline) with 19 URL lexical features such as component lengths, punctuation counts, HTTPS, IP-host, and host entropy. It uses the one-raw-URL-string inference contract. Dataset IDs, source labels, timestamps, fingerprints, duplicate flags, and other bookkeeping are not model inputs. No other URL dataset schema is mixed into this experiment.

**Splits and selection.** A 188,296 / 47,074 row split used `GroupShuffleSplit` by `feature_fingerprint_sha256`, seed 42, with zero group overlap. Class prevalence was 42.71% phishing in training and 42.69% in test. Classifier and C were selected by two-fold `GroupKFold` average precision on a group-preserving subset of the training partition. The selected estimator was `LinearSVC(C=0.25)`. The held-out test was not used for tuning.

**Held-out result.** Confusion matrix (true rows, predicted columns; class order legitimate, phishing): `[[26976, 0], [94, 20004]]`. The prior-only dummy baseline had accuracy 0.5731 and balanced accuracy 0.5000.

**Observed limitation.** The executed notebook’s illustrative inference call classified `https://www.python.org/` as phishing (decision score 0.9708). That example is not part of the held-out test. It demonstrates that a very high in-source score does not ensure correct out-of-source behavior. Do not use this model as an operational verdict without independent external validation and calibration.

Artifacts: [`url_threat.joblib`](../backend/models/url/url_threat.joblib), [`training_report.json`](../backend/models/url/training_report.json).

## Text pipeline

**Data and target.** The source files contain 85,680 ScamShield rows across its supplied train, validation, and test files, plus the verified 5,574-row UCI SMS collection. After connecting leakage components and collapsing exact NFKC/casefold/whitespace-normalized duplicates, 85,607 rows remained: 54,594 benign and 31,013 scam. Original binary labels are retained; UCI `ham` maps to 0 and `spam` maps to 1.

**Split constraints.** ScamShield’s six `split_group` values cross all three supplied file splits. A group-preserving three-way holdout was therefore generated after connecting shared `split_group` values and exact normalized text overlaps. The connected component containing the largest smishing source and SMS overlap was forced into training. The generated partitions contain 83,988 initial training rows, 854 validation rows, and 765 final test rows; group overlap is zero. Model choice used average precision on the independent validation partition. The final selected model was refit on training plus validation (84,842 rows), and test remained separate.

The small validation and test sizes are a consequence of keeping connected source/text groups indivisible, rather than splitting rows from those groups. The validation/test scam prevalence (18.50% / 18.82%) differs from the final fit prevalence (36.38%). The test has 621 benign and 144 scam examples.

**Predictors and held-out result.** Only message text is used. Word TF-IDF (1–2 grams) and character TF-IDF (3–5 grams) are fit on the initial training rows. IDs, language, source dataset, `split_group`, annotation heads, and metadata are excluded. Logistic regression with C=0.5 was selected. The held-out confusion matrix is `[[621, 0], [0, 144]]`; the prior-only dummy baseline accuracy was 0.8118 and balanced accuracy 0.5000.

**Limitations.** The perfect score is based on 765 group-disjoint examples from a limited set of remaining source groups. It may reflect dataset/source or language patterns and is not evidence of perfect field performance. The six source groups crossing official file splits mean these results use a newly generated group-safe split; they are not a score on ScamShield’s untouched official test file. Additional source-held-out and language-specific evaluation is needed.

Artifacts: [`text_scam.joblib`](../backend/models/text/text_scam.joblib), [`training_report.json`](../backend/models/text/training_report.json).

## Screenshot CNN

**Data and target.** The extracted folder tree contains 12,241 legitimate and 9,070 phishing screenshots (21,311 files). Hash scanning found 18 exact-byte groups with conflicting folder labels; all 580 rows in those groups were excluded. The resulting data contains 20,731 rows, 13,916 exact-hash groups, and 6,815 duplicate copies beyond one per group. The raw dataset was not changed.

**Preprocessing and model.** A compact three-block CNN takes RGB screenshots center-cropped and resized to 64×36, scaled to [0,1], then normalized to [-1,1]. It is trained on CPU and reads one batch at a time; the full image corpus is never loaded into RAM. File paths and names are not predictors. The saved bundle contains the CNN state, architecture config, preprocessing config, label mapping, and metrics. One epoch completed. No transfer learning was run because this local experiment used CPU-only PyTorch.

**Splits and sample cap.** Exact SHA-256 groups are split into train, validation, and test pools before any capped sampling. The pools contain 13,510 / 3,079 / 4,142 rows. The CPU run sampled 974 / 756 / 755 rows from those pools, retaining group separation and similar class proportions. The three sample partitions have zero hash overlap. The final test contains 435 legitimate and 320 phishing screenshots.

**Held-out result.** Confusion matrix: `[[178, 257], [63, 257]]`. The prior-only dummy baseline had accuracy 0.5762 and balanced accuracy 0.5000. This is a preliminary, underfit baseline with low-resolution inputs, one epoch, and capped samples. It needs a larger training run and site/campaign-aware evaluation before practical use. Visually similar screenshots can still cross exact-byte hash splits.

Artifacts: [`screenshot_phishing.joblib`](../backend/models/image/screenshot_phishing.joblib), [`training_report.json`](../backend/models/image/training_report.json), and resumable [`cnn_checkpoint.pt`](../backend/models/image/cnn_checkpoint.pt).

## Inference and verification

Independent entry points are `backend.ml.url.inference.predict_url`, `backend.ml.text.inference.predict_text`, and `backend.ml.image.inference.predict_screenshot`. Each loads its own versioned bundle and returns the persisted class mapping and a model score. The image inference path applies the same resize and normalization contract stored with the CNN.

Executed notebooks: `notebooks/05_url_model_training.ipynb`, `notebooks/06_text_model_training.ipynb`, and `notebooks/07_image_model_training.ipynb`. All three were executed locally; their saved inference cells completed. Python modules compiled successfully and notebook JSON parsed successfully.

Inference tests: `python -m pytest backend/tests/test_ml_inference.py -q` — **6 passed**. Tests load each saved artifact, exercise valid inference, and check empty/missing inputs.

## Remaining work

- Evaluate URL and text models on independent external sources and report per-source/per-language performance.
- Revisit the 64×36 screenshot CNN with a longer CPU run, more training rows, and site/campaign grouping if suitable site identifiers can be derived without leakage.
- Calibrate scores on independent validation data before exposing them as probabilities.
- Confirm source rights before redistributing or productizing the screenshot dataset, as recorded in the dataset catalog.
