from .models import Goal


def sync_status(goal):
    """Conclui ou reabre a meta conforme o valor acumulado.

    Metas canceladas não são alteradas automaticamente.
    """
    if goal.status == Goal.Status.CANCELLED:
        return
    reached = goal.accumulated >= goal.target_amount
    if reached and goal.status != Goal.Status.COMPLETED:
        goal.status = Goal.Status.COMPLETED
        goal.save(update_fields=["status", "updated_at"])
    elif not reached and goal.status == Goal.Status.COMPLETED:
        goal.status = Goal.Status.ACTIVE
        goal.save(update_fields=["status", "updated_at"])