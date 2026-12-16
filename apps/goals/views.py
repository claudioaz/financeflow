from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ContributionForm, GoalForm
from .models import Contribution, Goal
from .selectors import user_goals
from .services import sync_status


@login_required
def goal_list(request):
    goals = list(user_goals(request.user))
    ongoing = [g for g in goals if g.status == Goal.Status.ACTIVE]
    finished = [g for g in goals if g.status != Goal.Status.ACTIVE]
    return render(request, "goals/goal_list.html", {"ongoing": ongoing, "finished": finished})


@login_required
def goal_create(request):
    if request.method == "POST":
        form = GoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, "Meta criada com sucesso.")
            return redirect("goals:goal_detail", pk=goal.pk)
    else:
        form = GoalForm()
    return render(request, "goals/goal_form.html", {"form": form, "page_title": "Nova meta"})


@login_required
def goal_update(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    if request.method == "POST":
        form = GoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            sync_status(goal)  # o novo valor desejado pode concluir ou reabrir
            messages.success(request, "Meta atualizada com sucesso.")
            return redirect("goals:goal_detail", pk=goal.pk)
    else:
        form = GoalForm(instance=goal)
    return render(
        request,
        "goals/goal_form.html",
        {"form": form, "page_title": "Editar meta", "goal": goal},
    )


@login_required
def goal_detail(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    can_contribute = goal.status == Goal.Status.ACTIVE

    if request.method == "POST":
        if not can_contribute:
            messages.error(request, "Só é possível contribuir para metas em andamento.")
            return redirect("goals:goal_detail", pk=goal.pk)
        form = ContributionForm(request.POST)
        if form.is_valid():
            contribution = form.save(commit=False)
            contribution.goal = goal
            contribution.save()
            sync_status(goal)
            if goal.status == Goal.Status.COMPLETED:
                messages.success(request, "Parabéns! Você atingiu a meta! 🎉")
            else:
                messages.success(request, "Contribuição registrada.")
            return redirect("goals:goal_detail", pk=goal.pk)
    else:
        form = ContributionForm()

    return render(
        request,
        "goals/goal_detail.html",
        {
            "goal": goal,
            "form": form,
            "contributions": goal.contributions.all(),
            "can_contribute": can_contribute,
        },
    )


@login_required
def goal_delete(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    if request.method == "POST":
        goal.delete()
        messages.success(request, "Meta excluída com sucesso.")
        return redirect("goals:goal_list")
    return render(request, "goals/goal_confirm_delete.html", {"goal": goal})


@login_required
@require_POST
def contribution_delete(request, pk):
    contribution = get_object_or_404(Contribution, pk=pk, goal__user=request.user)
    goal = contribution.goal
    contribution.delete()
    sync_status(goal)
    messages.success(request, "Contribuição excluída.")
    return redirect("goals:goal_detail", pk=goal.pk)