from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import PublicLocationListAPIView, TripShareAPIView, TripViewSet

app_name = 'api'

router = DefaultRouter()
router.register('trips', TripViewSet, basename='trip')

urlpatterns = [
    path('share/<uuid:token>/', TripShareAPIView.as_view(), name='share'),
    path('locations/', PublicLocationListAPIView.as_view(), name='locations'),
    path('', include(router.urls)),
]