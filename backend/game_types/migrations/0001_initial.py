from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("games", "0026_game_type_lookup")]

    # The games migration already created and populated this table.
    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name="GameType",
                    fields=[
                        ("code", models.CharField(max_length=20, primary_key=True, serialize=False)),
                        ("name", models.CharField(max_length=100, unique=True)),
                    ],
                    options={"db_table": "games_gametype"},
                ),
            ],
        ),
    ]
