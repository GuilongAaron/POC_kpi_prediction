# KPI Time-Series Forecasting PoC: Dataset Builder

> This file is the single entry point for project context. In a new chat window, upload this file together with `ARCHITECTURE.md` and state the one task for that window.


---

## 1. Goal and Success Criteria

**Goal.** Build a proof of concept that takes 9 days of dummy data, automatically cuts training samples around an Anchor Time, and prepares data for predicting the next 4 hours of a KPI.

**The PoC proves that the data pipeline runs end to end and is correct.** It does not prove model accuracy. No model training, no baselines, no model comparison.

Success criteria:
1. One command generates `train.parquet`, `valid.parquet`, `test.parquet` from dummy data.
2. Every sample has a fixed X and Y shape that matches the config.
3. Any sample can be traced back to its source timestamps through metadata and verified by hand.
4. The Validator passes: timeline continuity, window boundaries, label alignment, no NaN.
5. Repeated runs give identical output (fixed seed, stateless functions).

**Resources.** One person, fast validation, no over-engineering.

---

## 2. Scope

In scope:
- Generate 9 days of 5-minute dummy data with daily cycle, trend, and noise.
- Normalize timestamps and add time features.
- Build samples per Anchor Time and write parquet files.

Out of scope (consistent with ARCHITECTURE.md):
- Real data sources (InfluxDB etc.), data cleaning, missing-value interpolation.
- Tensor conversion (Torch/TF), model training, inference, baselines.

---

## 3. Data and Time Conventions

### 3.1 Dummy data
- 9 days, numbered day 0 to day 8, 288 points per day at 5-minute spacing, 2592 rows in total.
- Must contain a daily cycle, a trend, and noise.
- Five KPIs generated in parallel: `kpi_1` to `kpi_5`.

### 3.2 Two granularities
- **Storage granularity:** 5 minutes. Kept in the dummy data to increase the number of usable anchors.
- **Training granularity:** 15 minutes. Inside a sample, only points at 15-minute spacing from the anchor are taken (no averaging).

### 3.3 Anchor offsets
Anchors may fall on any 5-minute grid point. The 15-minute grid therefore has three offsets: `+0`, `+5`, `+10` minutes. This roughly triples the number of samples.

### 3.4 Columns per timestamp (12 in total)

Time features (7):

| Column | Meaning |
|--------|---------|
| `sin_hour`, `cos_hour` | Time-of-day cycle encoding, computed from the 288-slot daily index |
| `flag_working_hour` | Working-hours flag |
| `sin_day`, `cos_day` | Day-of-week cycle encoding (period 7) |
| `flag_weekday` | Weekday flag |
| `flag_holiday` | Holiday flag |

KPI features (5): `kpi_1` to `kpi_5`.

The 288-slot day is handled by the existing encoding functions in `time_index.py`.

### 3.5 Lookup table
- Used only for dummy data generation and manual verification.
- Not a model input.
- Provides the sin/cos values per slot so they can be checked by hand against the generated columns.

### 3.6 Who generates what
- `generate_dummy_raw.py` produces `dummy_raw.csv` with a timestamp and 5 KPI columns.
- `preprocess_timestamp.py` produces the normalized dataframe and adds the 7 time features.
- `dataset_builder` performs no feature generation.

---

## 4. Sample Structure

### 4.1 X: four history windows

| Window | Range (t = same time of day, N days before the anchor) | Points at 15 min |
|--------|--------------------------------------------------------|------------------|
| `-7d` | [t-8h, t+4h) | 48 |
| `-2d` | [t-8h, t+4h) | 48 |
| `-1d` | [t-8h, t+4h) | 48 |
| `today` | (anchor-20h, anchor], includes the anchor | 80 |

Total 224 time steps with 12 columns each, so **X has shape (224, 12)**. All 5 KPIs are inputs.

**X contains history only.** The future 4 hours are the label and are never given to the model as input. No future time features are used.

### 4.2 Y
The 4 hours after the anchor, (anchor, anchor+4h], at 15-minute spacing: 16 points of **`kpi_1` only**. **Y has shape (16,)**.

### 4.3 Interval convention
`-Nd` windows are left-closed, right-open. `today` includes the anchor. The label starts right after the anchor. X and Y neither overlap nor leave a gap. All values live in `config.py`.

