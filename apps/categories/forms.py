from django import forms

from .models import Category


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "type", "is_active")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        self.fields["name"].widget.attrs.update(
            {"class": "form-control", "autofocus": True}
        )
        self.fields["type"].widget.attrs.update({"class": "form-control"})

        # O tipo não pode mudar depois de criada (evita inconsistência
        # com as transações já vinculadas).
        if self.instance.pk:
            self.fields["type"].disabled = True
            self.fields["type"].help_text = "O tipo não pode ser alterado depois de criada."

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get("name")
        category_type = cleaned.get("type")
        if name and category_type:
            duplicates = Category.objects.filter(
                user=self.user, type=category_type, name__iexact=name
            )
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error("name", "Você já tem uma categoria com este nome e tipo.")
        return cleaned