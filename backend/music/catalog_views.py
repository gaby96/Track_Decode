from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Genre
from .serializers import HostGenreSerializer


class GenreCatalogListCreateView(generics.ListCreateAPIView):
    serializer_class = HostGenreSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Genre.objects.filter(
            owner=self.request.user,
            is_enabled=True,
        ).order_by("name")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
