from django import forms

from apps.categories.models import Category
from apps.wallets.models import Wallet
from django.db import connection
from django.test.utils import CaptureQueriesContext
from .models import Transaction
from django.db.models import Q

class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("type", "description", "amount", "category", "wallet", "date")
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        # O modelo valida o dono da categoria e da carteira em clean(),
        # então o usuário precisa estar definido ANTES da validação.
        self.instance.user = user

        # Só categorias e carteiras ativas do usuário. Na edição, mantém a

        # Só categorias e carteiras ativas do usuário. Na edição, mantém a
        # que já estava vinculada mesmo se foi desativada depois.
        wallets = Wallet.objects.filter(user=user, is_active=True)
        categories = Category.objects.filter(user=user, is_active=True)
        if self.instance.pk:
            wallets = Wallet.objects.filter(user=user).filter(
                Q(is_active=True) | Q(pk=self.instance.wallet_id)
            )
            categories = Category.objects.filter(user=user).filter(
                Q(is_active=True) | Q(pk=self.instance.category_id)
            )
        self.fields["wallet"].queryset = wallets
        self.fields["category"].queryset = categories
        self.fields["wallet"].empty_label = "Selecione a carteira"
        self.fields["category"].empty_label = "Selecione a categoria"

        for name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["amount"].widget.attrs.update({"step": "0.01", "min": "0.01"})
        self.fields["description"].widget.attrs["autofocus"] = True

    def clean_description(self):
        return self.cleaned_data["description"].strip()

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        tx_type = cleaned.get("type")
        if category and tx_type and category.type != tx_type:
            self.add_error("category", "O tipo da categoria não corresponde ao tipo da transação.")
        return cleaned


class TransactionFilterForm(forms.Form):
    q = forms.CharField(required=False, label="Buscar")
    type = forms.ChoiceField(
        required=False,
        label="Tipo",
        choices=[("", "Todos")] + list(Transaction.Type.choices),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(), required=False, label="Categoria",
        empty_label="Todas",
    )
    wallet = forms.ModelChoiceField(
        queryset=Wallet.objects.none(), required=False, label="Carteira",
        empty_label="Todas",
    )
    date_from = forms.DateField(
        required=False, label="De", widget=forms.DateInput(attrs={"type": "date"})
    )
    date_to = forms.DateField(
        required=False, label="Até", widget=forms.DateInput(attrs={"type": "date"})
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(user=user)
        self.fields["wallet"].queryset = Wallet.objects.filter(user=user)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["q"].widget.attrs["placeholder"] = "Descrição..."

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("date_from"), cleaned.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError("A data inicial não pode ser posterior à final.")
        return cleaned

