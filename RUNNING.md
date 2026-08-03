# Running Directory Builder

This is a fully local Python script. No data is sent to any online service or LLM.

## Prerequisites

Install dependencies once:

```bash
pip install -r requirements.txt
```

Download the ZIP centroid database (one-time, for geographic zone grouping):

```bash
python3 build_directory.py --download-zip-db
```

## Basic Usage

Create a `data/` folder in the project root if it doesn't exist, drop your CSV or Excel file in it, then run:

```bash
cd /Users/DA/Documents/github/directory-builder
python3 build_directory.py
```

The output PDF will be written to the `output/` folder.

## Common Flags

| Flag | Description |
|------|-------------|
| *(no flags)* | Uses `settings.yaml` defaults, picks most recent file in `data/` |
| `--data path/to/file.csv` | Use a specific data file instead of auto-detecting |
| `--output path/to/out.pdf` | Override the output path from `settings.yaml` |
| `--open` | Automatically open the PDF when done (macOS) |
| `--booklet` | Generate a B&W half-letter booklet layout |
| `--download-zip-db` | One-time download of the ZIP centroid database for geo zones |

## Configuration

Edit `settings.yaml` to change org name, year, layout, column count, sort order, privacy settings, and more. Settings in that file are the defaults; CLI flags override them when provided.
