from django.shortcuts import render

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Crop, CropType, CropActivity
from .serializers import CropSerializer, CropTypeSerializer, CropActivitySerializer

class CropTypeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CropType.objects.all()
    serializer_class = CropTypeSerializer
    permission_classes = [IsAuthenticated]

class CropViewSet(viewsets.ModelViewSet):
    serializer_class = CropSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Crop.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def add_activity(self, request, pk=None):
        crop = self.get_object()
        serializer = CropActivitySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(crop=crop, user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        crops = self.get_queryset()
        stats = {
            'total_crops': crops.count(),
            'active_crops': crops.exclude(status='harvested').count(),
            'overdue_harvests': sum(1 for crop in crops if crop.is_overdue_harvest()),
            'recent_activities': CropActivity.objects.filter(
                crop__user=request.user
            ).order_by('-date_performed')[:5].count()
        }
        return Response(stats)