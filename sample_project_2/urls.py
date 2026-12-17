from django.conf.urls import url
from django.http import JsonResponse

from links import check_link
from tokens import read_token


def status(request):
    user = read_token(request.headers.get("Authorization", ""))
    return JsonResponse({"user": user, "ok": check_link(request.GET["link"])})


urlpatterns = [url(r"^status/$", status)]
