"""Weekly email digest builder and sender (Resend API or Gmail SMTP)."""

from __future__ import annotations

import html
import os
import smtplib
from email.message import EmailMessage
from typing import Any

import httpx


def _format_job_row_html(job: dict[str, Any]) -> str:
    title = html.escape(str(job.get("title") or "Untitled"))
    url = html.escape(str(job.get("url") or "#"))
    employer = html.escape(str(job.get("employer") or "Unknown employer"))
    location = html.escape(str(job.get("location") or "Location TBC"))
    salary = html.escape(
        str(job.get("salary_text") or job.get("grade_or_band") or "Salary not listed")
    )
    source_label = "NHS Jobs" if job.get("source") == "nhs_jobs" else "Civil Service"
    closing = job.get("closing_at")
    closing_str = (
        closing.strftime("%d %b %Y")
        if hasattr(closing, "strftime")
        else (str(closing)[:10] if closing else "")
    )
    closing_html = f" &middot; Closes {html.escape(closing_str)}" if closing_str else ""

    return (
        "<li style='margin-bottom:14px;line-height:1.45;'>"
        f"<a href='{url}' style='color:#0f4c81;font-weight:600;text-decoration:none;'>{title}</a>"
        f" <span style='font-size:12px;color:#52606d;'>({source_label})</span><br/>"
        f"<span style='font-size:13px;color:#334e68;'>{employer} &middot; {location} &middot; {salary}{closing_html}</span>"
        "</li>"
    )


def build_digest_content(
    new_jobs: list[dict[str, Any]],
    closing_soon: list[dict[str, Any]],
    lookback_days: int = 7,
) -> tuple[str, str, str]:
    """Return (subject, plain_text_body, html_body) for the email digest."""
    subject = f"Data Job Hunter: {len(new_jobs)} new role(s) in the last {lookback_days} days"

    lines = [
        f"Data Job Hunter Weekly Summary (last {lookback_days} days)",
        "=" * 52,
        f"\nNew roles ({len(new_jobs)}):",
    ]
    if new_jobs:
        for job in new_jobs:
            lines.append(
                f"- {job.get('title')} | {job.get('employer') or 'N/A'} | "
                f"{job.get('location') or 'N/A'} | {job.get('salary_text') or 'N/A'}\n  {job.get('url')}"
            )
    else:
        lines.append("- No new matching roles found this period.")

    lines.append(f"\nClosing soon ({len(closing_soon)}):")
    if closing_soon:
        for job in closing_soon:
            lines.append(
                f"- {job.get('title')} ({job.get('employer') or 'N/A'}) - {job.get('url')}"
            )
    else:
        lines.append("- No roles closing in the next 7 days.")

    plain_text = "\n".join(lines)

    new_html = (
        "<ul style='padding-left:18px;'>"
        + "".join(_format_job_row_html(j) for j in new_jobs)
        + "</ul>"
        if new_jobs
        else "<p style='color:#52606d;'>No new matching roles found this period.</p>"
    )
    closing_html = (
        "<ul style='padding-left:18px;'>"
        + "".join(_format_job_row_html(j) for j in closing_soon)
        + "</ul>"
        if closing_soon
        else "<p style='color:#52606d;'>No roles closing in the next 7 days.</p>"
    )

    html_body = f"""<!doctype html>
<html>
  <body style="font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#102a43;max-width:680px;margin:0 auto;padding:24px;">
    <h1 style="font-size:20px;margin:0 0 6px;">Data Job Hunter Weekly Digest</h1>
    <p style="font-size:14px;color:#486581;margin:0 0 20px;">
      Cardiff / hybrid &middot; NHS Wales Band 7+ &amp; Civil Service equivalent &middot; Last {lookback_days} days
    </p>
    <h2 style="font-size:16px;border-bottom:1px solid #d9e2ec;padding-bottom:4px;">
      New roles ({len(new_jobs)})
    </h2>
    {new_html}
    <h2 style="font-size:16px;border-bottom:1px solid #d9e2ec;padding-bottom:4px;margin-top:24px;">
      Closing soon ({len(closing_soon)})
    </h2>
    {closing_html}
  </body>
</html>
"""
    return subject, plain_text, html_body


def send_via_resend(
    to_email: str,
    from_email: str,
    subject: str,
    text_body: str,
    html_body: str,
    api_key: str,
) -> None:
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "from": from_email,
            "to": [to_email],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        },
        timeout=20.0,
    )
    response.raise_for_status()


def send_via_smtp(
    to_email: str,
    from_email: str,
    subject: str,
    text_body: str,
    html_body: str,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP_SSL(smtp_host, smtp_port) as server:
        server.login(smtp_user, smtp_password)
        server.send_message(msg)


def send_digest_email(subject: str, text_body: str, html_body: str) -> str:
    """Send digest email using Resend API (preferred) or SMTP fallback."""
    to_email = os.getenv("DIGEST_TO_EMAIL", "").strip()
    if not to_email:
        raise RuntimeError("DIGEST_TO_EMAIL is not set.")

    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    from_email = os.getenv("DIGEST_FROM_EMAIL", "Data Job Hunter <onboarding@resend.dev>").strip()

    if resend_key:
        send_via_resend(to_email, from_email, subject, text_body, html_body, resend_key)
        return "resend"

    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    if smtp_user and smtp_password:
        smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
        smtp_port = int(os.getenv("SMTP_PORT", "465"))
        send_via_smtp(
            to_email=to_email,
            from_email=from_email or smtp_user,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_user=smtp_user,
            smtp_password=smtp_password,
        )
        return "smtp"

    raise RuntimeError(
        "Configure either RESEND_API_KEY or SMTP_USER/SMTP_PASSWORD to send digest emails."
    )
