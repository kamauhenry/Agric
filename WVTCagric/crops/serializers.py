from rest_framework import serializers
from .models import Crop, CropType, CropActivity

class CropTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CropType
        fields = '__all__'

class CropActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = CropActivity
        fields = '__all__'
        read_only_fields = ('user',)

class CropSerializer(serializers.ModelSerializer):
    activities = CropActivitySerializer(many=True, read_only=True)
    crop_type_name = serializers.CharField(source='crop_type.name', read_only=True)
    days_since_planting = serializers.ReadOnlyField()
    is_overdue_harvest = serializers.ReadOnlyField()

    class Meta:
        model = Crop
        fields = '__all__'
        read_only_fields = ('user',)

class CropCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crop
        fields = '__all__'
        read_only_fields = ('user',)