from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from api.permissions import IsOwner
from api.serializers import LocationSerializer, ShareSerializer, TripSerializer
from api.throttles import ShareRateThrottle
from places.models import SafeLocation
from trips.exceptions import InvalidTripStateError
from trips.models import Trip


class TripViewSet(viewsets.ModelViewSet):
    #list, create, retrieve, update and delete my trips, plus start / arrive / cancel

    serializer_class = TripSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        return Trip.objects.filter(owner=self.request.user).prefetch_related('contacts')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.status != Trip.Status.PLANNED:
            raise ValidationError('Only planned trips can be edited.')
        serializer.save()

    def _change_state(self, method_name):
        trip = self.get_object()
        try:
            getattr(trip, method_name)()
        except InvalidTripStateError as error:
            return Response({'detail': str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(trip).data)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        return self._change_state('start')

    @action(detail=True, methods=['post'])
    def arrive(self, request, pk=None):
        return self._change_state('mark_arrived')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._change_state('cancel')


class TripShareAPIView(RetrieveAPIView):
    #public: anyone with the secret token can read the trip's status

    serializer_class = ShareSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ShareRateThrottle]
    lookup_field = 'share_token'
    lookup_url_kwarg = 'token'
    queryset = Trip.objects.select_related('destination', 'owner__profile')


class PublicLocationListAPIView(ListAPIView):
    #public: verified public safe places

    serializer_class = LocationSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    queryset = SafeLocation.objects.filter(is_public=True, is_verified=True)