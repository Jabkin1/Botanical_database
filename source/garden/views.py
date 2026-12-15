from __future__ import annotations

import csv
import io
import json
import re
import secrets
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Max, Q
from django.db.models.functions import Lower
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from garden.documents import create_docx, create_pdf
from garden.i18n import translate
from garden.models import (
    CLIMATE_ZONES,
    NATIONAL_COLLECTIONS,
    Edition,
    EditionItem,
    GardenSetting,
    GardenUser,
    Plant,
    SeedHarvest,
    TitleImage,
)
from garden.services import PROFILE_DEFAULTS, get_profile, now, plant_form_data, save_profile, valid_ipen


SORT_COLUMNS = {
    "sequence": "id",
    **{field: field for field in ("ipen", "family", "scientific_name", "synonyms", "origin", "usecase", "climate_zone", "national_collection", "plant_count", "location", "comments")},
}


def tr(request, key: str) -> str:
    return translate(request.session.get("language", "cs"), key)


def flash(request, key: str, level=messages.INFO) -> None:
    messages.add_message(request, level, tr(request, key))


def login_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.garden_user is None:
            return redirect(f"{reverse('login')}?{urlencode({'next': request.get_full_path()})}")
        return view(request, *args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.garden_user.role != "admin":
            return error_403(request)
        return view(request, *args, **kwargs)

    return wrapped


def safe_next(value: str, fallback: str) -> str:
    if not value.startswith("/") or value.startswith("//"):
        return fallback
    return value


def integer(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def index_records_for_year(year: int):
    return (
        SeedHarvest.objects.filter(harvest_year=year, available=True)
        .select_related("plant")
        .annotate(
            ipen=F("plant__ipen"),
            family=F("plant__family"),
            scientific_name=F("plant__scientific_name"),
            synonyms=F("plant__synonyms"),
        )
        .order_by(Lower("plant__family"), Lower("plant__scientific_name"), "plant__ipen", "id")
    )


def index_year(request, default=None):
    default = default or date.today().year
    value = integer(request.GET.get("year"), default)
    return value if 1900 <= value <= 2200 else default


@login_required
def index(request):
    year = date.today().year
    return render(request, "dashboard.html", {
        "counts": {
            "plants": Plant.objects.count(),
            "harvests": SeedHarvest.objects.count(),
            "current_seeds": SeedHarvest.objects.filter(harvest_year=year, available=True).count(),
        },
        "year": year,
    })


def setup(request):
    if GardenUser.objects.exists():
        return redirect("login")
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        confirm = request.POST.get("confirm_password") or ""
        garden_code = (request.POST.get("garden_code") or "").strip().upper()
        errors = []
        if len(username) < 3:
            errors.append("account_error")
        if len(password) < 12:
            errors.append("password_short")
        if password != confirm:
            errors.append("password_mismatch")
        if garden_code and not re.fullmatch(r"[A-Z0-9]{1,10}", garden_code):
            errors.append("invalid_ipen")
        if errors:
            for error in errors:
                flash(request, error, messages.ERROR)
            return render(request, "setup.html", {"username": username, "garden_code": garden_code})
        try:
            with transaction.atomic():
                if GardenUser.objects.exists():
                    return redirect("login")
                user = GardenUser.objects.create(
                    username=username,
                    display_name=username,
                    password_hash=generate_password_hash(password),
                    role="admin",
                    is_active=True,
                    created_at=timezone.now(),
                )
                if garden_code:
                    GardenSetting.objects.update_or_create(key="garden_code", defaults={"value": garden_code})
            language = request.session.get("language", "cs")
            request.session.flush()
            request.session["language"] = language
            request.session["user_id"] = user.id
            flash(request, "account_created", messages.SUCCESS)
            return redirect("index")
        except IntegrityError:
            flash(request, "account_exists", messages.ERROR)
    return render(request, "setup.html", {"username": "", "garden_code": get_profile().get("garden_code", "")})


def login_view(request):
    if not GardenUser.objects.exists():
        return redirect("setup")
    if request.garden_user is not None:
        return redirect("index")
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = GardenUser.objects.filter(username__iexact=username, is_active=True).first()
        if user and check_password_hash(user.password_hash, password):
            language = request.session.get("language", "cs")
            request.session.flush()
            request.session["language"] = language
            request.session["user_id"] = user.id
            return redirect(safe_next(request.POST.get("next", ""), reverse("index")))
        flash(request, "login_failed", messages.ERROR)
    return render(request, "login.html", {"next": request.GET.get("next", "")})


@require_POST
@login_required
def logout_view(request):
    language = request.session.get("language", "cs")
    request.session.flush()
    request.session["language"] = language
    return redirect("login")


def language(request, language: str):
    if language in {"cs", "en"}:
        request.session["language"] = language
    fallback = reverse("index") if request.garden_user else reverse("login")
    return redirect(safe_next(request.GET.get("next", ""), fallback))


@login_required
def collection(request):
    query = (request.GET.get("q") or "").strip()
    family = (request.GET.get("family") or "").strip()
    climate_zone = request.GET.get("climate_zone", "")
    if climate_zone not in CLIMATE_ZONES:
        climate_zone = ""
    national_collection = request.GET.get("national_collection", "")
    if national_collection not in NATIONAL_COLLECTIONS:
        national_collection = ""
    ipen_status = request.GET.get("ipen_status", "")
    generated_mode = request.GET.get("generated") == "1"
    sort = request.GET.get("sort", "sequence")
    if sort not in SORT_COLUMNS:
        sort = "sequence"
    direction = request.GET.get("direction", "asc").lower()
    if direction not in {"asc", "desc"}:
        direction = "asc"

    rows = Plant.objects.all()
    if query:
        rows = rows.filter(
            Q(ipen__icontains=query)
            | Q(family__icontains=query)
            | Q(scientific_name__icontains=query)
            | Q(synonyms__icontains=query)
            | Q(origin__icontains=query)
            | Q(usecase__icontains=query)
            | Q(national_collection__icontains=query)
            | Q(location__icontains=query)
            | Q(comments__icontains=query)
        )
    if family:
        rows = rows.filter(family=family)
    if climate_zone:
        rows = rows.filter(climate_zone=climate_zone)
    if national_collection:
        rows = rows.filter(national_collection=national_collection)
    if ipen_status == "missing":
        rows = rows.filter(Q(ipen__isnull=True) | Q(ipen=""))
    elif ipen_status == "assigned":
        rows = rows.exclude(Q(ipen__isnull=True) | Q(ipen=""))
    if generated_mode:
        generated_ids = [value for value in request.session.get("last_generated_ipen_ids", []) if isinstance(value, int)]
        rows = rows.filter(id__in=generated_ids)
    order_field = SORT_COLUMNS[sort]
    prefix = "-" if direction == "desc" else ""
    if order_field == "plant_count":
        rows = rows.order_by(F("plant_count").desc(nulls_last=True) if direction == "desc" else F("plant_count").asc(nulls_last=True), "id")
    else:
        rows = rows.order_by(f"{prefix}{order_field}", "id")
    paginator = Paginator(rows, 50)
    page = paginator.get_page(request.GET.get("page", 1))
    families = [{"family": value} for value in Plant.objects.values_list("family", flat=True).distinct().order_by(Lower("family"))]
    suggestion_values = set()
    for field in ("ipen", "family", "scientific_name", "synonyms", "origin", "usecase", "location"):
        suggestion_values.update(
            value for value in Plant.objects.exclude(**{f"{field}__isnull": True}).exclude(**{f"{field}": ""}).values_list(field, flat=True)
        )
    suggestions = sorted(suggestion_values)[:2500]
    return render(request, "collection.html", {
        "records": page.object_list,
        "families": families,
        "suggestions": suggestions,
        "query": query,
        "family": family,
        "climate_zone": climate_zone,
        "national_collection": national_collection,
        "ipen_status": ipen_status,
        "sort": sort,
        "direction": direction,
        "generated_mode": generated_mode,
        "page": page.number,
        "pages": paginator.num_pages,
        "total": paginator.count,
        "sort_columns": tuple((field, field) for field in ("ipen", "family", "scientific_name", "synonyms", "origin", "usecase", "climate_zone", "national_collection", "plant_count", "location", "comments")),
    })


@login_required
def plant_new(request):
    if request.method != "POST":
        return render(request, "plant_form.html", {"record": None, "editing": False})
    data, error = plant_form_data(request.POST)
    if error:
        flash(request, error, messages.ERROR)
        return render(request, "plant_form.html", {"record": request.POST, "editing": False})
    timestamp = now()
    try:
        plant = Plant.objects.create(
            ipen=f"PENDING-{secrets.token_hex(8)}",
            family=data["family"], scientific_name=data["scientific_name"], synonyms=data["synonyms"],
            origin=data["origin"], usecase=data["usecase"], climate_zone=data["climate_zone"],
            national_collection=data["national_collection"],
            plant_count=data["plant_count"], location=data["location"], comments=data["comments"],
            created_at=timestamp, updated_at=timestamp,
        )
        plant.ipen = data["ipen"] or f"XX-{data['restriction']}-{get_profile()['garden_code']}-{plant.id:05d}"
        plant.save(update_fields=("ipen",))
    except IntegrityError:
        flash(request, "invalid_ipen", messages.ERROR)
        return render(request, "plant_form.html", {"record": request.POST, "editing": False})
    flash(request, "plant_saved", messages.SUCCESS)
    return redirect("collection")


@login_required
def plant_edit(request, plant_id: int):
    plant = Plant.objects.filter(pk=plant_id).first()
    if not plant:
        raise Http404
    if request.method != "POST":
        return render(request, "plant_form.html", {"record": {field: getattr(plant, field) for field in ("ipen", "family", "scientific_name", "synonyms", "origin", "usecase", "climate_zone", "national_collection", "plant_count", "location", "comments")}, "editing": True})
    data, error = plant_form_data(request.POST, allow_pending=not plant.ipen)
    if error:
        flash(request, error, messages.ERROR)
        return render(request, "plant_form.html", {"record": request.POST, "editing": True})
    ipen = data["ipen"] or plant.ipen
    garden_code = get_profile().get("garden_code")
    if not ipen and garden_code:
        ipen = f"XX-{data.get('restriction', '0')}-{garden_code}-{plant.id:05d}"
    for field in ("family", "scientific_name", "synonyms", "origin", "usecase", "climate_zone", "national_collection", "plant_count", "location", "comments"):
        setattr(plant, field, data[field])
    plant.ipen = ipen
    plant.updated_at = now()
    try:
        plant.save()
    except IntegrityError:
        flash(request, "invalid_ipen", messages.ERROR)
        return render(request, "plant_form.html", {"record": request.POST, "editing": True})
    flash(request, "plant_saved", messages.SUCCESS)
    return redirect("collection")


@login_required
@require_POST
def plant_delete_selected(request):
    ids = [integer for value in request.POST.getlist("plant_ids") if (integer := safe_integer(value)) is not None]
    if not ids:
        flash(request, "no_selection", messages.ERROR)
        return redirect("collection")
    if request.POST.get("action") == "generate_ipen":
        if request.garden_user.role != "admin":
            return error_403(request)
        profile = get_profile()
        restriction = request.POST.get("restriction", "")
        if not profile.get("garden_code"):
            flash(request, "garden_code_missing", messages.ERROR)
            return redirect(f"{reverse('collection')}?ipen_status=missing")
        if restriction not in ("0", "1"):
            flash(request, "invalid_ipen", messages.ERROR)
            return redirect(f"{reverse('collection')}?ipen_status=missing")
        pending = list(Plant.objects.filter(id__in=ids).filter(Q(ipen__isnull=True) | Q(ipen="")).values_list("id", flat=True))
        if not pending:
            flash(request, "ipen_select_missing", messages.ERROR)
            return redirect(f"{reverse('collection')}?ipen_status=missing")
        try:
            with transaction.atomic():
                for plant_id in pending:
                    Plant.objects.filter(pk=plant_id).update(ipen=f"XX-{restriction}-{profile['garden_code']}-{plant_id:05d}", updated_at=now())
        except IntegrityError:
            flash(request, "invalid_ipen", messages.ERROR)
            return redirect(f"{reverse('collection')}?ipen_status=missing")
        request.session["last_generated_ipen_ids"] = pending
        flash(request, "ipen_generated", messages.SUCCESS)
        return redirect(f"{reverse('collection')}?generated=1")
    Plant.objects.filter(id__in=ids).delete()
    flash(request, "plants_deleted", messages.SUCCESS)
    return redirect("collection")


def safe_integer(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@login_required
def collection_export(request):
    records = Plant.objects.all().order_by("id")
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["IPEN", "Family", "Scientific name", "Synonyms", "Origin", "Usecase", "Climate zone", "National collection", "Number of plants", "Location in botanical garden", "Comments"])
    for plant in records:
        writer.writerow([plant.ipen or "", plant.family, plant.scientific_name, plant.synonyms, plant.origin, plant.usecase, plant.climate_zone, "Unassigned" if plant.national_collection == "unassigned" else plant.national_collection, plant.plant_count if plant.plant_count is not None else "", plant.location, plant.comments])
    response = HttpResponse("\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="botanical-collection.csv"'
    return response


@login_required
def seeds(request):
    year = index_year(request)
    rows = SeedHarvest.objects.filter(harvest_year=year).select_related("plant").annotate(
        scientific_name=F("plant__scientific_name"), family=F("plant__family"), ipen=F("plant__ipen")
    ).order_by(Lower("plant__family"), Lower("plant__scientific_name"), "id")
    available = index_records_for_year(year)
    prefill = request.GET.get("prefill") == "1"
    preselect_ids: set[int] = set()
    if prefill:
        previous_plant_ids = set(
            SeedHarvest.objects.filter(harvest_year__in=(year - 1, year - 2)).values_list("plant_id", flat=True)
        )
        preselect_ids = {row.id for row in available if row.plant_id in previous_plant_ids}
    harvest_years = set(SeedHarvest.objects.values_list("harvest_year", flat=True))
    edition_years = set(Edition.objects.values_list("year", flat=True))
    years = sorted(harvest_years | edition_years | {date.today().year}, reverse=True)
    editions = Edition.objects.annotate(item_count=Count("items")).order_by("-year", "-edition_number")
    images = TitleImage.objects.all()
    return render(request, "seeds.html", {
        "rows": rows,
        "year": year,
        "years": [{"harvest_year": value} for value in years],
        "available": available,
        "prefill": prefill,
        "preselect_ids": preselect_ids,
        "editions": editions,
        "images": images,
    })


@login_required
def seed_new(request):
    plants = list(Plant.objects.order_by(Lower("family"), Lower("scientific_name")).values("id", "family", "scientific_name", "ipen"))
    if request.method == "POST":
        return save_seed_harvest(request, None, plants)
    return render(request, "seed_form.html", {"record": None, "plants": plants, "editing": False, "default_year": index_year(request)})


@login_required
def seed_edit(request, harvest_id: int):
    record = SeedHarvest.objects.filter(pk=harvest_id).values().first()
    if not record:
        raise Http404
    plants = list(Plant.objects.order_by(Lower("family"), Lower("scientific_name")).values("id", "family", "scientific_name", "ipen"))
    if request.method == "POST":
        return save_seed_harvest(request, harvest_id, plants)
    return render(request, "seed_form.html", {"record": record, "plants": plants, "editing": True, "default_year": index_year(request)})


def save_seed_harvest(request, harvest_id, plants):
    plant_id = safe_integer(request.POST.get("plant_id"))
    year = safe_integer(request.POST.get("harvest_year"))
    exchange_status = request.POST.get("exchange_status", "sufficient")
    if exchange_status not in ("sufficient", "insufficient"):
        exchange_status = "sufficient"
    target = f"seed_edit" if harvest_id else "seed_new"
    if year is None or not 1900 <= year <= 2200:
        flash(request, "year_required", messages.ERROR)
        return redirect(target, **({"harvest_id": harvest_id} if harvest_id else {}))
    plant = Plant.objects.filter(pk=plant_id).first() if plant_id else None
    if plant is None:
        flash(request, "plant_required", messages.ERROR)
        return redirect(target, **({"harvest_id": harvest_id} if harvest_id else {}))
    values = {
        "plant": plant,
        "harvest_year": year,
        "available": exchange_status == "sufficient",
        "notes": (request.POST.get("notes") or "").strip(),
        "updated_at": now(),
    }
    if harvest_id:
        harvest = SeedHarvest.objects.get(pk=harvest_id)
        for field, value in values.items():
            setattr(harvest, field, value)
        harvest.save()
    else:
        values["created_at"] = values["updated_at"]
        SeedHarvest.objects.create(**values)
    flash(request, "harvest_saved", messages.SUCCESS)
    return redirect(f"{reverse('seeds')}?year={year}")


@require_POST
@login_required
def seed_delete(request, harvest_id: int):
    SeedHarvest.objects.filter(pk=harvest_id).delete()
    flash(request, "harvest_deleted", messages.SUCCESS)
    return redirect("seeds")


def store_title_image(upload):
    from PIL import Image, UnidentifiedImageError

    original_name = secure_filename(upload.name or "") or "title-image"
    try:
        with Image.open(upload) as probe:
            image_format = probe.format
            if image_format not in {"PNG", "JPEG"} or probe.width * probe.height > 40_000_000:
                raise ValueError("unsupported image")
            probe.verify()
        upload.seek(0)
        with Image.open(upload) as image:
            image.thumbnail((2400, 1800), Image.Resampling.LANCZOS)
            extension = ".jpg" if image_format == "JPEG" else ".png"
            filename = f"title-{secrets.token_hex(12)}{extension}"
            directory = settings.DATA_DIR / "title-images"
            directory.mkdir(parents=True, exist_ok=True)
            target = directory / filename
            if image_format == "JPEG":
                image.convert("RGB").save(target, format="JPEG", quality=90, optimize=True)
            else:
                image.convert("RGBA" if "A" in image.getbands() else "RGB").save(target, format="PNG", optimize=True)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
        raise ValueError("invalid image") from error
    image_record = TitleImage.objects.create(filename=filename, original_name=original_name, uploaded_at=now())
    return image_record


@login_required
def index_seminum(request):
    if request.method == "POST":
        year = safe_integer(request.POST.get("year"))
        harvest_ids = list(dict.fromkeys(value for raw in request.POST.getlist("harvest_ids") if (value := safe_integer(raw)) is not None))
        if year is None or not 1900 <= year <= 2200:
            flash(request, "year_required", messages.ERROR)
            return redirect("index_seminum")
        if not harvest_ids:
            flash(request, "no_seed_selection", messages.ERROR)
            return redirect(f"{reverse('index_seminum')}?year={year}")
        selected = list(
            SeedHarvest.objects.filter(id__in=harvest_ids, harvest_year=year, available=True)
            .select_related("plant")
            .annotate(ipen=F("plant__ipen"), family=F("plant__family"), scientific_name=F("plant__scientific_name"), synonyms=F("plant__synonyms"))
            .order_by(Lower("plant__family"), Lower("plant__scientific_name"), "plant__ipen", "id")
        )
        if len(selected) != len(harvest_ids):
            flash(request, "no_seed_selection", messages.ERROR)
            return redirect(f"{reverse('index_seminum')}?year={year}")
        image = None
        upload = request.FILES.get("title_image")
        if upload and upload.name:
            try:
                image = store_title_image(upload)
            except ValueError:
                flash(request, "invalid_image", messages.ERROR)
                return redirect(f"{reverse('index_seminum')}?year={year}")
        else:
            image_id = request.POST.get("title_image_id", "")
            if image_id:
                image_id = safe_integer(image_id)
                image = TitleImage.objects.filter(pk=image_id).first() if image_id else None
                if image is None:
                    flash(request, "invalid_image", messages.ERROR)
                    return redirect(f"{reverse('index_seminum')}?year={year}")
        profile = get_profile()
        if image:
            profile["title_image_filename"] = image.filename
            profile["title_image_original_name"] = image.original_name
        edition_number = (Edition.objects.filter(year=year).aggregate(value=Max("edition_number"))["value"] or 0) + 1
        title = f"INDEX SEMINUM {year}" if edition_number == 1 else f"INDEX SEMINUM {year} ({edition_number})"
        with transaction.atomic():
            edition = Edition.objects.create(
                year=year, edition_number=edition_number, title=title,
                profile_json=json.dumps(profile, ensure_ascii=False), created_by_id=request.garden_user.id, created_at=now(),
            )
            EditionItem.objects.bulk_create([
                EditionItem(edition=edition, source_harvest_id=row.id, sequence_no=number, ipen=row.ipen,
                           family=row.family, scientific_name=row.scientific_name, synonyms=row.synonyms,
                           quantity="", unit="")
                for number, row in enumerate(selected, 1)
            ])
        flash(request, "edition_created", messages.SUCCESS)
        return redirect("edition_detail", edition_id=edition.id)

    return redirect(f"{reverse('seeds')}?{urlencode({'year': index_year(request)})}")


@login_required
def title_image_file(request, image_id: int):
    image = TitleImage.objects.filter(pk=image_id).first()
    if image is None:
        raise Http404
    path = (settings.DATA_DIR / "title-images" / Path(image.filename).name).resolve()
    if not path.is_file() or not path.is_relative_to((settings.DATA_DIR / "title-images").resolve()):
        raise Http404
    return FileResponse(path.open("rb"), content_type="image/png" if path.suffix.lower() == ".png" else "image/jpeg")


@login_required
def edition_detail(request, edition_id: int):
    edition = Edition.objects.filter(pk=edition_id).first()
    if edition is None:
        raise Http404
    rows = edition.items.order_by(Lower("family"), Lower("scientific_name"), "ipen")
    profile = json.loads(edition.profile_json)
    image = TitleImage.objects.filter(filename=profile.get("title_image_filename", "")).first() if profile.get("title_image_filename") else None
    return render(request, "edition_detail.html", {"edition": edition, "rows": rows, "title_image": image})


def edition_data(edition_id: int):
    edition = Edition.objects.filter(pk=edition_id).first()
    if edition is None:
        raise Http404
    items = edition.items.order_by(Lower("family"), Lower("scientific_name"), "ipen")
    profile = json.loads(edition.profile_json)
    image_name = profile.get("title_image_filename")
    if image_name and Path(image_name).name == image_name:
        image_path = settings.DATA_DIR / "title-images" / image_name
        if image_path.is_file():
            profile["_title_image_path"] = str(image_path)
    return edition, items, profile


@login_required
def edition_docx(request, edition_id: int):
    edition, items, profile = edition_data(edition_id)
    output = create_docx(edition, items, profile, request.session.get("language", "cs"))
    return FileResponse(output, as_attachment=True, filename=f"index-seminum-{edition.year}.docx", content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@login_required
def edition_pdf(request, edition_id: int):
    edition, items, profile = edition_data(edition_id)
    output = create_pdf(edition, items, profile, request.session.get("language", "cs"))
    return FileResponse(output, as_attachment=True, filename=f"index-seminum-{edition.year}.pdf", content_type="application/pdf")


@admin_required
def settings_view(request):
    profile = get_profile()
    if request.method == "POST":
        new_profile = {key: (request.POST.get(key) or "").strip() for key in PROFILE_DEFAULTS}
        new_profile["garden_code"] = new_profile["garden_code"].upper()
        if new_profile["garden_code"] and not re.fullmatch(r"[A-Z0-9]{1,10}", new_profile["garden_code"]):
            flash(request, "invalid_ipen", messages.ERROR)
            return render(request, "settings.html", {"profile": new_profile})
        save_profile(new_profile)
        flash(request, "profile_saved", messages.SUCCESS)
        return redirect("settings")
    return render(request, "settings.html", {"profile": profile})


@admin_required
def users(request):
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        display_name = (request.POST.get("display_name") or "").strip() or username
        password = request.POST.get("password") or ""
        confirm = request.POST.get("confirm_password") or ""
        role = request.POST.get("role", "editor")
        if len(username) < 3 or len(password) < 12 or role not in ("admin", "editor"):
            flash(request, "account_error", messages.ERROR)
        elif password != confirm:
            flash(request, "password_mismatch", messages.ERROR)
        else:
            try:
                GardenUser.objects.create(username=username, display_name=display_name, password_hash=generate_password_hash(password), role=role, is_active=True, created_at=now())
                flash(request, "account_created", messages.SUCCESS)
                return redirect("users")
            except IntegrityError:
                flash(request, "account_exists", messages.ERROR)
    return render(request, "users.html", {"users": GardenUser.objects.order_by("created_at", "id")})


@require_POST
@admin_required
def user_update(request, user_id: int):
    user = GardenUser.objects.filter(pk=user_id).first()
    if user is None:
        raise Http404
    role = request.POST.get("role", user.role)
    if role not in ("admin", "editor"):
        return error_400(request)
    display_name = (request.POST.get("display_name") or user.display_name).strip()
    password = request.POST.get("password") or ""
    confirm = request.POST.get("confirm_password") or ""
    active = bool(request.POST.get("is_active"))
    if password and len(password) < 12:
        flash(request, "password_short", messages.ERROR)
        return redirect("users")
    if password and password != confirm:
        flash(request, "password_mismatch", messages.ERROR)
        return redirect("users")
    if user.role == "admin" and user.is_active and (role != "admin" or not active) and GardenUser.objects.filter(role="admin", is_active=True).count() <= 1:
        flash(request, "last_admin", messages.ERROR)
        return redirect("users")
    user.display_name = display_name
    user.role = role
    user.is_active = active
    if password:
        user.password_hash = generate_password_hash(password)
    user.save()
    flash(request, "account_updated", messages.SUCCESS)
    return redirect("users")


def healthz(request):
    Plant.objects.count()
    return JsonResponse({"status": "ok"})


def static_file(request, path: str):
    root = (settings.BASE_DIR / "static").resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise Http404
    return FileResponse(target.open("rb"))


def error_403(request, exception=None):
    return render(request, "error.html", {"message": tr(request, "generic_error")}, status=403)


def error_400(request, exception=None):
    return render(request, "error.html", {"message": tr(request, "generic_error")}, status=400)


def error_404(request, exception=None):
    return render(request, "error.html", {"message": tr(request, "page_not_found")}, status=404)
