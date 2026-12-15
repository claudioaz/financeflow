from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TransactionFilterForm, TransactionForm
from .models import Transaction
from .selectors import filter_transactions, totals, user_transactions

PAGE_SIZE = 15


@login_required
def transaction_list(request):
    filter_form = TransactionFilterForm(request.GET or None, user=request.user)
    queryset = user_transactions(request.user)

    if filter_form.is_valid():
        queryset = filter_transactions(queryset, filter_form.cleaned_data)

    summary = totals(queryset)
    page = Paginator(queryset, PAGE_SIZE).get_page(request.GET.get("page"))

    # Mantém os filtros nos links de paginação
    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "transactions/transaction_list.html",
        {
            "filter_form": filter_form,
            "page": page,
            "summary": summary,
            "querystring": params.urlencode(),
        },
    )


@login_required
def transaction_create(request):
    initial = {}
    if request.GET.get("type") in Transaction.Type.values:
        initial["type"] = request.GET["type"]

    if request.method == "POST":
        form = TransactionForm(request.POST, user=request.user)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user
            transaction.save()
            messages.success(request, "Transação registrada com sucesso.")
            return redirect("transactions:transaction_list")
    else:
        form = TransactionForm(user=request.user, initial=initial)

    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "page_title": "Nova transação"},
    )


@login_required
def transaction_update(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, user=request.user)

    if request.method == "POST":
        form = TransactionForm(request.POST, instance=transaction, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Transação atualizada com sucesso.")
            return redirect("transactions:transaction_list")
    else:
        form = TransactionForm(instance=transaction, user=request.user)

    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "page_title": "Editar transação"},
    )


@login_required
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, user=request.user)

    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Transação excluída com sucesso.")
        return redirect("transactions:transaction_list")

    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"transaction": transaction},
    )