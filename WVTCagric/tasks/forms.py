from django import forms
from django.forms.widgets import DateInput, TimeInput
from .models import Task, TaskComment, TaskCategory
from apps.crops.models import Crop
from apps.animals.models import Rabbit

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = [
            'category', 'crop', 'rabbit', 'title', 'description',
            'scheduled_date', 'scheduled_time', 'priority', 'status',
            'estimated_duration', 'notes'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'crop': forms.Select(attrs={'class': 'form-select'}),
            'rabbit': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'scheduled_date': DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'scheduled_time': TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'estimated_duration': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 2:30:00 (2 hours 30 minutes)'
            }),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        if user:
            # Filter crops and rabbits by user
            self.fields['crop'].queryset = Crop.objects.filter(user=user)
            self.fields['rabbit'].queryset = Rabbit.objects.filter(user=user)
            
        # Make crop and rabbit optional
        self.fields['crop'].required = False
        self.fields['rabbit'].required = False
        self.fields['scheduled_time'].required = False
        self.fields['estimated_duration'].required = False
        
        # Add empty option for crop and rabbit
        self.fields['crop'].empty_label = "Select a crop (optional)"
        self.fields['rabbit'].empty_label = "Select a rabbit (optional)"

class TaskCommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ['comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add a comment...'
            })
        }

class TaskFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + Task.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    priority = forms.ChoiceField(
        choices=[('', 'All Priorities')] + Task.PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    category = forms.ModelChoiceField(
        queryset=TaskCategory.objects.all(),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_filter = forms.ChoiceField(
        choices=[
            ('', 'All Dates'),
            ('today', 'Today'),
            ('tomorrow', 'Tomorrow'),
            ('week', 'This Week'),
            ('overdue', 'Overdue')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search tasks...'
        })
    )