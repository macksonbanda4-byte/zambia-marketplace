import json
import os
import urllib.request
from django.core.mail.backends.base import BaseEmailBackend

class BrevoAPIEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        api_key = os.environ.get("BREVO_API_KEY", "").strip()
        if not api_key:
            return 0

        sent_count = 0
        for message in email_messages:
            from_email = message.from_email or os.environ.get("DEFAULT_FROM_EMAIL", "noreply@NervianMarket.com")
            payload = {
                "sender": {"email": from_email, "name": "NervianMarket"},
                "to": [{"email": addr} for addr in message.to],
                "subject": message.subject,
                "textContent": message.body,
            }
            req = urllib.request.Request(
                "https://brevo.com" + "/v3/smtp/email",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "accept": "application/json",
                    "content-type": "application/json",
                    "api-key": api_key,
                },
                method="POST",
            )

            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if 200 <= resp.status < 300:
                        sent_count += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return sent_count
