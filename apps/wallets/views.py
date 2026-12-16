from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import WalletForm
from .models import Wallet
from .selectors import wallets_with_balance

@login_required
def wallet_list(request):
    wallets = wallets_with_balance(request.user)
    total_balance = sum((w.balance for w in wallets if w.is_active), Decimal("0.00"))
    return render(
        request,
        "wallets/wallet_list.html",
        {"wallets": wallets, "total_balance": total_balance},
    )

@login_required
def wallet_create(request):
    if request.method == "POST":
        form = WalletForm(request.POST, user=request.user)
        if form.is_valid():
            wallet = form.save(commit=False)
            wallet.user = request.user
            wallet.save()
            messages.success(request, "Carteira criada com sucesso.")
            return redirect("wallets:wallet_list")
    else:
        form = WalletForm(user=request.user)

    return render(
        request,
        "wallets/wallet_form.html",
        {"form": form, "page_title": "Nova carteira"},
    )


@login_required
def wallet_update(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, user=request.user)

    if request.method == "POST":
        form = WalletForm(request.POST, instance=wallet, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Carteira atualizada com sucesso.")
            return redirect("wallets:wallet_list")
    else:
        form = WalletForm(instance=wallet, user=request.user)

    return render(
        request,
        "wallets/wallet_form.html",
        {"form": form, "page_title": "Editar carteira", "wallet": wallet},
    )


@login_required
def wallet_delete(request, pk):
    wallet = get_object_or_404(Wallet, pk=pk, user=request.user)

    if request.method == "POST":
        try:
            wallet.delete()
        except ProtectedError:
            messages.error(
                request,
                "Esta carteira possui transações e não pode ser excluída. "
                "Você pode desativá-la editando a carteira.",
            )
        else:
            messages.success(request, "Carteira excluída com sucesso.")
        return redirect("wallets:wallet_list")

    return render(request, "wallets/wallet_confirm_delete.html", {"wallet": wallet})