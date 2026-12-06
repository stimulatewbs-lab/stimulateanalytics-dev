
from django.contrib import admin, messages

from .models import (
    Sport,
    Competition,
    Match,
    MatchOdds,
    Bet,
    BetSelection,
    Wallet,
    WalletTransaction,
)
def settle_selected_matches(modeladmin, request, queryset):

    finished_matches = queryset.filter(
        status=Match.Status.FINISHED
    )

    if not finished_matches.exists():
        modeladmin.message_user(
            request,
            "Please select matches marked as Finished.",
            level=messages.WARNING,
        )
        return

    affected_bets = Bet.objects.filter(
        selections__match__in=finished_matches
    ).distinct().prefetch_related("selections__match")

    settled_count = 0

    for bet in affected_bets:

        selections = list(bet.selections.all())

        has_lost = False
        all_finished = True
        all_won = True

        for selection in selections:

            match = selection.match

            if match.status != Match.Status.FINISHED:
                all_finished = False
                all_won = False
                continue

            if selection.market != "match_result":
                all_finished = False
                all_won = False
                continue

            if match.home_score > match.away_score:
                result = "Home Win"

            elif match.home_score < match.away_score:
                result = "Away Win"

            else:
                result = "Draw"

            if selection.selection != result:
                has_lost = True
                all_won = False

        if has_lost:
            new_status = Bet.Status.LOST

        elif all_finished and all_won:
            new_status = Bet.Status.WON

        else:
            new_status = Bet.Status.PENDING

        if bet.status != new_status:
            bet.status = new_status
            bet.save(update_fields=["status"])
            settled_count += 1

    modeladmin.message_user(
        request,
        f"Settlement completed. {settled_count} bet(s) updated.",
        level=messages.SUCCESS,
    )


settle_selected_matches.short_description = (
    "Settle bets for selected finished matches"
)

@admin.register(Sport)
class SportAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    list_display = ("name", "sport", "country", "is_active")
    list_filter = ("sport", "country", "is_active")
    search_fields = ("name", "country")


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    actions = [settle_selected_matches]
    list_display = (
        "home_team",
        "away_team",
        "competition",
        "kickoff",
        "status",
        "home_score",
        "away_score",
        "is_featured",
    )
    list_filter = ("status", "competition", "is_featured")
    search_fields = ("home_team", "away_team")
    list_editable = ("status", "home_score", "away_score", "is_featured")
    date_hierarchy = "kickoff"

from .models import MatchOdds


@admin.register(MatchOdds)
class MatchOddsAdmin(admin.ModelAdmin):
    list_display = (
        "match",
        "home_win",
        "draw",
        "away_win",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_active",)
    search_fields = (
        "match__home_team",
        "match__away_team",
    )
    list_select_related = ("match",)
class BetSelectionInline(admin.TabularInline):
    model = BetSelection
    extra = 0
    readonly_fields = ("odds_at_placement",)


@admin.register(Bet)
class BetAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "bet_type",
        "stake",
        "potential_payout",
        "status",
        "created_at",
    )
    list_filter = ("bet_type", "status", "created_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at",)
    inlines = [BetSelectionInline]


@admin.register(BetSelection)
class BetSelectionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "bet",
        "match",
        "market",
        "selection",
        "odds_at_placement",
    )
    list_filter = ("market",)
    search_fields = (
        "match__home_team",
        "match__away_team",
        "selection",
    )

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "balance",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "wallet",
        "transaction_type",
        "amount",
        "balance_after",
        "reference",
        "created_at",
    )

    list_filter = (
        "transaction_type",
        "created_at",
    )

    search_fields = (
        "wallet__user__username",
        "reference",
    )

    readonly_fields = (
        "wallet",
        "transaction_type",
        "amount",
        "balance_after",
        "reference",
        "description",
        "created_at",
    )
