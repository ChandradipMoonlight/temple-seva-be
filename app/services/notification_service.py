"""Email notification service"""
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import get_settings

settings = get_settings()


class NotificationService:
    """Email notification service"""

    async def send_email(self, recipient_email: str, subject: str, body: str, html_body: str = None):
        """Send email notification"""
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            # Log warning but don't fail
            print(f"Email not configured. Would send to {recipient_email}: {subject}")
            return

        message = MIMEMultipart("alternative")
        message["From"] = settings.EMAIL_FROM
        message["To"] = recipient_email
        message["Subject"] = subject

        # Add text and HTML parts
        text_part = MIMEText(body, "plain")
        message.attach(text_part)

        if html_body:
            html_part = MIMEText(html_body, "html")
            message.attach(html_part)

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=True,
            )
        except Exception as e:
            raise Exception(f"Failed to send email: {str(e)}")

    async def send_report_ready_notification(
        self, recipient_email: str, report_url: str, report_name: str
    ):
        """Send report ready notification"""
        subject = f"Report Ready: {report_name}"
        body = f"Your report '{report_name}' is ready for download.\n\nDownload link: {report_url}"
        html_body = f"""
        <html>
          <body>
            <h2>Report Ready</h2>
            <p>Your report <strong>{report_name}</strong> is ready for download.</p>
            <p><a href="{report_url}">Download Report</a></p>
          </body>
        </html>
        """
        await self.send_email(recipient_email, subject, body, html_body)

    async def send_reconciliation_alert(self, recipient_email: str, mismatch_amount: float):
        """Send reconciliation mismatch alert"""
        subject = "Reconciliation Mismatch Alert"
        body = f"Reconciliation mismatch detected. Amount difference: ₹{mismatch_amount:,.2f}"
        await self.send_email(recipient_email, subject, body)


# Global instance
notification_service = NotificationService()
