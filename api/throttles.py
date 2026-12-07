from rest_framework.throttling import SimpleRateThrottle


class ShareRateThrottle(SimpleRateThrottle):
    """Limits the public share endpoint per IP address (rate set in settings)."""

    scope = 'share'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}
