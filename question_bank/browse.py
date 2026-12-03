"""Read-only diverse browsing for native and web endpoints."""
from datetime import date
from django.core.paginator import Paginator
from question_bank.diversity import candidate_rows, browse_order

def diverse_page(query, request, page_size):
    seed = request.GET.get("shuffle", "")
    if seed and (len(seed) > 32 or any(c not in "0123456789abcdef" for c in seed)):
        raise ValueError("Invalid shuffle value.")
    # Legacy native clients do not send a seed. Keep navigation stable across
    # workers and requests; rotate the default daily. Explicit shuffle is fresh.
    if not seed:
        seed = f"{date.today().isoformat()}:{getattr(request.user, 'pk', None)}"
    ids, raw_count = browse_order(candidate_rows(query), seed)
    page = Paginator(ids, page_size).get_page(request.GET.get("page", 1))
    selected = query.select_related("subtopic__chapter").in_bulk(page.object_list)
    page.object_list = [selected[pk] for pk in page.object_list if pk in selected]
    return page, raw_count
