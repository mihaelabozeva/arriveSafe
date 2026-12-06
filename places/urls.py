from django.urls import path

from places.views import (
    LocationCreateView,
    LocationDeleteView,
    LocationDetailView,
    LocationListView,
    LocationUpdateView,
    ModerationQueueView,
    PublicLocationListView,
    VerifyLocationView,
)

app_name = 'places'

urlpatterns = [
    path('', LocationListView.as_view(), name='list'),
    path('add/', LocationCreateView.as_view(), name='create'),
    path('public/', PublicLocationListView.as_view(), name='public'),
    path('moderation/', ModerationQueueView.as_view(), name='moderation'),
    path('moderation/<int:pk>/verify/', VerifyLocationView.as_view(), name='verify'),
    path('<int:pk>/', LocationDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', LocationUpdateView.as_view(), name='update'),
    path('<int:pk>/delete/', LocationDeleteView.as_view(), name='delete'),
]