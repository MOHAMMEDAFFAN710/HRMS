import json
import os
import urllib.error
import urllib.request
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError
from django.utils import timezone
from api.models import Appointment, WhatsAppDailySummaryLog

TRANSLATIONS = {
    "en": {"title": "Careline appointment summary", "empty": "You have no appointments scheduled for today.", "line": "{time} — Dr. {doctor} ({status})", "body": "Hello {name}, here are your Careline appointments for {date}:\n{appointments}"},
    "hi": {"title": "केयरलाइन अपॉइंटमेंट सारांश", "empty": "आज आपके लिए कोई अपॉइंटमेंट निर्धारित नहीं है।", "line": "{time} — डॉ. {doctor} ({status})", "body": "नमस्ते {name}, {date} के लिए आपके केयरलाइन अपॉइंटमेंट:\n{appointments}"},
    "kn": {"title": "ಕೇರ್‌ಲೈನ್ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ವಿವರಗಳು", "empty": "ಇಂದು ನಿಮಗೆ ಯಾವುದೇ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳಿಲ್ಲ.", "line": "{time} — ಡಾ. {doctor} ({status})", "body": "ನಮಸ್ಕಾರ {name}, {date}ರ ನಿಮ್ಮ ಕೇರ್‌ಲೈನ್ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು:\n{appointments}"},
    "ta": {"title": "கேர்லைன் சந்திப்பு விவரங்கள்", "empty": "இன்று உங்களுக்கு சந்திப்புகள் எதுவும் இல்லை.", "line": "{time} — டாக்டர் {doctor} ({status})", "body": "வணக்கம் {name}, {date}க்கான உங்கள் கேர்லைன் சந்திப்புகள்:\n{appointments}"},
    "te": {"title": "కేర్‌లైన్ అపాయింట్‌మెంట్ వివరాలు", "empty": "ఈరోజు మీకు అపాయింట్‌మెంట్‌లు లేవు.", "line": "{time} — డా. {doctor} ({status})", "body": "నమస్కారం {name}, {date} నాటి మీ కేర్‌లైన్ అపాయింట్‌మెంట్‌లు:\n{appointments}"},
}

class Command(BaseCommand):
    help = "Send the daily Careline appointment summary through WhatsApp Cloud API. Schedule once each morning."

    def handle(self, *args, **options):
        token = os.getenv("WHATSAPP_ACCESS_TOKEN")
        phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
        version = os.getenv("WHATSAPP_API_VERSION")
        templates = {lang: os.getenv(f"WHATSAPP_TEMPLATE_{lang.upper()}") for lang in TRANSLATIONS}
        if not token or not phone_id or not version:
            raise CommandError("WhatsApp delivery is not configured. Set WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_API_VERSION after Meta setup.")
        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        start = timezone.make_aware(datetime.combine(today, datetime.min.time()), tz)
        end = timezone.make_aware(datetime.combine(today, datetime.max.time()), tz)
        patients = {}
        qs = Appointment.objects.select_related("patient__user", "doctor__user").filter(
            start_at__gte=start, start_at__lte=end, status__in=[Appointment.BOOKED, Appointment.CONFIRMED]
        ).order_by("start_at")
        for appt in qs:
            user = appt.patient.user
            if not user.whatsapp_opt_in or not user.phone:
                continue
            patients.setdefault(user.id, {"user": user, "appointments": []})["appointments"].append(appt)
        for group in patients.values():
            user, appointments = group["user"], group["appointments"]
            if WhatsAppDailySummaryLog.objects.filter(user=user, summary_date=today, status="sent").exists():
                continue
            lang = (user.preferred_language or "en").lower().split("-")[0]
            if lang not in TRANSLATIONS: lang = "en"
            template = templates.get(lang)
            if not template:
                self.stderr.write(f"Skipping {user.username}: set WHATSAPP_TEMPLATE_{lang.upper()} to an approved Meta template name.")
                continue
            # Template should have body parameters {{1}}=name, {{2}}=date, {{3}}=appointment summary.
            strings = TRANSLATIONS[lang]
            lines = [strings["line"].format(time=timezone.localtime(a.start_at).strftime("%I:%M %p"), doctor=a.doctor.user.get_full_name() or a.doctor.user.username, status=a.status.replace("_", " ").lower()) for a in appointments]
            summary = "\n".join(lines) if lines else strings["empty"]
            components = [{"type":"body","parameters":[{"type":"text","text":user.first_name or user.username},{"type":"text","text":today.strftime("%d %b %Y")},{"type":"text","text":summary[:900]}]}]
            payload = {"messaging_product":"whatsapp","to":"".join(ch for ch in user.phone if ch.isdigit()),"type":"template","template":{"name":template,"language":{"code":lang},"components":components}}
            request = urllib.request.Request(f"https://graph.facebook.com/{version}/{phone_id}/messages", data=json.dumps(payload).encode(), headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"}, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    data = json.loads(response.read().decode())
                WhatsAppDailySummaryLog.objects.update_or_create(user=user, summary_date=today, defaults={"status":"sent","provider_message_id":(data.get("messages") or [{}])[0].get("id", ""),"error":""})
                self.stdout.write(self.style.SUCCESS(f"Sent daily summary to {user.username}"))
            except (urllib.error.URLError, urllib.error.HTTPError, ValueError) as exc:
                WhatsAppDailySummaryLog.objects.update_or_create(user=user, summary_date=today, defaults={"status":"failed","error":str(exc)[:2000]})
                self.stderr.write(self.style.ERROR(f"WhatsApp delivery failed for {user.username}: {exc}"))
