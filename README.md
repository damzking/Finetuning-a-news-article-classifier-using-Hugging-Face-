# Nigerian News Sentiment Classification

This project collects Nigerian news metadata for manual sentiment annotation and
later model fine-tuning. The first supported source is
[Punch](https://punchng.com).

## Label definition

The target is the **tone of the reporting**, not whether the underlying event is
good or bad:

- `positive`: the writer presents the subject with clearly favorable,
  approving, hopeful, or celebratory language.
- `negative`: the writer presents the subject with clearly critical,
  disapproving, pessimistic, or alarming language.
- `neutral`: the report is mainly factual or balanced, even when the event being
  reported is tragic or beneficial.

For example, a factual report about a fatal accident is usually `neutral`.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Collect Punch articles

The default command stores titles and metadata but not full article bodies:

```powershell
python -m src.collect_punch --limit 200
```

Output is written to `data/raw/punch_articles.csv`. To fetch body text for
private research after confirming that your use complies with Punch's terms
and copyright notice:

```powershell
python -m src.collect_punch --limit 200 --include-text
```

To store only a short excerpt, such as the first two paragraphs:

```powershell
python -m src.collect_punch --limit 200 --paragraphs 2
```

Useful options:

```powershell
python -m src.collect_punch --help
python -m src.collect_punch --limit 50 --delay 2 --output data/raw/sample.csv
```

The collector checks `robots.txt`, waits between article requests, identifies
itself with a user agent, and deduplicates URLs. Avoid aggressive request rates.

## Annotation

Open the generated CSV in a spreadsheet and fill the `label` column using
`positive`, `neutral`, or `negative`. Read
[`docs/labeling_guide.md`](docs/labeling_guide.md) before labeling.

Do not use an existing generic sentiment model to create the final labels.
That would teach the fine-tuned model the generic model's mistakes rather than
create a Nigerian-news gold dataset.
