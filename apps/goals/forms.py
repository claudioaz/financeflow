from django import forms

from .models import Contribution, Goal


class GoalForm(forms.ModelForm):
    class Meta:
        model = Goal
        fields = ("name", "description", "target_amount", "start_date", "deadline", "status")
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["name"].widget.attrs["autofocus"] = True
        self.fields["target_amount"].widget.attrs.update({"step": "0.01", "min": "0.01"})

        # A conclusão é automática: o usuário só alterna entre
        # "Em andamento" e "Cancelada".
        if not self.instance.pk:
            del self.fields["status"]
        elif self.instance.status == Goal.Status.COMPLETED:
            del self.fields["status"]
        else:
            self.fields["status"].choices = [
                (Goal.Status.ACTIVE, Goal.Status.ACTIVE.label),
                (Goal.Status.CANCELLED, Goal.Status.CANCELLED.label),
            ]

    def clean_name(self):
        return self.cleaned_data["name"].strip()


class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ("amount", "date", "note")
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["amount"].widget.attrs.update({"step": "0.01", "min": "0.01"})
        self.fields["note"].widget.attrs["placeholder"] = "Opcional"