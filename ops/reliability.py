def summarize(records, target):
    """Return total, good, success_rate, and budget_used for the reporting window."""
    total = len(records)
    good = sum(request['status'] == 200 for request in records)
    success_rate = good / total if total else None
    budget_used = 1 - success_rate if success_rate is not None else None
    return {
        'total': total,
        'good': good,
        'success_rate': success_rate,
        'budget_used': budget_used,
    }
