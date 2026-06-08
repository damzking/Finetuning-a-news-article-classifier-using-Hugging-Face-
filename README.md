# Nigerian News Sentiment Classification

This project collects Nigerian news articles, labels their event sentiment, and
fine-tunes `Davlan/afro-xlmr-large` for three-class classification. The first
supported source is [Punch](https://punchng.com).

## Label definition

The target is the overall sentiment of the event or situation described by the
headline and opening paragraphs:

- `positive`: beneficial, successful, hopeful, or improving events.
- `negative`: harmful, tragic, threatening, or deteriorating events.
- `neutral`: routine, mixed, or unclear events without a strong outcome.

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

## Fine-tuning

The Colab-ready notebook is:

`notebooks/nigerian_news_sentiment_colab.ipynb`

Upload the notebook to Google Colab, enable a GPU, run the cells in order, and
upload the labeled `punch_articles.csv` file when prompted.

## Public dataset

`data/public/punch_article_labels.csv` contains article metadata and sentiment
labels without republishing Punch article text. Use each URL with the collector
to reconstruct excerpts for permitted private research.
