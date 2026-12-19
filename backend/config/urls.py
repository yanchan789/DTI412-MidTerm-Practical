"""
URL configuration for EventHub_User_management_system project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

from apps.events.views import dashboard_page, login_page, logout_page, register_page

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard_page, name='dashboard'),
    path('auth/login/', login_page, name='public-login'),
    path('auth/logout/', logout_page, name='public-logout'),
    path('auth/register/', register_page, name='public-register'),
    path('api/', include('apps.events.urls')),
]
