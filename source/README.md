# Botanical Garden Database

A bilingual (Czech-default, English-selectable) Django 5.2 web application for a university botanical garden. It uses SQLite, has a browser-based interface for collection and seed-harvest editing, and creates archived annual Index Seminum editions as editable DOCX files and PDFs.

## Included features

- Login-only application with a one-time first-run administrator setup. There is no public registration.
- Admin-managed editor and administrator accounts, including account activation and password resets.
- Collection table with the 10 fields from `structure_table.ods`, including separate Tropical, Subtropical, Temperate, Mediterranean, Alpine, Aquatic, Desert, Other, and Unknown climate-zone values.
- Sequential listing, text search, family/climate/IPEN-status filters, add/edit/delete, UTF-8 CSV export, and click-to-sort column headings (including numeric plant counts; clicking again reverses the order).
- IPEN code validation and generation for unknown-origin material (`XX`). Bulk generation shows only the newly coded accessions for manual review; source codes can be entered as received.
- Seed harvest records by year, with quantity, availability, and notes.
- Import command for the supplied greenhouse, medicinal-plant, and chilli workbooks, plus historical 2025/2026 Index Seminum editions.
- Plant-name search suggestions when recording a seed harvest.
- Select available harvests from a chosen year, including accessions without IPEN codes, to make a dated Index Seminum edition. The edition stores a snapshot, so later collection edits do not rewrite the historical catalogue.
- Upload or reuse a title-page illustration for an Index Seminum edition. DOCX/PDF exports include the image, use Czech-capable fonts, and follow the supplied 2025/2026 layout; export language follows the selected interface language.
- Django ORM models, Django sessions/CSRF middleware and migrations, with the existing SQLite tables/data preserved.
- Docker Compose deployment with persistent SQLite data and a health check.

## Start with Docker Compose

On the server, copy the application folder and run:

```sh
cp .env.example .env
```

Edit `.env` and set `SECRET_KEY` to a long random value. For example, generate one with:

```sh
openssl rand -hex 48
```

Build the image:

```sh
docker compose build
```

The service listens on `127.0.0.1:8000` by default. Put it behind the server's HTTPS reverse proxy and point the future domain at that proxy. Set `ALLOWED_HOSTS` to include the deployment domain and `CSRF_TRUSTED_ORIGINS` to its `https://` origin. After HTTPS is active, set `SESSION_COOKIE_SECURE=true` in `.env` and restart with `docker compose up -d`. The proxy should forward the original `Host` and `X-Forwarded-Proto` headers.

For local rootless-Docker testing, `compose.rootless.yaml` binds the app to `127.0.0.1:8065`. A complete rootless Engine installation requires `uidmap` (`newuidmap` and `newgidmap`) and configured subordinate UID/GID ranges.

To load the supplied example data into the persistent SQLite volume, run this once before starting the application:

```sh
docker compose --profile import run --rm import-examples
```

This imports the supplied greenhouse, medicinal-plant, and chilli workbook sheets, and archives the supplied 2025 PDF and 2026 DOCX seed lists. The workbook rows have no BGCI-issued IPEN codes; the importer leaves their IPEN blank rather than inventing an institutional code. The sample Index Seminum editions are preserved as historical snapshots. Re-running the importer skips already imported source files.

Start the web service:

```sh
docker compose up -d
```

Open the site to see the first-run setup page in Czech. Create the initial administrator, then sign in; switch to English from the top bar if needed. Once the admin is created, public visitors see only the login page. Additional editor accounts are created from **Accounts**. Set the garden's BGCI-assigned code in **Settings**, then review pending records, select accessions, choose the applicable transfer-restriction digit, and check the generated IPEN codes shown afterward.

## IPEN setup

IPEN numbers have the BGCI format `country-restriction-garden-code-accession`, for example `XX-0-WU-19892769`. `XX` means that the material's documented country of origin is unknown; it must not be inferred from the species' natural range. The restriction digit is `0` for no transfer restriction and `1` when a restriction exists.

Enter the garden code assigned by BGCI under **Settings**. The application deliberately does not invent a garden code. When a new accession is saved without an IPEN code, it creates an unknown-origin code such as `XX-0-{BGCI_CODE}-00001`. Imported workbook rows remain pending until their administrator-selected IPEN codes are generated. If a code was supplied with the material, enter it in the IPEN field instead; its accession part is kept as supplied. Review provenance and any transfer conditions before making seed material available for exchange.

