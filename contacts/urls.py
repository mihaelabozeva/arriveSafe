from django.urls import path

from contacts.views import (
    ContactCreateView,
    ContactDeleteView,
    ContactDetailView,
    ContactListView,
    ContactUpdateView,
)

app_name = 'contacts'

urlpatterns = [
    path('', ContactListView.as_view(), name='list'),
    path('add/', ContactCreateView.as_view(), name='create'),
    path('<int:pk>/', ContactDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', ContactUpdateView.as_view(), name='update'),
    path('<int:pk>/delete/', ContactDeleteView.as_view(), name='delete'),
]