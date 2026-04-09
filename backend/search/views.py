from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .ebay_client import search_items, EbayAPIError, CONDITION_MAP


@api_view(["GET"])
def search(request):
    query = request.GET.get("q", "").strip()
    if not query:
        return Response(
            {"error": "Query parameter 'q' is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        limit = _parse_int(request.GET.get("limit", "20"), min_val=1, max_val=50, default=20)
        offset = _parse_int(request.GET.get("offset", "0"), min_val=0, default=0)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    min_price = request.GET.get("min_price") or None
    max_price = request.GET.get("max_price") or None
    condition = request.GET.get("condition") or None

    if condition and condition.upper() not in CONDITION_MAP:
        valid = ", ".join(CONDITION_MAP.keys())
        return Response(
            {"error": f"Invalid condition '{condition}'. Valid values: {valid}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if min_price is not None:
        try:
            float(min_price)
        except ValueError:
            return Response({"error": "min_price must be a number."}, status=status.HTTP_400_BAD_REQUEST)

    if max_price is not None:
        try:
            float(max_price)
        except ValueError:
            return Response({"error": "max_price must be a number."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        result = search_items(
            query=query,
            limit=limit,
            offset=offset,
            min_price=min_price,
            max_price=max_price,
            condition=condition,
        )
        return Response(result)
    except EbayAPIError as exc:
        return Response({"error": str(exc)}, status=exc.status_code)
    except Exception as exc:
        return Response(
            {"error": "An unexpected error occurred. Please try again."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
def conditions(request):
    return Response(list(CONDITION_MAP.keys()))


def _parse_int(value: str, *, min_val: int | None = None, max_val: int | None = None, default: int) -> int:
    try:
        parsed = int(value)
    except (ValueError, TypeError):
        return default
    if min_val is not None and parsed < min_val:
        raise ValueError(f"Value must be at least {min_val}.")
    if max_val is not None and parsed > max_val:
        parsed = max_val
    return parsed
