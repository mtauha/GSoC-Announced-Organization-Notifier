import smtplib
import os
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("email_sender.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def send_email_with_attachment(
    csv_file_path: str = "scraped_data.csv",
    subject: str = None
) -> bool:
    """
    Send an email with the CSV file as an attachment.

    Args:
        csv_file_path: Path to the CSV file to attach
        subject: Email subject (defaults to timestamped subject)

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    # Get credentials from environment variables
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")
    recipient_email = os.getenv("RECIPIENT_EMAIL")

    # Validate required environment variables
    if not all([sender_email, sender_password, recipient_email]):
        logger.error(
            "Missing required environment variables. "
            "Please set SENDER_EMAIL, SENDER_PASSWORD, and RECIPIENT_EMAIL in .env file"
        )
        return False

    # Check if CSV file exists
    if not os.path.exists(csv_file_path):
        logger.error(f"CSV file not found: {csv_file_path}")
        return False

    # Default subject with timestamp
    if subject is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        subject = f"GSoC 2026 Organizations List - {timestamp}"

    try:
        # Create message
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg["Subject"] = subject

        # Email body
        body = f"""Hello,

Please find attached the latest GSoC 2026 organizations list.

Generated on: {datetime.now().strftime("%Y-%m-%d at %H:%M:%S")}

This email was sent automatically by the GSoC scraper cron job.

Best regards,
GSoC Scraper Bot
"""
        msg.attach(MIMEText(body, "plain"))

        # Attach CSV file
        with open(csv_file_path, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())

        encoders.encode_base64(part)

        # Add header with filename
        filename = os.path.basename(csv_file_path)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename= {filename}"
        )
        msg.attach(part)

        # Connect to Gmail SMTP server and send
        logger.info("Connecting to Gmail SMTP server...")
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipient_email, msg.as_string())

        logger.info(f"Email sent successfully to {recipient_email}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "Authentication failed. For Gmail, make sure you're using an App Password. "
            "See: https://support.google.com/accounts/answer/185833"
        )
        return False
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error occurred: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def test_email_connection() -> bool:
    """
    Test if the email configuration is correct by sending a simple test email.

    Returns:
        bool: True if test email sent successfully, False otherwise
    """
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")
    recipient_email = os.getenv("RECIPIENT_EMAIL")

    if not sender_email or not sender_password or not recipient_email:
        logger.error(
            "Missing required environment variables. "
            "Please set SENDER_EMAIL, SENDER_PASSWORD, and RECIPIENT_EMAIL in .env file"
        )
        return False

    try:
        msg = MIMEText("This is a test email from GSoC Scraper. Your email configuration is working correctly!")
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg["Subject"] = "GSoC Scraper - Test Email"

        logger.info("Testing email connection...")
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipient_email, msg.as_string())

        logger.info("Test email sent successfully!")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "Authentication failed. For Gmail, make sure you're using an App Password. "
            "See: https://support.google.com/accounts/answer/185833"
        )
        return False
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error occurred: {e}")
        return False
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Send GSoC organizations CSV file via email"
    )
    parser.add_argument(
        "--file",
        default="scraped_data.csv",
        help="Path to the CSV file to send (default: scraped_data.csv)"
    )
    parser.add_argument(
        "--subject",
        default=None,
        help="Custom email subject"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Send a test email to verify configuration"
    )

    args = parser.parse_args()

    if args.test:
        success = test_email_connection()
    else:
        success = send_email_with_attachment(
            csv_file_path=args.file,
            subject=args.subject
        )

    exit(0 if success else 1)
