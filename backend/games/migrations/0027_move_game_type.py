from django.db import migrations, models


def move_content_type(apps, schema_editor, source="games", target="game_types"):
    content_types = apps.get_model("contenttypes", "ContentType")
    content_types.objects.using(schema_editor.connection.alias).filter(
        app_label=source, model="gametype"
    ).update(app_label=target)


def restore_content_type(apps, schema_editor):
    move_content_type(apps, schema_editor, "game_types", "games")


class Migration(migrations.Migration):
    dependencies = [
        ("games", "0026_game_type_lookup"),
        ("game_types", "0001_initial"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name="game",
                    name="game_type",
                    field=models.ForeignKey(
                        default="MUSIC_TRIVIA",
                        on_delete=models.PROTECT,
                        related_name="games",
                        to="game_types.gametype",
                    ),
                ),
                migrations.DeleteModel(name="GameType"),
            ],
        ),
        migrations.RunPython(move_content_type, restore_content_type),
    ]