### 4.4 One anchor, one Sample
```
Sample
├── X         (224, 12)
├── Y         (16,)
└── Metadata  (sample_id, anchor_time, global_index, window ranges, label range)
```
Metadata is for debugging only and is not part of model training.

---

## 5. Anchor Range and Sample Count

Training start is 08:00, so the `-7d` window starts exactly at 00:00 of day 0.

- **First valid anchor:** day 7, 08:00 (the `-7d` window covers day 0, 00:00 to 12:00).
- **Last valid anchor:** day 8, 20:00 (the label then ends at 24:00).
- Span of 36 hours, **433 anchors** on the 5-minute grid (index 0 to 432).

| Offset | Anchors |
|--------|---------|
| +0 | 145 |
| +5 | 144 |
| +10 | 144 |
| Total | 433 |

Neighboring anchors have heavily overlapping windows, so the 433 samples are not independent. This does not matter for pipeline validation but matters for splitting (section 7).

`ARCHITECTURE.md` mentions an anchor interval of 4 hours, which would give only about 10 samples. The PoC uses the 5-minute grid. A 4-hour interval remains a configurable SamplingPolicy option.

---

## 6. Pipeline and Responsibilities

```
generate_dummy_raw.py    →  dummy_raw.csv
preprocess_timestamp.py  →  normalized dataframe (continuous, fixed interval, no duplicates, 7 time features)
window_generator.py      →  train.parquet / valid.parquet / test.parquet
```

`window_generator.py` is the entry point. It calls `dataset_builder`, performs the split, and writes parquet.

### 6.1 Function responsibilities
Two kinds of functions, never mixed:
- **Generation functions:** produce dummy data (cycle, trend, noise). They output a timeline and know nothing about anchors.
- **Construction functions:** given one anchor, cut X and Y from the timeline. They know nothing about how the data was made.

The only interface between them is the continuous timeline.

### 6.2 dataset_builder module
See ARCHITECTURE.md. Principles: single responsibility, Anchor Time driven, continuous timeline, stateless functions, all time arithmetic through `TimeIndex` (Global Index ↔ day/slot ↔ readable time). No manual datetime calculations anywhere else.

---

## 7. Data Split

Chronological split, no shuffling, ratio 80 / 10 / 10.

On the 433 anchors:

| Set | Anchor index | Count | Anchor time range |
|-----|--------------|-------|-------------------|
| train | 0 to 345 | 346 | day 7 08:00 to day 8 12:45 |
| valid | 346 to 388 | 43 | day 8 12:50 to 16:20 |
| test | 389 to 432 | 44 | day 8 16:25 to 20:00 |

**Leakage note.** The `today` window is 20 hours long, while valid and test each cover only about 3.6 hours, so adjacent sets necessarily share timeline points. A leakage-free split is impossible with 9 days of data. A 4-hour gap would remove 96 anchors (about 22%) and be longer than the valid set itself.

Handling: `config.py` provides `split_gap` with default 0. The PoC split validates pipeline structure only and must not be used to judge model quality. This is stated in the Validator report.

---

## 8. Parquet Storage Design

Priority: read/write efficiency and training efficiency. The data is small (433 × 224 × 12 × 4 bytes, about 4.6 MB), so the design stays simple.

- One file per set; one row per sample.
- `X`: fixed-size list column `FixedSizeList<float32>[2688]`, row-major flatten of (224, 12). Load with `reshape(-1, 224, 12)`.
- `Y`: fixed-size list column `FixedSizeList<float32>[16]`.
- Metadata: scalar columns `sample_id`, `anchor_time`, `anchor_global_index`, `anchor_offset_min`, plus global-index start/end for each window and the label.
- File-level key-value metadata: `x_shape`, `x_columns` (12 names), window layout, config hash, dummy-data seed.
- Compression zstd, a single row group per file, float32 throughout.

Rejected alternative: store the timeline once plus anchor indices and slice at load time. It removes duplication from overlapping windows but complicates loading, and is unnecessary at this size.

---

## 9. File List

