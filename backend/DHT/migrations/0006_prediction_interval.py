from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("DHT", "0005_monitor_last_alert_at")]

    operations = [
        migrations.AlterField(model_name="prediction", name="interval", field=models.FloatField()),
    ]
