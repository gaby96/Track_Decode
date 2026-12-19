from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("games", "0022_relabel_domain_content_types"),
        ("music", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="genre",
            name="game",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="genres",
                to="games.game",
            ),
        ),
        migrations.AlterField(
            model_name="genre",
            name="name",
            field=models.CharField(max_length=50),
        ),
        migrations.AddConstraint(
            model_name="genre",
            constraint=models.UniqueConstraint(
                fields=("game", "name"),
                name="unique_genre_name_per_game",
            ),
        ),
    ]
