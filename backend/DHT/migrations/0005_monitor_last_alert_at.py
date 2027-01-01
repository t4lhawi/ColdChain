from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("DHT", "0004_prediction")]

    operations = [
        migrations.AddField(
            model_name="monitor",
            name="last_alert_at",
            field=models.DateTimeField(null=True),
        ),
    ]
