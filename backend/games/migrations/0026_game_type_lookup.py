import django.db.models.deletion
from django.db import migrations, models


def seed_types(apps, schema_editor):
    GameType = apps.get_model("games", "GameType")
    GameType.objects.using(schema_editor.connection.alias).bulk_create([
        GameType(code="MUSIC_TRIVIA", name="Music Trivia"),
        GameType(code="WORLD_TRIVIA", name="World Trivia"),
    ])


class Migration(migrations.Migration):
    dependencies = [("games", "0025_game_type")]

    operations = [
        migrations.CreateModel(
            name="GameType",
            fields=[
                ("code", models.CharField(max_length=20, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100, unique=True)),
            ],
        ),
        # Existing game_type values already match the new primary keys.
        migrations.RunPython(seed_types, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="game",
            name="game_type",
            field=models.ForeignKey(
                default="MUSIC_TRIVIA",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="games",
                to="games.gametype",
            ),
        ),
    ]
