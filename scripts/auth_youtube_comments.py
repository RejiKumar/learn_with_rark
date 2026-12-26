#!/usr/bin/env python3
"""Run ONCE on your own computer to allow the bot to answer YouTube comments.

Same steps as auth_once.py (client_secret.json next to this file, pip install google-auth-oauthlib), but the permission
asked for is "manage your YouTube account comments". Sign in with the Google account that owns the RARK channel.
Copy the printed value into GitHub: Settings > Secrets and variables > Actions > New secret named YT_COMMENT_REFRESH_TOKEN.
Never paste it into chat or commit it. The upload token YT_REFRESH_TOKEN stays as it is.
"""
from google_auth_oauthlib.flow import InstalledAppFlow
flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", scopes=["https://www.googleapis.com/auth/youtube.force-ssl"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_COMMENT_REFRESH_TOKEN =", creds.refresh_token)
