"""The owner's admin (LLD "3. Security", admin; "8. Client", `/dash/admin`).

Every table of the `data` app, read-only whatever the user's permissions, and one write: "remove from public
view" on traces (LLD "3. Transactions", trace removal). Served only by the admin process (`DASH_ADMIN=on`).
"""

from collections.abc import Sequence
from typing import Any

from django.apps import apps
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import models, transaction
from django.db.models import QuerySet
from django.db.models.fields.json import KeyTextTransform
from django.http import HttpRequest
from django.template.response import TemplateResponse

from data.models import PublicTrace, TraceRemoval


class TransactionNow(models.Func):
    """The transaction's start time (Postgres `CURRENT_TIMESTAMP`). Django's `Now()` is
    `STATEMENT_TIMESTAMP()`, which differs between two statements of one transaction."""

    template = "CURRENT_TIMESTAMP"
    output_field = models.DateTimeField()


class OwnerAdminSite(admin.AdminSite):
    site_header = site_title = "zorzo.dev.br owner's admin"
    site_url = None  # no "view site" link: the admin process has no public page

    def _refuse(self, request: HttpRequest, extra_context: dict[str, Any] | None = None) -> TemplateResponse:
        # The password changes only with `changepassword` on the VPS: the action stays the admin's only write.
        raise PermissionDenied

    password_change = password_change_done = _refuse


owner_site = OwnerAdminSite(name="admin")
owner_site.disable_action("delete_selected")


class ReadOnlyAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # not subscriptable at runtime
    """Lists and row pages only: Django's own checks would let a superuser add, change and delete."""

    actions: Sequence[Any] | None = None  # typed so the traces admin can set its one action

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False


@admin.action(description="Remove from public view")
def remove_from_public_view(
    modeladmin: "admin.ModelAdmin[PublicTrace]", request: HttpRequest, queryset: QuerySet[PublicTrace]
) -> None:
    """Sets `removed_at` on the selected traces not removed yet and records each removal, in one transaction:
    both times are the transaction's start time, so they are equal. A trace already removed keeps its first
    removal."""
    removed_by = request.user.get_username()
    with transaction.atomic():
        selected = list(queryset.select_for_update().values_list("pk", "removed_at"))
        pending = [pk for pk, removed_at in selected if removed_at is None]
        PublicTrace.objects.filter(pk__in=pending).update(removed_at=TransactionNow())
        TraceRemoval.objects.bulk_create(
            [TraceRemoval(trace_id=pk, removed_at=TransactionNow(), removed_by=removed_by) for pk in pending]
        )
    modeladmin.message_user(
        request,
        f"Removed from public view: {len(pending)}. Already removed: {len(selected) - len(pending)}.",
    )


@admin.register(PublicTrace, site=owner_site)
class PublicTraceAdmin(ReadOnlyAdmin):
    """The traces, newest first; filtered on `public_ok` false, the hidden questions for the owner's
    review."""

    actions = (remove_from_public_view,)
    list_display = ("question", "created_at", "outcome", "intent", "lang", "public_ok", "removed_at")
    list_filter = ("public_ok", "outcome", ("removed_at", admin.EmptyFieldListFilter))
    ordering = ("-created_at",)

    def get_queryset(self, request: HttpRequest) -> QuerySet[PublicTrace]:
        # Only the question is read from the payload: the whole one (events, cut) stays in the database, and a
        # payload that isn't an object gives a null question instead of an error.
        traces: QuerySet[PublicTrace] = super().get_queryset(request)
        return traces.annotate(question_text=KeyTextTransform("question", "payload")).defer("payload")

    @admin.display(description="Question")
    def question(self, trace: PublicTrace) -> str:
        # The scrubbed question, shown also when hidden: the admin is private. Escaped by the templates.
        return trace.question_text or ""  # type: ignore[attr-defined]  # the queryset's annotation


for _model in apps.get_app_config("data").get_models():
    if not owner_site.is_registered(_model):
        owner_site.register(_model, ReadOnlyAdmin)
