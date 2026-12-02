from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("api", "0003_consultationsocketticket")]
    operations = [
        migrations.AddField(model_name="user", name="whatsapp_opt_in", field=models.BooleanField(default=False)),
        migrations.CreateModel(
            name="WhatsAppDailySummaryLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("summary_date", models.DateField()),
                ("status", models.CharField(default="sent", max_length=20)),
                ("provider_message_id", models.CharField(blank=True, max_length=160)),
                ("error", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="whatsapp_daily_summaries", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(model_name="whatsappdailysummarylog", constraint=models.UniqueConstraint(fields=("user", "summary_date"), name="unique_whatsapp_daily_summary_per_user_date")),
    ]
