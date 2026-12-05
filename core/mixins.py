from django.contrib.auth.mixins import LoginRequiredMixin


class OwnerRequiredMixin(LoginRequiredMixin):
    """Requires login. Only the owner's own objects are visible (others get a 404)."""

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class OwnerFormMixin:
    """For create/update views: passes the user to the form and sets the owner on save."""

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)