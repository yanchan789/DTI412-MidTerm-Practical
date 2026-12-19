from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Count, F, Prefetch, Q


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("A superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("A superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    def with_details(self):
        attendee_users = User.objects.only("id", "email", "first_name", "last_name")
        return (
            self.select_related("category", "organizer")
            .prefetch_related(Prefetch("attendees", queryset=attendee_users))
            .annotate(registered_attendees=Count("attendees", distinct=True))
            .order_by("starts_at", "id")
        )

    def active_with_details(self):
        return self.filter(is_active=True).with_details()

    def under_fifty_or_web_dev(self):
        return self.filter(Q(price__lt=50) | Q(category__slug="web-dev"))

    def over_capacity(self):
        return self.annotate(
            registered_attendees=Count("attendees", distinct=True)
        ).filter(registered_attendees__gt=F("max_capacity"))


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="events"
    )
    organizer = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="organized_events"
    )
    starts_at = models.DateTimeField()
    location = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    max_capacity = models.PositiveIntegerField()
    attendees = models.ManyToManyField(
        User, related_name="registered_events", blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0), name="event_price_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(max_capacity__gt=0), name="event_capacity_positive"
            ),
        ]

    def __str__(self):
        return self.title
