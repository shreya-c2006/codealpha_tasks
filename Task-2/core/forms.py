from django import forms
from django.contrib.auth import get_user_model

from .models import Task

User = get_user_model()


class TaskForm(forms.ModelForm):

    class Meta:
        model = Task

        fields = [
            "title",
            "description",
            "assigned_to",
            "priority",
            "due_date",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Enter task title"
            }),

            "description": forms.Textarea(attrs={
                "placeholder": "Describe the task",
                "rows": 4
            }),

            "due_date": forms.DateInput(attrs={
                "type": "date"
            }),
        }

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)

        if project is not None:
            member_ids = list(
                project.members.values_list("id", flat=True)
            )

            member_ids.append(project.owner_id)

            self.fields["assigned_to"].queryset = (
                User.objects.filter(id__in=member_ids)
                .distinct()
                .order_by("username")
            )

        self.fields["assigned_to"].required = False
        self.fields["assigned_to"].empty_label = "Select a team member"