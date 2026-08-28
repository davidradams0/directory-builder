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

Edit `settings.yaml` to change org name, year, sort order, privacy settings, and more. Settings in that file are the defaults; CLI flags override them when provided.

The standard PDF uses the **Almanac** design. The welcome letter on p2 is hand-maintained in `settings.yaml` under `welcome:` — the intro, the "how to use this book" list, and the pastor sign-off.

## Elders & staff page (p3)

People on this page come from the **member CSV**, not from `settings.yaml`, so
their contact details have one source of truth and nothing drifts. Tag members
with three optional columns:

| Column | Values | Notes |
|--------|--------|-------|
| `serving_group` | `elder` \| `staff` | Blank = not on the page. `pastor` is accepted and maps to `staff`. |
| `serving_title` | free text | e.g. `Lead Pastor`, `Worship Director`. Blank defaults to `Elder`. |
| `serving_order` | number | Optional. 1 comes first; blank sorts after by last name. |

Elders print first, then staff. Pastors have no section of their own — list them
as `staff` with `serving_title: Lead Pastor`.

Inactive members (`active=FALSE`) and members with `include_in_directory=FALSE`
are skipped — the opt-out is respected here too. The build prints a warning
naming anyone dropped that way who was tagged as serving, so a missing elder is
never a silent surprise.

### Headshots

Staff headshots are individual portraits, not the family photo used in the
household grid. They live in `photos_dir` and are looked up in this order:

```
{member_id}_staff.jpg  →  {member_id}_headshot.jpg  →  {member_id}.jpg
```

So you can drop in a dedicated `12_staff.jpg` for a formal headshot, or just let
it fall back to that member's ordinary photo. The box is 52×64pt portrait,
rendered at 300 dpi. Frame each one in `photo_crops.yaml` under either
`<member_id>_staff` (headshot only) or `<member_id>` (shared with their other
photo). `show_photo=FALSE` gives the striped placeholder instead.

People listed under `extra_people:` can point at a file directly with
`photo: "photos/somebody.jpg"`.

`settings.yaml` keeps only the church office block, optional per-section
`notes:`, and `extra_people:` for anyone serving who is not in the member CSV.

Everything else (cover stats, households grid, first-name index, city/ZIP index, page numbers) is generated automatically from the member data.

## Photo crops

By default every photo is centre-cropped at the widest zoom that fits, which
often leaves faces too small to recognise. `photo_crops.yaml` overrides that per
photo, keyed by `household_id` (family photos) or `member_id` (portraits):

```yaml
H004:
  zoom: 2.4          # 1.0 = widest crop that fits; higher = tighter
  focal: [48, 34]    # % across, % down — the point the crop centres on
```

Because these are build *inputs*, tuned crops survive every rebuild from the
CSV — unlike edits made to the output PDF, which get overwritten. Photos with no
entry are unchanged. Source photos are far larger than the print box, so zoom up
to roughly 10x still holds 300 dpi.

Set `photo_crops_file: ""` in `settings.yaml` to disable overrides entirely.

## A note on data files

`data/`, `photos/`, and `output/` are gitignored, as are `*.csv`, `*.xlsx`, and
`*.numbers` anywhere in the tree — member data must never reach the remote.
`settings.yaml` **is** tracked, so keep real staff contact details out of it if
that matters to you; point `staff_elders` at a file under `data/` instead.
