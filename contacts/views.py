from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from contacts.forms import ContactForm, ContactUpdateForm
from contacts.models import TrustedContact
from core.mixins import OwnerFormMixin, OwnerRequiredMixin


class ContactListView(OwnerRequiredMixin, ListView):
    model = TrustedContact
    template_name = 'contacts/contact_list.html'
    context_object_name = 'contacts'

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(Q(name__icontains=query) | Q(email__icontains=query))
        sort = self.request.GET.get('sort', 'name')
        if sort in ('name', '-created_at'):
            queryset = queryset.order_by(sort)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '').strip()
        context['sort'] = self.request.GET.get('sort', 'name')
        return context


class ContactDetailView(OwnerRequiredMixin, DetailView):
    model = TrustedContact
    template_name = 'contacts/contact_detail.html'
    context_object_name = 'contact'


class ContactCreateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, CreateView):
    model = TrustedContact
    form_class = ContactForm
    template_name = 'contacts/contact_form.html'
    success_message = 'Contact added.'

    def get_success_url(self):
        return reverse('contacts:detail', kwargs={'pk': self.object.pk})


class ContactUpdateView(OwnerRequiredMixin, OwnerFormMixin, SuccessMessageMixin, UpdateView):
    model = TrustedContact
    form_class = ContactUpdateForm
    template_name = 'contacts/contact_form.html'
    success_message = 'Contact updated.'

    def get_success_url(self):
        return reverse('contacts:detail', kwargs={'pk': self.object.pk})


class ContactDeleteView(OwnerRequiredMixin, DeleteView):
    model = TrustedContact
    template_name = 'contacts/contact_confirm_delete.html'
    context_object_name = 'contact'
    success_url = reverse_lazy('contacts:list')

    def form_valid(self, form):
        messages.success(self.request, f'Contact "{self.object.name}" was deleted.')
        return super().form_valid(form)