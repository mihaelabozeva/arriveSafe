from django.urls import path

from trips.views import (
    CheckInCreateView,
    TripActionView,
    TripCreateView,
    TripDeleteView,
    TripDetailView,
    TripListView,
    TripShareView,
    TripUpdateView,
)

app_name = 'trips'

urlpatterns = [
    path('', TripListView.as_view(), name='list'),
    path('add/', TripCreateView.as_view(), name='create'),
    path('share/<uuid:token>/', TripShareView.as_view(), name='share'),
    path('<int:pk>/', TripDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', TripUpdateView.as_view(), name='update'),
    path('<int:pk>/delete/', TripDeleteView.as_view(), name='delete'),
    path('<int:pk>/action/<str:action>/', TripActionView.as_view(), name='action'),
    path('<int:pk>/checkin/', CheckInCreateView.as_view(), name='checkin'),
]