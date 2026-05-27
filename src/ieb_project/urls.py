from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.documents import urls as wagtaildocs_urls

urlpatterns = [
    path('admin/',      admin.site.urls),
    path('cms/',        include(wagtailadmin_urls)),    # Wagtail Admin
    path('documents/', include(wagtaildocs_urls)),      # downloads de documentos Wagtail
    path('accounts/', include('allauth.urls')),
    path('ieb/',       include('ieb.urls')),
    path('',           include(wagtail_urls)),           # HomePage Wagtail na raiz
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
