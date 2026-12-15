from django.urls import include, path, re_path
from garden import views


urlpatterns = [
    path("healthz", views.healthz, name="healthz"),
    path("language/<str:language>", views.language, name="language"),
    path("setup", views.setup, name="setup"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("", views.index, name="index"),
    path("collection", views.collection, name="collection"),
    path("collection/new", views.plant_new, name="plant_new"),
    path("collection/delete", views.plant_delete_selected, name="plant_delete_selected"),
    path("collection/export.csv", views.collection_export, name="collection_export"),
    path("collection/<int:plant_id>/edit", views.plant_edit, name="plant_edit"),
    path("seeds", views.seeds, name="seeds"),
    path("seeds/new", views.seed_new, name="seed_new"),
    path("seeds/<int:harvest_id>/edit", views.seed_edit, name="seed_edit"),
    path("seeds/<int:harvest_id>/delete", views.seed_delete, name="seed_delete"),
    path("index-seminum", views.index_seminum, name="index_seminum"),
    path("title-images/<int:image_id>", views.title_image_file, name="title_image_file"),
    path("editions/<int:edition_id>", views.edition_detail, name="edition_detail"),
    path("editions/<int:edition_id>/docx", views.edition_docx, name="edition_docx"),
    path("editions/<int:edition_id>/pdf", views.edition_pdf, name="edition_pdf"),
    path("settings", views.settings_view, name="settings"),
    path("users", views.users, name="users"),
    path("users/<int:user_id>/update", views.user_update, name="user_update"),
    re_path(r"^static/(?P<path>.+)$", views.static_file, name="static"),
]

handler403 = views.error_403
handler404 = views.error_404
