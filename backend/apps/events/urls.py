from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .authentication import EmailObtainAuthToken
from .views import CategoryViewSet, EventViewSet, RegisterView

router = DefaultRouter()
router.register("events", EventViewSet, basename="event")
router.register("categories", CategoryViewSet, basename="category")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/token/", EmailObtainAuthToken.as_view(), name="token"),
    path("", include(router.urls)),
]
