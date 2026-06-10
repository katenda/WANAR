from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("rag", "0002_querylog"),
    ]

    operations = [
        migrations.CreateModel(
            name="EmbeddingCache",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content_hash", models.CharField(db_index=True, max_length=64, unique=True)),
                ("embedding", models.JSONField()),
                ("model_name", models.CharField(max_length=128)),
                ("dimensions", models.PositiveIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
