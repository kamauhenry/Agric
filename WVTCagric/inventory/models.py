from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from decimal import Decimal

class InventoryCategory(models.Model):
    TYPE_CHOICES = [
        ('seeds', 'Seeds'),
        ('fertilizers', 'Fertilizers'),
        ('pesticides', 'Pesticides'),
        ('feeds', 'Animal Feeds'),
        ('medicines', 'Medicines'),
        ('tools', 'Tools & Equipment'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"

    class Meta:
        verbose_name_plural = "Inventory Categories"
        ordering = ['type', 'name']

class InventoryItem(models.Model):
    UNIT_CHOICES = [
        ('kg', 'Kilograms'),
        ('g', 'Grams'),
        ('l', 'Liters'),
        ('ml', 'Milliliters'),
        ('pcs', 'Pieces'),
        ('bags', 'Bags'),
        ('bottles', 'Bottles'),
        ('packets', 'Packets'),
        ('boxes', 'Boxes'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(InventoryCategory, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    current_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    minimum_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    maximum_stock = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=200, blank=True)
    supplier_contact = models.CharField(max_length=100, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    barcode = models.CharField(max_length=50, blank=True, unique=True)
    image = models.ImageField(upload_to='inventory/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.current_stock} {self.get_unit_display()})"

    def get_absolute_url(self):
        return reverse('inventory:detail', kwargs={'pk': self.pk})

    def is_low_stock(self):
        return self.current_stock <= self.minimum_stock

    def is_expired(self):
        if self.expiry_date:
            from django.utils import timezone
            return timezone.now().date() > self.expiry_date
        return False

    def is_expiring_soon(self, days=30):
        if self.expiry_date:
            from django.utils import timezone
            from datetime import timedelta
            warning_date = timezone.now().date() + timedelta(days=days)
            return self.expiry_date <= warning_date
        return False

    def total_value(self):
        if self.unit_cost:
            return self.current_stock * self.unit_cost
        return Decimal('0.00')

    def stock_status(self):
        if self.is_expired():
            return 'expired'
        elif self.is_expiring_soon():
            return 'expiring'
        elif self.is_low_stock():
            return 'low'
        elif self.maximum_stock and self.current_stock >= self.maximum_stock:
            return 'overstocked'
        return 'normal'

    def get_status_class(self):
        status_classes = {
            'expired': 'danger',
            'expiring': 'warning',
            'low': 'warning',
            'overstocked': 'info',
            'normal': 'success'
        }
        return status_classes.get(self.stock_status(), 'secondary')

    class Meta:
        ordering = ['name']
        unique_together = ['user', 'name', 'category']

class InventoryTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('purchase', 'Purchase'),
        ('usage', 'Usage'),
        ('adjustment', 'Stock Adjustment'),
        ('transfer', 'Transfer'),
        ('waste', 'Waste/Loss'),
    ]

    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='transactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    reference_type = models.CharField(
        max_length=20, 
        choices=[
            ('crop_activity', 'Crop Activity'),
            ('rabbit_activity', 'Rabbit Activity'),
            ('task', 'Task'),
        ],
        null=True, blank=True
    )
    supplier = models.CharField(max_length=200, blank=True)
    receipt_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    date_recorded = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item.name} - {self.get_transaction_type_display()} ({self.quantity} {self.item.get_unit_display()})"

    def save(self, *args, **kwargs):
        # Calculate total cost if not provided
        if self.unit_cost and not self.total_cost:
            self.total_cost = self.quantity * self.unit_cost
        
        # Update item stock
        is_new = self.pk is None
        if is_new:
            super().save(*args, **kwargs)
            self.update_stock()
        else:
            # Handle stock update for existing transactions
            old_transaction = InventoryTransaction.objects.get(pk=self.pk)
            super().save(*args, **kwargs)
            self.revert_old_stock(old_transaction)
            self.update_stock()

    def update_stock(self):
        if self.transaction_type in ['purchase', 'adjustment']:
            self.item.current_stock += self.quantity
        elif self.transaction_type in ['usage', 'waste']:
            self.item.current_stock -= self.quantity
        
        self.item.save()

    def revert_old_stock(self, old_transaction):
        if old_transaction.transaction_type in ['purchase', 'adjustment']:
            self.item.current_stock -= old_transaction.quantity
        elif old_transaction.transaction_type in ['usage', 'waste']:
            self.item.current_stock += old_transaction.quantity

    class Meta:
        ordering = ['-date_recorded', '-created_at']

class StockAlert(models.Model):
    ALERT_TYPES = [
        ('low_stock', 'Low Stock'),
        ('expired', 'Expired'),
        ('expiring', 'Expiring Soon'),
        ('overstocked', 'Overstocked'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    message = models.TextField()
    is_active = models.BooleanField(default=True)
    acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_alert_type_display()}: {self.item.name}"

    def acknowledge(self):
        self.acknowledged = True
        from django.utils import timezone
        self.acknowledged_at = timezone.now()
        self.save()

    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'item', 'alert_type']