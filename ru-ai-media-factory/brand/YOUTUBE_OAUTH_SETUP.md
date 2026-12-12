# Connect NeuroTech RU to YouTube (existing Google account)

1. Create the channel while signed into the Google account you want to own it:
   YouTube > profile menu > Settings > Add or manage channel(s) > Create a channel.
2. Use channel name `NeuroTech RU`; check whether `@NeuroTechRU` is available.
3. Open Google Cloud Console and create/select a project.
4. Enable **YouTube Data API v3**.
5. Configure OAuth consent screen. For initial local development, use Testing
   and add your Google account as a test user if required.
6. Create an OAuth 2.0 Client ID of type **Desktop app** and download its JSON.
7. Store it locally as `secrets/youtube-client-secret.json` (never commit it).
8. The application should request only the scopes it needs. For uploads,
   use `https://www.googleapis.com/auth/youtube.upload`; for reading the
   authenticated channel, use `https://www.googleapis.com/auth/youtube.readonly`.
   Add analytics scopes only when we implement analytics.
9. Run the local OAuth flow. Google opens a browser; sign in and approve access.
10. Verify channel identity using `channels.list` with `mine=true`.
11. First upload must be private. Public publishing stays disabled until tests
    and release gates pass.

Never send your Google password, 2FA codes, OAuth client secret, or token file
to Claude/chat. OAuth should happen in your own browser and secrets stay local.
