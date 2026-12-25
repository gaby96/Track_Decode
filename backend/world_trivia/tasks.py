from celery import shared_task
from django.db import OperationalError, transaction
from django.utils import timezone
from game_types.models import GameType
from games.models import Game
from games.results import finish_game

from .services import REVEAL_TIME, open_question


@shared_task(bind=True, autoretry_for=(OperationalError,), retry_backoff=True, max_retries=5)
def advance_question(self, game_id, question_id):
    with transaction.atomic():
        game = Game.objects.select_for_update().filter(
            pk=game_id, game_type_id=GameType.WORLD, status=Game.Status.IN_PROGRESS
        ).first()
        if not game:
            return
        # A manual advance, restart or duplicate delivery invalidates this timer.
        question = game.questions.filter(pk=question_id, number=game.current_round).first()
        if not question:
            return
        now = timezone.now()
        due = question.closes_at + REVEAL_TIME
        if now < due:
            raise self.retry(eta=due)
        if game.current_round >= game.rounds_per_team:
            finish_game(game, now)
            return
        response = open_question(game)
        if response.status_code == 503:
            raise self.retry(countdown=3)