```
project/
├── README.md                    this file
├── dataset_builder/
│   ├── ARCHITECTURE.md          done
│   ├── __init__.py              TODO  public interface: Timeline → SamplingPolicy → DatasetBuilder → Sample list
│   ├── time_index.py            done  Global Index / day-slot conversion, slot encoding
│   ├── config.py                TODO  history length, window offsets, horizon, granularities, anchor range and offsets, split ratio, weekday/holiday settings
│   ├── sampling_policy.py       TODO  generate valid anchors (5-minute grid; 4-hour option kept)
│   ├── metadata.py              TODO  debug information structure
│   ├── label_generator.py       TODO  next 16 points of kpi_1 for an anchor
│   ├── dataset_builder.py       TODO  four windows for an anchor → Sample
│   └── validator.py             TODO  continuity, boundaries, anchor legality, label alignment, metadata consistency, no NaN
├── generate_dummy_raw.py        TODO  writes data/dummy_raw.csv and data/lookup_table.csv
├── preprocess_timestamp.py      TODO  timestamp normalization, adds 7 time features
├── window_generator.py          TODO  entry point: builder call, split, parquet write
├── data/
│   ├── dummy_raw.csv            generated
│   ├── lookup_table.csv         generated  288 slots: hh:mm, sin, cos (verification only)
│   └── processed/               generated  train / valid / test .parquet
└── tests/
    ├── test_time_index.py
    ├── test_sampling_policy.py  asserts 433 anchors, first = day 7 08:00, last = day 8 20:00
    ├── test_dataset_builder.py  asserts X = (224, 12), Y = (16,), correct window ranges
    ├── test_validator.py
    └── test_end_to_end.py       one command runs everything; repeated runs identical
```

Build order for the `dataset_builder/` files: `config.py` → `sampling_policy.py` → `metadata.py` → `label_generator.py` → `dataset_builder.py` → `validator.py`.

---

## 10. PoC Plan (one person)

Work in order. Each step has an exit criterion.

| Step | Work | Exit criterion |
|------|------|----------------|
| M0 | `config.py`; re-check `time_index.py` | All window offsets, anchor range, split ratio read from config; day 7 08:00 ↔ Global Index round-trips correctly |
| M1 | `generate_dummy_raw.py` + `preprocess_timestamp.py` | 2592 rows, no gaps or duplicates; 12 columns present; sin/cos match the lookup table point by point |
| M2 | `sampling_policy.py`, `metadata.py`, `label_generator.py`, `dataset_builder.py` | 433 anchors; for a hand-picked anchor, manually computed window ranges equal metadata |
| M3 | `validator.py` + `window_generator.py` | Three parquet files written; shapes, dtypes, row counts (346 / 43 / 44) correct; Validator passes |
| M4 | End-to-end rerun and manual spot check | Spot-check first, middle, last samples and all three offsets; two runs produce identical output |

Main risks:
- Off-by-one errors in interval boundaries. Mitigation: hand-computed checks in M2 and label-alignment checks in the Validator.
- Mixing the 5-minute and 15-minute grids. Mitigation: all time arithmetic through `TimeIndex`.
- Leakage from overlapping samples. Mitigation: declared in section 7; the split is not used for model evaluation.

---

## 11. Decisions Log and Config Defaults

All design decisions are made:

| Topic | Decision |
|-------|----------|
| Y target | `kpi_1` only, 16 points |
| X inputs | 5 KPIs plus 7 time features, history only |
| Future time features | Not used as input |
| Interval convention | Section 4.3 |
| Split | Chronological, 80 / 10 / 10, `split_gap` default 0 |
| Parquet layout | Section 8 |
| Lookup table | Not a model input; generation and manual verification only |
| `window_generator.py` | Entry point that calls `dataset_builder` |

Config defaults. These are values, not open questions. Change them in `config.py` when needed; no design change is involved:

| Parameter | Default |
|-----------|---------|
| Working hours | 09:00 to 18:00 |
| Weekday of day 0 | Monday |
| Holidays | None within the 9 days |
| Random seed | 42 |

---

## 12. Using This File in a New Window

1. Upload `README.md` and `ARCHITECTURE.md`.
2. State one task for the window, for example "implement `config.py` and `sampling_policy.py`".
3. Before the window ends, ask Claude to update the status columns in sections 9 and 10, then carry the updated file to the next window.


generate_dummy_raw.py
        │
        ▼
dummy_raw.csv
        │
        ▼
preprocess_timestamp.py
        │
        ▼
normalized dataframe
        │
        ▼
window_generator.py
        │
        ▼
train.parquet
valid.parquet
test.parquet


所有 Sample 都围绕一个 Anchor Time 构建。
Anchor Time
      │
      ├── history
      ├── lookup
      ├── label
      └── metadata

任何时间计算都必须由统一的时间接口完成。