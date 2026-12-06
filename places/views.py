from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import OwnerFormMixin, OwnerRequiredMixin
from places.forms import LocationForm
from places.models import SafeLocation


class LocationListView(OwnerRequiredMixin, ListView):
    model = SafeLocation
    template_name = 'places/location_list.html'
    context_object_name = 'locations'

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(Q(name__icontains=query) | Q(address__icontains=query))
        category = self.request.GET.get('category', '')
        if category in SafeLocation.Category.values:
            queryset = queryset.filter(category=category)
        sort = self.request.GET.get('sort', 'name')
        if sort in ('name', '-created_at'):
            queryset = queryset.order_by(sort)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '').strip()
        context['category'] = self.request.GET.get('category', '')
        context['sort'] = self.request.GET.get('sort', 'name')
        context['categories'] = SafeLocation.Category.choices
        return context


class LocationDetailView(OwnerRequiredMixin, DetailView):
    model = SafeLocation
    template_name = 'places/location_detail.html'
    context_object_name = 'location'


class LocationCreateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, CreateView):
    model = SafeLocation
    form_class = LocationForm
    template_name = 'places/location_form.html'
    success_message = 'Place added.'

    def get_success_url(self):
        return reverse('places:detail', kwargs={'pk': self.object.pk})


class LocationUpdateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, UpdateView):
    model = SafeLocation
    form_class = LocationForm
    template_name = 'places/location_form.html'
    success_message = 'Place updated.'

    def form_valid(self, form):
        # Any change sends a public place back to review.
        if form.has_changed():
            form.instance.is_verified = False
            form.instance.verified_by = None
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('places:detail', kwargs={'pk': self.object.pk})


class LocationDeleteView(OwnerRequiredMixin, DeleteView):
    model = SafeLocation
    template_name = 'places/location_confirm_delete.html'
    context_object_name = 'location'
    success_url = reverse_lazy('places:list')

    def form_valid(self, form):
        messages.success(self.request, f'Place "{self.object.name}" was deleted.')
        return super().form_valid(form)


class PublicLocationListView(ListView):
    template_name = 'places/public_list.html'
    context_object_name = 'locations'
    paginate_by = 9

    def get_queryset(self):
        return SafeLocation.objects.filter(is_public=True, is_verified=True)


class ModerationQueueView(PermissionRequiredMixin, ListView):
    permission_required = 'places.can_verify_location'
    template_name = 'places/moderation_queue.html'
    context_object_name = 'locations'

    def get_queryset(self):
        return (
            SafeLocation.objects
            .filter(is_public=True, is_verified=False)
            .select_related('owner')
            .order_by('created_at')
        )


class VerifyLocationView(PermissionRequiredMixin, View):
    permission_required = 'places.can_verify_location'

    def post(self, request, pk):
        location = get_object_or_404(SafeLocation, pk=pk, is_public=True)
        location.is_verified = True
        location.verified_by = request.user
        location.save(update_fields=['is_verified', 'verified_by', 'updated_at'])
        messages.success(request, f'"{location.name}" is now verified.')
        return redirect('places:moderation')