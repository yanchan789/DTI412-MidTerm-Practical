from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Category, Event
from .permissions import IsOrganizerOrReadOnly
from .serializers import CategorySerializer, EventSerializer, UserRegistrationSerializer


def dashboard_page(request):
    events = Event.objects.active_with_details()[:12]
    return render(request, "events/dashboard.html", {
        "events": events,
        "category_count": Category.objects.count(),
    })


@require_http_methods(["GET", "POST"])
def login_page(request):
    if request.method == "POST":
        email = request.POST.get("email", "").lower()
        password = request.POST.get("password", "")
        user = authenticate(request=request, email=email, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid email or password.")
    return render(request, "events/login.html")


@require_http_methods(["POST"])
def logout_page(request):
    logout(request)
    return redirect("dashboard")


class RegisterView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


@require_http_methods(["GET", "POST"])
def register_page(request):
    if request.method == "POST":
        serializer = UserRegistrationSerializer(data=request.POST)
        if serializer.is_valid():
            serializer.save()
            messages.success(request, "Your account has been created.")
            return redirect("public-register")
        context = {"errors": serializer.errors, "form_data": request.POST}
    else:
        context = {}

    return render(request, "events/register.html", context)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class EventViewSet(viewsets.ModelViewSet):
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description", "category__name", "location"]
    ordering_fields = ["starts_at", "price", "created_at"]

    def get_queryset(self):
        queryset = Event.objects.active_with_details()
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category__slug=category)
        minimum_price = self.request.query_params.get("price_min")
        if minimum_price is not None:
            queryset = queryset.filter(price__gte=minimum_price)
        maximum_price = self.request.query_params.get("price_max")
        if maximum_price is not None:
            queryset = queryset.filter(price__lte=maximum_price)
        if self.request.query_params.get("deal", "").lower() == "true":
            queryset = queryset.under_fifty_or_web_dev()
        return queryset

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    @action(
        detail=True,
        methods=["post", "delete"],
        permission_classes=[IsAuthenticatedOrReadOnly],
    )
    def registration(self, request, pk=None):
        event = self.get_object()
        if request.method == "POST":
            if event.attendees.filter(pk=request.user.pk).exists():
                return Response(
                    {"detail": "You are already registered."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if event.attendees.count() >= event.max_capacity:
                return Response(
                    {"detail": "This event is at capacity."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            event.attendees.add(request.user)
            return Response(status=status.HTTP_201_CREATED)
        event.attendees.remove(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
