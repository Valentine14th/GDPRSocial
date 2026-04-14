"""Twitter URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/1.9/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  url(r'^$', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  url(r'^$', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.conf.urls import url, include
    2. Add a URL to urlpatterns:  url(r'^blog/', include('blog.urls'))
"""
from django.urls import path, include # type: ignore
from django.contrib import admin # type: ignore
from django.conf import settings # type: ignore
from django.conf.urls.static import static # type: ignore

from instrlib.django.url import InstrumentURL
from twitt.enforcer import logger

urlpatterns = [ 
    path('admin/', admin.site.urls),
    path('', include('twitt.urls')),
]

to_instrument = {
    "twitt.views.SetCookieConsentView",
    "twitt.views.DeleteAllView",
    # GDPR user views
    "twitt.views.ConsentManagementView",
    "twitt.views.SpecialConsentView",
    "twitt.views.RequestAccessView",
    "twitt.views.RequestRectificationView",
    "twitt.views.ContestAccuracyView",
    "twitt.views.RequestObjectionView",
    "twitt.views.RequestErasureView",
    "twitt.views.RequestPortabilityView",
    "twitt.views.RequestRestrictionView",
    "twitt.views.RequestRecipientInfoView",
    "twitt.views.RequestFurtherCopyView",
    # Data collection views
    "twitt.views.SignUpView",
    "twitt.views.PostTwitView",
    "twitt.views.FollowUserView",
    # Admin views
    "twitt.views.AdminClaimView",
    "twitt.views.AdminLiftRestrictionView",
    "twitt.views.AdminSendDataView",
}

urlpatterns = InstrumentURL(logger, to_instrument, events = {'input'})(urlpatterns)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
