from django.db import models


class GameType(models.Model):
    MUSIC = "MUSIC_TRIVIA"
    WORLD = "WORLD_TRIVIA"

    code = models.CharField(max_length=20, primary_key=True)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "games_gametype"

    def __str__(self):
        return self.name
