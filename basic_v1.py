# import section
import gspread # pyright: ignore[reportMissingImports]
from oauth2client.service_account import ServiceAccountCredentials # pyright: ignore[reportMissingImports]
import pandas as pd # pyright: ignore[reportMissingModuleSource]
from datetime import datetime
import pytz # pyright: ignore[reportMissingModuleSource]
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import credentials as cred # credentials file

env = 'UAT'
ist = pytz.timezone("Asia/Kolkata")
today = datetime.now(ist).date()

# code section -- version 1.0
class v1():
    def gspread(self, x):
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(cred.cred, scope)
        client = gspread.authorize(creds)
        sheet = client.open_by_url(x).sheet1
        return sheet

    def data_transform(self):
        mail_entry = self.gspread(cred.mail_entry)
        data = mail_entry.get_all_records()
        data = pd.DataFrame(data)
        data = data[data['category'] == env]
        data.replace("", pd.NA, inplace=True)
        data.dropna(subset=['name', 'component', 'email_id', 'priority', 'target_date', 'alert_days', 'mail_body', 'mail_sub', 'interval_days', 'index'], how='any', inplace=True)
        data['target_date'] = pd.to_datetime(data['target_date'],  errors='coerce').dt.date
        return data

    def data_log(self, log_level, message):
        log_sheet = self.gspread(cred.log_sheet)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_sheet.append_row([timestamp, log_level, message])

    def sanjay_notifier(self, df):
        date_diff_0 = (df['target_date'] - today).days
        date_diff_1 = str(date_diff_0) + " days left"
        date_diff_2 = "out of date " + str(date_diff_0) + " days passed"
        if(date_diff_0 > 0):
            date_diff = date_diff_1
        elif(date_diff_0 < 0):
            date_diff = date_diff_2
        else:
            date_diff = "today is last day"
        sender_email = "sanjay.govimala@gmail.com"
        sender_name = "Sanjay IT Works"
        reply_to_email = 'sanjay.govimala@gmail.com'
        receiver_email = df['email_id']
        ID = df['index']
        subject = f"Alert from Sanjay IT Works | Action to be taken for {df['mail_sub']}"
        body = f"""
<html>
  <head></head>
  <body>
    <p style="font-family: Calibri, sans-serif; color: #000000; font-size: 12px;">
      <b>Hi {df['name']},</b>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #303030; font-size: 12px;">
      <b>Alert Notification from Sanjay!</b>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #000000; font-size: 12px;">
    This is the remainder for you to take action on {df['mail_body']} and {date_diff}<br><br>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #333333; font-size: 14px;">
      <b>Regards,</b>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #7A513C; font-size: 14px;">
      <b>Sanjay,</b>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #4682B4; font-size: 14px;">
      <b>sanjay.govimala@gmail.com,</b>
    </p>
    <p style="font-family: Calibri, sans-serif; color: #5C4033; font-size: 14px;">
      <b>+91 XXX-XXX-XXXX.</b>
    </p>
  </body>
</html>
"""
        message = MIMEMultipart()
        message["From"] = f"{sender_name} <{sender_email}>"  # Alias in the From field
        message["To"] = receiver_email
        message["Subject"] = subject
        message['Reply-To'] = reply_to_email
        message.attach(MIMEText(body, "html"))
        smtp_server = "smtp.gmail.com"
        smtp_port = 587  # For sending emails via TLS
        # Login credentials (use app-specific password for Gmail if 2-step verification is enabled)
        password = cred.password
        try:
            # Connect to Gmail's SMTP server
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()  # Start TLS encryption
                server.login(sender_email, password)  # Log in to your Gmail account
                server.sendmail(sender_email, receiver_email, message.as_string())  # Send email
            self.data_log("INFO", f"Email {ID} sent successfully to {receiver_email} for {df['mail_sub']}")
        except Exception as e:
            self.data_log("ERROR", f"Failed {ID} to send email to {receiver_email}: {str(e)}")

# Execution Block
if __name__ == "__main__":
    notifier = v1()
    df = notifier.data_transform()
    if env == 'UAT':
        for _, row in df.iterrows():
            notifier.sanjay_notifier(row)
    else:
        for _, row in df.iterrows():
            date_diff = (row['target_date'] - notifier.today).days
            if date_diff < 0 or date_diff % int(row['interval_days']) == 0:
                notifier.sanjay_notifier(row)
