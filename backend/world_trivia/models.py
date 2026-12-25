import uuid

from django.db import models


class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    game = models.ForeignKey(
        "games.Game", on_delete=models.CASCADE, related_name="questions"
    )
    number = models.PositiveIntegerField()
    country = models.CharField(max_length=2)
    options = models.JSONField()
    correct_index = models.PositiveSmallIntegerField()
    opens_at = models.DateTimeField()
    closes_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["game", "number"], name="world_question_number"
            ),
            models.UniqueConstraint(
                fields=["game", "country"], name="world_question_country"
            ),
        ]


class Answer(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="answers"
    )
    player = models.ForeignKey(
        "lobby.Player", on_delete=models.CASCADE, related_name="flag_answers"
    )
    team = models.ForeignKey(
        "lobby.Team", on_delete=models.CASCADE, related_name="flag_answers"
    )
    choice = models.PositiveSmallIntegerField()
    elapsed_ms = models.PositiveIntegerField()
    points = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["question", "player"], name="world_one_answer"
            ),
        ]
