from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CategoryForm
from .models import Category


@login_required
def category_list(request):
    categories = Category.objects.filter(user=request.user)
    context = {
        "income_categories": categories.filter(type=Category.Type.INCOME),
        "expense_categories": categories.filter(type=Category.Type.EXPENSE),
    }
    return render(request, "categories/category_list.html", context)


@login_required
def category_create(request):
    initial_type = request.GET.get("type")
    initial = {"type": initial_type} if initial_type in Category.Type.values else {}

    if request.method == "POST":
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, "Categoria criada com sucesso.")
            return redirect("categories:category_list")
    else:
        form = CategoryForm(user=request.user, initial=initial)

    return render(
        request,
        "categories/category_form.html",
        {"form": form, "page_title": "Nova categoria"},
    )


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Categoria atualizada com sucesso.")
            return redirect("categories:category_list")
    else:
        form = CategoryForm(instance=category, user=request.user)

    return render(
        request,
        "categories/category_form.html",
        {"form": form, "page_title": "Editar categoria", "category": category},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)

    if request.method == "POST":
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                "Esta categoria possui transações e não pode ser excluída. "
                "Você pode desativá-la editando a categoria.",
            )
        else:
            messages.success(request, "Categoria excluída com sucesso.")
        return redirect("categories:category_list")

    return render(request, "categories/category_confirm_delete.html", {"category": category})