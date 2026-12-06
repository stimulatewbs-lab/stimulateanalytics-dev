from django.conf import settings
from django.db import models


class Sport(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Competition(models.Model):
    sport = models.ForeignKey(
        Sport,
        on_delete=models.CASCADE,
        related_name="competitions",
    )
    name = models.CharField(max_length=150)
    country = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["sport", "name", "country"],
                name="unique_sport_competition_country",
            )
        ]

    def __str__(self):
        return self.name


class Match(models.Model):
    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        LIVE = "live", "Live"
        FINISHED = "finished", "Finished"
        POSTPONED = "postponed", "Postponed"
        CANCELLED = "cancelled", "Cancelled"

    competition = models.ForeignKey(
        Competition,
        on_delete=models.PROTECT,
        related_name="matches",
    )
    home_team = models.CharField(max_length=150)
    away_team = models.CharField(max_length=150)
    kickoff = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPCOMING,
    )
    home_score = models.PositiveIntegerField(default=0)
    away_score = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["kickoff"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(home_team=models.F("away_team")),
                name="match_teams_must_differ",
            )
        ]

    def __str__(self):
        return f"{self.home_team} vs {self.away_team}"

class MatchOdds(models.Model):
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name="odds",
    )
    home_win = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    draw = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    away_win = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Match Odds"
        verbose_name_plural = "Match Odds"

    def __str__(self):
        return f"{self.match} - Match Result Odds"

from django.conf import settings


class Bet(models.Model):
    class BetType(models.TextChoices):
        SINGLE = "single", "Single"
        MULTIPLE = "multiple", "Multiple"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        WON = "won", "Won"
        LOST = "lost", "Lost"
        VOID = "void", "Void"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bets",
    )

    bet_type = models.CharField(
        max_length=20,
        choices=BetType.choices,
        default=BetType.SINGLE,
    )

    stake = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    potential_payout = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(stake__gt=0),
                name="bet_stake_must_be_positive",
            )
        ]

    def __str__(self):
        return f"Bet #{self.pk} - {self.user}"


class BetSelection(models.Model):
    bet = models.ForeignKey(
        Bet,
        on_delete=models.CASCADE,
        related_name="selections",
    )

    match = models.ForeignKey(
        Match,
        on_delete=models.PROTECT,
        related_name="bet_selections",
    )

    market = models.CharField(max_length=100)
    selection = models.CharField(max_length=150)

    # Store the odds at the time the bet is submitted.
    odds_at_placement = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )

    class Meta:
        verbose_name = "Bet Selection"
        verbose_name_plural = "Bet Selections"

    def __str__(self):
        return f"{self.match} - {self.selection}"

class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
    )

    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} - Wallet"


class WalletTransaction(models.Model):

    class TransactionType(models.TextChoices):
        DEPOSIT = "deposit", "Deposit"
        WITHDRAWAL = "withdrawal", "Withdrawal"
        BET_STAKE = "bet_stake", "Bet Stake"
        BET_WINNING = "bet_winning", "Bet Winnings"
        REFUND = "refund", "Refund"

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name="transactions",
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices,
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
    )

    balance_after = models.DecimalField(
        max_digits=14,
        decimal_places=2,
    )

    reference = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )

    description = models.CharField(
        max_length=255,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="wallet_transaction_amount_positive",
            )
        ]

    def __str__(self):
        return f"{self.transaction_type} - {self.amount}"