## Garden details and Index Seminum

The Settings page contains the institution, contacts, staff names, address, and return deadline used on generated documents. Defaults reflect the supplied CULS Prague sample; edit them to match the garden. Plant and seed records are managed from the Collection and Seed harvests pages. A harvest must be marked **Available for exchange** to appear in that year's Index Seminum selection; it can be selected even if its IPEN is still pending.

Creating an edition saves its seed list and garden-profile snapshot in the database. Each later edition is assigned a revision number, preserving earlier generated lists. Download links remain available in the historical editions table. DOCX and PDF exports are generated from the same archived list.

## Data persistence and backup

SQLite, title-page images, and the application secret are kept in the named `garden-data` Docker volume mounted at `/data`; rebuilding the image does not erase them. To create a SQLite-consistent backup, stop writes briefly and copy the volume contents, or use SQLite's online backup API. For example, from the application directory:

```sh
docker compose exec garden-database python -c "import sqlite3; s=sqlite3.connect('/data/botanical_garden.sqlite3'); d=sqlite3.connect('/data/botanical_garden-backup.sqlite3'); s.backup(d); d.close(); s.close()"
docker cp "$(docker compose ps -q garden-database)":/data/botanical_garden-backup.sqlite3 ./botanical_garden-backup.sqlite3
```

Keep backups outside the server as well. Restore by stopping the service and replacing the database in the persistent volume.

## Database snapshot and restoring

The repository ships a ready SQLite snapshot in `deploy-data/botanical_garden.sqlite3` (current collection, no user accounts), so a fresh clone already contains the data. Install it into the volume before the first start:

```sh
docker compose --profile restore run --rm restore-data
docker compose up -d
```

The restore service refuses to overwrite an existing database in the volume. The snapshot has no administrator account — the first visit opens the Czech administrator setup page. Title-page images are restored from `deploy-data/title-images/` if that folder is present. To deploy a newer snapshot, replace the file in `deploy-data/`, delete the volume (`docker compose down -v` — this erases server-side data, so back up first), and run the restore again. For local testing, `APP_ENV` defaults to `dev` (SQLite); set `APP_ENV=prod` with the `DB_*` variables only when a PostgreSQL instance is provided.

## Local development

Python 3.12 is recommended. Install the dependencies and start the development server:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate --fake-initial --noinput
python manage.py runserver
```

The development server uses `http://localhost:8000`; application data is stored in `./data/`. Load the examples locally with `python import_example_data.py`, or inspect the mapping counts first with `python import_example_data.py --dry-run`. Run the regression suite with `python manage.py test`. For local testing, `SESSION_COOKIE_SECURE=false` is appropriate. Use Gunicorn via Docker Compose for production.

## IPEN reference

BGCI, [The International Plant Exchange Network](https://www.bgci.org/our-work/inspiring-and-leading-people/policy-and-advocacy/access-and-benefit-sharing/the-international-plant-exchange-network/), and the [Manual for the application of IPEN numbers](https://www.bgci.org/resource/ipen-manual-for-application-of-numbers/).

## Environments

`APP_ENV` selects the database:

- `dev` (default): SQLite at `DATABASE_PATH` (default `DATA_DIR/botanical_garden.sqlite3`), for local development.
- `test` / `prod`: PostgreSQL from `DB_HOST`, `DB_PORT` (default 5432), `DB_NAME`, `DB_USER`, `DB_PASSWORD`. `SECRET_KEY` must be set. The app refuses to start when any of them is missing, so a cloud instance never falls back to SQLite silently.

Uploaded title images stay in `DATA_DIR/title-images` in every environment, so cloud instances still need a persistent volume on `DATA_DIR`.

To move data from a SQLite database to PostgreSQL:

```sh
APP_ENV=dev DATABASE_PATH=/path/to/botanical_garden.sqlite3 python manage.py dumpdata garden --indent 2 > garden.json
APP_ENV=test ... python manage.py migrate --noinput
APP_ENV=test ... python manage.py loaddata garden.json
```
