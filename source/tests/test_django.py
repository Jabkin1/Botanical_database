import io
import re
import zipfile
from datetime import date
from pathlib import Path

from django.test import Client, TestCase
from PIL import Image
from pypdf import PdfReader

from garden.models import Edition, EditionItem, GardenUser, Plant, SeedHarvest, TitleImage
from import_example_data import import_indexes, import_workbooks, read_historical_indexes, read_workbook_records


def csrf_from(response):
    match = re.search(rb'name="csrfmiddlewaretoken" value="([^"]+)"', response.content)
    if not match:
        raise AssertionError("CSRF token was not rendered")
    return match.group(1).decode()


def response_body(response):
    return b"".join(response.streaming_content) if response.streaming else response.content


class GardenDjangoTest(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        setup = self.client.get("/setup")
        self.assertEqual(setup.status_code, 200)
        self.assertIn(b'<html lang="cs">', setup.content)
        self.assertIn("Vytvořit prvního správce".encode(), setup.content)
        self.client.post("/setup", data={
            "csrfmiddlewaretoken": csrf_from(setup),
            "username": "garden-admin",
            "password": "a long test password",
            "confirm_password": "a long test password",
            "garden_code": "BGZ",
        })

    def create_plant(self, **overrides):
        values = {
            "ipen": "",
            "family": "Acanthaceae",
            "scientific_name": "Acanthus testii",
            "climate_zone": "Unknown",
            "plant_count": "1",
            "location": "Glasshouse",
        }
        values.update(overrides)
        page = self.client.get("/collection/new")
        response = self.client.post("/collection/new", data={"csrfmiddlewaretoken": csrf_from(page), **values})
        self.assertEqual(response.status_code, 302)
        return Plant.objects.get(scientific_name=values["scientific_name"])

    def test_czech_default_authentication_and_roles(self):
        self.assertEqual(self.client.get("/collection").status_code, 200)
        self.assertEqual(GardenUser.objects.get().role, "admin")
        accounts = self.client.get("/users")
        response = self.client.post("/users", data={
            "csrfmiddlewaretoken": csrf_from(accounts),
            "username": "garden-editor",
            "display_name": "Garden editor",
            "password": "another test password",
            "confirm_password": "another test password",
            "role": "editor",
        })
        self.assertEqual(response.status_code, 302)
        logout_page = self.client.get("/")
        self.client.post("/logout", data={"csrfmiddlewaretoken": csrf_from(logout_page)})
        login_page = self.client.get("/login")
        self.assertIn(b'<html lang="cs">', login_page.content)
        response = self.client.post("/login", data={
            "csrfmiddlewaretoken": csrf_from(login_page),
            "username": "garden-editor",
            "password": "another test password",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/collection").status_code, 200)
        self.assertEqual(self.client.get("/settings").status_code, 403)
        self.client.get("/language/en?next=/collection")
        self.assertIn(b'<html lang="en">', self.client.get("/collection").content)

    def test_login_redirects_to_first_admin_setup_when_account_table_is_empty(self):
        GardenUser.objects.all().delete()
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/setup", response.url)

    def test_generated_ipen_review_and_numeric_sorting(self):
        low = self.create_plant(scientific_name="Acanthus lowerii", plant_count="2", climate_zone="Tropical")
        high = self.create_plant(scientific_name="Acanthus higherii", plant_count="12", climate_zone="Subtropical")
        Plant.objects.filter(pk__in=(low.id, high.id)).update(ipen=None)
        ascending = self.client.get("/collection?sort=plant_count&direction=asc")
        descending = self.client.get("/collection?sort=plant_count&direction=desc")
        self.assertLess(ascending.content.index(b'class="latin-name">Acanthus lowerii'), ascending.content.index(b'class="latin-name">Acanthus higherii'))
        self.assertLess(descending.content.index(b'class="latin-name">Acanthus higherii'), descending.content.index(b'class="latin-name">Acanthus lowerii'))
        self.assertIn(b'value="Tropical"', self.client.get("/collection?climate_zone=Tropical").content)

        page = self.client.get("/collection?ipen_status=missing")
        result = self.client.post("/collection/delete", data={
            "csrfmiddlewaretoken": csrf_from(page),
            "action": "generate_ipen",
            "restriction": "1",
            "plant_ids": [str(low.id), str(high.id)],
        })
        self.assertIn("generated=1", result.url)
        reviewed = self.client.get(result.url)
        self.assertEqual(reviewed.status_code, 200)
        self.assertIn(b"XX-1-BGZ-", reviewed.content)
        self.assertEqual(reviewed.content.count(b'name="plant_ids"'), 2)
        self.assertNotIn(b"Acanthus pendingii", reviewed.content)

    def test_harvest_autocomplete_ipenless_index_and_image_exports(self):
        plant = Plant.objects.create(
            ipen=None,
            family="Acanthaceae",
            scientific_name="Acanthus pendingii",
            climate_zone="Tropical",
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
            updated_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        harvest = SeedHarvest.objects.create(
            plant=plant,
            harvest_year=date.today().year,
            available=True,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
            updated_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        search_page = self.client.get("/seeds/new")
        self.assertIn(b'list="plant-options"', search_page.content)
        self.assertIn(b"Acanthus pendingii", search_page.content)
        seeds_page = self.client.get(f"/seeds?year={date.today().year}")
        self.assertIn(b"Acanthus pendingii", seeds_page.content)
        index_page = self.client.get(f"/seeds?year={date.today().year}&prefill=1")
        self.assertIn(b'Acanthus pendingii', index_page.content)
        self.assertIn(b'name="harvest_ids"', index_page.content)
        image_bytes = io.BytesIO()
        Image.new("RGB", (80, 50), (53, 103, 70)).save(image_bytes, format="PNG")
        image_bytes.seek(0)
        response = self.client.post("/index-seminum", data={
            "csrfmiddlewaretoken": csrf_from(index_page),
            "year": str(date.today().year),
            "harvest_ids": str(harvest.id),
            "title_image": (image_bytes, "garden-illustration.png"),
        })
        self.assertEqual(response.status_code, 302)
        edition = Edition.objects.get(year=date.today().year)
        item = EditionItem.objects.get(edition=edition)
        self.assertIsNone(item.ipen)
        self.assertIn("title_image_filename", edition.profile_json)
        docx_response = self.client.get(f"/editions/{edition.id}/docx")
        docx_bytes = response_body(docx_response)
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as archive:
            self.assertTrue(any(name.startswith("word/media/") for name in archive.namelist()))
        pdf_response = self.client.get(f"/editions/{edition.id}/pdf")
        pdf_bytes = response_body(pdf_response)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        czech_pdf = PdfReader(io.BytesIO(pdf_bytes))
        self.assertIn("Představujeme nabídku semen", czech_pdf.pages[0].extract_text())

        image = TitleImage.objects.get()
        gallery_page = self.client.get(f"/seeds?year={date.today().year}")
        self.assertIn(image.original_name.encode(), gallery_page.content)
        saved_image_edition = self.client.post("/index-seminum", data={
            "csrfmiddlewaretoken": csrf_from(gallery_page),
            "year": str(date.today().year),
            "harvest_ids": str(harvest.id),
            "title_image_id": str(image.id),
        })
        self.assertEqual(saved_image_edition.status_code, 302)
        self.assertTrue(response_body(self.client.get(saved_image_edition.url + "/docx")).startswith(b"PK"))
        listing = self.client.get(f"/seeds?year={date.today().year}").content
        self.assertIn(b"INDEX SEMINUM", listing)
        self.assertNotIn(f'href="/editions/{edition.id}"'.encode(), listing)
        self.assertEqual(self.client.get(f"/editions/{edition.id}").status_code, 200)

    def test_search_suggestions_exchange_status_and_national_collection(self):
        listed = self.create_plant(scientific_name="Acanthus listedii", national_collection="NTSR")
        other = self.create_plant(scientific_name="Acanthus otherii", national_collection="NSC")
        collection_page = self.client.get("/collection")
        self.assertIn(b'id="search-options"', collection_page.content)
        self.assertIn(b'Acanthus listedii', collection_page.content)
        self.assertIn(b'placeholder="Hledat"', collection_page.content)
        filtered = self.client.get("/collection?national_collection=NTSR")
        self.assertIn(b'class="latin-name">Acanthus listedii', filtered.content)
        self.assertNotIn(b'class="latin-name">Acanthus otherii', filtered.content)
        self.assertIn(b"NTSR", self.client.get("/collection/export.csv").content)
        self.assertIn(b"National collection", self.client.get("/collection/export.csv").content)

        form = self.client.get("/seeds/new")
        year = date.today().year
        created = self.client.post("/seeds/new", data={
            "csrfmiddlewaretoken": csrf_from(form),
            "plant_id": str(listed.id),
            "harvest_year": str(year),
            "exchange_status": "sufficient",
        })
        self.assertEqual(created.status_code, 302)
        harvest = SeedHarvest.objects.get(plant=listed, harvest_year=year)
        self.assertTrue(harvest.available)
        updated = self.client.post(f"/seeds/{harvest.id}/edit", data={
            "csrfmiddlewaretoken": csrf_from(self.client.get(f"/seeds/{harvest.id}/edit")),
            "plant_id": str(listed.id),
            "harvest_year": str(year),
            "exchange_status": "insufficient",
        })
        self.assertEqual(updated.status_code, 302)
        harvest.refresh_from_db()
        self.assertFalse(harvest.available)
        seeds_page = self.client.get(f"/seeds?year={year}").content
        self.assertIn("Nedostatečná pro výměnu".encode(), seeds_page)
        self.assertNotIn("Dostatečná pro výměnu".encode(), seeds_page)

        previous_year_harvest = SeedHarvest.objects.create(
            plant=listed, harvest_year=year - 1, available=True,
            created_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
            updated_at=__import__("django.utils.timezone", fromlist=["now"]).now(),
        )
        harvest.available = True
        harvest.save()
        prefilled = self.client.get(f"/seeds?year={year}&prefill=1").content
        self.assertIn(f'value="{harvest.id}" checked'.encode(), prefilled)
        plain = self.client.get(f"/seeds?year={year}").content
        self.assertIn("Dostatečná pro výměnu".encode(), plain)
        self.assertIn(f'value="{harvest.id}"'.encode(), plain)
        self.assertNotIn(f'value="{harvest.id}" checked'.encode(), plain)
        self.assertIn(f'value="{year - 1}"'.encode(), prefilled)
        self.assertEqual(other.national_collection, "NSC")

    def test_example_import_and_historical_lists(self):
        source_dir = Path(__file__).resolve().parents[1]
        sources = read_workbook_records(source_dir)
        indexes = read_historical_indexes(source_dir)
        self.assertEqual(import_workbooks(source_dir, sources), 970)
        self.assertEqual(import_indexes(source_dir, indexes), 1318)
        self.assertEqual(Plant.objects.count(), 970)
        self.assertEqual(Plant.objects.filter(ipen__isnull=True).count(), 970)
        self.assertTrue({"Tropical", "Subtropical", "Temperate", "Unknown"}.issubset(set(Plant.objects.values_list("climate_zone", flat=True).distinct())))
        self.assertEqual(EditionItem.objects.count(), 1318)
