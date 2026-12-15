from django.utils.deprecation import MiddlewareMixin

from garden.models import GardenUser


class GardenIdentityMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request.args = request.GET
        request.full_path = request.get_full_path()
        user_id = request.session.get("user_id")
        request.garden_user = GardenUser.objects.filter(pk=user_id, is_active=True).first() if user_id else None
        if user_id and request.garden_user is None:
            request.session.pop("user_id", None)

    def process_view(self, request, view_func, view_args, view_kwargs):
        request.endpoint = request.resolver_match.url_name if request.resolver_match else None
