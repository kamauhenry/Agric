from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.urls import reverse_lazy
from django.db.models import Q, Sum, F, Count
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from datetime import datetime, timedelta
import csv
from .models import InventoryItem, InventoryCategory, InventoryTransaction, StockAlert
from .forms import InventoryItemForm, InventoryTransactionForm

class InventoryListView(LoginRequiredMixin, ListView):
    model = InventoryItem
    template_name = 'inventory/list.html'
    context_object_name = 'items'
    paginate_by = 20

    def get_queryset(self):
        queryset = InventoryItem.objects.filter(user=self.request.user)
        
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        
        # Filter by stock status
        status = self.request.GET.get('status')
        if status == 'low':
            queryset = queryset.filter(current_stock__lte=F('minimum_stock'))
        elif status == 'expired':
            queryset = queryset.filter(expiry_date__lt=timezone.now().date())
        elif status == 'expiring':
            warning_date = timezone.now().date() + timedelta(days=30)
            queryset = queryset.filter(expiry_date__lte=warning_date, expiry_date__gte=timezone.now().date())
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(description__icontains=search) |
                Q(supplier__icontains=search)
            )
        
        return queryset.select_related('category').order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = InventoryCategory.objects.all()
        
        # Statistics
        user_items = InventoryItem.objects.filter(user=self.request.user)
        total_value = user_items.aggregate(
            total=Sum(F('current_stock') * F('unit_cost'))
        )['total'] or 0
        
        context['inventory_stats'] = {
            'total_items': user_items.count(),
            'total_value': total_value,
            'low_stock_count': user_items.filter(current_stock__lte=F('minimum_stock')).count(),
            'expired_count': user_items.filter(expiry_date__lt=timezone.now().date()).count(),
            'categories_count': user_items.values('category').distinct().count(),
        }
        
        # Recent transactions
        context['recent_transactions'] = InventoryTransaction.objects.filter(
            user=self.request.user
        ).select_related('item').order_by('-created_at')[:5]
        
        return context

class InventoryCreateView(LoginRequiredMixin, CreateView):
    model = InventoryItem
    form_class = InventoryItemForm
    template_name = 'inventory/create.html'
    success_url = reverse_lazy('inventory:list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, f'Item "{form.instance.name}" added to inventory!')
        return super().form_valid(form)

class InventoryUpdateView(LoginRequiredMixin, UpdateView):
    model = InventoryItem
    form_class = InventoryItemForm
    template_name = 'inventory/update.html'

    def get_queryset(self):
        return InventoryItem.objects.filter(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Item "{form.instance.name}" updated successfully!')
        return super().form_valid(form)

class InventoryDetailView(LoginRequiredMixin, DetailView):
    model = InventoryItem
    template_name = 'inventory/detail.html'
    context_object_name = 'item'

    def get_queryset(self):
        return InventoryItem.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['transactions'] = self.object.transactions.all()[:20]
        context['transaction_form'] = InventoryTransactionForm()
        return context

@login_required
def add_transaction(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk, user=request.user)
    
    if request.method == 'POST':
        form = InventoryTransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.item = item
            transaction.user = request.user
            
            # Validate stock levels for usage/waste transactions
            if transaction.transaction_type in ['usage', 'waste']:
                if transaction.quantity > item.current_stock:
                    messages.error(request, f'Insufficient stock. Available: {item.current_stock} {item.get_unit_display()}')
                    return redirect('inventory:detail', pk=pk)
            
            transaction.save()
            messages.success(request, f'Transaction recorded successfully!')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    
    return redirect('inventory:detail', pk=pk)

@login_required
def stock_alerts(request):
    alerts = StockAlert.objects.filter(user=request.user, is_active=True).order_by('-created_at')
    
    if request.method == 'POST':
        alert_id = request.POST.get('alert_id')
        if alert_id:
            alert = get_object_or_404(StockAlert, id=alert_id, user=request.user)
            alert.acknowledge()
            messages.success(request, 'Alert acknowledged.')
    
    return render(request, 'inventory/alerts.html', {'alerts': alerts})

@login_required
def export_inventory(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Name', 'Category', 'Current Stock', 'Unit', 'Minimum Stock',
        'Unit Cost', 'Total Value', 'Supplier', 'Expiry Date', 'Location', 'Status'
    ])
    
    items = InventoryItem.objects.filter(user=request.user).select_related('category')
    for item in items:
        writer.writerow([
            item.name,
            item.category.name,
            item.current_stock,
            item.get_unit_display(),
            item.minimum_stock,
            item.unit_cost or '',
            item.total_value(),
            item.supplier,
            item.expiry_date or '',
            item.location,
            item.stock_status().title()
        ])
    
    return response

@login_required
def inventory_dashboard_data(request):
    """Return inventory data for dashboard charts"""
    items = InventoryItem.objects.filter(user=request.user)
    
    # Category distribution
    category_data = items.values('category__name').annotate(
        count=Count('id'),
        value=Sum(F('current_stock') * F('unit_cost'))
    ).order_by('-count')
    
    # Stock status distribution
    low_stock = items.filter(current_stock__lte=F('minimum_stock')).count()
    expired = items.filter(expiry_date__lt=timezone.now().date()).count()
    normal = items.count() - low_stock - expired
    
    # Monthly transactions
    transactions = InventoryTransaction.objects.filter(user=request.user)
    monthly_data = transactions.extra(
        select={'month': 'EXTRACT(month FROM date_recorded)'}
    ).values('month').annotate(
        count=Count('id'),
        total_cost=Sum('total_cost')
    ).order_by('month')
    
    return JsonResponse({
        'category_distribution': {
            'labels': [item['category__name'] for item in category_data],
            'data': [float(item['value'] or 0) for item in category_data]
        },
        'stock_status': {
            'labels': ['Normal', 'Low Stock', 'Expired'],
            'data': [normal, low_stock, expired]
        },
        'monthly_transactions': {
            'labels': [f'Month {item["month"]}' for item in monthly_data],
            'data': [item['count'] for item in monthly_data]
        }
    })