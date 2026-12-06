from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import OwnerFormMixin, OwnerRequiredMixin
from trips.exceptions import InvalidTripStateError
from trips.forms import CheckInForm, TripForm
from trips.models import Trip

ACTIONS = {
    'start': 'start',
    'arrive': 'mark_arrived',
    'cancel': 'cancel',
    'resolve': 'resolve',
}

ACTION_MESSAGES = {
    'start': 'Trip started. Your contacts will be alerted if you do not arrive in time.',
    'arrive': 'Glad you arrived safely!',
    'cancel': 'Trip cancelled.',
    'resolve': 'Trip marked as resolved.',
}


class TripListView(OwnerRequiredMixin, ListView):
    model = Trip
    template_name = 'trips/trip_list.html'
    context_object_name = 'trips'

    def get_queryset(self):
        queryset = super().get_queryset().select_related('destination')
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(title__icontains=query)
        status = self.request.GET.get('status', '')
        if status in Trip.Status.values:
            queryset = queryset.filter(status=status)
        sort = self.request.GET.get('sort', '-expected_arrival')
        if sort in ('expected_arrival', '-expected_arrival', 'title'):
            queryset = queryset.order_by(sort)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '').strip()
        context['status'] = self.request.GET.get('status', '')
        context['sort'] = self.request.GET.get('sort', '-expected_arrival')
        context['statuses'] = Trip.Status.choices
        return context


class TripDetailView(OwnerRequiredMixin, DetailView):
    model = Trip
    template_name = 'trips/trip_detail.html'
    context_object_name = 'trip'

    def get_queryset(self):
        return super().get_queryset().select_related('destination').prefetch_related('contacts')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['checkins'] = self.object.checkins.all()[:10]
        context['checkin_form'] = CheckInForm()
        context['share_url'] = self.request.build_absolute_uri(
            reverse('trips:share', kwargs={'token': self.object.share_token})
        )
        return context


class TripCreateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, CreateView):
    model = Trip
    form_class = TripForm
    template_name = 'trips/trip_form.html'
    success_message = 'Trip created.'

    def get_success_url(self):
        return reverse('trips:detail', kwargs={'pk': self.object.pk})


class TripUpdateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, UpdateView):
    model = Trip
    form_class = TripForm
    template_name = 'trips/trip_form.html'
    success_message = 'Trip updated.'

    def get_queryset(self):
        # Only planned trips can be edited; any other trip gives a 404.
        return super().get_queryset().filter(status=Trip.Status.PLANNED)

    def get_success_url(self):
        return reverse('trips:detail', kwargs={'pk': self.object.pk})


class TripDeleteView(OwnerRequiredMixin, DeleteView):
    model = Trip
    template_name = 'trips/trip_confirm_delete.html'
    context_object_name = 'trip'
    success_url = reverse_lazy('trips:list')

    def form_valid(self, form):
        messages.success(self.request, f'Trip "{self.object.title}" was deleted.')
        return super().form_valid(form)


class TripActionView(LoginRequiredMixin, View):
    #POST only: start / arrive / cancel / resolve a trip.

    def post(self, request, pk, action):
        if action not in ACTIONS:
            raise Http404
        trip = get_object_or_404(Trip, pk=pk, owner=request.user)
        try:
            getattr(trip, ACTIONS[action])()
        except InvalidTripStateError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, ACTION_MESSAGES[action])
        return redirect('trips:detail', pk=trip.pk)


class CheckInCreateView(LoginRequiredMixin, View):
    #POST only: add a check-in note to one of my trips.

    def post(self, request, pk):
        trip = get_object_or_404(Trip, pk=pk, owner=request.user)
        if not trip.can_check_in:
            messages.error(request, 'You can only check in on a trip that has started.')
            return redirect('trips:detail', pk=trip.pk)
        form = CheckInForm(request.POST)
        if form.is_valid():
            checkin = form.save(commit=False)
            checkin.trip = trip
            checkin.save()
            messages.success(request, 'Check-in saved.')
        else:
            messages.error(request, 'Your note is too long (200 characters maximum).')
        return redirect('trips:detail', pk=trip.pk)


class TripShareView(DetailView):
    #Public page for contacts: found by the secret token, no login needed.

    model = Trip
    slug_field = 'share_token'
    slug_url_kwarg = 'token'
    template_name = 'trips/trip_share.html'
    context_object_name = 'trip'

    def get_queryset(self):
        return Trip.objects.select_related('destination', 'owner__profile')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_checkin'] = self.object.checkins.first()
        return context