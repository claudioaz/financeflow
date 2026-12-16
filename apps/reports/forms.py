from django import forms

from apps.wallets.models import Wallet


class ReportFilterForm(forms.Form):
    date_from = forms.DateField(
        required=False, label="De", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
    )
    date_to = forms.DateField(
        required=False, label="Até", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
    )
    wallet = forms.ModelChoiceField(
        queryset=Wallet.objects.none(), required=False, label="Carteira", empty_label="Todas"
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["wallet"].queryset = Wallet.objects.filter(user=user)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("date_from"), cleaned.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError("A data inicial não pode ser posterior à final.")
        return cleaned