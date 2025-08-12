from django.contrib.admin import AdminSite
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.urls import path, include
from . import admin_urls


class CustomAdminSite(AdminSite):
    site_header = _('TECH2DESIGN Store Admin')
    site_title = _('TECH2DESIGN Store Admin')
    index_title = _('Dashboard')
    site_url = None
    index_template = 'admin/dashboard.html'
    login_template = 'admin/login.html'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('', include((admin_urls.urlpatterns, 'backend'), namespace='dashboard')),
        ]
        return custom + urls

custom_admin_site = CustomAdminSite(name='admin')

# Register core auth models so Settings and user management are available
custom_admin_site.register(User, UserAdmin)
custom_admin_site.register(Group, GroupAdmin)


