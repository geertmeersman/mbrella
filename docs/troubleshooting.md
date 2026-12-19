# Troubleshooting

## Enable Debug Logging

1. Go to **Settings > Devices & Services**.
2. Click the three dots for the Mbrella integration.
3. Select **Enable Debug Logging**.

## Manual debug logging

Add the following to your `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.mbrella: debug
    custom_components.mbrella.client: debug
    custom_components.mbrella.config_flow: debug
```

## Authentication errors

If you see `Silent auth failed: login_required`:

1. Go to **Settings > Devices & Services**.
2. Click **Re-authenticate** on the Mbrella integration.
3. Log in to [https://app.mbrella.io](https://app.mbrella.io) in your browser.
4. Open DevTools (F12) → **Application** → **Cookies** → `https://login.mbrella.io`.
5. Copy the `auth0` and `did` cookie values and paste them in the form.

This is needed when Home Assistant has been offline for more than 1 hour.
