from django import forms

from .models import Wallet


class WalletForm(forms.ModelForm):
    class Meta:
        model = Wallet
        fields = ("name", "type", "initial_balance", "is_active")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        self.fields["name"].widget.attrs.update(
            {"class": "form-control", "autofocus": True}
        )
        self.fields["type"].widget.attrs.update({"class": "form-control"})
        self.fields["initial_balance"].widget.attrs.update(
            {"class": "form-control", "step": "0.01"}
        )
        self.fields["initial_balance"].help_text = (
            "Pode ser negativo (por exemplo, cheque especial ou dívida)."
        )

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        duplicates = Wallet.objects.filter(user=self.user, name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Você já tem uma carteira com este nome.")
        return name