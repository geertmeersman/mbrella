<img src="https://github.com/geertmeersman/mbrella/raw/main/custom_components/mbrella/brand/logo.png"
     alt="Mbrella Logo"
     align="right"
     style="width: 200px; margin-right: 10px;" />

# Mbrella for Home Assistant

A Home Assistant integration to monitor your **Mbrella** mobility budget.

---

[![Maintainer](https://img.shields.io/badge/maintainer-Geert%20Meersman-green?style=for-the-badge&logo=github)](https://github.com/geertmeersman)
[![Buy me an Omer](https://img.shields.io/badge/Buy%20me%20an%20Omer-donate-yellow?style=for-the-badge&logo=buymeacoffee)](https://www.buymeacoffee.com/geertmeersman)

[![MIT License](https://img.shields.io/github/license/geertmeersman/mbrella?style=flat-square)](https://github.com/geertmeersman/mbrella/blob/master/LICENSE)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=flat-square)](https://github.com/hacs/integration)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?style=flat-square)](https://my.home-assistant.io/redirect/hacs_repository/?owner=geertmeersman&repository=mbrella&category=integration)

[![GitHub Issues](https://img.shields.io/github/issues/geertmeersman/mbrella)](https://github.com/geertmeersman/mbrella/issues)
[![Resolve Time](http://isitmaintained.com/badge/resolution/geertmeersman/mbrella.svg)](http://isitmaintained.com/project/geertmeersman/mbrella)
[![Open Issues](http://isitmaintained.com/badge/open/geertmeersman/mbrella.svg)](http://isitmaintained.com/project/geertmeersman/mbrella)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](https://github.com/geertmeersman/mbrella/pulls)

[![Validation Status](https://github.com/geertmeersman/mbrella/actions/workflows/validate.yml/badge.svg)](https://github.com/geertmeersman/mbrella/actions/workflows/validate.yml)
[![Python](https://img.shields.io/badge/Python-FFD43B?logo=python)](https://github.com/geertmeersman/mbrella/search?l=python)
[![Latest Release](https://img.shields.io/github/v/release/geertmeersman/mbrella?logo=github)](https://github.com/geertmeersman/mbrella/releases)
[![Downloads (latest release)](https://img.shields.io/github/downloads/geertmeersman/mbrella/latest/total)](https://github.com/geertmeersman/mbrella/releases/latest)
[![Last Commit](https://img.shields.io/github/last-commit/geertmeersman/mbrella)](https://github.com/geertmeersman/mbrella/commits)

---

## Table of contents

- [Mbrella for Home Assistant](#mbrella-for-home-assistant)
  - [Features](#features)
  - [Sensors](#sensors)
  - [Installation](#installation)
    - [Using HACS (recommended)](#using-hacs-recommended)
    - [Manual](#manual-installation)
  - [Authentication](#authentication)
  - [Contributions](#contributions)
  - [Troubleshooting](#troubleshooting)
  - [Disclaimer](#disclaimer)

## Features

- 🚲 Trips count this month with monthly breakdown
- 💶 Allowance amount this month
- 📏 Kilometers this month
- 🕐 Recent trips list (last 20)
- ✅ Allowances pending / approved / refused
- 📊 Total allowance per year with distribution per category

## Sensors

| Sensor | Description | Attributes |
|--------|-------------|------------|
| `trips_count` | Number of trips this month | `monthly`, `allowances_count`, `registered_km`, `co2_emissions_g`, `main_transport_mode` |
| `allowance_amount` | Allowance amount this month (€) | `monthly`, `registered_km`, `main_transport_mode` |
| `km_this_month` | Kilometers registered this month | `monthly` |
| `trips_recent` | Number of recent trips (last 20) | `trips` (list), `monthly` |
| `allowances_pending` | Number of pending allowances | `total_amount`, `recent` (list) |
| `allowances_approved` | Number of approved allowances | `total_amount`, `recent` (list) |
| `allowances_refused` | Number of refused allowances | `total_amount`, `recent` (list) |
| `total_allowance` | Total allowance current year (€) | `yearly`, `distribution` |

## Installation

### Using HACS (recommended)

**Click on this button:**

[![Open your Home Assistant instance and open the repository inside the Home Assistant Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg?style=flat-square)](https://my.home-assistant.io/redirect/hacs_repository/?owner=geertmeersman&repository=mbrella&category=integration)

**or follow these steps:**

1. Search for `Mbrella` in HACS and install it.
2. Restart Home Assistant.
3. Go to **Settings > Devices & Services > Integrations** and add `Mbrella`.

### Manual Installation

1. Copy the `custom_components/mbrella` directory to `config/custom_components/mbrella`.
2. Restart Home Assistant.
3. Follow steps 3 and 4 from the HACS installation.

## Authentication

Mbrella uses [Auth0](https://auth0.com) with a browser-based login flow (no username/password API). You can authenticate in two ways during initial setup, re-authentication, or via **Configure (Options)**:

1. **`auth-service` (recommended)** — uses a self-hosted [auth-service](https://github.com/geertmeersman/auth-service) container to perform the browser login and re-authenticate automatically when tokens expire.
2. **Manual Auth0 cookies** — reuse existing `auth0` and `did` session cookies copied from your browser.

### How it works

```mermaid
flowchart TD
    subgraph A["Option A: auth-service (recommended)"]
        HA1["Home Assistant"] -->|"POST /mbrella/login"| AS["auth-service (Playwright + Chromium)"]
        AS -->|"access_token, refresh_token, cookies"| HA1
    end

    subgraph B["Option B: Manual cookies"]
        BR["Browser login (app.mbrella.io)"] -->|"Copy auth0 + did cookies"| HA2["Home Assistant"]
    end

    HA1 --> TOK["access_token + refresh_token"]
    HA2 --> PKCE["Silent OAuth2 authorize (PKCE)"]
    PKCE --> TOK
    TOK --> DPOP["DPoP token rotation (every 20 min)"]
    DPOP -->|"New access_token + refresh_token"| TOK
```

### Initial setup

#### Option 1: Via `auth-service` (recommended)

1. Deploy and start [`geertmeersman/auth-service`](https://github.com/geertmeersman/auth-service) on your internal network (default container port `8080`, commonly mapped to `8099`).
2. In Home Assistant, add **Mbrella** and choose the **`auth-service`** login option.
3. Fill in the required fields:
   - **Auth service URL** (`auth_service_url`): URL of your service, e.g. `http://127.0.0.1:8099` (default) or `http://<your-server-ip>:8099` / `http://auth-service:8080` on a shared Docker network.
   - **API key** (`api_key`): the `API_KEY` configured on the `auth-service` container.
   - **Email** (`email`): your Mbrella account email address.
   - **Password** (`password`): your Mbrella account password.

> **Note:** When using `auth-service`, your credentials are stored in the Home Assistant config entry so the integration can log in again automatically if both tokens and cookies expire. Keep `auth-service` on your internal network only.

#### Option 2: Manual browser cookies

1. Log in to [https://app.mbrella.io](https://app.mbrella.io) in your browser.
2. Open [https://login.mbrella.io/authorize](https://login.mbrella.io/authorize) in the **same browser** (it will show an error page — that's normal).
3. Open DevTools (F12) → **Application** → **Cookies** → `https://login.mbrella.io` and copy the `auth0` and `did` cookie values.
4. In Home Assistant, add **Mbrella**, choose the cookie login option, and enter:
   - **Auth0 cookie** (`auth0_cookie`)
   - **DID cookie** (`did_cookie`)

### Token lifecycle

| What | Lifetime | How renewed |
|------|----------|-------------|
| Access token | 60 min | Automatically via DPoP refresh |
| Refresh token | 60 min (rotates) | Automatically every 20 min |
| Auth0 session (cookies) | Browser session | Automatically via `auth-service` (if configured), or manually via re-auth |

As long as Home Assistant is running, tokens are rotated automatically every 20 minutes. If Home Assistant is **offline for more than 1 hour** and both tokens have expired:
- With **`auth-service`**, the integration can re-login automatically (or you can trigger re-auth in the UI and choose **auth-service**).
- With **manual cookies**, Home Assistant will show a **re-authentication notification** asking for fresh cookies (you can also switch to `auth-service` during re-auth or in **Configure**).

### DPoP (Demonstrating Proof of Possession)

The Mbrella app uses [DPoP](https://datatracker.ietf.org/doc/html/rfc9449) — a security mechanism that cryptographically binds tokens to a specific keypair. This integration generates an EC P-256 keypair on first setup, stores it in the config entry, and includes a signed DPoP proof with every token refresh request. This matches the behaviour of the official Mbrella Android app.

---

## Contributions

Contributions are welcome! Please read the [Contribution Guidelines](CONTRIBUTING.md) before submitting a PR.

---

## Troubleshooting

→ Full troubleshooting guide: [docs/troubleshooting.md](docs/troubleshooting.md)

---

## Disclaimer

🚨 This project is not affiliated with Mbrella. It was developed by analyzing the Mbrella mobile app and web application. Use at your own risk.
