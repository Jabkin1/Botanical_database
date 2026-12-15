from django.db import models
from django.db.models.functions import Lower


CLIMATE_ZONES = (
    "Tropical",
    "Subtropical",
    "Temperate",
    "Mediterranean",
    "Alpine",
    "Aquatic",
    "Desert",
    "Other",
    "Unknown",
)

NATIONAL_COLLECTIONS = ("NTSR", "NSSR", "NSC", "unassigned")


class GardenUser(models.Model):
    username = models.CharField(max_length=150, unique=True)
    display_name = models.CharField(max_length=200)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=16, choices=(("admin", "Administrator"), ("editor", "Editor")))
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "users"
        # Case-insensitive uniqueness; portable between SQLite and PostgreSQL.
        constraints = [models.UniqueConstraint(Lower("username"), name="users_username_lower_uniq")]

    def __getitem__(self, key):
        return getattr(self, key)

    def __str__(self):
        return self.display_name


class GardenSetting(models.Model):
    key = models.CharField(max_length=100, primary_key=True)
    value = models.TextField()

    class Meta:
        db_table = "settings"


class Plant(models.Model):
    ipen = models.CharField(max_length=255, null=True, blank=True, unique=True)
    family = models.CharField(max_length=200)
    scientific_name = models.CharField(max_length=500)
    synonyms = models.TextField(blank=True, default="")
    origin = models.TextField(blank=True, default="")
    usecase = models.TextField(blank=True, default="")
    climate_zone = models.CharField(max_length=40, choices=tuple((value, value) for value in CLIMATE_ZONES), default="Unknown")
    national_collection = models.CharField(max_length=20, choices=tuple((value, value) for value in NATIONAL_COLLECTIONS), default="unassigned")
    plant_count = models.PositiveIntegerField(null=True, blank=True)
    location = models.TextField(blank=True, default="")
    comments = models.TextField(blank=True, default="")
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        db_table = "plants"
        ordering = ("id",)
        indexes = [models.Index(fields=("family", "scientific_name"), name="plants_family_name_idx")]

    def __str__(self):
        return self.scientific_name


class SeedHarvest(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="harvests")
    harvest_year = models.PositiveSmallIntegerField()
    available = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        db_table = "seed_harvests"
        indexes = [models.Index(fields=("harvest_year", "available"), name="seed_harvest_year_idx")]


class Edition(models.Model):
    year = models.PositiveSmallIntegerField()
    edition_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=200)
    profile_json = models.TextField()
    created_by_id = models.IntegerField(null=True, blank=True, db_column="created_by")
    created_at = models.DateTimeField()

    class Meta:
        db_table = "editions"
        constraints = [models.UniqueConstraint(fields=("year", "edition_number"), name="editions_year_number_uniq")]
        ordering = ("-year", "-edition_number")


class EditionItem(models.Model):
    edition = models.ForeignKey(Edition, on_delete=models.CASCADE, related_name="items")
    source_harvest_id = models.IntegerField(null=True, blank=True)
    sequence_no = models.PositiveIntegerField()
    ipen = models.CharField(max_length=255, null=True, blank=True)
    family = models.CharField(max_length=200)
    scientific_name = models.CharField(max_length=500)
    synonyms = models.TextField(blank=True, default="")
    quantity = models.CharField(max_length=200, blank=True, default="")
    unit = models.CharField(max_length=80, blank=True, default="")

    class Meta:
        db_table = "edition_items"
        indexes = [models.Index(fields=("edition", "family", "scientific_name"), name="edition_items_order_idx")]


class ImportBatch(models.Model):
    source_key = models.CharField(max_length=200, primary_key=True)
    sha256 = models.CharField(max_length=64)
    row_count = models.PositiveIntegerField()
    imported_at = models.DateTimeField()

    class Meta:
        db_table = "import_batches"


class TitleImage(models.Model):
    filename = models.CharField(max_length=255, unique=True)
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField()

    class Meta:
        db_table = "title_images"
        ordering = ("-uploaded_at", "-id")
