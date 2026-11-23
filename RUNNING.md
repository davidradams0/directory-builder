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
| `serving_group` | `elder` \| `staff` \| `elder, staff` | Blank = not on the page. `pastor` is accepted and maps to `staff`. |
| `serving_title` | free text | The staff title, e.g. `Lead Pastor`, `Worship Director`. Blank defaults to `Elder` / `Staff`. |
| `serving_order` | number | Optional. 1 comes first; blank sorts after by last name. |

Someone who is both (e.g. a pastor who is also an elder) uses `elder, staff`
and appears in both sections: as "Elder" under Elders, and with their
`serving_title` under Staff.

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
photo). No photo, or `show_photo=FALSE`, gives a neutral silhouette instead.

People listed under `extra_people:` can point at a file directly with
`photo: "photos/somebody.jpg"`.

`settings.yaml` keeps only the church office block, optional per-section
`notes:`, and `extra_people:` for anyone serving who is not in the member CSV.

Everything else (cover stats, households grid, first-name index, city/ZIP index, page numbers) is generated automatically from the member data.

## Household tiles and photos

Households print in a fixed 3 × 3 grid (layout 3a in the design canvas): every
tile is 202pt tall, so each page holds nine and rows line up page to page.
Each tile opens with a 91pt photo band:

| Layout | When | Photo band |
|--------|------|------------|
| Family | a household photo is on file | household photo, with the adults' headshots stacked beside it |
| Single | no household photo, one adult | headshot, with the name and address beside it |
| Couple | no household photo, two or more adults | the adults' headshots side by side |

Headshots run in the same order as the contact lines below them. An adult with
no headshot (or `show_photo=FALSE`) gets a neutral silhouette.

A long kids line steps down half a point to stay on one line before it wraps. A household that still can't fit (four adults, or three plus kids) takes
two slots in its column.

Photos live in `photos_dir` (`.jpg`, `.jpeg`, `.png` or `.webp`):

```
H001.jpg   (or H001_family.jpg)   household photo, keyed by household_id
5.jpg                             adult headshot, keyed by member_id
```

### Face framing

Every slot is a different shape from the photos, so every photo is cropped.
The build finds the faces in each photo (Apple's Vision framework, macOS) and
crops around them: headshots zoom to head and shoulders, and household photos
keep every face in view. Faces are found once per photo and cached in
`.cache/`; new or changed photos are scanned on the next build.

A `photo_crops.yaml` entry for a photo always wins over face framing. Set
`face_framing: false` in `settings.yaml` to turn it off; photos then use a
fixed default crop.

## Name order in a household

Add a `gender` column (`M` or `F`). Men list first, so a couple reads
"John & Jane Smith" (or "John Smith & Jane Doe"), and the headshots and
contact lines follow the same order; the household sorts under his last name.
Without it, adults print in spreadsheet row order.

## Data checks

Every build lists problems worth fixing in the spreadsheet: a duplicate or
blank `member_id`, a blank `household_id` (that row is left out), a row with no
name, a blank `is_child` (treated as an adult), an unrecognised `gender`, and a
couple with no adult marked `M`. It also names any household too big for one
tile, which takes two slots.

## Hiding a household's address

Add a `show_address` column and set it to `FALSE` on any member's row in the
household (one row is enough). The family still appears in the directory with
names, phones and emails; their card reads "Address not listed", and they are
left out of the City & ZIP index entirely. Blank means show.

## Photo crops

Face framing handles most photos. For one it gets wrong, `photo_crops.yaml`
overrides the crop per photo, keyed by `household_id` (family photos) or `member_id` (portraits):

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
